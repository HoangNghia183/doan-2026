"""Tenant-scoped shop order drafts."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_auth, require_tenant_admin
from app.core.org_context import get_current_org_id
from app.db.database import get_db
from app.models import Organization, User
from app.models.conversation import Conversation
from app.models.customer import Customer
from app.models.user import TENANT_ADMIN_ROLES, UserRole
from app.services.demo_shop_write import DEMO_SHOPS, get_shop_organization, shop_connection, shop_request
from app.services.log_service import LogService
from app.services.order_sync import OrderSyncService
from app.services.storefront_advice import folded

router = APIRouter(prefix="/drafts")
VIETNAMESE_ACCENTS = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"


def draft_customers_query(org_id: UUID):
    return select(Customer).where(Customer.organization_id == org_id, Customer.external_id.is_not(None))


def customer_option(row: Customer):
    return {"id": str(row.id), "name": row.name, "email": row.email, "phone": row.phone}


def assigned_draft_conversations(org_id: UUID, user_id: UUID):
    return (Conversation.organization_id == org_id, Conversation.assigned_staff_id == user_id)


def visible_draft_customers(org_id: UUID, user: User):
    query = draft_customers_query(org_id)
    if user.role not in TENANT_ADMIN_ROLES:
        query = query.where(Customer.id.in_(
            select(Conversation.customer_id).where(*assigned_draft_conversations(org_id, user.id))
        ))
    return query


class CheckoutItem(BaseModel):
    id: str = Field(min_length=3, max_length=40, pattern=r"^[A-Z0-9-]+$")
    quantity: int = Field(ge=1, le=20)


class Checkout(BaseModel):
    items: list[CheckoutItem] = Field(min_length=1, max_length=50)
    province_code: str = Field(min_length=1, max_length=12)
    ward_code: str = Field(min_length=1, max_length=12)
    address_detail: str = Field(min_length=5, max_length=200)
    phone: str = Field(min_length=8, max_length=25)
    coupon_code: str = Field(default="", max_length=24)
    confirm_address: bool = False
    payment_method: Literal["cod"] = "cod"


class DraftCommand(BaseModel):
    action: Literal["create", "edit", "remove", "submit", "return", "approve", "quote"]
    draft_id: UUID | None = None
    request_id: UUID | None = None
    conversation_id: UUID | None = None
    customer_id: UUID | None = None
    checkout: Checkout | None = None
    version: int | None = Field(default=None, ge=1)
    reason: str | None = Field(default=None, max_length=500)


class ApprovalSettings(BaseModel):
    approvers: list[UUID] = Field(max_length=100)
    self_approval: bool = False


def approval(org: Organization, user: User):
    settings = (org.settings or {}).get("order_approval") or {}
    return (user.role in TENANT_ADMIN_ROLES or str(user.id) in settings.get("approvers", []),
            settings.get("self_approval") is True)


async def send(org, user, action, draft_id=None, data=None):
    can_approve, self_approve = approval(org, user)
    return await shop_request(org.slug, "/order-drafts", "POST", body={
        "actor": str(user.id), "canApprove": can_approve, "selfApprove": self_approve,
        "action": action, "id": str(draft_id) if draft_id else None, "input": data or {},
    })


@router.get("")
async def list_drafts(
    db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_auth),
):
    org = await get_shop_organization(db, org_id)
    can_approve, self_approve = approval(org, user)
    if not shop_connection(org.slug):
        reason = (
            "Shop cần cấu hình kết nối ghi để lập và cập nhật đơn tại đây."
            if org.slug in DEMO_SHOPS
            else "Đơn hàng của tenant này đang ở chế độ chỉ đọc. Tạo và cập nhật đơn trong trang quản trị shop."
        )
        return {"enabled": False, "drafts": [], "can_approve": False, "reason": reason}
    result = await send(org, user, "list")
    return {**result, "enabled": True, "can_approve": can_approve, "self_approval": self_approve, "actor": str(user.id)}


@router.put("/approval")
async def save_approval(
    data: ApprovalSettings, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    staff_ids = set((await db.scalars(select(User.id).where(
        User.organization_id == org_id, User.role == UserRole.STAFF, User.id.in_(data.approvers),
    ))).all())
    if staff_ids != set(data.approvers):
        raise HTTPException(400, "Danh sách có tài khoản ngoài nhóm nhân viên của tenant.")
    org = await db.scalar(select(Organization).where(Organization.id == org_id).with_for_update())
    if not org:
        raise HTTPException(404, "Không tìm thấy tenant.")
    org.settings = {**(org.settings or {}), "order_approval": data.model_dump(mode="json")}
    await LogService(db, org_id).info("order-sync", "Đã cập nhật quyền duyệt đơn", {"actor": str(user.id)})
    await db.commit()
    return data


@router.get("/approval")
async def get_approval(
    db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_tenant_admin),
):
    org = await get_shop_organization(db, org_id)
    staff = (await db.scalars(select(User).where(User.organization_id == org_id, User.role == UserRole.STAFF))).all()
    return {**((org.settings or {}).get("order_approval") or {}),
            "staff": [{"id": str(item.id), "email": item.email} for item in staff]}


@router.get("/options")
async def get_options(
    db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_auth),
    customer_id: UUID | None = None,
    include_customers: bool = True,
):
    org = await get_shop_organization(db, org_id)
    customers = []
    if customer_id or include_customers:
        query = visible_draft_customers(org_id, user)
        if customer_id:
            customers = (await db.scalars(query.where(Customer.id == customer_id))).all()
        elif include_customers:
            customers = (await db.scalars(query.order_by(Customer.name, Customer.id).limit(150))).all()
    return {"divisions": await send(org, user, "divisions"),
            "customers": [customer_option(row) for row in customers]}


@router.get("/customers")
async def search_draft_customers(
    q: str = Query("", max_length=150),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_auth),
):
    visible = visible_draft_customers(org_id, user)
    query = visible
    term = q.strip()
    if term:
        normalized_name = func.translate(func.lower(Customer.name), VIETNAMESE_ACCENTS, folded(VIETNAMESE_ACCENTS))
        conditions = [normalized_name.contains(folded(term), autoescape=True), Customer.email.icontains(term, autoescape=True)]
        phone_digits = "".join(char for char in term if char in "0123456789")
        if phone_digits and all(char in "0123456789+().- " for char in term):
            normalized_phone = func.regexp_replace(Customer.phone, "[^0-9]", "", "g")
            conditions.append(normalized_phone.contains(phone_digits, autoescape=True))
        query = query.where(or_(*conditions))
    rows = (await db.scalars(query.order_by(Customer.name, Customer.id).limit(26))).all()
    has_eligible_customers = bool(rows) or (
        bool(term) and await db.scalar(visible.with_only_columns(Customer.id).limit(1)) is not None
    )
    return {"customers": [customer_option(row) for row in rows[:25]], "has_more": len(rows) > 25,
            "has_eligible_customers": has_eligible_customers}


@router.post("")
async def run_draft(
    data: DraftCommand, db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_auth),
):
    org = await get_shop_organization(db, org_id)
    payload = {"version": data.version, "reason": data.reason}
    if data.action == "create":
        if not data.checkout or not data.request_id:
            raise HTTPException(422, "Cần thông tin giao hàng và mã yêu cầu.")
        query = draft_customers_query(org_id)
        conversation_id = data.conversation_id
        if conversation_id:
            query = query.join(Conversation, Conversation.customer_id == Customer.id).where(
                Conversation.id == conversation_id, Conversation.organization_id == org_id,
            )
            if user.role not in TENANT_ADMIN_ROLES:
                query = query.where(Conversation.assigned_staff_id == user.id)
        elif data.customer_id:
            query = query.where(Customer.id == data.customer_id)
            if user.role not in TENANT_ADMIN_ROLES:
                conversation_id = await db.scalar(select(Conversation.id).where(
                    *assigned_draft_conversations(org_id, user.id), Conversation.customer_id == data.customer_id,
                ).order_by(Conversation.updated_at.desc(), Conversation.id).limit(1))
                if not conversation_id:
                    raise HTTPException(403, "Chỉ có thể tạo đơn cho khách trong hội thoại được phân công.")
        else:
            raise HTTPException(403, "Hãy mở hội thoại đã được phân công và liên kết tài khoản khách.")
        customer = await db.scalar(query)
        if not customer or not customer.external_id:
            raise HTTPException(404, "Hội thoại chưa liên kết với khách đã đồng bộ từ shop.")
        payload.update(customer=customer.external_id, requestId=str(data.request_id),
                       checkout=data.checkout.model_dump())
        if conversation_id:
            payload["checkout"]["conversation_id"] = str(conversation_id)
    elif not data.draft_id or not data.version:
        raise HTTPException(422, "Cần mã và phiên bản đơn nháp.")
    elif data.action == "edit":
        if not data.checkout:
            raise HTTPException(422, "Cần thông tin giao hàng.")
        payload["checkout"] = data.checkout.model_dump()

    result = await send(org, user, data.action, data.draft_id, payload)
    if data.action == "quote":
        from app.api.v1.chat import StaffMessageRequest, send_staff_message

        checkout = result["payload"]
        belongs = await db.scalar(select(Customer.id).join(
            Conversation, Conversation.customer_id == Customer.id,
        ).where(
            Conversation.id == UUID(checkout["conversation_id"]),
            Conversation.organization_id == org_id, Customer.organization_id == org_id,
            Customer.external_id.endswith("-customer-" + str(result["customer_id"]), autoescape=True),
        ))
        if belongs is None:
            raise HTTPException(409, "Khách liên kết với hội thoại đã thay đổi. Hãy lập nháp mới.")
        quote = result["quote"]
        amounts = [f"{quote[key]:,} ₫".replace(",", ".") for key in
                   ("subtotal", "discount_amount", "shipping_fee", "total")]
        items = ", ".join(f"{item['quantity']} × {item['id']}" for item in checkout["items"])
        content = (
            f"Mình gửi bạn báo giá cho {items}.\n"
            f"Tiền hàng {amounts[0]} · Giảm giá {amounts[1]} · Phí giao {amounts[2]}\n"
            f"Tổng dự kiến {amounts[3]} (thanh toán khi nhận hàng). "
            "Bạn xác nhận giúp mình để kiểm tra lại tồn kho và tiếp tục đặt đơn nhé."
        )
        await send_staff_message(checkout["conversation_id"], StaffMessageRequest(content=content), db, user, org_id)
        result["quote_sent"] = True
    await LogService(db, org_id).info("order-sync", "Shop đã xác nhận thao tác đơn nháp", {
        "actor": str(user.id), "draft": result.get("id"), "order": result.get("order_id"), "action": data.action,
    })
    await db.commit()
    if data.action == "approve":
        try:
            stats = await OrderSyncService.sync_organization_orders(db, org_id)
            result["sync_required"] = bool(stats["errors"])
        except Exception:
            await db.rollback()
            result["sync_required"] = True
    return result
