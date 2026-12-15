"""API Usage Tracking Service"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from decimal import Decimal
from typing import Optional
import uuid

from app.models import ApiUsage, ApiKey, Conversation


class ApiUsageService:
    """Track API usage and costs"""
    
    @staticmethod
    async def log_usage(
        db: AsyncSession,
        organization_id: uuid.UUID,
        api_key_id: Optional[uuid.UUID],
        conversation_id: Optional[uuid.UUID],
        model: str,
        tokens_input: int,
        tokens_output: int,
    ) -> ApiUsage:
        """
        Log API usage
        
        Args:
            db: Database session
            organization_id: Organization ID
            api_key_id: API Key ID (optional)
            conversation_id: Conversation ID (optional)
            model: Model name
            tokens_input: Input tokens used
            tokens_output: Output tokens used
        
        Returns:
            Created ApiUsage record
        """
        # Cost tracking - can be enhanced with database-stored pricing later
        cost_usd = 0.0
        
        # Create usage record
        usage = ApiUsage(
            organization_id=organization_id,
            api_key_id=api_key_id,
            conversation_id=conversation_id,
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            cost_usd=Decimal(str(cost_usd)),
        )
        
        db.add(usage)
        await db.flush()
        return usage
    
    @staticmethod
    async def get_organization_usage(
        db: AsyncSession,
        organization_id: uuid.UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> dict:
        """
        Get organization usage statistics
        
        Returns:
            {
                "total_cost": Decimal,
                "total_tokens": int,
                "by_model": {...},
                "by_date": {...}
            }
        """
        query = select(ApiUsage).where(ApiUsage.organization_id == organization_id)
        
        if start_date:
            query = query.where(ApiUsage.created_at >= start_date)
        if end_date:
            query = query.where(ApiUsage.created_at <= end_date)
        
        result = await db.execute(query)
        usages = result.scalars().all()
        
        # Calculate statistics
        total_cost = sum(usage.cost_usd for usage in usages)
        total_tokens = sum(usage.tokens_input + usage.tokens_output for usage in usages)
        
        by_model = {}
        for usage in usages:
            if usage.model not in by_model:
                by_model[usage.model] = {
                    "count": 0,
                    "cost": Decimal(0),
                    "tokens": 0
                }
            by_model[usage.model]["count"] += 1
            by_model[usage.model]["cost"] += usage.cost_usd
            by_model[usage.model]["tokens"] += usage.tokens_input + usage.tokens_output
        
        return {
            "total_cost": total_cost,
            "total_tokens": total_tokens,
            "total_requests": len(usages),
            "by_model": by_model,
        }
