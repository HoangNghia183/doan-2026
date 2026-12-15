"""Flush merged widget lines: one customer message + AI + WebSocket (debounced path)."""
from __future__ import annotations

import logging
from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import AsyncSessionLocal
from app.models import Conversation, User
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.services.chatbot_service import ChatbotService
from app.services.conversation_service import ConversationService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


async def flush_widget_merged_lines(
    organization_id: UUID,
    guest_id: str,
    lines: List[str],
) -> None:
    merged = "\n".join(s.strip() for s in lines if s and str(s).strip()).strip()
    if not merged:
        return

    async with AsyncSessionLocal() as db:
        await _flush_widget_merged_lines_with_session(db, organization_id, guest_id, merged, lines)


async def _flush_widget_merged_lines_with_session(
    db: AsyncSession,
    organization_id: UUID,
    guest_id: str,
    merged: str,
    raw_lines: List[str],
) -> None:
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.organization_id == organization_id,
            Conversation.guest_id == guest_id,
            Conversation.channel == "widget",
            Conversation.status.notin_([ConversationStatus.RESOLVED, ConversationStatus.CLOSED]),
        )
        .order_by(Conversation.created_at.desc())
        .limit(1)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        logger.warning(
            "widget debounce flush: no conversation org=%s guest=%s",
            organization_id,
            guest_id,
        )
        return

    conversation_id = conv.id
    org_id = conv.organization_id

    meta = None
    if len(raw_lines) > 1:
        meta = {"widget_batched": True, "batch_lines": len(raw_lines)}

    user_message = await ConversationService.add_message(
        db=db,
        conversation_id=conversation_id,
        sender=MessageSender.CUSTOMER,
        content=merged,
        metadata=meta,
    )
    await db.commit()

    from app.api.v1 import chat as chat_api

    await chat_api.manager.broadcast_to_conversation(
        str(conversation_id),
        {
            "type": "new_message",
            "message": {
                "id": str(user_message.id),
                "conversation_id": str(conversation_id),
                "sender": "customer",
                "content": merged,
                "created_at": user_message.created_at.isoformat(),
            },
        },
    )

    await NotificationService.notify_new_message(
        conversation_id=conversation_id,
        message_id=user_message.id,
        sender="customer",
        content=merged,
        staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
        organization_id=org_id,
        db=db,
    )

    if conv.status == ConversationStatus.STAFF_HANDLING:
        return

    try:
        await ChatbotService.process_message(
            db=db,
            organization_id=org_id,
            conversation_id=conversation_id,
            message_content=merged,
            model=None,
        )
    except Exception:
        logger.exception("Widget AI failed for conversation %s", conversation_id)
        await db.rollback()
        await ConversationService.add_message(
            db=db,
            conversation_id=conversation_id,
            sender=MessageSender.AI,
            content="Xin lỗi, trợ lý AI đang gặp sự cố. Vui lòng thử lại sau.",
            metadata={"type": "error"},
        )
        await db.commit()

    try:
        await db.refresh(conv)

        messages = await ConversationService.get_conversation_messages(
            db, conversation_id=conversation_id
        )

        ai_message = None
        assignment_message = None
        for msg in reversed(messages):
            if msg.sender == MessageSender.AI:
                if msg.extra_data and msg.extra_data.get("type") == "staff_assignment":
                    assignment_message = msg
                elif not ai_message:
                    ai_message = msg

        if not ai_message and messages:
            for msg in reversed(messages):
                if not (msg.extra_data and msg.extra_data.get("type") == "staff_assignment"):
                    ai_message = msg
                    break

        if assignment_message:
            staff_name = None
            if conv.assigned_staff_id:
                staff = await db.get(User, conv.assigned_staff_id)
                staff_name = staff.full_name if staff else None
            await chat_api.manager.broadcast_to_conversation(
                str(conversation_id),
                {
                    "type": "staff_assigned",
                    "message": {
                        "id": str(assignment_message.id),
                        "conversation_id": str(conversation_id),
                        "sender": "ai",
                        "content": assignment_message.content,
                        "created_at": assignment_message.created_at.isoformat(),
                        "metadata": {
                            "type": "staff_assignment",
                            "staff_id": str(conv.assigned_staff_id)
                            if conv.assigned_staff_id
                            else None,
                            "staff_name": staff_name,
                        },
                    },
                    "status": "staff_handling",
                    "staff_name": staff_name,
                },
            )
            await chat_api.manager.broadcast_to_conversation(
                str(conversation_id),
                {
                    "type": "new_message",
                    "message": {
                        "id": str(assignment_message.id),
                        "conversation_id": str(conversation_id),
                        "sender": "ai",
                        "content": assignment_message.content,
                        "created_at": assignment_message.created_at.isoformat(),
                        "metadata": {
                            "type": "staff_assignment",
                            "staff_id": str(conv.assigned_staff_id)
                            if conv.assigned_staff_id
                            else None,
                            "staff_name": staff_name,
                        },
                    },
                },
            )

        if ai_message:
            await chat_api.manager.broadcast_to_conversation(
                str(conversation_id),
                {
                    "type": "new_message",
                    "message": {
                        "id": str(ai_message.id),
                        "conversation_id": str(conversation_id),
                        "sender": "ai",
                        "content": ai_message.content,
                        "confidence": ai_message.confidence,
                        "created_at": ai_message.created_at.isoformat(),
                    },
                },
            )
            await NotificationService.notify_new_message(
                conversation_id=conversation_id,
                message_id=ai_message.id,
                sender="ai",
                content=ai_message.content,
                staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
                organization_id=org_id,
                db=db,
            )
    except Exception as e:
        logger.exception("widget debounce flush AI error: %s", e)
        try:
            await db.rollback()
        except Exception:
            pass
