"""Admin Tool Layer - Functions callable by the admin ops/legal assistant agent

Each tool accepts a db session + organization_id and returns structured data
(plain dicts) that the LLM can reason over.

Tool registry (for agent dispatch):
  - get_sales_summary      : tổng hợp doanh thu theo khoảng thời gian
  - calculate_profit       : ước tính lợi nhuận gộp từ đơn hàng
  - get_staff_summary      : tổng hợp số lượng nhân viên & ca làm
  - calculate_staff_payroll: ước tính quỹ lương cho tuần/tháng
  - get_product_summary    : tổng hợp tổng số sản phẩm, active/inactive
  - search_products_by_description : tìm sản phẩm tương đồng theo mô tả (trả về danh sách kèm ảnh)
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, select, cast
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import String

from app.models.customer import Order
from app.models.organization import Organization
from app.models.conversation import Conversation
from app.models.product import Product
from app.models.product_category import ProductCategory
from app.models.staff_schedule import StaffSchedule
from app.models.system_log import LogType, SystemLog
from app.models.tax_event import TaxEvent
from app.models.user import User, UserRole
from app.models.work_shift import WorkShift
from app.services.embedding import get_embedding_service
from app.services.order_revenue import is_revenue_order, parse_order_amount, sum_order_revenue
from app.services.product_lookup_service import search_products_scored
from app.services.rag_engine import RAGEngine
from app.services.tax_calendar_dates import tax_calendar_today

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Private helpers
# ─────────────────────────────────────────────────────────────────────────────

def _date_range(period: str) -> tuple[datetime, datetime]:
    """Return (start_dt, end_dt) for a named period."""
    today = date.today()
    if period == "today":
        start = datetime.combine(today, datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
    elif period == "this_week":
        monday = today - timedelta(days=today.weekday())
        start = datetime.combine(monday, datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
    elif period == "last_week":
        monday = today - timedelta(days=today.weekday() + 7)
        sunday = monday + timedelta(days=6)
        start = datetime.combine(monday, datetime.min.time())
        end = datetime.combine(sunday, datetime.max.time())
    elif period == "this_month":
        start = datetime.combine(today.replace(day=1), datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
    elif period == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        start = datetime.combine(first_prev, datetime.min.time())
        end = datetime.combine(last_prev, datetime.max.time())
    else:
        # Default: this_month
        start = datetime.combine(today.replace(day=1), datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
    return start, end


# ─────────────────────────────────────────────────────────────────────────────
# Tools
# ─────────────────────────────────────────────────────────────────────────────

async def get_sales_summary(
    db: AsyncSession,
    organization_id: UUID,
    period: str = "this_month",
) -> Dict[str, Any]:
    """
    Tổng hợp doanh thu đơn hàng theo khoảng thời gian.

    Args:
        period: "today" | "this_week" | "last_week" | "this_month" | "last_month"

    Returns:
        {
            "period": str,
            "total_orders": int,
            "completed_orders": int,
            "cancelled_orders": int,
            "total_revenue": float,       # đơn đã xác nhận và đã thanh toán
            "confirmed_revenue": float,   # cùng quy tắc với total_revenue
            "avg_order_value": float,
            "currency_note": str,
        }
    """
    start_dt, end_dt = _date_range(period)

    result = await db.execute(
        select(Order).where(
            Order.organization_id == organization_id,
            Order.order_date >= start_dt,
            Order.order_date <= end_dt,
        )
    )
    orders: List[Order] = list(result.scalars().all())

    total_orders = len(orders)
    completed = [o for o in orders if (o.status or "").lower() in ("completed", "delivered", "confirmed")]
    cancelled = [o for o in orders if (o.status or "").lower() in ("cancelled", "canceled", "refunded")]

    total_revenue = sum_order_revenue(orders)
    revenue_order_count = sum(is_revenue_order(order) for order in orders)
    avg_order_value = float(total_revenue) / revenue_order_count if revenue_order_count else 0.0

    return {
        "period": period,
        "period_start": start_dt.date().isoformat(),
        "period_end": end_dt.date().isoformat(),
        "total_orders": total_orders,
        "completed_orders": len(completed),
        "cancelled_orders": len(cancelled),
        "total_revenue": float(total_revenue),
        "confirmed_revenue": float(total_revenue),
        "avg_order_value": round(avg_order_value, 2),
        "currency_note": "Đơn vị tiền tệ phụ thuộc vào cấu hình nguồn đơn hàng.",
    }


async def calculate_profit(
    db: AsyncSession,
    organization_id: UUID,
    period: str = "this_month",
    cost_ratio: float = 0.6,
) -> Dict[str, Any]:
    """
    Ước tính lợi nhuận gộp từ doanh thu đơn hàng đã xác nhận.

    Args:
        period    : khoảng thời gian (same as get_sales_summary)
        cost_ratio: tỉ lệ giá vốn / doanh thu (default 0.6 = 60%).
                   Đây là ước tính — admin nên cung cấp tỷ lệ thực.

    Returns:
        {
            "period": str,
            "confirmed_revenue": float,
            "estimated_cogs": float,
            "gross_profit": float,
            "gross_margin_pct": float,
            "cost_ratio_used": float,
            "disclaimer": str,
        }
    """
    sales = await get_sales_summary(db, organization_id, period)
    confirmed_revenue = Decimal(str(sales["confirmed_revenue"]))
    organization = await db.get(Organization, organization_id)
    demo_estimate = bool(organization and organization.slug in {"mach-mobile-demo", "nep-studio-demo"})
    if demo_estimate:
        start, end = _date_range(period)
        orders = (await db.scalars(select(Order).where(
            Order.organization_id == organization_id,
            Order.order_date >= start, Order.order_date <= end,
        ))).all()
        revenue_orders = [order for order in orders if is_revenue_order(order)]
        lines = [item for order in revenue_orders for item in (order.items or []) if isinstance(item, dict)]
        prices = [
            (parse_order_amount(item.get("unit_price", item.get("price"))),
             parse_order_amount(item.get("quantity")))
            for item in lines
        ]
        if any(not order.items for order in revenue_orders) or any(price <= 0 or quantity <= 0 for price, quantity in prices):
            return {"period": period, "confirmed_revenue": float(confirmed_revenue),
                    "estimated_cogs": None, "gross_profit": None,
                    "disclaimer": "Chưa đủ đơn giá và số lượng đã lưu để tính giá nhập ước tính theo giả định demo."}
        cost_ratio = 0.75
        estimated_cogs = sum((price * quantity for price, quantity in prices), Decimal(0)) * Decimal("0.75")
    else:
        estimated_cogs = confirmed_revenue * Decimal(str(cost_ratio))
    gross_profit = confirmed_revenue - estimated_cogs
    margin_pct = float(gross_profit / confirmed_revenue * 100) if confirmed_revenue else 0.0

    return {
        "period": period,
        "period_start": sales["period_start"],
        "period_end": sales["period_end"],
        "confirmed_revenue": float(confirmed_revenue),
        "estimated_cogs": float(estimated_cogs),
        "gross_profit": float(gross_profit),
        "gross_margin_pct": round(margin_pct, 2),
        "cost_ratio_used": cost_ratio,
        "disclaimer": "Giá nhập ước tính theo giả định demo, bằng 75% đơn giá lưu trên từng dòng đơn." if demo_estimate else (
            "Lợi nhuận gộp được ước tính dựa trên tỷ lệ giá vốn do admin cung cấp. "
            "Kết quả này chỉ mang tính tham khảo, không thay thế báo cáo tài chính chính thức."
        ),
    }


async def get_staff_summary(
    db: AsyncSession,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    Tổng hợp số lượng nhân viên, ca làm và trạng thái lịch.

    Returns:
        {
            "total_staff": int,
            "active_shifts": int,
            "registered_this_week": int,
        }
    """
    staff_result = await db.execute(
        select(func.count(User.id)).where(
            User.organization_id == organization_id,
            User.role == "staff",
        )
    )
    total_staff = staff_result.scalar() or 0

    shift_result = await db.execute(
        select(func.count(WorkShift.id)).where(
            WorkShift.organization_id == organization_id,
            WorkShift.is_active == True,
        )
    )
    active_shifts = shift_result.scalar() or 0

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)

    reg_result = await db.execute(
        select(func.count(StaffSchedule.id))
        .join(User, StaffSchedule.user_id == User.id)
        .where(
            User.organization_id == organization_id,
            StaffSchedule.week_start_date == monday,
            StaffSchedule.status.in_(["pending", "approved"]),
        )
    )
    registered_this_week = reg_result.scalar() or 0

    return {
        "total_staff": total_staff,
        "active_shifts": active_shifts,
        "registered_this_week": registered_this_week,
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
    }


async def calculate_staff_payroll(
    db: AsyncSession,
    organization_id: UUID,
    hourly_rate: float = 50000.0,
    period: str = "this_week",
) -> Dict[str, Any]:
    """
    Ước tính tổng quỹ lương nhân viên dựa trên số ca đã đăng ký.

    Args:
        hourly_rate: đơn giá theo giờ (VNĐ). Default 50,000 VNĐ/giờ.
        period     : "this_week" hoặc "last_week"

    Returns:
        {
            "period": str,
            "total_shifts_registered": int,
            "total_hours_estimated": float,
            "estimated_payroll": float,
            "hourly_rate_used": float,
            "disclaimer": str,
        }
    """
    today = date.today()
    if period == "last_week":
        monday = today - timedelta(days=today.weekday() + 7)
    else:
        monday = today - timedelta(days=today.weekday())

    reg_result = await db.execute(
        select(StaffSchedule)
        .join(User, StaffSchedule.user_id == User.id)
        .where(
            User.organization_id == organization_id,
            StaffSchedule.week_start_date == monday,
            StaffSchedule.status.in_(["approved", "pending"]),
        )
    )
    registrations = list(reg_result.scalars().all())

    total_hours = 0.0
    for reg in registrations:
        if reg.start_time and reg.end_time:
            start_minutes = reg.start_time.hour * 60 + reg.start_time.minute
            end_minutes = reg.end_time.hour * 60 + reg.end_time.minute
            hours = max(0, (end_minutes - start_minutes) / 60)
            total_hours += hours
        else:
            total_hours += 8.0  # Assume 8h if not set

    estimated_payroll = total_hours * hourly_rate

    return {
        "period": period,
        "week_start": monday.isoformat(),
        "total_shifts_registered": len(registrations),
        "total_hours_estimated": round(total_hours, 1),
        "estimated_payroll": round(estimated_payroll, 0),
        "hourly_rate_used": hourly_rate,
        "disclaimer": (
            "Quỹ lương ước tính dựa trên số ca đã đăng ký và đơn giá theo giờ. "
            "Kết quả này chỉ mang tính tham khảo, không thay thế bảng lương chính thức."
        ),
    }


async def get_product_summary(
    db: AsyncSession,
    organization_id: UUID,
    product_group: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Tổng hợp danh mục sản phẩm: tổng số, active, inactive.
    Có thể lọc theo nhóm sản phẩm (danh mục) khi người dùng hỏi cụ thể, ví dụ "nhóm Máy tính".
    Nếu không có sản phẩm nào gán đúng trường category thì dùng tìm kiếm semantic (giống Tìm AI trên trang Sản phẩm) để thống kê theo mô tả.

    Args:
        product_group: Tên nhóm/danh mục sản phẩm cần thống kê (ví dụ "Máy tính", "điện thoại"). Nếu không truyền thì thống kê toàn bộ.

    Returns:
        {"total": int, "active": int, "inactive": int, "last_synced": str|None, "product_group": str|None, "source": "category"|"semantic_search"|None}
    """
    base = Product.organization_id == organization_id
    category_filter = None
    if product_group and product_group.strip():
        # Use ProductCategory table for filtering
        category_value = product_group.strip()
        subq = (
            select(Product.id)
            .join(ProductCategory, ProductCategory.id == Product.category_id)
            .where(
                Product.organization_id == organization_id,
                ProductCategory.name.ilike(f"%{category_value}%"),
            )
        )
        category_filter = Product.id.in_(subq)

    if category_filter is not None:
        base = base & category_filter

    total_result = await db.execute(select(func.count(Product.id)).where(base))
    total = total_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Product.id)).where(base, Product.is_active == True)
    )
    active = active_result.scalar() or 0

    latest_result = await db.execute(
        select(Product.synced_at).where(base).order_by(Product.synced_at.desc()).limit(1)
    )
    last_synced_row = latest_result.scalar_one_or_none()
    last_synced = last_synced_row.isoformat() if last_synced_row else None

    # Fallback: nếu lọc theo nhóm mà đếm theo category = 0, dùng tìm kiếm semantic (cùng cách trang Sản phẩm "Tìm AI")
    source: Optional[str] = "category" if (product_group and product_group.strip()) else None
    if product_group and product_group.strip() and total == 0:
        try:
            embedding_service = await get_embedding_service(db, organization_id)
            results = await RAGEngine.search_products(
                db=db,
                organization_id=organization_id,
                query=product_group.strip(),
                top_k=500,
                similarity_threshold=0.4,
                embedding_service=embedding_service,
            )
            product_ids = [r.id for r in results]
            total = len(product_ids)
            if product_ids:
                active_result = await db.execute(
                    select(func.count(Product.id)).where(
                        Product.id.in_(product_ids),
                        Product.is_active == True,
                    )
                )
                active = active_result.scalar() or 0
                # last_synced: lấy từ sản phẩm có synced_at mới nhất trong nhóm
                latest_result = await db.execute(
                    select(Product.synced_at)
                    .where(Product.id.in_(product_ids))
                    .order_by(Product.synced_at.desc())
                    .limit(1)
                )
                last_synced_row = latest_result.scalar_one_or_none()
                last_synced = last_synced_row.isoformat() if last_synced_row else None
            source = "semantic_search"
        except Exception as e:
            logger.warning("get_product_summary semantic fallback failed: %s", e)

    out: Dict[str, Any] = {
        "total": total,
        "active": active,
        "inactive": total - active,
        "last_synced": last_synced,
    }
    if product_group and product_group.strip():
        out["product_group"] = product_group.strip()
    if source:
        out["source"] = source
    return out


async def search_products_by_description(
    db: AsyncSession,
    organization_id: UUID,
    query: str = "",
    top_k: int = 8,
) -> Dict[str, Any]:
    """
    Tìm các sản phẩm tương đồng với mô tả (semantic search). Dùng khi admin mô tả sản phẩm
    và cần liệt kê danh sách sản phẩm phù hợp kèm ảnh.

    Args:
        query: Mô tả sản phẩm (ví dụ "laptop gaming", "áo thun nam giá rẻ").
        top_k: Số lượng tối đa sản phẩm trả về (mặc định 8).

    Returns:
        {"query": str, "products": [{"id", "name", "description", "images", "similarity"}], "total": int}
    """
    if not query or not query.strip():
        return {"query": "", "products": [], "total": 0, "error": "Thiếu mô tả tìm kiếm."}

    try:
        lookup = await search_products_scored(
            db=db,
            organization_id=organization_id,
            query=query.strip(),
            top_k=min(top_k, 20),
            similarity_threshold=0.5,
        )
    except ValueError as e:
        logger.warning("search_products_by_description: %s", e)
        return {
            "query": query.strip(),
            "products": [],
            "total": 0,
            "error": str(e),
        }
    products = []
    for p in lookup.get("products", []):
        desc = p.get("description") or ""
        products.append(
            {
                "id": p.get("id"),
                "name": p.get("name", ""),
                "description": (desc[:300] + "…") if len(desc) > 300 else desc,
                "images": p.get("images", []),
                "similarity": p.get("score", 0.0),
            }
        )
    return {"query": query.strip(), "products": products, "total": len(products), "source": lookup.get("source")}


async def get_org_comparison(
    db: AsyncSession,
    organization_id: UUID,
    period: str = "30d",
) -> Dict[str, Any]:
    """
    So sánh KPI giữa các tổ chức (chỉ dành cho super admin).

    Args:
        period: "7d" | "30d" | "90d"
    """
    import httpx
    # We call the internal superadmin analytics endpoint logic directly
    # to avoid HTTP overhead — inline the logic here
    from datetime import date, timedelta
    from decimal import Decimal
    from sqlalchemy import func, select
    from app.models import Organization
    from app.models.conversation import Conversation
    from app.models.customer import Order
    from app.models.product import Product
    from app.models.user import User as UserModel

    today = date.today()
    days_map = {"7d": 7, "30d": 30, "90d": 90}
    days = days_map.get(period, 30)
    start = datetime.combine(today - timedelta(days=days), datetime.min.time())
    end = datetime.combine(today, datetime.max.time())

    orgs_result = await db.execute(select(Organization).order_by(Organization.created_at.asc()))
    orgs = list(orgs_result.scalars().all())

    rows: List[Dict[str, Any]] = []
    for org in orgs:
        oid = org.id
        orders_q = await db.execute(
            select(Order).where(
                Order.organization_id == oid,
                Order.order_date >= start,
                Order.order_date <= end,
            )
        )
        orders = orders_q.scalars().all()
        revenue = float(sum_order_revenue(orders))

        prods = (await db.execute(
            select(func.count(Product.id)).where(Product.organization_id == oid)
        )).scalar() or 0

        staff = (await db.execute(
            select(func.count(UserModel.id)).where(
                UserModel.organization_id == oid, UserModel.role == "staff"
            )
        )).scalar() or 0

        convs = (await db.execute(
            select(func.count(Conversation.id)).where(
                Conversation.organization_id == oid,
                Conversation.created_at >= start,
                Conversation.created_at <= end,
            )
        )).scalar() or 0

        rows.append({
            "org_name": org.name,
            "total_orders": len(orders),
            "total_revenue": round(revenue, 0),
            "total_products": prods,
            "total_staff": staff,
            "total_conversations": convs,
        })

    rows.sort(key=lambda x: x["total_revenue"], reverse=True)
    return {
        "period": period,
        "organizations": rows,
        "total_orgs": len(rows),
    }


async def get_anomaly_alerts(
    db: AsyncSession,
    organization_id: UUID,
    limit: int = 10,
) -> Dict[str, Any]:
    """
    Lấy danh sách cảnh báo bất thường gần nhất của tổ chức.

    Args:
        limit: Số lượng cảnh báo tối đa trả về (mặc định 10)

    Returns:
        {"alerts": [...], "total": int}
    """
    from app.services.anomaly_service import get_recent_alerts
    alerts = await get_recent_alerts(organization_id=organization_id, db=db, limit=limit)
    return {"alerts": alerts, "total": len(alerts)}


async def create_staff_member(
    db: AsyncSession,
    organization_id: UUID,
    email: str,
    full_name: str,
    password: Optional[str] = None,
    phone: Optional[str] = None,
    address: Optional[str] = None,
    facebook_url: Optional[str] = None,
    avatar_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Tạo một hoặc nhiều nhân viên mới cho tổ chức.

    Args:
        email     : Email nhân viên (bắt buộc, phải là duy nhất)
        full_name : Họ và tên (bắt buộc)
        password  : Mật khẩu tạm thời. Nếu không cung cấp, sẽ tự sinh ngẫu nhiên.
        phone     : Số điện thoại (tuỳ chọn)
        address   : Địa chỉ (tuỳ chọn)
        facebook_url: Đường dẫn Facebook (tuỳ chọn)
        avatar_url: URL ảnh đại diện (tuỳ chọn)

    Returns:
        {"success": bool, "staff_id": str, "email": str, "full_name": str,
         "generated_password": str|None, "message": str}
    """
    import secrets
    import string
    from app.core.security import get_password_hash

    # Check email uniqueness
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing:
        return {
            "success": False,
            "email": email,
            "message": f"Email '{email}' đã tồn tại trong hệ thống.",
        }

    generated_password: Optional[str] = None
    if not password:
        alphabet = string.ascii_letters + string.digits
        generated_password = "".join(secrets.choice(alphabet) for _ in range(12))
        password = generated_password

    staff = User(
        organization_id=organization_id,
        email=email,
        password_hash=get_password_hash(password),
        full_name=full_name,
        role=UserRole.STAFF,
        is_active=True,
        phone=phone,
        address=address,
        facebook_url=facebook_url,
        avatar_url=avatar_url,
    )
    db.add(staff)
    await db.commit()
    await db.refresh(staff)

    result: Dict[str, Any] = {
        "success": True,
        "staff_id": str(staff.id),
        "email": staff.email,
        "full_name": staff.full_name,
        "message": f"Đã tạo nhân viên '{full_name}' ({email}) thành công.",
    }
    if generated_password:
        result["generated_password"] = generated_password
        result["message"] += f" Mật khẩu tạm: {generated_password}"
    return result


async def get_upcoming_tax_deadlines(
    db: AsyncSession,
    organization_id: UUID,
    days_ahead: int = 30,
) -> Dict[str, Any]:
    """
    Lấy danh sách deadline thuế sắp đến trong N ngày tới.

    Args:
        days_ahead: Số ngày tới cần kiểm tra (mặc định 30)

    Returns:
        {"events": [...], "total": int, "overdue": int}
    """
    days_ahead = max(0, min(days_ahead, 366))
    today = tax_calendar_today()
    cutoff = today + timedelta(days=days_ahead)

    result = await db.execute(
        select(TaxEvent).where(
            TaxEvent.organization_id == organization_id,
            TaxEvent.due_date >= today,
            TaxEvent.due_date <= cutoff,
            TaxEvent.is_completed.is_(False),
        ).order_by(TaxEvent.due_date.asc(), TaxEvent.title.asc(), TaxEvent.id.asc())
    )
    events = result.scalars().all()

    return {
        "events": [
            {
                "id": str(e.id),
                "title": e.title,
                "due_date": e.due_date.isoformat(),
                "days_until": (e.due_date - today).days,
                "is_overdue": False,
                "category": e.category,
                "description": e.description,
            }
            for e in events
        ],
        "total": len(events),
        "overdue": 0,
        "checked_period_days": days_ahead,
        "period_start": today.isoformat(),
        "period_end": cutoff.isoformat(),
    }


async def get_csat_summary(
    db: AsyncSession,
    organization_id: UUID,
    period: str = "this_month",
) -> Dict[str, Any]:
    """Tổng hợp điểm CSAT theo khoảng thời gian.

    Args:
        period: 'this_week' | 'this_month' | 'last_month'
    """
    today = date.today()
    if period == "this_week":
        start = today - timedelta(days=today.weekday())
        end = today
    elif period == "last_month":
        first_of_this_month = today.replace(day=1)
        last_month_end = first_of_this_month - timedelta(days=1)
        start = last_month_end.replace(day=1)
        end = last_month_end
    else:  # this_month
        start = today.replace(day=1)
        end = today

    from datetime import timezone as _tz
    from sqlalchemy import cast, Float

    start_dt = datetime.combine(start, datetime.min.time()).replace(tzinfo=_tz.utc)
    end_dt = datetime.combine(end, datetime.max.time()).replace(tzinfo=_tz.utc)

    result = await db.execute(
        select(Conversation).where(
            Conversation.organization_id == organization_id,
            Conversation.csat_submitted_at >= start_dt,
            Conversation.csat_submitted_at <= end_dt,
            Conversation.csat_score.isnot(None),
        )
    )
    convs = result.scalars().all()

    if not convs:
        return {
            "period": period,
            "total_responses": 0,
            "average_score": None,
            "distribution": {str(i): 0 for i in range(1, 6)},
            "note": "Chưa có phản hồi CSAT trong khoảng thời gian này.",
        }

    scores = [c.csat_score for c in convs if c.csat_score]
    avg = sum(scores) / len(scores) if scores else None
    distribution = {str(i): scores.count(i) for i in range(1, 6)}

    return {
        "period": period,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "total_responses": len(scores),
        "average_score": round(avg, 2) if avg else None,
        "distribution": distribution,
        "percentage_positive": (
            round((distribution.get("4", 0) + distribution.get("5", 0)) / len(scores) * 100, 1)
            if scores else 0
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tool registry — for agent dispatch loop
# ─────────────────────────────────────────────────────────────────────────────

ADMIN_TOOLS: Dict[str, Any] = {
    "get_sales_summary": {
        "fn": get_sales_summary,
        "description": (
            "Tổng hợp doanh thu và số lượng đơn hàng theo khoảng thời gian. "
            "Dùng khi admin hỏi về doanh thu, số đơn, trạng thái đơn hàng."
        ),
        "parameters": {
            "period": {
                "type": "string",
                "description": "Khoảng thời gian: 'today', 'this_week', 'last_week', 'this_month', 'last_month'",
                "enum": ["today", "this_week", "last_week", "this_month", "last_month"],
            }
        },
        "required": [],
    },
    "calculate_profit": {
        "fn": calculate_profit,
        "description": (
            "Ước tính lợi nhuận gộp từ doanh thu đã xác nhận. "
            "Dùng khi admin hỏi về lợi nhuận, biên lợi nhuận, profit margin."
        ),
        "parameters": {
            "period": {
                "type": "string",
                "description": "Khoảng thời gian: 'today', 'this_week', 'last_week', 'this_month', 'last_month'",
                "enum": ["today", "this_week", "last_week", "this_month", "last_month"],
            },
            "cost_ratio": {
                "type": "number",
                "description": "Tỉ lệ giá vốn / doanh thu (0.0–1.0). Mặc định 0.6",
            },
        },
        "required": [],
    },
    "get_staff_summary": {
        "fn": get_staff_summary,
        "description": (
            "Tổng hợp số lượng nhân viên, ca làm đang hoạt động và ca đã đăng ký tuần này. "
            "Dùng khi admin hỏi về nhân sự, ca làm, tình trạng lịch làm việc."
        ),
        "parameters": {},
        "required": [],
    },
    "calculate_staff_payroll": {
        "fn": calculate_staff_payroll,
        "description": (
            "Ước tính tổng quỹ lương nhân viên dựa trên số ca đã đăng ký. "
            "Dùng khi admin hỏi về chi phí nhân sự, quỹ lương, chi phí lao động."
        ),
        "parameters": {
            "hourly_rate": {
                "type": "number",
                "description": "Đơn giá theo giờ (VNĐ). Mặc định 50000",
            },
            "period": {
                "type": "string",
                "description": "Khoảng thời gian: 'this_week' hoặc 'last_week'",
                "enum": ["this_week", "last_week"],
            },
        },
        "required": [],
    },
    "get_product_summary": {
        "fn": get_product_summary,
        "description": (
            "Tổng hợp danh mục sản phẩm: tổng số, đang hoạt động, không hoạt động. "
            "Khi admin hỏi về MỘT NHÓM SẢN PHẨM CỤ THỂ (ví dụ 'nhóm Máy tính', 'danh mục Điện thoại') thì BẮT BUỘC truyền product_group đúng tên nhóm đó để thống kê đúng. "
            "Chỉ khi hỏi chung chung 'có bao nhiêu sản phẩm' thì không truyền product_group."
        ),
        "parameters": {
            "product_group": {
                "type": "string",
                "description": "Tên nhóm/danh mục sản phẩm cần thống kê (ví dụ: Máy tính, Điện thoại). Bỏ trống nếu cần thống kê toàn bộ.",
            },
        },
        "required": [],
    },
    "search_products_by_description": {
        "fn": search_products_by_description,
        "description": (
            "Tìm danh sách sản phẩm tương đồng với mô tả (tìm theo ngữ nghĩa). "
            "Dùng khi admin mô tả sản phẩm và cần liệt kê các sản phẩm phù hợp (có thể kèm ảnh). "
            "Ví dụ: 'laptop gaming', 'áo thun nam', 'điện thoại tầm 5 triệu'."
        ),
        "parameters": {
            "query": {
                "type": "string",
                "description": "Mô tả sản phẩm cần tìm (bắt buộc). Lấy đúng ý admin đang hỏi.",
            },
            "top_k": {
                "type": "integer",
                "description": "Số lượng sản phẩm tối đa trả về (mặc định 8, tối đa 20).",
            },
        },
        "required": [],
    },
    "get_anomaly_alerts": {
        "fn": get_anomaly_alerts,
        "description": (
            "Lấy danh sách cảnh báo bất thường gần nhất: doanh thu giảm, đơn hủy cao, "
            "hết hàng, hội thoại chưa xử lý. Dùng khi admin hỏi về cảnh báo, bất thường, vấn đề."
        ),
        "parameters": {
            "limit": {
                "type": "integer",
                "description": "Số lượng cảnh báo tối đa (mặc định 10)",
            }
        },
        "required": [],
    },
    "get_upcoming_tax_deadlines": {
        "fn": get_upcoming_tax_deadlines,
        "description": (
            "Lấy danh sách deadline thuế sắp đến trong N ngày tới. "
            "Chỉ đọc các mục chưa hoàn thành từ Lịch thuế của khách thuê trong kỳ tới."
        ),
        "parameters": {
            "days_ahead": {
                "type": "integer",
                "description": "Số ngày tới cần kiểm tra (mặc định 30)",
            }
        },
        "required": [],
    },
    "get_org_comparison": {
        "fn": get_org_comparison,
        "description": (
            "So sánh KPI giữa các tổ chức: doanh thu, đơn hàng, sản phẩm, nhân viên, hội thoại. "
            "Chỉ dành cho super admin. Dùng khi hỏi về so sánh tổ chức, tổng quan toàn hệ thống."
        ),
        "parameters": {
            "period": {
                "type": "string",
                "description": "Khoảng thời gian: '7d', '30d', '90d'",
                "enum": ["7d", "30d", "90d"],
            }
        },
        "required": [],
        "superadmin_only": True,
    },
    "get_csat_summary": {
        "fn": get_csat_summary,
        "description": (
            "Lấy tổng hợp điểm CSAT (Customer Satisfaction Score): điểm trung bình, "
            "phân phối 1-5, xu hướng theo thời gian. "
            "Dùng khi admin hỏi về hài lòng khách hàng, CSAT, đánh giá dịch vụ."
        ),
        "parameters": {
            "period": {
                "type": "string",
                "description": "Khoảng thời gian: 'this_week', 'this_month', 'last_month'",
                "enum": ["this_week", "this_month", "last_month"],
            }
        },
        "required": [],
    },
    "create_staff_member": {
        "fn": create_staff_member,
        "description": (
            "Tạo nhân viên mới cho tổ chức. Dùng khi admin yêu cầu tạo nhân viên với email và tên. "
            "Nếu admin không cung cấp mật khẩu, hệ thống sẽ tự sinh mật khẩu ngẫu nhiên và trả về. "
            "Ví dụ: 'Tạo nhân viên tên Nguyễn Văn A email a@example.com' hoặc 'tạo nhân viên từ danh sách...'. "
            "Gọi nhiều lần nếu cần tạo nhiều nhân viên."
        ),
        "parameters": {
            "email": {
                "type": "string",
                "description": "Email đăng nhập của nhân viên (bắt buộc, phải là duy nhất)",
            },
            "full_name": {
                "type": "string",
                "description": "Họ và tên đầy đủ của nhân viên (bắt buộc)",
            },
            "password": {
                "type": "string",
                "description": "Mật khẩu tạm thời. Để trống để hệ thống tự sinh ngẫu nhiên.",
            },
            "phone": {
                "type": "string",
                "description": "Số điện thoại (tuỳ chọn)",
            },
            "address": {
                "type": "string",
                "description": "Địa chỉ (tuỳ chọn)",
            },
            "facebook_url": {
                "type": "string",
                "description": "Đường dẫn Facebook (tuỳ chọn)",
            },
            "avatar_url": {
                "type": "string",
                "description": "URL ảnh đại diện (tuỳ chọn)",
            },
        },
        "required": ["email", "full_name"],
    },
}
