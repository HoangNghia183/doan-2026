"""Canned Response API Endpoints"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.db.database import get_db
from app.core.auth import get_current_user, require_auth
from app.core.org_context import get_current_org_id
from app.models import User
from app.schemas.canned_response import (
    CannedResponseCreate,
    CannedResponseUpdate,
    CannedResponseResponse,
    CannedResponseSubstitutionRequest,
    CannedResponseSubstitutionResponse,
)
from app.services.canned_response_service import canned_response_service


router = APIRouter(prefix="/canned-responses", tags=["Canned Responses"])


@router.post("", response_model=CannedResponseResponse, status_code=status.HTTP_201_CREATED)
async def create_canned_response(
    data: CannedResponseCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Create a new canned response"""
    try:
        response = await canned_response_service.create_canned_response(
            db=db,
            organization_id=org_id,
            shortcut=data.shortcut,
            title=data.title,
            content=data.content,
            tags=data.tags,
        )
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=List[CannedResponseResponse])
async def list_canned_responses(
    request: Request,
    response: Response,
    search: Optional[str] = Query(None, description="Search in shortcut, title, or content"),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(20, ge=1, le=100, description="Pagination limit"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """List all canned responses with optional filtering"""
    tag_list = tags.split(',') if tags else None
    
    total = await canned_response_service.count_canned_responses(
        db=db,
        organization_id=org_id,
        search=search,
        tags=tag_list,
        is_active=is_active,
    )

    responses = await canned_response_service.get_canned_responses(
        db=db,
        organization_id=org_id,
        search=search,
        tags=tag_list,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )

    response.headers["X-Total-Count"] = str(total)
    
    return responses


@router.get("/search", response_model=List[CannedResponseResponse])
async def search_by_shortcut(
    request: Request,
    q: str = Query(..., description="Shortcut to search for"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Search canned responses by shortcut prefix"""
    responses = await canned_response_service.get_canned_responses(
        db=db,
        organization_id=org_id,
        search=q,
        is_active=True,
    )
    
    return responses


@router.get("/{response_id}", response_model=CannedResponseResponse)
async def get_canned_response(
    response_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get a single canned response"""
    response = await canned_response_service.get_canned_response(
        db=db,
        response_id=response_id,
        organization_id=org_id,
    )
    
    if not response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Canned response not found",
        )
    
    return response


@router.put("/{response_id}", response_model=CannedResponseResponse)
async def update_canned_response(
    response_id: str,
    data: CannedResponseUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Update a canned response"""
    try:
        response = await canned_response_service.update_canned_response(
            db=db,
            response_id=response_id,
            organization_id=org_id,
            shortcut=data.shortcut,
            title=data.title,
            content=data.content,
            tags=data.tags,
            is_active=data.is_active,
        )
        
        if not response:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Canned response not found",
            )
        
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{response_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_canned_response(
    response_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Delete a canned response"""
    success = await canned_response_service.delete_canned_response(
        db=db,
        response_id=response_id,
        organization_id=org_id,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Canned response not found",
        )


@router.post("/{response_id}/use", response_model=CannedResponseSubstitutionResponse)
async def use_canned_response(
    response_id: str,
    data: CannedResponseSubstitutionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Use a canned response with variable substitution and increment usage count"""
    content = await canned_response_service.get_with_substitution(
        db=db,
        response_id=response_id,
        organization_id=org_id,
        variables=data.variables,
        increment_usage=True,
    )
    
    if content is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Canned response not found",
        )
    
    return CannedResponseSubstitutionResponse(content=content)
