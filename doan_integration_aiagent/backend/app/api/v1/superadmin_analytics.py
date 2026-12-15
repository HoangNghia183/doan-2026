"""Multi-Org Analytics - So sánh KPI giữa các tổ chức

Endpoints:
  GET /superadmin/analytics/orgs — so sánh KPI: đơn hàng, doanh thu, sản phẩm, nhân viên, hội thoại

Chỉ admin (role=ADMIN) mới truy cập được.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_admin
from app.config import settings
from app.db.database import get_db
from app.models import Organization, User
from app.models.conversation import Conversation
from app.models.customer import Order
from app.models.product import Product
from app.models.user import User as UserModel
from app.services.order_revenue import sum_order_revenue

router = APIRouter(prefix="/superadmin/analytics", tags=["Super Admin Analytics"])

logger = logging.getLogger(__name__)



def _date_range(period: str, now: datetime | None = None):
    zone = ZoneInfo(settings.TIMEZONE)
    now = (now or datetime.now(zone)).astimezone(zone)
    days = {"7d": 7, "30d": 30, "90d": 90}.get(period, 30)
    start = datetime.combine(now.date() - timedelta(days=days - 1), datetime.min.time(), tzinfo=zone)
    return start, now


@router.get("/orgs", summary="Compare KPIs across all organizations")
async def org_comparison(
    period: str = Query("30d", description="Period: '7d', '30d', '90d'"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Compare KPI metrics across all organizations.
    Admin only.
    """

    start_dt, end_dt = _date_range(period)

    # Fetch all orgs
    orgs_result = await db.execute(select(Organization).order_by(Organization.created_at.asc()))
    orgs = orgs_result.scalars().all()

    comparison: List[Dict[str, Any]] = []

    for org in orgs:
        org_id = org.id

        # Orders & revenue
        orders_result = await db.execute(
            select(Order).where(
                Order.organization_id == org_id,
                Order.order_date >= start_dt,
                Order.order_date < end_dt,
            )
        )
        orders = orders_result.scalars().all()
        total_revenue = float(sum_order_revenue(orders))
        last_order_sync_at = await db.scalar(
            select(func.max(Order.synced_at)).where(Order.organization_id == org_id)
        )

        # Products
        products_result = await db.execute(
            select(
                func.count(Product.id),
                func.count(Product.id).filter(Product.is_active.is_(True)),
            ).where(
                Product.organization_id == org_id,
                Product.source_removed_at.is_(None),
                Product.deleted_at.is_(None),
            )
        )
        total_products, active_products = products_result.one()

        # Staff
        staff_result = await db.execute(
            select(func.count(UserModel.id)).where(
                UserModel.organization_id == org_id,
                UserModel.role == "staff",
            )
        )
        total_staff = staff_result.scalar() or 0

        # Conversations
        conv_result = await db.execute(
            select(func.count(Conversation.id)).where(
                Conversation.organization_id == org_id,
                Conversation.created_at >= start_dt,
                Conversation.created_at < end_dt,
            )
        )
        total_conversations = conv_result.scalar() or 0

        comparison.append({
            "org_id": str(org_id),
            "org_name": org.name,
            "period": period,
            "total_orders": len(orders),
            "total_revenue": round(total_revenue, 0),
            "order_sync_configured": bool((org.order_sync_config or {}).get("api_url")),
            "last_order_sync_at": last_order_sync_at.isoformat() if last_order_sync_at else None,
            "total_products": total_products,
            "active_products": active_products,
            "total_staff": total_staff,
            "total_conversations": total_conversations,
        })

    # Sort by revenue desc
    comparison.sort(key=lambda x: x["total_revenue"], reverse=True)

    return {
        "period": period,
        "period_start": start_dt.date().isoformat(),
        "period_end": end_dt.date().isoformat(),
        "organizations": comparison,
        "total_orgs": len(comparison),
    }
