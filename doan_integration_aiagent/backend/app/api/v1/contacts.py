"""
Contacts API Endpoints
=============================================
Author: Agent
Create date: 31/01/2026
Description: Manage extracted and verified contacts from conversations
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.models import User, Contact
from app.models.conversation import Conversation
router = APIRouter()

ALLOWED_CONTACT_CHANNELS = frozenset({"widget", "facebook"})


# =============================================
# Request/Response Schemas
# =============================================

class ContactResponse(BaseModel):
    """Contact response"""
    id: str
    conversation_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    channel: Optional[str] = None
    is_verified: bool
    verified_by: Optional[str] = None
    verified_by_name: Optional[str] = None
    source: str
    created_at: str
    
    class Config:
        from_attributes = True


class ContactListResponse(BaseModel):
    """Paginated contact list"""
    contacts: List[ContactResponse]
    total: int
    page: int
    page_size: int


class VerifyContactRequest(BaseModel):
    """Request to verify/update contact"""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class CreateContactRequest(BaseModel):
    """Request to manually create contact"""
    conversation_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class UpdateContactRequest(BaseModel):
    """Partial update (staff edit) — does not change verification by itself"""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


def _contact_to_response(
    contact: Contact,
    *,
    channel: Optional[str],
    verified_by_name: Optional[str],
) -> ContactResponse:
    return ContactResponse(
        id=str(contact.id),
        conversation_id=str(contact.conversation_id),
        name=contact.name,
        email=contact.email,
        phone=contact.phone,
        address=contact.address,
        channel=channel,
        is_verified=contact.is_verified,
        verified_by=str(contact.verified_by) if contact.verified_by else None,
        verified_by_name=verified_by_name,
        source=contact.source,
        created_at=contact.created_at.isoformat(),
    )


# =============================================
# Endpoints
# =============================================

@router.get("/", response_model=ContactListResponse)
async def list_contacts(
    verified_only: bool = Query(False, description="Only show verified contacts"),
    conversation_id: Optional[str] = Query(None, description="Filter by conversation"),
    channel: Optional[str] = Query(
        None,
        description="Filter by conversation channel: widget, facebook",
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """List all contacts for organization"""
    if channel is not None and channel not in ALLOWED_CONTACT_CHANNELS:
        raise HTTPException(status_code=400, detail="channel must be widget or facebook")

    from sqlalchemy import func

    def _base_filters():
        q = (
            select(Contact)
            .join(Conversation, Contact.conversation_id == Conversation.id)
            .where(Contact.organization_id == org_id)
        )
        if verified_only:
            q = q.where(Contact.is_verified == True)
        if conversation_id:
            q = q.where(Contact.conversation_id == UUID(conversation_id))
        if channel:
            q = q.where(Conversation.channel == channel)
        return q

    count_q = (
        select(func.count(Contact.id))
        .select_from(Contact)
        .join(Conversation, Contact.conversation_id == Conversation.id)
        .where(Contact.organization_id == org_id)
    )
    if verified_only:
        count_q = count_q.where(Contact.is_verified == True)
    if conversation_id:
        count_q = count_q.where(Contact.conversation_id == UUID(conversation_id))
    if channel:
        count_q = count_q.where(Conversation.channel == channel)

    total = (await db.execute(count_q)).scalar() or 0

    offset = (page - 1) * page_size
    query = _base_filters().order_by(Contact.created_at.desc()).offset(offset).limit(page_size)

    result = await db.execute(query)
    contacts = result.scalars().all()

    conv_ids = list({c.conversation_id for c in contacts})
    ch_map: dict = {}
    if conv_ids:
        ch_rows = await db.execute(
            select(Conversation.id, Conversation.channel).where(Conversation.id.in_(conv_ids))
        )
        ch_map = {str(r[0]): r[1] for r in ch_rows.all()}

    items = []
    for contact in contacts:
        verified_by_name = None
        if contact.verified_by:
            user = await db.get(User, contact.verified_by)
            verified_by_name = user.full_name if user else None
        ch = ch_map.get(str(contact.conversation_id))
        items.append(
            _contact_to_response(contact, channel=ch, verified_by_name=verified_by_name)
        )
    
    return ContactListResponse(
        contacts=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/conversation/{conversation_id}", response_model=List[ContactResponse])
async def get_conversation_contacts(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get all contacts for a specific conversation"""
    result = await db.execute(
        select(Contact).where(
            and_(
                Contact.organization_id == org_id,
                Contact.conversation_id == UUID(conversation_id)
            )
        ).order_by(Contact.created_at.desc())
    )
    contacts = result.scalars().all()

    conv_ch = None
    if conversation_id:
        conv = await db.get(Conversation, UUID(conversation_id))
        conv_ch = conv.channel if conv else None
    
    items = []
    for contact in contacts:
        verified_by_name = None
        if contact.verified_by:
            user = await db.get(User, contact.verified_by)
            verified_by_name = user.full_name if user else None
        items.append(
            _contact_to_response(contact, channel=conv_ch, verified_by_name=verified_by_name)
        )
    
    return items


@router.post("/", response_model=ContactResponse)
async def create_contact(
    request: CreateContactRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Manually create a contact"""
    contact = Contact(
        organization_id=org_id,
        conversation_id=UUID(request.conversation_id),
        name=request.name,
        email=request.email,
        phone=request.phone,
        address=request.address,
        source="manual",
        is_verified=False,
    )
    db.add(contact)
    await db.commit()
    await db.refresh(contact)

    conv = await db.get(Conversation, contact.conversation_id)
    conv_ch = conv.channel if conv else None

    return _contact_to_response(contact, channel=conv_ch, verified_by_name=None)


@router.patch("/{contact_id}", response_model=ContactResponse)
async def patch_contact(
    contact_id: str,
    request: UpdateContactRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Update contact fields (staff edit); does not toggle verification."""
    contact = await db.get(Contact, UUID(contact_id))

    if not contact or contact.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy liên hệ")

    if request.name is not None:
        contact.name = request.name
    if request.email is not None:
        contact.email = request.email
    if request.phone is not None:
        contact.phone = request.phone
    if request.address is not None:
        contact.address = request.address

    await db.commit()
    await db.refresh(contact)

    verified_by_name = None
    if contact.verified_by:
        user = await db.get(User, contact.verified_by)
        verified_by_name = user.full_name if user else None

    conv = await db.get(Conversation, contact.conversation_id)
    conv_ch = conv.channel if conv else None

    return _contact_to_response(contact, channel=conv_ch, verified_by_name=verified_by_name)


@router.put("/{contact_id}/verify", response_model=ContactResponse)
async def verify_contact(
    contact_id: str,
    request: VerifyContactRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Verify and optionally update a contact"""
    contact = await db.get(Contact, UUID(contact_id))
    
    if not contact or contact.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy liên hệ")
    
    # Update fields if provided
    if request.name is not None:
        contact.name = request.name
    if request.email is not None:
        contact.email = request.email
    if request.phone is not None:
        contact.phone = request.phone
    if request.address is not None:
        contact.address = request.address
    
    # Mark as verified
    contact.is_verified = True
    contact.verified_by = current_user.id
    
    await db.commit()
    await db.refresh(contact)

    conv = await db.get(Conversation, contact.conversation_id)
    conv_ch = conv.channel if conv else None

    return _contact_to_response(
        contact,
        channel=conv_ch,
        verified_by_name=current_user.full_name,
    )


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: str,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Delete a contact"""
    contact = await db.get(Contact, UUID(contact_id))
    
    if not contact or contact.organization_id != org_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy liên hệ")
    
    await db.delete(contact)
    await db.commit()
