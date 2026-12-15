"""Canned Response Service - Quick reply templates for staff"""
from typing import List, Optional, Dict
import uuid
import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func

from app.models import CannedResponse


class CannedResponseService:
    """Service for managing canned responses"""
    
    async def create_canned_response(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        shortcut: str,
        title: str,
        content: str,
        tags: Optional[List[str]] = None,
    ) -> CannedResponse:
        """
        Create a new canned response
        
        Args:
            db: Database session
            organization_id: Organization ID
            shortcut: Shortcut trigger (e.g., "/hello")
            title: Response title
            content: Response content with optional variables
            tags: Optional list of tags
            
        Returns:
            Created CannedResponse
        """
        # Validate shortcut format
        if not shortcut.startswith('/'):
            shortcut = f"/{shortcut}"
        
        # Check if shortcut already exists
        existing = await self.get_by_shortcut(db, organization_id, shortcut)
        if existing:
            raise ValueError(f"Shortcut '{shortcut}' already exists")
        
        canned_response = CannedResponse(
            organization_id=organization_id,
            shortcut=shortcut,
            title=title,
            content=content,
            tags=tags or [],
            usage_count=0,
            is_active=True,
        )
        
        db.add(canned_response)
        await db.commit()
        await db.refresh(canned_response)
        
        return canned_response
    
    async def get_canned_responses(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[CannedResponse]:
        """
        List canned responses with optional filtering
        
        Args:
            db: Database session
            organization_id: Organization ID
            search: Search query (shortcut or title)
            tags: Filter by tags
            is_active: Filter by active status
            
        Returns:
            List of CannedResponse objects
        """
        query = select(CannedResponse).where(
            CannedResponse.organization_id == organization_id
        )
        
        # Filter by search
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    CannedResponse.shortcut.ilike(search_pattern),
                    CannedResponse.title.ilike(search_pattern),
                    CannedResponse.content.ilike(search_pattern),
                )
            )
        
        # Filter by tags
        if tags:
            query = query.where(CannedResponse.tags.overlap(tags))
        
        # Filter by active status
        if is_active is not None:
            query = query.where(CannedResponse.is_active == is_active)
        
        # Order by usage count descending, then alphabetically
        query = query.order_by(
            CannedResponse.usage_count.desc(),
            CannedResponse.shortcut,
        )
        
        query = query.offset(skip).limit(limit)

        result = await db.execute(query)
        return result.scalars().all()

    async def count_canned_responses(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_active: Optional[bool] = None,
    ) -> int:
        """Count canned responses with optional filtering."""
        query = select(func.count()).select_from(CannedResponse).where(
            CannedResponse.organization_id == organization_id
        )

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    CannedResponse.shortcut.ilike(search_pattern),
                    CannedResponse.title.ilike(search_pattern),
                    CannedResponse.content.ilike(search_pattern),
                )
            )

        if tags:
            query = query.where(CannedResponse.tags.overlap(tags))

        if is_active is not None:
            query = query.where(CannedResponse.is_active == is_active)

        result = await db.execute(query)
        return int(result.scalar() or 0)
    
    async def get_by_shortcut(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        shortcut: str,
    ) -> Optional[CannedResponse]:
        """Get canned response by shortcut"""
        # Ensure shortcut starts with /
        if not shortcut.startswith('/'):
            shortcut = f"/{shortcut}"
        
        query = select(CannedResponse).where(
            CannedResponse.organization_id == organization_id,
            CannedResponse.shortcut == shortcut,
        )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_canned_response(
        self,
        db: AsyncSession,
        response_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Optional[CannedResponse]:
        """Get a single canned response"""
        query = select(CannedResponse).where(
            CannedResponse.id == response_id,
            CannedResponse.organization_id == organization_id,
        )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def update_canned_response(
        self,
        db: AsyncSession,
        response_id: uuid.UUID,
        organization_id: uuid.UUID,
        shortcut: Optional[str] = None,
        title: Optional[str] = None,
        content: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[CannedResponse]:
        """Update a canned response"""
        response = await self.get_canned_response(db, response_id, organization_id)
        
        if not response:
            return None
        
        # Update shortcut if provided
        if shortcut is not None:
            if not shortcut.startswith('/'):
                shortcut = f"/{shortcut}"
            # Check if new shortcut conflicts
            if shortcut != response.shortcut:
                existing = await self.get_by_shortcut(db, organization_id, shortcut)
                if existing:
                    raise ValueError(f"Shortcut '{shortcut}' already exists")
            response.shortcut = shortcut
        
        # Update other fields
        if title is not None:
            response.title = title
        if content is not None:
            response.content = content
        if tags is not None:
            response.tags = tags
        if is_active is not None:
            response.is_active = is_active
        
        await db.commit()
        await db.refresh(response)
        
        return response
    
    async def delete_canned_response(
        self,
        db: AsyncSession,
        response_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> bool:
        """Delete a canned response"""
        response = await self.get_canned_response(db, response_id, organization_id)
        
        if not response:
            return False
        
        await db.delete(response)
        await db.commit()
        
        return True
    
    async def increment_usage(
        self,
        db: AsyncSession,
        response_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Optional[CannedResponse]:
        """Increment usage count for a canned response"""
        response = await self.get_canned_response(db, response_id, organization_id)
        
        if not response:
            return None
        
        response.usage_count += 1
        await db.commit()
        await db.refresh(response)
        
        return response
    
    def substitute_variables(
        self,
        content: str,
        variables: Dict[str, str],
    ) -> str:
        """
        Substitute variables in canned response content
        
        Variables are denoted by {{variable_name}} syntax
        
        Args:
            content: Canned response content
            variables: Dictionary of variable names to values
            
        Returns:
            Content with variables substituted
        """
        # Find all variables in format {{variable_name}}
        pattern = r'\{\{(\w+)\}\}'
        
        def replace_variable(match):
            var_name = match.group(1)
            return variables.get(var_name, match.group(0))
        
        return re.sub(pattern, replace_variable, content)
    
    async def get_with_substitution(
        self,
        db: AsyncSession,
        response_id: uuid.UUID,
        organization_id: uuid.UUID,
        variables: Optional[Dict[str, str]] = None,
        increment_usage: bool = True,
    ) -> Optional[str]:
        """
        Get canned response content with variable substitution
        
        Args:
            db: Database session
            response_id: Canned response ID
            organization_id: Organization ID
            variables: Variables to substitute
            increment_usage: Whether to increment usage count
            
        Returns:
            Processed content with variables substituted
        """
        response = await self.get_canned_response(db, response_id, organization_id)
        
        if not response:
            return None
        
        # Increment usage if requested
        if increment_usage:
            response.usage_count += 1
            await db.commit()
        
        # Substitute variables
        if variables:
            return self.substitute_variables(response.content, variables)
        
        return response.content


# Create singleton instance
canned_response_service = CannedResponseService()
