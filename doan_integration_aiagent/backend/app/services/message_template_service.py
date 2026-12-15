"""Canned Response Service - Manage message templates"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from app.models import CannedResponse


class MessageTemplateService:
    """Manage message templates (canned responses)"""
    
    @staticmethod
    async def list_templates(
        db: AsyncSession,
        organization_id: uuid.UUID,
        category: str = None,
    ) -> List[CannedResponse]:
        """List all templates"""
        query = select(CannedResponse).where(
            CannedResponse.organization_id == organization_id,
            CannedResponse.is_active == True,
        )
        
        if category:
            query = query.where(CannedResponse.category == category)
        
        query = query.order_by(CannedResponse.title)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def create_template(
        db: AsyncSession,
        organization_id: uuid.UUID,
        title: str,
        content: str,
        category: str = None,
        shortcuts: List[str] = None,
    ) -> CannedResponse:
        """Create new template"""
        template = CannedResponse(
            organization_id=organization_id,
            title=title,
            content=content,
            category=category,
            shortcuts=shortcuts or [],
            is_active=True,
        )
        
        db.add(template)
        await db.flush()
        return template
    
    @staticmethod
    async def get_by_shortcut(
        db: AsyncSession,
        organization_id: uuid.UUID,
        shortcut: str,
    ) -> CannedResponse:
        """Get template by shortcut"""
        result = await db.execute(
            select(CannedResponse).where(
                CannedResponse.organization_id == organization_id,
                CannedResponse.shortcuts.contains([shortcut]),
                CannedResponse.is_active == True,
            )
        )
        return result.scalar_one_or_none()
