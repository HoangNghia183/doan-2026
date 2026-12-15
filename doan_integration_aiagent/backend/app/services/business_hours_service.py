"""Business Hours Service - Manage business hours and auto-reply messages"""
from typing import List, Optional
from datetime import datetime, time
import uuid
from zoneinfo import ZoneInfo
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.business_hours import BusinessHours, AutoReply, AutoReplyType


class BusinessHoursService:
    """Service for managing business hours and auto-replies"""
    
    async def create_business_hours(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        day_of_week: int,
        start_time: time,
        end_time: time,
    ) -> BusinessHours:
        """
        Create business hours for a day
        
        Args:
            db: Database session
            organization_id: Organization ID
            day_of_week: Day of week (0=Sunday, 1=Monday, ..., 6=Saturday)
            start_time: Start time
            end_time: End time
        """
        if not 0 <= day_of_week <= 6:
            raise ValueError("day_of_week must be between 0-6")
        
        if start_time >= end_time:
            raise ValueError("start_time must be before end_time")
        
        business_hours = BusinessHours(
            organization_id=organization_id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            is_active=True,
        )
        
        db.add(business_hours)
        await db.commit()
        await db.refresh(business_hours)
        
        return business_hours
    
    async def get_business_hours(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        is_active: Optional[bool] = None,
    ) -> List[BusinessHours]:
        """Get all business hours for an organization"""
        query = select(BusinessHours).where(
            BusinessHours.organization_id == organization_id
        )
        
        if is_active is not None:
            query = query.where(BusinessHours.is_active == is_active)
        
        query = query.order_by(BusinessHours.day_of_week, BusinessHours.start_time)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    async def update_business_hours(
        self,
        db: AsyncSession,
        hours_id: uuid.UUID,
        organization_id: uuid.UUID,
        start_time: Optional[time] = None,
        end_time: Optional[time] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[BusinessHours]:
        """Update business hours"""
        query = select(BusinessHours).where(
            BusinessHours.id == hours_id,
            BusinessHours.organization_id == organization_id,
        )
        
        result = await db.execute(query)
        hours = result.scalar_one_or_none()
        
        if not hours:
            return None
        
        if start_time is not None:
            hours.start_time = start_time
        if end_time is not None:
            hours.end_time = end_time
        if is_active is not None:
            hours.is_active = is_active
        
        # Validate times
        if hours.start_time >= hours.end_time:
            raise ValueError("start_time must be before end_time")
        
        await db.commit()
        await db.refresh(hours)
        
        return hours
    
    async def delete_business_hours(
        self,
        db: AsyncSession,
        hours_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> bool:
        """Delete business hours"""
        query = select(BusinessHours).where(
            BusinessHours.id == hours_id,
            BusinessHours.organization_id == organization_id,
        )
        
        result = await db.execute(query)
        hours = result.scalar_one_or_none()
        
        if not hours:
            return False
        
        await db.delete(hours)
        await db.commit()
        
        return True
    
    async def is_business_hours_now(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        timezone: str = "UTC",
    ) -> bool:
        """
        Check if current time is within business hours
        
        Args:
            db: Database session
            organization_id: Organization ID
            timezone: Timezone string (e.g., "Asia/Ho_Chi_Minh")
            
        Returns:
            True if within business hours, False otherwise
        """
        try:
            tz = ZoneInfo(timezone)
        except Exception:
            tz = ZoneInfo("UTC")
        
        now = datetime.now(tz)
        current_day = (now.weekday() + 1) % 7  # Convert Monday=0 to Sunday=0
        current_time = now.time()
        
        # Get business hours for current day
        query = select(BusinessHours).where(
            and_(
                BusinessHours.organization_id == organization_id,
                BusinessHours.day_of_week == current_day,
                BusinessHours.is_active == True,
            )
        )
        
        result = await db.execute(query)
        hours_list = result.scalars().all()
        
        # Check if current time falls within any business hours range
        for hours in hours_list:
            if hours.start_time <= current_time <= hours.end_time:
                return True
        
        return False
    
    # Auto-Reply Methods
    
    async def set_auto_reply(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        reply_type: AutoReplyType,
        message: str,
        is_active: bool = True,
    ) -> AutoReply:
        """
        Create or update an auto-reply message
        
        Args:
            db: Database session
            organization_id: Organization ID
            reply_type: Type of auto-reply
            message: Auto-reply message
            is_active: Whether auto-reply is active
        """
        # Check if auto-reply already exists
        query = select(AutoReply).where(
            AutoReply.organization_id == organization_id,
            AutoReply.type == reply_type,
        )
        
        result = await db.execute(query)
        auto_reply = result.scalar_one_or_none()
        
        if auto_reply:
            # Update existing
            auto_reply.message = message
            auto_reply.is_active = is_active
        else:
            # Create new
            auto_reply = AutoReply(
                organization_id=organization_id,
                type=reply_type,
                message=message,
                is_active=is_active,
            )
            db.add(auto_reply)
        
        await db.commit()
        await db.refresh(auto_reply)
        
        return auto_reply
    
    async def get_auto_replies(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> List[AutoReply]:
        """Get all auto-reply messages for an organization"""
        query = select(AutoReply).where(
            AutoReply.organization_id == organization_id
        )
        
        result = await db.execute(query)
        return result.scalars().all()
    
    async def get_auto_reply(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        reply_type: AutoReplyType,
    ) -> Optional[AutoReply]:
        """Get a specific auto-reply message"""
        query = select(AutoReply).where(
            AutoReply.organization_id == organization_id,
            AutoReply.type == reply_type,
        )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_appropriate_auto_reply(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        timezone: str = "UTC",
    ) -> Optional[str]:
        """
        Get the appropriate auto-reply message based on current status
        
        Returns:
            Auto-reply message if outside business hours, None otherwise
        """
        is_open = await self.is_business_hours_now(db, organization_id, timezone)
        
        if not is_open:
            # Get outside hours auto-reply
            auto_reply = await self.get_auto_reply(
                db,
                organization_id,
                AutoReplyType.OUTSIDE_HOURS,
            )
            
            if auto_reply and auto_reply.is_active:
                return auto_reply.message
        
        return None


# Create singleton instance
business_hours_service = BusinessHoursService()
