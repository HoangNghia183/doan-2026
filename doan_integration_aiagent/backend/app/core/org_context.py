"""
Organization Context Dependency
=============================================
Author: Agent
Create date: 26/01/2026
Description: Provides organization context for API endpoints.
             Admin can specify org via header, Staff uses their own org.
=============================================
"""
from fastapi import Request, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.db.database import get_db
from app.models import User, Organization
from app.models.user import UserRole
from app.core.auth import require_auth


def reject_foreign_tenant(request: Request, user: User) -> None:
    selected = request.headers.get("X-Organization-Id")
    if user.role == UserRole.TENANT_ADMIN and selected and selected.lower() != str(user.organization_id):
        raise HTTPException(status_code=403, detail="Không có quyền truy cập khách thuê này")


async def get_current_org(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
) -> Organization:
    """
    Get the current organization context.
    
    For Admin: Can specify org via X-Organization-Id header (manages all orgs)
    For Staff: Always uses their own organization
    
    Returns:
        Organization: The current organization context
    
    Raises:
        HTTPException: If org not found or access denied
    """
    reject_foreign_tenant(request, current_user)
    org_id = None
    
    # Admin can specify org via header (owner manages all orgs)
    if current_user.role == UserRole.ADMIN:
        header_org_id = request.headers.get('X-Organization-Id')
        if header_org_id:
            try:
                org_id = uuid.UUID(header_org_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid organization ID format"
                )
    
    # Default to user's own organization
    if not org_id:
        org_id = current_user.organization_id
    
    # Fetch organization
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Verify access (Staff can only access their own org)
    if current_user.role != UserRole.ADMIN:
        if org.id != current_user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this organization"
            )
    
    return org


async def get_current_org_id(
    request: Request,
    current_user: User = Depends(require_auth),
) -> uuid.UUID:
    """
    Get the current organization ID without fetching the full org.
    Useful for simple filtering operations.
    
    Returns:
        uuid.UUID: The current organization ID
    """
    reject_foreign_tenant(request, current_user)
    # Admin can specify org via header
    if current_user.role == UserRole.ADMIN:
        header_org_id = request.headers.get('X-Organization-Id')
        if header_org_id:
            try:
                return uuid.UUID(header_org_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid organization ID format"
                )
    
    # Default to user's own organization
    return current_user.organization_id


def is_admin(current_user: User = Depends(require_auth)) -> bool:
    """Check if current user is Admin"""
    return current_user.role == UserRole.ADMIN


async def require_admin(
    current_user: User = Depends(require_auth),
) -> User:
    """
    Dependency that requires Admin role.
    
    Returns:
        User: The authenticated admin user
    
    Raises:
        HTTPException: If user is not an admin
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user
