"""Customer API Endpoints"""
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone
from cryptography.fernet import InvalidToken
from pydantic import BaseModel, Field
from sqlalchemy import select
from app.core.auth import require_auth, require_tenant_admin
from app.core.security import api_key_encryption
from app.models.conversation import Conversation
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.services.customer_sync import STATE_KEY, fetch_customers, import_customers, lock_customer_identity, validate_source
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.org_context import get_current_org_id
from app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerDetailResponse,
    CustomerContextResponse,
)
from app.services.customer_service import customer_service


router = APIRouter(prefix="/customers", tags=["Customers"])


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_tenant_admin)])
async def create_customer(
    data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Create a new customer"""
    try:
        customer = await customer_service.create_customer(
            db=db,
            organization_id=org_id,
            email=data.email,
            phone=data.phone,
            name=data.name,
            external_id=data.external_id,
            metadata=data.metadata,
        )
        return customer
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=List[CustomerResponse])
async def list_customers(
    search: Optional[str] = Query(None, description="Search by name, email, or phone"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """List customers with optional search"""
    customers = await customer_service.list_customers(
        db=db,
        organization_id=org_id,
        search=search,
        limit=limit,
        offset=offset,
    )
    return [
        CustomerResponse.model_validate(customer).model_copy(update={"order_count": count})
        for customer, count in customers
    ]


class CustomerSyncMapping(BaseModel):
    external_id: str = Field(default="id", min_length=1, max_length=255)
    name: str = Field(default="name", max_length=255)
    email: str = Field(default="email", max_length=255)
    phone: str = Field(default="phone", max_length=255)
    updated_at: str = Field(default="updated_at", max_length=255)
    addresses: str = Field(default="addresses", max_length=255)


class CustomerSyncConfig(BaseModel):
    api_url: str = Field(min_length=1, max_length=2048)
    bearer_token: str | None = Field(default=None, max_length=2048)
    customers_path: str = Field(default="customers", max_length=255)
    mappings: CustomerSyncMapping = Field(default_factory=CustomerSyncMapping)


async def sync_organization(db, org_id, *, lock=False):
    query = select(Organization).where(Organization.id == org_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    org = await db.scalar(query)
    if not org:
        raise HTTPException(404, "Không tìm thấy khách thuê.")
    return org


def sync_config(org):
    return (org.settings or {}).get(STATE_KEY) or {}


def safe_config(config):
    return {**{k: v for k, v in config.items() if k != "token_encrypted"},
            "has_token": bool(config.get("token_encrypted"))}


def read_token(config):
    encrypted = config.get("token_encrypted")
    if not encrypted:
        return None
    try:
        return api_key_encryption.decrypt(encrypted)
    except InvalidToken:
        raise HTTPException(400, "Hãy nhập lại Bearer token của nguồn khách hàng.") from None


def request_config(payload, old):
    config = payload.model_dump(exclude={"bearer_token"})
    config["api_url"] = config["api_url"].strip()
    validate_source(config["api_url"])
    token = (payload.bearer_token or "").strip()
    if not token and config["api_url"] == old.get("api_url"):
        token = read_token(old)
    if not token or not token.isascii() or any(char.isspace() for char in token):
        raise HTTPException(400, "Nhập Bearer token hợp lệ cho URL nguồn.")
    return config, token


@router.get("/sync/config", dependencies=[Depends(require_tenant_admin)])
async def get_customer_sync_config(db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id)):
    return safe_config(sync_config(await sync_organization(db, org_id)))


@router.put("/sync/config", dependencies=[Depends(require_tenant_admin)])
async def save_customer_sync_config(payload: CustomerSyncConfig, db: AsyncSession = Depends(get_db),
                                    org_id: UUID = Depends(get_current_org_id)):
    org = await sync_organization(db, org_id, lock=True)
    previous = sync_config(org)
    config, token = request_config(payload, previous)
    config["token_encrypted"] = api_key_encryption.encrypt(token)
    if previous.get("api_url") == config["api_url"]:
        config["last_run"] = previous.get("last_run")
    org.settings = {**org.settings, STATE_KEY: config}
    await db.commit()
    return safe_config(config)


@router.post("/sync/test", dependencies=[Depends(require_tenant_admin)])
async def test_customer_sync(payload: CustomerSyncConfig, db: AsyncSession = Depends(get_db),
                             org_id: UUID = Depends(get_current_org_id)):
    org = await sync_organization(db, org_id)
    config, token = request_config(payload, sync_config(org))
    rows = await fetch_customers(config, token)
    return {"total": len(rows), "sample": rows[:5]}


@router.post("/sync/run", dependencies=[Depends(require_tenant_admin)])
async def run_customer_sync(db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id)):
    org = await sync_organization(db, org_id)
    config = sync_config(org)
    if not config:
        raise HTTPException(400, "Lưu cấu hình đồng bộ trước khi chạy.")
    try:
        rows = await fetch_customers(config, read_token(config))
        fetch_error = None
    except HTTPException as error:
        rows, fetch_error = [], error

    await lock_customer_identity(db, org_id)
    org = await sync_organization(db, org_id, lock=True)
    current = sync_config(org)
    if {k: v for k, v in current.items() if k != "last_run"} != {
        k: v for k, v in config.items() if k != "last_run"
    }:
        raise HTTPException(409, "Cấu hình đã thay đổi. Hãy chạy đồng bộ lại.")
    result = {"at": datetime.now(timezone.utc).isoformat(), "success": fetch_error is None}
    if fetch_error:
        result["error"] = fetch_error.detail
    else:
        result.update(await import_customers(db, org_id, rows))
    org.settings = {**org.settings, STATE_KEY: {**current, "last_run": result}}
    await db.commit()
    if fetch_error:
        raise fetch_error
    return result


@router.get("/{customer_id}", response_model=CustomerDetailResponse)
async def get_customer(
    customer_id: UUID,
    include_orders: bool = Query(True, description="Include order history"),
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Get customer details"""
    customer = await customer_service.get_customer(
        db=db,
        customer_id=customer_id,
        organization_id=org_id,
        include_orders=include_orders,
    )
    
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )
    
    orders = customer.orders if include_orders else []
    conversation_query = select(Conversation).where(
        Conversation.organization_id == org_id, Conversation.customer_id == customer_id
    )
    if current_user.role == UserRole.STAFF:
        conversation_query = conversation_query.where(Conversation.assigned_staff_id == current_user.id)
    conversations = (await db.scalars(conversation_query.order_by(Conversation.updated_at.desc()).limit(50))).all()
    return CustomerDetailResponse(
        **CustomerResponse.model_validate(customer).model_dump(),
        orders=orders,
        conversations=conversations,
    )


@router.put("/{customer_id}", response_model=CustomerResponse, dependencies=[Depends(require_tenant_admin)])
async def update_customer(
    customer_id: UUID,
    data: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Update customer information"""
    try:
        customer = await customer_service.update_customer(
            db=db,
            customer_id=customer_id,
            organization_id=org_id,
            email=data.email,
            phone=data.phone,
            name=data.name,
            external_id=data.external_id,
            metadata=data.metadata,
        )
    except ValueError as error:
        raise HTTPException(409, str(error)) from error

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )
    
    return customer


@router.get("/{customer_id}/context", response_model=CustomerContextResponse)
async def get_customer_context(
    customer_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Get customer context for chatbot"""
    context = await customer_service.get_customer_context(
        db=db,
        customer_id=customer_id,
        organization_id=org_id,
    )
    
    if not context:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )
    
    return context

