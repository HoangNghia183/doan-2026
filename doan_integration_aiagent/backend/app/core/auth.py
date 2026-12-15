from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.core.security import verify_token
from app.config import settings
from app.db.database import get_db
from app.models import User, UserRole
from app.models.user import TENANT_ADMIN_ROLES

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR if hasattr(settings, 'API_V1_STR') else '/api/v1'}/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception
        
    email: str = payload.get("sub")
    if email is None:
        raise credentials_exception
        
    # Get user from database
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
        
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    return user


async def require_auth(
    user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to require authentication without checking role
    """
    return user


async def require_admin(
    user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to require admin role
    """
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges"
        )
    return user


async def require_tenant_admin(user: User = Depends(require_auth)) -> User:
    if user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Cần quyền quản trị tenant")
    return user
