import json
import re
import secrets
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.services.notification_service import connection_manager, NotificationService
from app.services.conversation_service import ConversationService
from app.services.staff_service import StaffOnlineService
from app.models import Conversation, User
from app.models.conversation import ConversationStatus
from app.models.user import TENANT_ADMIN_ROLES, UserRole
from app.core.security import get_password_hash
from app.config import settings

router = APIRouter()


# ---------------------------------------------------------------------------
# Username helpers
# ---------------------------------------------------------------------------

def _slugify(text: str) -> str:
    """Convert a display name to a lowercase ASCII slug for use as username."""
    # Normalize to NFD so combining diacritics become separate chars
    text = unicodedata.normalize("NFD", text)
    # Drop combining diacritical marks (category Mn)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    # Lowercase, keep only alphanumeric
    text = re.sub(r"[^a-z0-9]", "", text.lower())
    return text or "user"


async def _generate_username(db: AsyncSession, full_name: Optional[str], email: str) -> str:
    """Generate a unique username from full_name (fallback: email local part)."""
    base = _slugify(full_name or email.split("@")[0])
    candidate = base
    counter = 2
    while True:
        existing = await db.execute(
            select(User).where(func.lower(User.username) == candidate.lower())
        )
        if not existing.scalar_one_or_none():
            return candidate
        candidate = f"{base}{counter}"
        counter += 1


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class StaffResponse(BaseModel):
    """Staff member response schema"""
    id: str
    email: str
    username: Optional[str] = None
    full_name: Optional[str] = None
    role: str
    is_active: bool
    phone: Optional[str] = None
    address: Optional[str] = None
    facebook_url: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class StaffCreatedResponse(StaffResponse):
    generated_password: Optional[str] = None


class ConversationQueueItem(BaseModel):
    """Conversation in queue"""
    id: str
    customer_email: Optional[str] = None
    status: str
    created_at: str
    message_count: int
    last_message_preview: Optional[str] = None


class CreateStaffRequest(BaseModel):
    """Create staff — password is handled automatically by the backend"""
    email: str
    full_name: Optional[str] = None
    username: Optional[str] = None          # override auto-generated username
    phone: Optional[str] = None
    address: Optional[str] = None
    facebook_url: Optional[str] = None
    avatar_url: Optional[str] = None
    generate_password: bool = False


class UpdateStaffRequest(BaseModel):
    """Update staff member fields"""
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None          # admin may reset password explicitly
    phone: Optional[str] = None
    address: Optional[str] = None
    facebook_url: Optional[str] = None
    avatar_url: Optional[str] = None


# ---------------------------------------------------------------------------
# Helper: build StaffResponse from ORM object
# ---------------------------------------------------------------------------

def _to_response(s: User) -> StaffResponse:
    return StaffResponse(
        id=str(s.id),
        email=s.email,
        username=s.username,
        full_name=s.full_name,
        role=s.role.value,
        is_active=s.is_active,
        phone=s.phone,
        address=s.address,
        facebook_url=s.facebook_url,
        avatar_url=s.avatar_url,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/", response_model=List[StaffResponse])
async def list_staff(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """List all staff members (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể xem danh sách nhân viên")

    query = select(User).where(User.organization_id == org_id)
    if current_user.role == UserRole.TENANT_ADMIN:
        query = query.where(User.role == UserRole.STAFF)
    result = await db.execute(query.order_by(User.created_at.desc()))
    return [_to_response(s) for s in result.scalars().all()]


@router.get("/{staff_id}/conversations", response_model=List[ConversationQueueItem])
async def get_staff_conversations(
    staff_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get conversations assigned to a staff member"""
    if current_user.role not in TENANT_ADMIN_ROLES and current_user.id != staff_id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập hội thoại")
    result = await db.execute(
        select(Conversation).where(
            Conversation.assigned_staff_id == staff_id,
            Conversation.organization_id == org_id,
            Conversation.status == ConversationStatus.STAFF_HANDLING,
        ).order_by(Conversation.created_at.desc())
    )
    queue_items = []
    for conv in result.scalars().all():
        messages = await ConversationService.get_conversation_messages(db, conv.id)
        last_msg = messages[-1] if messages else None
        queue_items.append(ConversationQueueItem(
            id=str(conv.id),
            customer_email=conv.customer.email if conv.customer else None,
            status=conv.status.value,
            created_at=conv.created_at.isoformat(),
            message_count=len(messages),
            last_message_preview=last_msg.content[:100] if last_msg else None,
        ))
    return queue_items


@router.get("/queue", response_model=List[ConversationQueueItem])
async def get_conversation_queue(db: AsyncSession = Depends(get_db)):
    """Get unassigned conversations waiting for staff (DEPRECATED)"""
    return []


@router.post("/{staff_id}/take-conversation/{conversation_id}")
async def take_conversation(
    staff_id: UUID,
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Staff member takes a conversation from queue"""
    if current_user.role not in TENANT_ADMIN_ROLES and current_user.id != staff_id:
        raise HTTPException(status_code=403, detail="Không có quyền giao hội thoại")
    staff = await db.get(User, staff_id)
    conversation = await db.get(Conversation, conversation_id)
    if not staff or not conversation or staff.organization_id != org_id or conversation.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên hoặc hội thoại")
    conversation = await ConversationService.assign_staff(
        db=db,
        conversation_id=conversation_id,
        staff_id=staff_id,
    )
    await db.commit()
    await NotificationService.notify_new_conversation(
        staff_id=str(staff_id),
        conversation_id=conversation_id,
    )
    return {"message": "Đã giao hội thoại", "conversation_id": str(conversation.id)}


@router.post("/", response_model=StaffCreatedResponse, response_model_exclude_unset=True)
async def create_staff(
    request: CreateStaffRequest,
    req: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Create new staff member (admin only).
    Interactive creation can request a unique password; bulk imports can use the configured default.
    Username is generated from full_name if not supplied.
    """
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể tạo nhân viên")

    # Email uniqueness check
    existing_email = await db.execute(select(User).where(User.email == request.email))
    if existing_email.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email đã tồn tại")

    # Resolve username
    if request.username:
        slug = _slugify(request.username)
        dup = await db.execute(
            select(User).where(func.lower(User.username) == slug.lower())
        )
        if dup.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Username '{slug}' đã được sử dụng")
        username = slug
    else:
        username = await _generate_username(db, request.full_name, request.email)

    password = secrets.token_urlsafe(18) if request.generate_password else settings.STAFF_DEFAULT_PASSWORD
    if not password:
        raise HTTPException(
            status_code=500,
            detail="Biến môi trường STAFF_DEFAULT_PASSWORD chưa được cấu hình",
        )

    staff = User(
        organization_id=org_id,
        email=request.email,
        username=username,
        password_hash=get_password_hash(password),
        full_name=request.full_name,
        role=UserRole.STAFF,
        is_active=True,
        phone=request.phone,
        address=request.address,
        facebook_url=request.facebook_url,
        avatar_url=request.avatar_url,
    )
    db.add(staff)
    await db.commit()
    await db.refresh(staff)
    staff_response = _to_response(staff)
    if request.generate_password:
        response.headers["Cache-Control"] = "no-store"
        return StaffCreatedResponse(**staff_response.model_dump(), generated_password=password)
    return StaffCreatedResponse(**staff_response.model_dump())


@router.put("/{staff_id}", response_model=StaffResponse)
async def update_staff(
    staff_id: str,
    request: UpdateStaffRequest,
    req: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Update staff member (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể cập nhật nhân viên")

    staff = await db.get(User, UUID(staff_id))
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    if staff.organization_id != org_id:
        raise HTTPException(status_code=403, detail="Không thể cập nhật nhân viên từ tổ chức khác")
    if current_user.role == UserRole.TENANT_ADMIN and staff.role != UserRole.STAFF:
        raise HTTPException(status_code=403, detail="Khách thuê chỉ có thể quản lý tài khoản nhân viên")

    if request.email is not None:
        dup = await db.execute(
            select(User).where(User.email == request.email, User.id != UUID(staff_id))
        )
        if dup.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email đã tồn tại")
        staff.email = request.email

    if request.username is not None and request.username != staff.username:
        raise HTTPException(status_code=400, detail="Tên đăng nhập là cố định và không thể chỉnh sửa")

    if request.full_name is not None:
        staff.full_name = request.full_name
    if request.is_active is not None:
        staff.is_active = request.is_active
    if request.password is not None:
        staff.password_hash = get_password_hash(request.password)
    if request.phone is not None:
        staff.phone = request.phone
    if request.address is not None:
        staff.address = request.address
    if request.facebook_url is not None:
        staff.facebook_url = request.facebook_url
    if request.avatar_url is not None:
        staff.avatar_url = request.avatar_url

    await db.commit()
    await db.refresh(staff)
    return _to_response(staff)


@router.delete("/{staff_id}")
async def delete_staff(
    staff_id: str,
    req: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Soft-delete (deactivate) staff member (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể xóa nhân viên")

    staff = await db.get(User, UUID(staff_id))
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    if staff.organization_id != org_id:
        raise HTTPException(status_code=403, detail="Không thể xóa nhân viên từ tổ chức khác")
    if current_user.role == UserRole.TENANT_ADMIN and staff.role != UserRole.STAFF:
        raise HTTPException(status_code=403, detail="Khách thuê chỉ có thể quản lý tài khoản nhân viên")
    if staff.role == UserRole.ADMIN:
        raise HTTPException(status_code=400, detail="Không thể xóa tài khoản quản trị viên")

    staff.is_active = False
    await db.commit()
    return {"message": "Đã vô hiệu hóa nhân viên"}


@router.post("/{staff_id}/reset-password")
async def reset_staff_password(
    staff_id: str,
    req: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Reset staff password to STAFF_DEFAULT_PASSWORD (admin only)."""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể cấp lại mật khẩu")

    staff = await db.get(User, UUID(staff_id))
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    if staff.organization_id != org_id:
        raise HTTPException(status_code=403, detail="Không thể cấp lại mật khẩu cho nhân viên từ tổ chức khác")
    if staff.role != UserRole.STAFF:
        raise HTTPException(status_code=403, detail="Chỉ nhân viên có thể dùng mật khẩu mặc định")

    default_pwd = settings.STAFF_DEFAULT_PASSWORD
    if not default_pwd:
        raise HTTPException(
            status_code=500,
            detail="Biến môi trường STAFF_DEFAULT_PASSWORD chưa được cấu hình",
        )

    staff.password_hash = get_password_hash(default_pwd)
    await db.commit()
    return {"message": "Đã cấp lại mật khẩu mặc định cho nhân viên"}


@router.websocket("/ws/{staff_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    staff_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket endpoint for real-time staff notifications.
    Token must be provided in query parameter 'token'.
    """
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing authentication token")
        return

    try:
        from app.core.security import verify_token

        payload = verify_token(token)
        if not payload:
            await websocket.close(code=4003, reason="Invalid token")
            return

        email: str = payload.get("sub")
        if not email:
            await websocket.close(code=4003, reason="Invalid token payload")
            return

        result = await db.execute(select(User).where(User.email == email))
        current_user = result.scalar_one_or_none()

        if not current_user or not current_user.is_active:
            await websocket.close(code=4003, reason="User not found or inactive")
            return

        if str(current_user.id) != staff_id and current_user.role != UserRole.ADMIN:
            await websocket.close(code=4003, reason="Unauthorized: staff_id mismatch")
            return

    except Exception as e:
        print(f"WebSocket auth error: {e}")
        await websocket.close(code=4003, reason="Authentication failed")
        return

    await websocket.accept()

    user_role = current_user.role.value if current_user else "unknown"
    print(f"[WebSocket] Connection accepted for staff_id={staff_id}, user={current_user.email}, role={user_role}", flush=True)

    await connection_manager.connect(websocket, staff_id)

    try:
        await StaffOnlineService.set_online(db, UUID(staff_id))
        print(f"[WebSocket] Staff {staff_id} ({user_role}) marked ONLINE", flush=True)
    except Exception as e:
        print(f"[WebSocket] Failed to mark staff online: {e}", flush=True)

    print(f"[WebSocket] Staff {staff_id} ({user_role}) connected and added to connection manager", flush=True)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            msg_type = message.get("type")

            if msg_type == "watch":
                conversation_id = message.get("conversation_id")
                if current_user.role != UserRole.ADMIN:
                    try:
                        requested_id = UUID(conversation_id)
                    except (ValueError, TypeError, AttributeError):
                        await websocket.send_json({"type": "error", "message": "Hội thoại không hợp lệ"})
                        continue
                    org_id = await db.scalar(select(Conversation.organization_id).where(Conversation.id == requested_id))
                    if org_id != current_user.organization_id:
                        await websocket.send_json({"type": "error", "message": "Không có quyền truy cập hội thoại"})
                        continue
                print(f"[WebSocket] Staff {staff_id} ({user_role}) watching conversation {conversation_id}", flush=True)
                await connection_manager.watch_conversation(conversation_id, staff_id)
                await websocket.send_json({"type": "ack", "action": "watch"})

            elif msg_type == "unwatch":
                conversation_id = message.get("conversation_id")
                print(f"[WebSocket] Staff {staff_id} ({user_role}) unwatching conversation {conversation_id}", flush=True)
                await connection_manager.unwatch_conversation(conversation_id, staff_id)
                await websocket.send_json({"type": "ack", "action": "unwatch"})

            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, staff_id)
        try:
            await StaffOnlineService.set_offline(db, UUID(staff_id))
            print(f"[WebSocket] Staff {staff_id} ({user_role}) marked OFFLINE", flush=True)
        except Exception as e:
            print(f"[WebSocket] Failed to mark staff offline: {e}", flush=True)
        print(f"[WebSocket] Staff {staff_id} ({user_role}) disconnected", flush=True)
    except Exception as e:
        print(f"[WebSocket] Error for staff {staff_id} ({user_role}): {e}", flush=True)
        connection_manager.disconnect(websocket, staff_id)
        try:
            await StaffOnlineService.set_offline(db, UUID(staff_id))
        except Exception:
            pass
