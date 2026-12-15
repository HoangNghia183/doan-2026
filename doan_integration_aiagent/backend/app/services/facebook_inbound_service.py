"""Facebook Messenger webhook: map PSID → conversation, AI reply, outbound send."""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Customer, ExternalUserIdentity, Message
from app.models.channel_connection import ChannelConnection, ChannelType
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.services.chatbot_service import ChatbotService
from app.services.conversation_service import ConversationService
from app.services.contact_confirmation_service import upsert_user_confirmed_contact
from app.services.demo_shop_write import shop_request
from app.models.organization import Organization
from app.services.facebook_channel_service import (
    decrypt_page_access_token,
    fetch_messenger_user_profile,
    messenger_display_name,
    messenger_profile_pic_url,
    send_messenger_message_bundle,
    send_text_message,
)
from app.services.notification_service import NotificationService
from app.services.facebook_batch_service import try_schedule_facebook_batch
from app.services.facebook_inbound_normalize import normalize_facebook_messaging_event

logger = logging.getLogger(__name__)
MACH_MOBILE = "mach-mobile-demo"


def _guest_id_for_psid(psid: str) -> str:
    return f"fb:{psid}"


async def _get_or_create_identity_and_conversation(
    db: AsyncSession,
    organization_id: uuid.UUID,
    page_id: str,
    psid: str,
    profile_name: Optional[str],
    profile_pic_url: Optional[str] = None,
    *,
    use_shop_checkout: bool = False,
) -> Conversation:
    """Resolve ExternalUserIdentity + Customer + active Conversation for Facebook."""
    if use_shop_checkout:
        await db.execute(select(func.pg_advisory_xact_lock(
            func.hashtext(f"facebook-identity:{organization_id}:{psid}")
        )))
        await db.execute(insert(ExternalUserIdentity).values(
            organization_id=organization_id,
            channel=ChannelType.FACEBOOK,
            external_user_id=psid,
            channel_external_id=page_id,
            profile={},
        ).on_conflict_do_nothing(constraint="uix_external_user_identity_org_channel_user"))
    r = await db.execute(
        select(ExternalUserIdentity).where(
            ExternalUserIdentity.organization_id == organization_id,
            ExternalUserIdentity.channel == ChannelType.FACEBOOK,
            ExternalUserIdentity.external_user_id == psid,
        )
    )
    ext = r.scalar_one_or_none()

    customer_id: Optional[uuid.UUID] = None
    if use_shop_checkout:
        assert ext is not None
        ext.channel_external_id = page_id
        ext.profile = {
            **(ext.profile or {}),
            **({"name": profile_name} if profile_name else {}),
            **({"profile_pic": profile_pic_url} if profile_pic_url else {}),
        }
    elif ext and ext.customer_id:
        customer_id = ext.customer_id
        cust = await db.get(Customer, customer_id)
        if cust:
            if profile_name:
                cust.name = profile_name
            ed = dict(cust.extra_data) if isinstance(cust.extra_data, dict) else {}
            ed.setdefault("source", "facebook")
            ed["psid"] = psid
            if profile_pic_url:
                ed["avatar_url"] = profile_pic_url
            cust.extra_data = ed
            db.add(cust)
        pr = dict(ext.profile or {})
        if profile_name:
            pr["name"] = profile_name
        if profile_pic_url:
            pr["profile_pic"] = profile_pic_url
        ext.channel_external_id = page_id
        ext.profile = pr
        db.add(ext)
        await db.flush()
    else:
        ed_new: dict = {"source": "facebook", "psid": psid}
        if profile_pic_url:
            ed_new["avatar_url"] = profile_pic_url
        cust = Customer(
            organization_id=organization_id,
            name=profile_name or f"Facebook {psid[:8]}",
            extra_data=ed_new,
        )
        db.add(cust)
        await db.flush()
        customer_id = cust.id

        if ext:
            ext.customer_id = customer_id
            ext.channel_external_id = page_id
            ep: dict = {}
            if profile_name:
                ep["name"] = profile_name
            if profile_pic_url:
                ep["profile_pic"] = profile_pic_url
            ext.profile = {**(ext.profile or {}), **ep}
            db.add(ext)
        else:
            ep2: dict = {}
            if profile_name:
                ep2["name"] = profile_name
            if profile_pic_url:
                ep2["profile_pic"] = profile_pic_url
            db.add(
                ExternalUserIdentity(
                    organization_id=organization_id,
                    channel=ChannelType.FACEBOOK,
                    external_user_id=psid,
                    channel_external_id=page_id,
                    customer_id=customer_id,
                    profile=ep2,
                )
            )
        await db.flush()

    gid = _guest_id_for_psid(psid)
    conv_result = await db.execute(
        select(Conversation)
        .where(
            Conversation.organization_id == organization_id,
            Conversation.guest_id == gid,
            Conversation.channel == "facebook",
            Conversation.status.notin_([ConversationStatus.RESOLVED, ConversationStatus.CLOSED]),
        )
        .order_by(Conversation.created_at.desc())
        .limit(1)
    )
    conv = conv_result.scalar_one_or_none()
    extra = {"facebook_page_id": page_id, "facebook_psid": psid}
    if use_shop_checkout:
        profile = (ext.profile if ext else None) or {}
        extra["facebook_name"] = profile.get("name") or f"Facebook {psid[:8]}"
        if profile.get("profile_pic"):
            extra["facebook_profile_pic"] = profile["profile_pic"]
    if conv:
        updated = {**(conv.extra_data or {}), **extra}
        if updated != conv.extra_data:
            conv.extra_data = updated
        return conv

    conv = Conversation(
        organization_id=organization_id,
        customer_id=customer_id,
        guest_id=gid,
        status=ConversationStatus.AI_HANDLING,
        channel="facebook",
        extra_data=extra,
    )
    db.add(conv)
    await db.flush()
    return conv


async def _already_processed(db: AsyncSession, external_mid: str) -> bool:
    if not external_mid:
        return False
    r = await db.execute(
        select(Message.id).where(Message.external_message_id == external_mid).limit(1)
    )
    if r.scalar_one_or_none() is not None:
        return True
    try:
        from app.core.redis import get_redis

        redis = await get_redis()
        if await redis.get(f"fb:processed_mid:{external_mid}"):
            return True
    except Exception:
        pass
    return False


async def _mark_facebook_mids_processed_redis(mids: List[str]) -> None:
    """Mark mids as processed so Meta webhook redelivery is ignored."""
    try:
        from app.core.redis import get_redis

        r = await get_redis()
        for m in mids:
            if m:
                await r.set(f"fb:processed_mid:{m}", "1", ex=604800)
    except Exception as e:
        logger.warning("Facebook processed_mid Redis set failed: %s", e)


async def deliver_facebook_ai_messages_after_turn(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    after_customer_message_id: uuid.UUID,
    recipient_psid: str,
    page_access_token: str,
) -> None:
    """Send all AI messages created after the customer message to Messenger."""
    user_msg = await db.get(Message, after_customer_message_id)
    if not user_msg:
        return

    r = await db.execute(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.sender == MessageSender.AI,
            or_(
                Message.created_at > user_msg.created_at,
                and_(
                    Message.created_at == user_msg.created_at,
                    Message.id != user_msg.id,
                ),
            ),
        )
        .order_by(Message.created_at, Message.id)
    )
    ai_messages: List[Message] = list(r.scalars().all())
    for msg in ai_messages:
        try:
            await send_messenger_message_bundle(
                page_access_token, recipient_psid, msg.content or ""
            )
        except Exception as e:
            logger.exception("Failed to send AI line to Messenger: %s", e)


async def finalize_facebook_customer_message(
    db: AsyncSession,
    conn: ChannelConnection,
    page_id: str,
    psid: str,
    merged_text: str,
    mids: List[str],
    events: List[Dict[str, Any]],
    *,
    skip_ai: bool = False,
) -> None:
    """Persist one customer message, notify, optional AI + Messenger outbound."""
    page_token = decrypt_page_access_token(conn)
    if not page_token:
        logger.error(
            "Facebook page token missing for org=%s page=%s",
            conn.organization_id,
            page_id,
        )
        return

    profile_raw = await fetch_messenger_user_profile(page_token, str(psid))
    disp_name = messenger_display_name(profile_raw)
    pic_url = messenger_profile_pic_url(profile_raw)

    org = await db.get(Organization, conn.organization_id)
    use_shop_checkout = org is not None and org.slug == MACH_MOBILE
    conv = await _get_or_create_identity_and_conversation(
        db,
        organization_id=conn.organization_id,
        page_id=page_id,
        psid=str(psid),
        profile_name=disp_name,
        profile_pic_url=pic_url,
        use_shop_checkout=use_shop_checkout,
    )

    ext_id = next((m for m in mids if m), None)
    meta: dict = {}
    nonempty_mids = [m for m in mids if m]
    if len(nonempty_mids) > 1:
        meta["facebook_batched"] = True
        meta["facebook_mids"] = nonempty_mids
    if skip_ai:
        meta["facebook_skip_ai"] = True

    if len(events) == 1:
        raw_payload: Any = events[0]
    else:
        raw_payload = {"facebook_batched": True, "events": events}

    user_message = await ConversationService.add_message(
        db=db,
        conversation_id=conv.id,
        sender=MessageSender.CUSTOMER,
        content=merged_text,
        external_message_id=ext_id,
        metadata=meta if meta else None,
        raw_payload=raw_payload,
    )

    # Opportunistically extract phone number from message text
    if conv.customer_id and merged_text and not use_shop_checkout:
        try:
            from app.services.contact_extraction_service import try_fill_customer_phone_from_message
            await try_fill_customer_phone_from_message(db, conv.customer_id, merged_text)
        except Exception:
            pass

    await db.commit()

    await _mark_facebook_mids_processed_redis(nonempty_mids)

    try:
        from app.api.v1 import chat as chat_api

        await chat_api.manager.broadcast_to_conversation(
            str(conv.id),
            {
                "type": "new_message",
                "message": {
                    "id": str(user_message.id),
                    "conversation_id": str(conv.id),
                    "sender": "customer",
                    "content": merged_text,
                    "created_at": user_message.created_at.isoformat(),
                },
            },
        )
    except Exception as ws_err:
        logger.warning("Facebook inbound WebSocket broadcast failed: %s", ws_err)

    await NotificationService.notify_new_message(
        conversation_id=conv.id,
        message_id=user_message.id,
        sender="customer",
        content=merged_text,
        staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
        organization_id=conv.organization_id,
        db=db,
    )

    if conv.status == ConversationStatus.STAFF_HANDLING:
        return

    if skip_ai:
        return

    try:
        if use_shop_checkout and merged_text.strip():
            await db.execute(select(func.pg_advisory_xact_lock(
                func.hashtext(f"facebook-checkout:{conv.id}")
            )))
            try:
                result = await shop_request(MACH_MOBILE, "/facebook-checkout", "POST", body={
                    "conversation_id": str(conv.id),
                    "message_id": ext_id or str(user_message.id),
                    "content": merged_text,
                    "name": (conv.extra_data or {}).get("facebook_name"),
                })
            except HTTPException as exc:
                logger.warning("Mạch Mobile Facebook checkout unavailable (HTTP %s)", exc.status_code)
                result = {"handled": True, "text": "Mạch Mobile chưa kết nối được với cửa hàng. Bạn vui lòng thử lại."}
            if result.get("handled"):
                order = result.get("order")
                if order:
                    receipt = await db.scalar(select(Message.id).where(
                        Message.conversation_id == conv.id,
                        Message.sender == MessageSender.AI,
                        Message.extra_data["type"].as_string() == "facebook_checkout",
                        Message.extra_data["order_id"].as_string() == order["id"],
                    ).limit(1))
                    if receipt is None:
                        await upsert_user_confirmed_contact(
                            db, conn.organization_id, conv.id, order, source="facebook"
                        )
                metadata = {"type": "facebook_checkout"}
                if order:
                    metadata["order_id"] = order["id"]
                    if all(order.get(field) for field in ("name", "phone", "address")):
                        metadata["order_contact"] = {
                            "order_id": order["id"], "recipient_name": order["name"],
                            "phone": order["phone"], "address": order["address"],
                        }
                checkout_message = await ConversationService.add_message(
                    db, conv.id, MessageSender.AI, result["text"],
                    metadata=metadata, model_used="storefront_checkout",
                )
                await db.commit()
                await deliver_facebook_ai_messages_after_turn(
                    db, conv.id, user_message.id, str(psid), page_token
                )
                if order:
                    await NotificationService.notify_new_message(
                        conversation_id=conv.id, message_id=checkout_message.id, sender="ai",
                        content=checkout_message.content, organization_id=conn.organization_id, db=db,
                        staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
                    )
                return
            await db.commit()
        await ChatbotService.process_message(
            db=db,
            organization_id=conn.organization_id,
            conversation_id=conv.id,
            message_content=merged_text,
        )
        await deliver_facebook_ai_messages_after_turn(
            db,
            conv.id,
            user_message.id,
            str(psid),
            page_token,
        )
    except Exception as e:
        logger.exception("Facebook AI pipeline error: %s", e)
        try:
            await db.rollback()
        except Exception:
            pass
        err_text = (
            "Xin lỗi, hệ thống đang gặp sự cố. "
            "Bạn vui lòng thử lại hoặc để lại tin nhắn, nhân viên sẽ phản hồi sớm."
        )
        try:
            await ConversationService.add_message(
                db=db,
                conversation_id=conv.id,
                sender=MessageSender.AI,
                content=err_text,
                metadata={"type": "error", "channel": "facebook"},
            )
            await db.commit()
            await send_text_message(page_token, str(psid), err_text)
        except Exception as send_err:
            logger.exception("Failed to send error message to Messenger: %s", send_err)


async def finalize_facebook_inbound_batch(
    db: AsyncSession,
    organization_id: uuid.UUID,
    page_id: str,
    psid: str,
    texts: List[str],
    mids: List[str],
    events: List[Dict[str, Any]],
) -> None:
    """Filter duplicate mids, merge lines, load channel connection, delegate to finalize."""
    kept_t: List[str] = []
    kept_m: List[str] = []
    kept_e: List[Dict[str, Any]] = []
    for t, m, e in zip(texts, mids, events):
        if m and await _already_processed(db, m):
            continue
        kept_t.append(t)
        kept_m.append(m)
        kept_e.append(e)
    if not kept_t:
        return

    merged = "\n".join(kept_t)
    r = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.organization_id == organization_id,
            ChannelConnection.channel == ChannelType.FACEBOOK,
            ChannelConnection.channel_external_id == page_id,
        )
    )
    conn = r.scalar_one_or_none()
    if not conn:
        logger.error(
            "Facebook batch: ChannelConnection missing org=%s page=%s",
            organization_id,
            page_id,
        )
        return

    await finalize_facebook_customer_message(
        db, conn, page_id, psid, merged, kept_m, kept_e, skip_ai=False
    )


async def process_facebook_entry(
    db: AsyncSession,
    conn: ChannelConnection,
    entry: Dict[str, Any],
) -> None:
    page_id = str(entry.get("id") or "")
    messaging_list = entry.get("messaging") or []
    page_token = decrypt_page_access_token(conn)
    if not page_token:
        logger.error("Facebook page token missing for org=%s page=%s", conn.organization_id, page_id)
        return

    for event in messaging_list:
        if event.get("delivery") or event.get("read"):
            continue
        if event.get("message", {}).get("is_echo"):
            continue

        sender = event.get("sender") or {}
        recipient = event.get("recipient") or {}
        psid = sender.get("id")
        if not psid:
            continue
        # Ignore page-originated events (page id can appear as sender in
        # some inbox/handover flows). Those are not customer PSIDs and will
        # fail profile lookup with Graph code 100/subcode 33.
        if str(psid) == page_id:
            continue
        # Also guard against malformed routing where recipient is not this page.
        recipient_id = str(recipient.get("id") or "")
        if recipient_id and recipient_id != page_id:
            continue

        norm = normalize_facebook_messaging_event(event, str(psid))
        if norm is None:
            continue

        if norm.dedupe_id and await _already_processed(db, norm.dedupe_id):
            continue

        if norm.immediate:
            await finalize_facebook_customer_message(
                db,
                conn,
                page_id,
                str(psid),
                norm.text,
                [norm.dedupe_id] if norm.dedupe_id else [],
                [event],
                skip_ai=norm.skip_ai,
            )
            continue

        if await try_schedule_facebook_batch(
            organization_id=conn.organization_id,
            page_id=page_id,
            psid=str(psid),
            text=norm.text,
            mid=norm.dedupe_id or "",
            event=event,
        ):
            continue

        await finalize_facebook_customer_message(
            db,
            conn,
            page_id,
            str(psid),
            norm.text,
            [norm.dedupe_id] if norm.dedupe_id else [],
            [event],
            skip_ai=norm.skip_ai,
        )
