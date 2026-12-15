"""Holiday Service - Manage holidays with Nager.Date sync"""
from typing import List, Optional
from datetime import date
import uuid
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.holiday import Holiday


class HolidayService:
    """Service for managing holidays"""
    
    NAGER_API_BASE = "https://date.nager.at/api/v3"
    
    @staticmethod
    async def sync_from_nager(
        db: AsyncSession,
        organization_id: uuid.UUID,
        country_code: str = "VN",
        year: Optional[int] = None,
    ) -> List[Holiday]:
        """
        Sync holidays from Nager.Date API
        
        Args:
            db: Database session
            organization_id: Organization ID
            country_code: ISO 2-letter country code (default: VN for Vietnam)
            year: Year to sync (default: current year)
        
        Returns:
            List of created/updated holidays
        """
        if year is None:
            year = date.today().year
        
        url = f"{HolidayService.NAGER_API_BASE}/PublicHolidays/{year}/{country_code}"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                holidays_data = response.json()
        except httpx.HTTPError as e:
            print(f"[HolidayService] Failed to fetch from Nager.Date: {e}")
            return []
        
        created_holidays = []
        
        for data in holidays_data:
            holiday_date = date.fromisoformat(data["date"])
            holiday_name = data["localName"] or data["name"]
            
            # Check if holiday already exists
            existing = await db.execute(
                select(Holiday).where(
                    and_(
                        Holiday.organization_id == organization_id,
                        Holiday.date == holiday_date,
                    )
                )
            )
            existing_holiday = existing.scalar_one_or_none()
            
            if existing_holiday:
                # Update if from nager_api
                if existing_holiday.source == "nager_api":
                    existing_holiday.name = holiday_name
                    existing_holiday.is_active = True
                # Skip if manual (user override)
            else:
                # Create new
                holiday = Holiday(
                    organization_id=organization_id,
                    date=holiday_date,
                    name=holiday_name,
                    source="nager_api",
                    is_active=True,
                )
                db.add(holiday)
                created_holidays.append(holiday)
        
        await db.commit()
        
        print(f"[HolidayService] Synced {len(created_holidays)} holidays from Nager.Date for {year}")
        return created_holidays
    
    @staticmethod
    async def get_holidays(
        db: AsyncSession,
        organization_id: uuid.UUID,
        year: Optional[int] = None,
    ) -> List[Holiday]:
        """Get all holidays for organization"""
        query = select(Holiday).where(
            Holiday.organization_id == organization_id,
            Holiday.is_active == True,
        )
        
        if year:
            # Filter by year using date range
            start = date(year, 1, 1)
            end = date(year, 12, 31)
            query = query.where(
                and_(Holiday.date >= start, Holiday.date <= end)
            )
        
        query = query.order_by(Holiday.date)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def create_holiday(
        db: AsyncSession,
        organization_id: uuid.UUID,
        holiday_date: date,
        name: str,
    ) -> Holiday:
        """Create a manual holiday"""
        # Check if exists
        existing = await db.execute(
            select(Holiday).where(
                and_(
                    Holiday.organization_id == organization_id,
                    Holiday.date == holiday_date,
                )
            )
        )
        existing_holiday = existing.scalar_one_or_none()
        
        if existing_holiday:
            # Update existing (manual override)
            existing_holiday.name = name
            existing_holiday.source = "manual"
            existing_holiday.is_active = True
            await db.commit()
            await db.refresh(existing_holiday)
            return existing_holiday
        
        # Create new
        holiday = Holiday(
            organization_id=organization_id,
            date=holiday_date,
            name=name,
            source="manual",
            is_active=True,
        )
        
        db.add(holiday)
        await db.commit()
        await db.refresh(holiday)
        
        return holiday
    
    @staticmethod
    async def update_holiday(
        db: AsyncSession,
        holiday_id: uuid.UUID,
        organization_id: uuid.UUID,
        name: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[Holiday]:
        """Update a holiday"""
        holiday = await db.get(Holiday, holiday_id)
        if not holiday or holiday.organization_id != organization_id:
            return None
        
        if name is not None:
            holiday.name = name
            holiday.source = "manual"  # Mark as manually modified
        
        if is_active is not None:
            holiday.is_active = is_active
        
        await db.commit()
        await db.refresh(holiday)
        
        return holiday
    
    @staticmethod
    async def delete_holiday(
        db: AsyncSession,
        holiday_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> bool:
        """Delete a holiday"""
        holiday = await db.get(Holiday, holiday_id)
        if not holiday or holiday.organization_id != organization_id:
            return False
        
        await db.delete(holiday)
        await db.commit()
        
        return True
    
    @staticmethod
    async def is_holiday_today(
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> bool:
        """Check if today is a holiday"""
        today = date.today()
        
        result = await db.execute(
            select(Holiday).where(
                and_(
                    Holiday.organization_id == organization_id,
                    Holiday.date == today,
                    Holiday.is_active == True,
                )
            )
        )
        
        return result.scalar_one_or_none() is not None


# Create singleton
holiday_service = HolidayService()
