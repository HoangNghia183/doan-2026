"""
Conversations API Endpoints
=============================================
Author: Agent
Create date: 24/01/2026
Description: Manage chat conversations - list, get, update, delete, handoff, CSAT
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.pydantic_compat import SchemaWithModelFields
from datetime import datetime, timezone
from uuid import UUID

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.models import User, Conversation, Message, Customer
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.models.user import TENANT_ADMIN_ROLES
from app.services.conversation_service import ConversationService
from app.models.system_log import SystemLog

router = APIRouter()


class InternalNote(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


async def require_notes_access(db, org_id, conversation_id, user):
    query = select(Conversation.id).where(
        Conversation.id == conversation_id, Conversation.organization_id == org_id,
    )
    if user.role not in TENANT_ADMIN_ROLES:
        query = query.where(Conversation.assigned_staff_id == user.id)
    if await db.scalar(query) is None:
        raise HTTPException(404, "Không tìm thấy hội thoại trong phạm vi được phân công.")


@router.get("/{conversation_id}/notes")
async def list_internal_notes(
    conversation_id: UUID, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_auth),
):
    await require_notes_access(db, org_id, conversation_id, user)
    notes = (await db.scalars(select(SystemLog).where(
        SystemLog.organization_id == org_id, SystemLog.log_type == "conversation-note",
        SystemLog.extra_data["conversation_id"].as_string() == str(conversation_id),
    ).order_by(SystemLog.created_at.desc(), SystemLog.id.desc()).limit(50))).all()
    return [{"id": str(note.id), "author": note.extra_data["author"],
             "content": note.extra_data["content"], "created_at": note.created_at} for note in notes]


@router.post("/{conversation_id}/notes", status_code=201)
async def add_internal_note(
    conversation_id: UUID, data: InternalNote, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_auth),
):
    await require_notes_access(db, org_id, conversation_id, user)
    if not data.content.strip():
        raise HTTPException(422, "Nhập nội dung ghi chú.")
    db.add(SystemLog(
        organization_id=org_id, log_type="conversation-note", level="info", message="Ghi chú bàn giao hội thoại",
        extra_data={"conversation_id": str(conversation_id), "actor": str(user.id),
                    "author": user.full_name or user.email, "content": data.content.strip()},
    ))
    await db.commit()
    return {"saved": True}


# =============================================
# Request/Response Schemas
# =============================================

class MessageResponse(SchemaWithModelFields):
    """Message in conversation"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    sender: str
    content: str
    confidence: Optional[float] = None
    model_used: Optional[str] = None
    created_at: str
    extra_data: Optional[dict] = None  # Contains images and other metadata


class CustomerInfo(BaseModel):
    """Identity shown in a conversation; only linked customers have an ID."""
    id: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None


def _customer_info_from_model(customer: Customer) -> CustomerInfo:
    ed = customer.extra_data or {}
    if not isinstance(ed, dict):
        ed = {}
    raw_av = ed.get("avatar_url") or ed.get("facebook_profile_pic")
    avatar_url = raw_av if isinstance(raw_av, str) and raw_av.startswith("http") else None
    return CustomerInfo(
        id=str(customer.id),
        email=customer.email,
        name=customer.name,
        phone=customer.phone,
        avatar_url=avatar_url,
    )


def _facebook_participant(conversation: Conversation) -> Optional[CustomerInfo]:
    if conversation.channel != "facebook":
        return None
    extra = conversation.extra_data or {}
    name = extra.get("facebook_name")
    return CustomerInfo(name=name, avatar_url=extra.get("facebook_profile_pic")) if name else None


class ConversationListItem(BaseModel):
    """Conversation list item"""
    id: str
    status: str
    channel: str
    customer: Optional[CustomerInfo] = None
    assigned_staff_id: Optional[str] = None
    assigned_staff_name: Optional[str] = None
    assigned_staff_avatar_url: Optional[str] = None
    ai_messages_count: int
    staff_messages_count: int
    ai_confidence_avg: Optional[float] = None
    last_message_preview: Optional[str] = None
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None
    # Handoff / CSAT / Language fields
    needs_human_review: bool = False
    handoff_reason: Optional[str] = None
    handoff_at: Optional[str] = None
    csat_score: Optional[int] = None
    csat_comment: Optional[str] = None
    csat_submitted_at: Optional[str] = None
    detected_language: Optional[str] = None

    class Config:
        from_attributes = True


class ConversationDetailResponse(BaseModel):
    """Conversation detail with messages"""
    id: str
    status: str
    channel: str
    customer: Optional[CustomerInfo] = None
    assigned_staff_id: Optional[str] = None
    assigned_staff_name: Optional[str] = None
    assigned_staff_avatar_url: Optional[str] = None
    ai_messages_count: int
    staff_messages_count: int
    ai_confidence_avg: Optional[float] = None
    messages: List[MessageResponse]
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None
    needs_human_review: bool = False
    handoff_reason: Optional[str] = None
    handoff_at: Optional[str] = None
    csat_score: Optional[int] = None
    csat_comment: Optional[str] = None
    csat_submitted_at: Optional[str] = None
    detected_language: Optional[str] = None

    class Config:
        from_attributes = True


class HandoffRequest(BaseModel):
    """Manual handoff request"""
    reason: Optional[str] = "manual"
    staff_id: Optional[str] = None


class CSATSubmitRequest(BaseModel):
    """CSAT submission"""
    score: int = Field(..., ge=1, le=5, description="Rating 1-5")
    comment: Optional[str] = None


class CSATResponse(BaseModel):
    """CSAT data response"""
    conversation_id: str
    csat_score: Optional[int]
    csat_comment: Optional[str]
    csat_submitted_at: Optional[str]


class ConversationListResponse(BaseModel):
    """Paginated conversation list"""
    conversations: List[ConversationListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class UpdateConversationRequest(BaseModel):
    """Update conversation request"""
    status: Optional[str] = None
    assigned_staff_id: Optional[str] = None


class ConversationStats(BaseModel):
    """Conversation statistics"""
    total: int
    ai_handling: int
    staff_handling: int
    resolved: int
    avg_ai_confidence: Optional[float] = None


# =============================================
# Endpoints
# =============================================

def _parse_conversation_status_query(raw: str) -> ConversationStatus:
    """Accept enum name or value; case-insensitive (e.g. ai_handling → AI_HANDLING)."""
    key = raw.strip().upper().replace("-", "_")
    try:
        return ConversationStatus[key]
    except KeyError:
        pass
    try:
        return ConversationStatus(raw.strip())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Trạng thái không hợp lệ. Phải là một trong: "
                f"{[s.value for s in ConversationStatus]}"
            ),
        )


@router.get("/", response_model=ConversationListResponse)
async def list_conversations(
    request: Request,
    conversation_status: Optional[str] = Query(
        None,
        alias="status",
        description="Filter by status: ai_handling, staff_handling, resolved (case-insensitive)",
    ),
    channel: Optional[str] = Query(None, description="Filter by channel: widget, api, n8n"),
    staff_id: Optional[str] = Query(None, description="Filter by assigned staff"),
    customer_email: Optional[str] = Query(None, description="Filter by customer email"),
    search: Optional[str] = Query(None, description="Search in customer email/name"),
    needs_human_review: Optional[bool] = Query(None, description="Filter handoff conversations"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Sort by field"),
    sort_order: str = Query("desc", description="Sort order: asc or desc"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    List all conversations with filtering and pagination
    
    Supports filtering by:
    - status: conversation status
    - channel: communication channel
    - staff_id: assigned staff member
    - customer_email: customer's email
    - search: search in customer info
    
    Admin can specify organization via X-Organization-Id header.
    """
    # Base query - filter by organization
    query = select(Conversation).where(
        Conversation.organization_id == org_id
    )
    
    # Staff can only see their assigned conversations (unless admin)
    if current_user.role not in TENANT_ADMIN_ROLES:
        query = query.where(
            Conversation.assigned_staff_id == current_user.id
        )
    
    # Apply filters
    if conversation_status:
        status_enum = _parse_conversation_status_query(conversation_status)
        query = query.where(Conversation.status == status_enum)
    
    if channel:
        query = query.where(Conversation.channel == channel)
    
    if staff_id:
        query = query.where(Conversation.assigned_staff_id == UUID(staff_id))
    
    if customer_email:
        query = query.join(Customer).where(Customer.email == customer_email)
    
    if search:
        query = query.join(Customer, isouter=True).where(
            (Customer.email.ilike(f"%{search}%")) |
            (Customer.name.ilike(f"%{search}%"))
        )

    if needs_human_review is not None:
        query = query.where(Conversation.needs_human_review == needs_human_review)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply sorting
    if sort_order.lower() == "asc":
        query = query.order_by(getattr(Conversation, sort_by))
    else:
        query = query.order_by(desc(getattr(Conversation, sort_by)))
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    # Execute query
    result = await db.execute(query)
    conversations = result.scalars().all()
    
    # Build response
    items = []
    for conv in conversations:
        # Get last message preview
        messages = await ConversationService.get_conversation_messages(db, conv.id)
        last_msg = messages[-1] if messages else None
        
        # Get customer info
        customer_info = None
        if conv.customer_id:
            customer = await db.get(Customer, conv.customer_id)
            if customer:
                customer_info = _customer_info_from_model(customer)
        
        # Get assigned staff name and avatar
        staff_name = None
        staff_avatar_url = None
        if conv.assigned_staff_id:
            staff = await db.get(User, conv.assigned_staff_id)
            if staff:
                staff_name = staff.full_name or staff.email
                staff_avatar_url = staff.avatar_url
        
        items.append(ConversationListItem(
            id=str(conv.id),
            status=conv.status.value,
            channel=conv.channel,
            customer=customer_info or _facebook_participant(conv),
            assigned_staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
            assigned_staff_name=staff_name,
            assigned_staff_avatar_url=staff_avatar_url,
            ai_messages_count=conv.ai_messages_count,
            staff_messages_count=conv.staff_messages_count,
            ai_confidence_avg=conv.ai_confidence_avg,
            last_message_preview=last_msg.content[:100] if last_msg else None,
            created_at=conv.created_at.isoformat(),
            updated_at=conv.updated_at.isoformat(),
            resolved_at=conv.resolved_at.isoformat() if conv.resolved_at else None,
            needs_human_review=conv.needs_human_review or False,
            handoff_reason=conv.handoff_reason,
            handoff_at=conv.handoff_at.isoformat() if conv.handoff_at else None,
            csat_score=conv.csat_score,
            csat_comment=conv.csat_comment,
            csat_submitted_at=conv.csat_submitted_at.isoformat() if conv.csat_submitted_at else None,
            detected_language=conv.detected_language,
        ))
    
    total_pages = (total + page_size - 1) // page_size
    
    return ConversationListResponse(
        conversations=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/stats", response_model=ConversationStats)
async def get_conversation_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Get conversation statistics
    
    Returns counts by status and average AI confidence.
    Admin sees all conversations, staff sees only assigned ones.
    Admin can specify organization via X-Organization-Id header.
    """
    is_admin = current_user.role in TENANT_ADMIN_ROLES
    
    # Base condition for all queries
    # Admin sees all, staff sees only assigned conversations
    def get_base_conditions():
        conditions = [Conversation.organization_id == org_id]
        if not is_admin:
            conditions.append(Conversation.assigned_staff_id == current_user.id)
        return conditions
    
    # Total count
    total_result = await db.execute(
        select(func.count(Conversation.id)).where(
            and_(*get_base_conditions())
        )
    )
    total = total_result.scalar()
    
    # Count by status
    status_counts = {}
    for conv_status in ConversationStatus:
        result = await db.execute(
            select(func.count(Conversation.id)).where(
                and_(
                    *get_base_conditions(),
                    Conversation.status == conv_status
                )
            )
        )
        status_counts[conv_status.value] = result.scalar()
    
    # Average AI confidence
    avg_result = await db.execute(
        select(func.avg(Conversation.ai_confidence_avg)).where(
            and_(
                *get_base_conditions(),
                Conversation.ai_confidence_avg.isnot(None)
            )
        )
    )
    avg_confidence = avg_result.scalar()
    
    return ConversationStats(
        total=total,
        ai_handling=status_counts.get("AI_HANDLING", 0),
        staff_handling=status_counts.get("STAFF_HANDLING", 0),
        resolved=status_counts.get("RESOLVED", 0),
        avg_ai_confidence=float(avg_confidence) if avg_confidence else None,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Get conversation details with messages
    
    Returns full conversation with all messages.
    Admin can see all conversations, staff can only see assigned ones.
    """
    # Get conversation
    query = select(Conversation).where(
        and_(
            Conversation.id == UUID(conversation_id),
            Conversation.organization_id == org_id
        )
    )
    
    # Staff can only access their assigned conversations (unless admin)
    if current_user.role not in TENANT_ADMIN_ROLES:
        query = query.where(Conversation.assigned_staff_id == current_user.id)
    
    result = await db.execute(query)
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hội thoại",
        )
    
    # Get messages
    messages = await ConversationService.get_conversation_messages(db, conversation.id)
    
    # Get customer info
    customer_info = None
    if conversation.customer_id:
        customer = await db.get(Customer, conversation.customer_id)
        if customer:
            customer_info = _customer_info_from_model(customer)
    
    # Get assigned staff name and avatar
    staff_name = None
    staff_avatar_url = None
    if conversation.assigned_staff_id:
        staff = await db.get(User, conversation.assigned_staff_id)
        if staff:
            staff_name = staff.full_name or staff.email
            staff_avatar_url = staff.avatar_url
    
    return ConversationDetailResponse(
        id=str(conversation.id),
        status=conversation.status.value,
        channel=conversation.channel,
        customer=customer_info or _facebook_participant(conversation),
        assigned_staff_id=str(conversation.assigned_staff_id) if conversation.assigned_staff_id else None,
        assigned_staff_name=staff_name,
        assigned_staff_avatar_url=staff_avatar_url,
        ai_messages_count=conversation.ai_messages_count,
        staff_messages_count=conversation.staff_messages_count,
        ai_confidence_avg=conversation.ai_confidence_avg,
        messages=[
            MessageResponse(
                id=str(msg.id),
                sender=msg.sender.value,
                content=msg.content,
                confidence=msg.confidence,
                model_used=msg.model_used,
                created_at=msg.created_at.isoformat(),
                extra_data=msg.extra_data,
            )
            for msg in messages
        ],
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        resolved_at=conversation.resolved_at.isoformat() if conversation.resolved_at else None,
        needs_human_review=conversation.needs_human_review or False,
        handoff_reason=conversation.handoff_reason,
        handoff_at=conversation.handoff_at.isoformat() if conversation.handoff_at else None,
        csat_score=conversation.csat_score,
        csat_comment=conversation.csat_comment,
        csat_submitted_at=conversation.csat_submitted_at.isoformat() if conversation.csat_submitted_at else None,
        detected_language=conversation.detected_language,
    )


@router.patch("/{conversation_id}", response_model=ConversationListItem)
async def update_conversation(
    conversation_id: str,
    data: UpdateConversationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Update conversation
    
    Update status or assign to staff member.
    """
    # Get conversation
    result = await db.execute(
        select(Conversation).where(
            and_(
                Conversation.id == UUID(conversation_id),
                Conversation.organization_id == current_user.organization_id
            )
        )
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hội thoại",
        )
    
    # Update status
    if data.status:
        try:
            new_status = ConversationStatus(data.status)
            conversation.status = new_status
            if new_status == ConversationStatus.RESOLVED:
                conversation.resolved_at = datetime.now(timezone.utc)
                conversation.needs_human_review = False
            elif new_status == ConversationStatus.STAFF_HANDLING:
                # Manual "chuyển nhân viên" — thoát hàng chờ handoff để UI/badge khớp NV
                conversation.needs_human_review = False
                conversation.handoff_reason = None
                conversation.handoff_at = None
            elif new_status == ConversationStatus.AI_HANDLING:
                # Chuyển lại AI — xóa cờ chờ xử lý
                conversation.needs_human_review = False
                conversation.handoff_reason = None
                conversation.handoff_at = None
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Trạng thái không hợp lệ. Phải là một trong: {[s.value for s in ConversationStatus]}"
            )
    
    # Update assigned staff
    if data.assigned_staff_id:
        staff = await db.get(User, UUID(data.assigned_staff_id))
        if not staff or staff.organization_id != org_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không tìm thấy nhân viên",
            )
        conversation.assigned_staff_id = UUID(data.assigned_staff_id)
        if conversation.status == ConversationStatus.AI_HANDLING:
            conversation.status = ConversationStatus.STAFF_HANDLING
    
    await db.commit()
    await db.refresh(conversation)

    # Đồng bộ widget + danh sách admin khi đổi AI / NV / resolved
    if data.status:
        from app.api.v1 import chat as chat_api
        from app.services.notification_service import NotificationService

        await chat_api.manager.broadcast_to_conversation(
            str(conversation.id),
            {
                "type": "status_change",
                "status": conversation.status.value.lower(),
            },
        )
        await NotificationService.notify_conversation_status_changed(
            organization_id=conversation.organization_id,
            conversation_id=conversation.id,
            status=conversation.status.value,
            db=db,
            assigned_staff_id=conversation.assigned_staff_id,
        )
    
    # Get customer info
    customer_info = None
    if conversation.customer_id:
        customer = await db.get(Customer, conversation.customer_id)
        if customer:
            customer_info = _customer_info_from_model(customer)
    
    # Get assigned staff name
    staff_name = None
    if conversation.assigned_staff_id:
        staff = await db.get(User, conversation.assigned_staff_id)
        if staff:
            staff_name = staff.full_name or staff.email
    
    return ConversationListItem(
        id=str(conversation.id),
        status=conversation.status.value,
        channel=conversation.channel,
        customer=customer_info or _facebook_participant(conversation),
        assigned_staff_id=str(conversation.assigned_staff_id) if conversation.assigned_staff_id else None,
        assigned_staff_name=staff_name,
        ai_messages_count=conversation.ai_messages_count,
        staff_messages_count=conversation.staff_messages_count,
        ai_confidence_avg=conversation.ai_confidence_avg,
        last_message_preview=None,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        resolved_at=conversation.resolved_at.isoformat() if conversation.resolved_at else None,
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Delete conversation
    
    Permanently delete a conversation and all its messages.
    """
    # Get conversation
    result = await db.execute(
        select(Conversation).where(
            and_(
                Conversation.id == UUID(conversation_id),
                Conversation.organization_id == current_user.organization_id
            )
        )
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hội thoại",
        )
    
    await db.delete(conversation)
    await db.commit()


@router.post("/{conversation_id}/assign", response_model=dict)
async def assign_conversation_manually(
    conversation_id: str,
    request: Request,
    staff_id: Optional[str] = Query(None, description="Optional: specific staff ID. If not provided, uses round-robin"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Manually assign conversation to staff (admin only)
    
    If staff_id is provided, assigns to that staff.
    Otherwise, uses round-robin to find best available staff.
    """
    # Only admin can assign manually
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Only admin can assign conversations manually")
    
    # Get conversation
    conversation = await db.get(Conversation, UUID(conversation_id))
    if not conversation:
        raise HTTPException(status_code=404, detail="Không tìm thấy hội thoại")
    
    if conversation.organization_id != org_id:
        raise HTTPException(status_code=403, detail="Không thể giao hội thoại từ tổ chức khác")
    
    # Determine which staff to assign
    if staff_id:
        # Assign to specific staff
        target_staff = await db.get(User, UUID(staff_id))
        if not target_staff:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        if target_staff.organization_id != org_id:
            raise HTTPException(status_code=403, detail="Không thể giao cho nhân viên từ tổ chức khác")
    else:
        # Use round-robin to find best staff
        target_staff = await ConversationService.get_available_staff(
            db=db,
            organization_id=conversation.organization_id
        )
        
        # If no available staff, get any active staff
        if not target_staff:
            result = await db.execute(
                select(User)
                .where(
                    User.organization_id == conversation.organization_id,
                    User.is_active == True,
                )
                .order_by(User.role.desc(), User.created_at.asc())
                .limit(1)
            )
            target_staff = result.scalar_one_or_none()
    
    if not target_staff:
        raise HTTPException(status_code=400, detail="Không có nhân viên sẵn sàng để giao")
    
    # Assign conversation
    conversation.assigned_staff_id = target_staff.id
    conversation.status = ConversationStatus.STAFF_HANDLING
    await db.commit()
    
    # Create assignment message for widget
    staff_name = target_staff.full_name or target_staff.email.split('@')[0]
    assignment_message = f"Nhân viên {staff_name} sẽ hỗ trợ bạn."
    
    assignment_msg = await ConversationService.add_message(
        db=db,
        conversation_id=UUID(conversation_id),
        sender=MessageSender.AI,
        content=assignment_message,
        metadata={"type": "staff_assignment", "staff_id": str(target_staff.id)},
    )
    await db.commit()
    
    # Broadcast assignment message to widget
    from app.api.v1.chat import manager
    await manager.broadcast_to_conversation(
        conversation_id,
        {
            "type": "staff_assigned",
            "message": {
                "id": str(assignment_msg.id),
                "conversation_id": conversation_id,
                "sender": "ai",
                "content": assignment_message,
                "created_at": assignment_msg.created_at.isoformat(),
                "metadata": {
                    "type": "staff_assignment",
                    "staff_id": str(target_staff.id),
                    "staff_name": staff_name,
                }
            },
            "status": "staff_handling",
            "staff_name": staff_name,
        }
    )
    
    # Also send as regular message for backward compatibility
    await manager.broadcast_to_conversation(
        conversation_id,
        {
            "type": "new_message",
            "message": {
                "id": str(assignment_msg.id),
                "conversation_id": conversation_id,
                "sender": "ai",
                "content": assignment_message,
                "created_at": assignment_msg.created_at.isoformat(),
                "metadata": {
                    "type": "staff_assignment",
                    "staff_id": str(target_staff.id),
                    "staff_name": staff_name,
                }
            }
        }
    )

    try:
        from app.services.facebook_channel_service import try_send_facebook_outbound

        await try_send_facebook_outbound(db, conversation, assignment_message)
    except Exception:
        pass
    
    # Notify staff via WebSocket to refresh conversations list
    from app.services.notification_service import NotificationService
    print(f"[CONVERSATIONS] Notifying staff {target_staff.id} about manual conversation assignment {conversation_id}", flush=True)
    await NotificationService.notify_new_conversation(
        staff_id=str(target_staff.id),
        conversation_id=UUID(conversation_id),
        customer_name=conversation.customer.name if conversation.customer else None,
        preview=assignment_message[:100] if assignment_message else None,
    )
    print(f"[CONVERSATIONS] Notification sent to staff {target_staff.id}", flush=True)
    
    # Also notify all admins in the organization
    print(f"[CONVERSATIONS] Notifying all admins in organization {conversation.organization_id} about manual conversation assignment", flush=True)
    await NotificationService.notify_admins_new_conversation(
        organization_id=conversation.organization_id,
        conversation_id=UUID(conversation_id),
        assigned_staff_id=str(target_staff.id),
        customer_name=conversation.customer.name if conversation.customer else None,
        preview=assignment_message[:100] if assignment_message else None,
        db=db,
    )
    print(f"[CONVERSATIONS] Admin notifications sent", flush=True)
    
    return {
        "message": "Giao hội thoại thành công",
        "conversation_id": conversation_id,
        "staff_id": str(target_staff.id),
        "staff_name": staff_name,
    }


# =============================================
# Handoff endpoint
# =============================================

@router.post("/{conversation_id}/handoff", response_model=dict)
async def trigger_handoff(
    conversation_id: str,
    data: HandoffRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Manually trigger conversation handoff from AI to human staff.

    Admin or staff can call this to flag a conversation as needing human review,
    optionally assigning to a specific staff member.
    """
    conversation = await db.get(Conversation, UUID(conversation_id))
    if not conversation or conversation.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy hội thoại")

    conversation.needs_human_review = True
    conversation.handoff_reason = data.reason or "manual"
    conversation.handoff_at = datetime.now(timezone.utc)
    conversation.status = ConversationStatus.STAFF_HANDLING

    # Optionally assign to a specific staff
    if data.staff_id:
        target_staff = await db.get(User, UUID(data.staff_id))
        if not target_staff or target_staff.organization_id != org_id:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        conversation.assigned_staff_id = target_staff.id
    else:
        # Use existing assign logic
        target_staff = await ConversationService.get_available_staff(
            db=db, organization_id=org_id
        )
        if target_staff:
            conversation.assigned_staff_id = target_staff.id

    await db.commit()
    await db.refresh(conversation)

    # Notify staff
    if conversation.assigned_staff_id:
        from app.services.notification_service import NotificationService
        await NotificationService.notify_escalation(
            staff_id=str(conversation.assigned_staff_id),
            conversation_id=UUID(conversation_id),
            reason=conversation.handoff_reason,
        )

    return {
        "message": "Đã chuyển cho nhân viên",
        "conversation_id": conversation_id,
        "needs_human_review": True,
        "handoff_reason": conversation.handoff_reason,
        "assigned_staff_id": str(conversation.assigned_staff_id) if conversation.assigned_staff_id else None,
    }


# =============================================
# Staff assigned conversations
# =============================================

@router.get("/staff/assigned", response_model=ConversationListResponse)
async def get_assigned_conversations(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Get conversations assigned to the current staff member.
    """
    query = select(Conversation).where(
        and_(
            Conversation.organization_id == org_id,
            Conversation.assigned_staff_id == current_user.id,
            Conversation.status.in_([
                ConversationStatus.STAFF_HANDLING,
                ConversationStatus.AI_HANDLING,
            ]),
        )
    ).order_by(desc(Conversation.updated_at))

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        messages = await ConversationService.get_conversation_messages(db, conv.id)
        last_msg = messages[-1] if messages else None

        customer_info = None
        if conv.customer_id:
            customer = await db.get(Customer, conv.customer_id)
            if customer:
                customer_info = _customer_info_from_model(customer)

        items.append(ConversationListItem(
            id=str(conv.id),
            status=conv.status.value,
            channel=conv.channel,
            customer=customer_info or _facebook_participant(conv),
            assigned_staff_id=str(conv.assigned_staff_id) if conv.assigned_staff_id else None,
            assigned_staff_name=current_user.full_name or current_user.email,
            ai_messages_count=conv.ai_messages_count,
            staff_messages_count=conv.staff_messages_count,
            ai_confidence_avg=conv.ai_confidence_avg,
            last_message_preview=last_msg.content[:100] if last_msg else None,
            created_at=conv.created_at.isoformat(),
            updated_at=conv.updated_at.isoformat(),
            resolved_at=conv.resolved_at.isoformat() if conv.resolved_at else None,
            needs_human_review=conv.needs_human_review or False,
            handoff_reason=conv.handoff_reason,
            handoff_at=conv.handoff_at.isoformat() if conv.handoff_at else None,
            csat_score=conv.csat_score,
            csat_comment=conv.csat_comment,
            csat_submitted_at=conv.csat_submitted_at.isoformat() if conv.csat_submitted_at else None,
            detected_language=conv.detected_language,
        ))

    total_pages = (total + page_size - 1) // page_size
    return ConversationListResponse(
        conversations=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# =============================================
# CSAT endpoints
# =============================================

@router.post("/{conversation_id}/csat", response_model=CSATResponse)
async def submit_csat(
    conversation_id: str,
    data: CSATSubmitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Submit CSAT score (1-5) and optional comment for a conversation.
    Can be called by any authenticated user or via the customer widget.
    """
    conversation = await db.get(Conversation, UUID(conversation_id))
    if not conversation or conversation.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy hội thoại")

    if conversation.csat_submitted_at:
        raise HTTPException(status_code=409, detail="Đánh giá CSAT đã được gửi cho hội thoại này")

    conversation.csat_score = data.score
    conversation.csat_comment = data.comment
    conversation.csat_submitted_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(conversation)

    return CSATResponse(
        conversation_id=conversation_id,
        csat_score=conversation.csat_score,
        csat_comment=conversation.csat_comment,
        csat_submitted_at=conversation.csat_submitted_at.isoformat() if conversation.csat_submitted_at else None,
    )


@router.get("/{conversation_id}/csat", response_model=CSATResponse)
async def get_csat(
    conversation_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get CSAT data for a specific conversation."""
    conversation = await db.get(Conversation, UUID(conversation_id))
    if not conversation or conversation.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy hội thoại")

    return CSATResponse(
        conversation_id=conversation_id,
        csat_score=conversation.csat_score,
        csat_comment=conversation.csat_comment,
        csat_submitted_at=conversation.csat_submitted_at.isoformat() if conversation.csat_submitted_at else None,
    )
