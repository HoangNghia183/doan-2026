"""
Organizations API Endpoints
=============================================
Author: Agent
Create date: 26/01/2026
Description: CRUD operations for organizations (Admin only)
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
import uuid
import re
import secrets

from app.db.database import get_db
from app.models import User, Organization
from app.models.user import UserRole
from app.core.auth import require_auth
from app.core.org_context import require_admin
from app.core.security import get_password_hash

router = APIRouter()


# =============================================
# Request/Response Schemas
# =============================================

class OrganizationCreate(BaseModel):
    """Create organization request"""
    name: str = Field(..., min_length=1, max_length=255)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    tenant_admin_email: EmailStr = Field(max_length=255)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Shop Thời Trang",
                "slug": "shop-thoi-trang",
                "tenant_admin_email": "owner@example.com",
            }
        }


class OrganizationUpdate(BaseModel):
    """Update organization request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)


class OrganizationResponse(BaseModel):
    """Organization response"""
    id: str
    name: str
    slug: str
    created_at: str
    updated_at: str
    user_count: Optional[int] = None
    
    class Config:
        from_attributes = True


class OrganizationListResponse(BaseModel):
    """List of organizations response"""
    organizations: List[OrganizationResponse]
    total: int


class OrganizationCreated(OrganizationResponse):
    tenant_admin_email: str
    generated_password: str


# =============================================
# Helper Functions
# =============================================

def generate_slug(name: str) -> str:
    """Generate a URL-friendly slug from name"""
    # Convert to lowercase and replace spaces with hyphens
    slug = name.lower().strip()
    # Remove special characters, keep only alphanumeric and hyphens
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    # Replace spaces with hyphens
    slug = re.sub(r'[\s_]+', '-', slug)
    # Remove consecutive hyphens
    slug = re.sub(r'-+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    return slug or 'organization'


async def ensure_unique_slug(db: AsyncSession, slug: str, exclude_id: uuid.UUID = None) -> str:
    """Ensure slug is unique, append number if needed"""
    original_slug = slug
    counter = 1
    
    while True:
        query = select(Organization).where(Organization.slug == slug)
        if exclude_id:
            query = query.where(Organization.id != exclude_id)
        
        result = await db.execute(query)
        existing = result.scalar_one_or_none()
        
        if not existing:
            return slug
        
        slug = f"{original_slug}-{counter}"
        counter += 1
        
        if counter > 100:  # Prevent infinite loop
            slug = f"{original_slug}-{uuid.uuid4().hex[:8]}"
            return slug


async def save_new_organization(
    db: AsyncSession, org: Organization, email: str, response: Response
) -> OrganizationCreated:
    email = email.lower()
    if await db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise HTTPException(status_code=409, detail="Email khách thuê đã được sử dụng")

    password = secrets.token_urlsafe(18)
    db.add(org)
    try:
        await db.flush()
        db.add(User(
            organization_id=org.id,
            email=email,
            password_hash=get_password_hash(password),
            role=UserRole.TENANT_ADMIN,
            is_active=True,
        ))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email khách thuê hoặc mã đường dẫn đã được sử dụng") from exc
    await db.refresh(org)
    response.headers["Cache-Control"] = "no-store"
    return OrganizationCreated(
        id=str(org.id), name=org.name, slug=org.slug,
        created_at=org.created_at.isoformat(), updated_at=org.updated_at.isoformat(), user_count=1,
        tenant_admin_email=email, generated_password=password,
    )


# =============================================
# Endpoints
# =============================================

@router.get("", response_model=OrganizationListResponse)
async def list_organizations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    List all organizations (Admin only)
    
    Returns all organizations with user count.
    """
    # Get organizations with user count
    result = await db.execute(
        select(Organization).order_by(Organization.created_at.desc())
    )
    organizations = result.scalars().all()
    
    # Get user counts
    org_responses = []
    for org in organizations:
        user_count_result = await db.execute(
            select(func.count(User.id)).where(User.organization_id == org.id)
        )
        user_count = user_count_result.scalar() or 0
        
        org_responses.append(OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            created_at=org.created_at.isoformat(),
            updated_at=org.updated_at.isoformat(),
            user_count=user_count,
        ))
    
    return OrganizationListResponse(
        organizations=org_responses,
        total=len(org_responses),
    )


@router.post("", response_model=OrganizationCreated, status_code=status.HTTP_201_CREATED)
async def create_organization(
    data: OrganizationCreate,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Create a new organization (Admin only)
    
    Creates a new organization. If slug is not provided, it will be generated from name.
    """
    # Generate or validate slug
    if data.slug:
        slug = generate_slug(data.slug)
    else:
        slug = generate_slug(data.name)
    
    # Ensure unique slug
    slug = await ensure_unique_slug(db, slug)
    
    # Create organization
    org = Organization(
        name=data.name,
        slug=slug,
        settings={},
    )
    
    return await save_new_organization(db, org, data.tenant_admin_email, response)


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Get organization details (Admin only)
    """
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tổ chức"
        )
    
    # Get user count
    user_count_result = await db.execute(
        select(func.count(User.id)).where(User.organization_id == org.id)
    )
    user_count = user_count_result.scalar() or 0
    
    return OrganizationResponse(
        id=str(org.id),
        name=org.name,
        slug=org.slug,
        created_at=org.created_at.isoformat(),
        updated_at=org.updated_at.isoformat(),
        user_count=user_count,
    )


@router.put("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: uuid.UUID,
    data: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update organization (Admin only)
    """
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tổ chức"
        )
    
    # Update name
    if data.name is not None:
        org.name = data.name
    
    # Update slug
    if data.slug is not None:
        new_slug = generate_slug(data.slug)
        new_slug = await ensure_unique_slug(db, new_slug, exclude_id=org.id)
        org.slug = new_slug
    
    await db.commit()
    await db.refresh(org)
    
    # Get user count
    user_count_result = await db.execute(
        select(func.count(User.id)).where(User.organization_id == org.id)
    )
    user_count = user_count_result.scalar() or 0
    
    return OrganizationResponse(
        id=str(org.id),
        name=org.name,
        slug=org.slug,
        created_at=org.created_at.isoformat(),
        updated_at=org.updated_at.isoformat(),
        user_count=user_count,
    )


@router.delete("/{org_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Delete organization (Admin only)
    
    WARNING: This will delete all related data (users, conversations, products, etc.)
    """
    org = await db.get(Organization, org_id, with_for_update=True)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tổ chức"
        )
    
    # Lock the accounts until deletion commits so staff cannot be reactivated during the check.
    accounts = (await db.execute(
        select(User.role, User.is_active).where(User.organization_id == org.id).with_for_update()
    )).all()
    if org.id == current_user.organization_id or any(role == UserRole.ADMIN for role, _ in accounts):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể xóa khách thuê có tài khoản quản trị hệ thống.",
        )

    active_staff_count = sum(role == UserRole.STAFF and active for role, active in accounts)
    if active_staff_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "active_staff",
                "active_staff_count": active_staff_count,
                "message": f"Khách thuê còn {active_staff_count} nhân viên đang hoạt động. Hãy vô hiệu hóa họ trong mục Nhân viên.",
            },
        )
    
    await db.delete(org)
    await db.commit()

    return None


@router.post("/{org_id}/clone", response_model=OrganizationCreated, status_code=status.HTTP_201_CREATED)
async def clone_organization(
    org_id: uuid.UUID,
    body: OrganizationCreate,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Clone the field mappings of an organization and create a new tenant administrator.

    The new org will inherit all GlobalConfig defaults automatically via resolve_setting().
    """
    source = await db.get(Organization, org_id)
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tổ chức nguồn")

    new_slug = generate_slug(body.slug or body.name)
    new_slug = await ensure_unique_slug(db, new_slug)

    new_org = Organization(
        name=body.name,
        slug=new_slug,
        product_sync_config={
            key: value for key, value in (source.product_sync_config or {}).items()
            if key in {"mappings", "mappings_detail", "products_path", "product_id_path", "detail_path", "detail_id_path"}
        },
        order_sync_config={
            key: value for key, value in (source.order_sync_config or {}).items()
            if key in {"mappings", "field_mappings", "orders_path", "order_id_path", "customer_identifier_path",
                       "customer_identifier_type", "status_path", "total_amount_path", "items_path", "order_date_path"}
        },
        settings={},
    )
    return await save_new_organization(db, new_org, body.tenant_admin_email, response)

