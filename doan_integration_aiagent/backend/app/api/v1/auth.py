"""
Authentication API Endpoints
=============================================
Author: Agent
Create date: 24/01/2026
Description: JWT-based authentication with login, register, refresh, logout
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta
import uuid

from app.db.database import get_db
from app.models import User, Organization
from app.models.user import UserRole
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    verify_token,
)
from app.config import settings

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# =============================================
# Request/Response Schemas
# =============================================

class TokenResponse(BaseModel):
    """Token response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """Refresh token request"""
    refresh_token: str


class RegisterRequest(BaseModel):
    """User registration request"""
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    organization_name: Optional[str] = None


class UserResponse(BaseModel):
    """User response"""
    id: str
    email: str
    username: Optional[str] = None
    full_name: Optional[str]
    role: str
    organization_id: str
    organization_name: Optional[str] = None
    is_active: bool
    created_at: str
    phone: Optional[str] = None
    address: Optional[str] = None
    facebook_url: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class UpdateProfileRequest(BaseModel):
    """Update profile request"""
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    facebook_url: Optional[str] = None
    avatar_url: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    """Change password request"""
    current_password: str
    new_password: str


# =============================================
# Helper Functions
# =============================================

def create_tokens(user_id: str, email: str) -> dict:
    """Create access and refresh tokens"""
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_token_expires = timedelta(days=7)
    
    access_token = create_access_token(
        data={"sub": email, "user_id": user_id},
        expires_delta=access_token_expires
    )
    
    refresh_token = create_access_token(
        data={"sub": email, "user_id": user_id, "type": "refresh"},
        expires_delta=refresh_token_expires
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


# =============================================
# Endpoints
# =============================================

@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    User login - returns JWT tokens.

    Accepts either email or username in the 'username' field (OAuth2 form).
    Returns access_token and refresh_token for API authentication.
    """
    identifier = form_data.username.strip()

    # Try email first, then username (case-insensitive)
    result = await db.execute(
        select(User).where(User.email == identifier)
    )
    user = result.scalar_one_or_none()

    if not user:
        from sqlalchemy import func as sa_func
        result = await db.execute(
            select(User).where(sa_func.lower(User.username) == identifier.lower())
        )
        user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email/tên đăng nhập hoặc mật khẩu không chính xác",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email/tên đăng nhập hoặc mật khẩu không chính xác",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tài khoản đã bị vô hiệu hóa",
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()
    
    # Create tokens
    tokens = create_tokens(str(user.id), user.email)
    
    return TokenResponse(**tokens)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register new user
    
    First user registration:
    - Becomes SUPER_ADMIN (owner of the instance)
    - Automatically creates a default organization
    
    Subsequent registrations:
    - Disabled. Staff must be created by Super Admin via /staff endpoint.
    """
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email đã được đăng ký",
        )
    
    # Check if this is the first user (will become Admin/Owner)
    user_count_result = await db.execute(select(func.count(User.id)))
    user_count = user_count_result.scalar() or 0
    
    if user_count == 0:
        # First user = Admin (owner of the instance)
        # Create default organization
        org_name = data.organization_name or "Default Organization"
        
        # Generate slug from org name
        import re
        slug = org_name.lower().strip()
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'[\s_]+', '-', slug)
        slug = slug.strip('-') or 'default'
        
        organization = Organization(
            name=org_name,
            slug=slug,
            settings={},
        )
        db.add(organization)
        await db.flush()
        
        # Create Admin user
        user = User(
            organization_id=organization.id,
            email=data.email,
            password_hash=get_password_hash(data.password),
            full_name=data.full_name,
            role=UserRole.ADMIN,
            is_active=True,
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        return UserResponse(
            id=str(user.id),
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            role=user.role.value,
            organization_id=str(user.organization_id),
            is_active=user.is_active,
            created_at=user.created_at.isoformat(),
        )
    else:
        # Not first user - registration disabled
        # Staff must be created by Admin via /staff endpoint
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Đăng ký đã bị tắt. Liên hệ quản trị viên để tạo tài khoản.",
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh JWT token
    
    Use refresh_token to get a new access_token when current one expires.
    """
    # Verify refresh token
    payload = verify_token(data.refresh_token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token làm mới không hợp lệ hoặc đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if it's a refresh token
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Loại token không hợp lệ",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = payload.get("sub")
    
    # Get user
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không tìm thấy người dùng hoặc tài khoản không hoạt động",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create new tokens
    tokens = create_tokens(str(user.id), user.email)
    
    return TokenResponse(**tokens)


@router.post("/logout")
async def logout():
    """
    User logout
    
    Client should delete tokens. For enhanced security,
    implement token blacklisting with Redis in production.
    """
    return {"message": "Đăng xuất thành công"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user info
    
    Returns the authenticated user's profile information.
    """
    payload = verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = payload.get("sub")
    
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy người dùng",
        )
    
    organization = await db.get(Organization, user.organization_id)
    return UserResponse(
        id=str(user.id),
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role.value,
        organization_id=str(user.organization_id),
        organization_name=organization.name if organization else None,
        is_active=user.is_active,
        created_at=user.created_at.isoformat(),
        phone=user.phone,
        address=user.address,
        facebook_url=user.facebook_url,
        avatar_url=user.avatar_url,
    )


@router.put("/me", response_model=UserResponse)
async def update_profile(
    data: UpdateProfileRequest,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    """Update current user profile (full_name, phone, address, social links, avatar)."""
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    email = payload.get("sub")
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy người dùng")

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.phone is not None:
        user.phone = data.phone
    if data.address is not None:
        user.address = data.address
    if data.facebook_url is not None:
        user.facebook_url = data.facebook_url
    if data.avatar_url is not None:
        user.avatar_url = data.avatar_url

    await db.commit()
    await db.refresh(user)

    return UserResponse(
        id=str(user.id),
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role.value,
        organization_id=str(user.organization_id),
        is_active=user.is_active,
        created_at=user.created_at.isoformat(),
        phone=user.phone,
        address=user.address,
        facebook_url=user.facebook_url,
        avatar_url=user.avatar_url,
    )


@router.post("/change-password")
async def change_password(
    data: ChangePasswordRequest,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Change user password
    
    Requires current password for verification.
    """
    payload = verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = payload.get("sub")
    
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy người dùng",
        )
    
    # Verify current password
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu hiện tại không chính xác",
        )
    
    # Update password
    user.password_hash = get_password_hash(data.new_password)
    await db.commit()
    
    return {"message": "Đổi mật khẩu thành công"}
