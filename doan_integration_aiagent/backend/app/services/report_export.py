"""Report Export Service - Xuất báo cáo PDF / CSV cho admin

Supported report types:
  - sales   : Doanh thu & đơn hàng theo kỳ
  - payroll : Quỹ lương ước tính nhân viên
  - products: Danh mục sản phẩm
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Order
from app.models.product import Product
from app.models.staff_schedule import StaffSchedule
from app.models.user import User
from app.models.work_shift import WorkShift
from app.services.order_revenue import parse_order_amount, sum_order_revenue

logger = logging.getLogger(__name__)

REPORT_CONTENT_TYPES: Dict[str, str] = {
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _date_range(period: str) -> Tuple[datetime, datetime]:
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
    elif period == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        start = datetime.combine(first_prev, datetime.min.time())
        end = datetime.combine(last_prev, datetime.max.time())
    else:  # this_month default
        start = datetime.combine(today.replace(day=1), datetime.min.time())
        end = datetime.combine(today, datetime.max.time())
    return start, end


# ─────────────────────────────────────────────────────────────────────────────
# CSV generators
# ─────────────────────────────────────────────────────────────────────────────


async def export_sales_report_csv(org_id: UUID, period: str, db: AsyncSession) -> bytes:
    start_dt, end_dt = _date_range(period)
    result = await db.execute(
        select(Order).where(
            Order.organization_id == org_id,
            Order.order_date >= start_dt,
            Order.order_date <= end_dt,
        ).order_by(Order.order_date.desc())
    )
    orders = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Mã đơn", "Mã ngoài", "Trạng thái", "Mã khách hàng",
        "Tổng tiền", "Ngày đặt", "Ngày đồng bộ",
    ])
    for o in orders:
        writer.writerow([
            str(o.id),
            o.external_order_id or "",
            o.status or "",
            str(o.customer_id) if o.customer_id else "",
            str(parse_order_amount(o.total_amount)),
            o.order_date.isoformat() if o.order_date else "",
            o.synced_at.isoformat() if o.synced_at else "",
        ])

    # Summary row
    total_rev = sum_order_revenue(orders)
    writer.writerow([])
    writer.writerow(["DOANH THU GHI NHẬN", "", "", "", str(total_rev), "", ""])
    return output.getvalue().encode("utf-8-sig")


async def export_payroll_report_csv(org_id: UUID, period: str, db: AsyncSession) -> bytes:
    today = date.today()
    if period == "last_week":
        monday = today - timedelta(days=today.weekday() + 7)
    else:
        monday = today - timedelta(days=today.weekday())

    reg_result = await db.execute(
        select(StaffSchedule, User, WorkShift)
        .join(User, StaffSchedule.user_id == User.id)
        .outerjoin(WorkShift, StaffSchedule.work_shift_id == WorkShift.id)
        .where(
            User.organization_id == org_id,
            StaffSchedule.week_start_date == monday,
            StaffSchedule.status.in_(["approved", "pending"]),
        )
    )
    rows = reg_result.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Tên nhân viên", "Email", "Tên ca", "Ngày", "Giờ bắt đầu", "Giờ kết thúc",
        "Số giờ", "Trạng thái",
    ])

    total_hours = 0.0
    for reg, user, shift in rows:
        if reg.start_time and reg.end_time:
            h = max(0, (reg.end_time.hour * 60 + reg.end_time.minute
                        - reg.start_time.hour * 60 - reg.start_time.minute) / 60)
        else:
            h = 8.0
        total_hours += h
        writer.writerow([
            user.full_name or user.email,
            user.email,
            shift.name if shift else "",
            reg.week_start_date.isoformat() if reg.week_start_date else monday.isoformat(),
            str(reg.start_time) if reg.start_time else "",
            str(reg.end_time) if reg.end_time else "",
            f"{h:.1f}",
            reg.status or "",
        ])

    writer.writerow([])
    writer.writerow(["TỔNG SỐ GIỜ", "", "", "", "", "", f"{total_hours:.1f}", ""])
    return output.getvalue().encode("utf-8-sig")


async def export_products_report_csv(org_id: UUID, db: AsyncSession) -> bytes:
    result = await db.execute(
        select(Product).where(
            Product.organization_id == org_id,
        ).order_by(Product.name.asc())
    )
    products = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
            "Mã sản phẩm", "Mã ngoài", "Tên", "Đang hoạt động", "Ngày đồng bộ",
        ])
    for p in products:
        writer.writerow([
            str(p.id),
            p.external_id or "",
            p.name or "",
            "Có" if p.is_active else "Không",
            p.synced_at.isoformat() if p.synced_at else "",
        ])
    return output.getvalue().encode("utf-8-sig")


# ─────────────────────────────────────────────────────────────────────────────
# PDF generators (using reportlab)
# ─────────────────────────────────────────────────────────────────────────────


def _make_pdf_header(doc_title: str, period_label: str) -> bytes:
    """Generate a simple PDF with title, period, and generated timestamp."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=16, spaceAfter=12)
        body_style = styles["Normal"]

        story = [
            Paragraph(doc_title, title_style),
            Paragraph(f"Kỳ báo cáo: {period_label}", body_style),
            Paragraph(f"Xuất lúc: {datetime.now().strftime('%d/%m/%Y %H:%M')}", body_style),
            Spacer(1, 0.5 * cm),
        ]
        return buffer, doc, story, styles, colors, Table, TableStyle, Spacer
    except ImportError:
        raise ImportError("reportlab is not installed. Run: pip install reportlab")


async def export_sales_report_pdf(org_id: UUID, period: str, db: AsyncSession) -> bytes:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    except ImportError:
        raise ImportError("reportlab is not installed")

    start_dt, end_dt = _date_range(period)
    result = await db.execute(
        select(Order).where(
            Order.organization_id == org_id,
            Order.order_date >= start_dt,
            Order.order_date <= end_dt,
        ).order_by(Order.order_date.desc())
    )
    orders = result.scalars().all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm,
                             topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Báo cáo Doanh thu", styles["Heading1"]))
    story.append(Paragraph(f"Kỳ: {period} ({start_dt.date()} → {end_dt.date()})", styles["Normal"]))
    story.append(Paragraph(f"Xuất lúc: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles["Normal"]))
    story.append(Spacer(1, 0.5 * cm))

    total_rev = sum_order_revenue(orders)
    completed = [o for o in orders if (o.status or "").lower() in ("completed", "delivered", "confirmed")]
    cancelled = [o for o in orders if (o.status or "").lower() in ("cancelled", "canceled", "refunded")]

    summary_data = [
        ["Chỉ tiêu", "Giá trị"],
        ["Tổng số đơn", str(len(orders))],
        ["Đơn hoàn thành", str(len(completed))],
        ["Đơn hủy", str(len(cancelled))],
        ["Tổng doanh thu", f"{float(total_rev):,.0f}"],
    ]
    table = Table(summary_data, colWidths=[10 * cm, 8 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 0.5 * cm))

    # Detail table (up to 100 rows)
    if orders:
        detail_data = [["Mã ngoài", "Trạng thái", "Số tiền", "Ngày"]]
        for o in orders[:100]:
            detail_data.append([
                o.external_order_id or str(o.id)[:8],
                o.status or "",
                f"{float(parse_order_amount(o.total_amount)):,.0f}",
                o.order_date.strftime("%d/%m/%Y") if o.order_date else "",
            ])
        detail_table = Table(detail_data, colWidths=[5 * cm, 4 * cm, 5 * cm, 4 * cm])
        detail_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366F1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(detail_table)

    doc.build(story)
    return buffer.getvalue()


async def export_products_report_pdf(org_id: UUID, db: AsyncSession) -> bytes:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        raise ImportError("reportlab is not installed")

    result = await db.execute(
        select(Product).where(Product.organization_id == org_id).order_by(Product.name.asc())
    )
    products = result.scalars().all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm,
                             topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Báo cáo Danh mục Sản phẩm", styles["Heading1"]),
        Paragraph(f"Xuất lúc: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles["Normal"]),
        Spacer(1, 0.5 * cm),
    ]

    data = [["Tên sản phẩm", "External ID", "Trạng thái", "Đồng bộ lần cuối"]]
    for p in products[:200]:
        data.append([
            (p.name or "")[:40],
            p.external_id or "",
            "Hoạt động" if p.is_active else "Tắt",
            p.synced_at.strftime("%d/%m/%Y") if p.synced_at else "Chưa đồng bộ",
        ])

    table = Table(data, colWidths=[8 * cm, 4 * cm, 4 * cm, 4 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(table)
    doc.build(story)
    return buffer.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
# Main export dispatcher
# ─────────────────────────────────────────────────────────────────────────────


async def export_report(
    org_id: UUID,
    report_type: str,
    period: str,
    fmt: str,
    db: AsyncSession,
) -> Tuple[bytes, str]:
    """
    Dispatch export request.

    Returns: (content_bytes, filename)
    """
    valid_types = {"sales", "payroll", "products"}
    valid_formats = {"csv", "pdf"}

    if report_type not in valid_types:
        raise ValueError(f"Invalid report type '{report_type}'. Choose from: {valid_types}")
    if fmt not in valid_formats:
        raise ValueError(f"Invalid format '{fmt}'. Choose from: {valid_formats}")

    today = datetime.now().strftime("%Y%m%d")

    if report_type == "sales":
        if fmt == "csv":
            content = await export_sales_report_csv(org_id, period, db)
        else:
            content = await export_sales_report_pdf(org_id, period, db)
        filename = f"sales_report_{period}_{today}.{fmt}"

    elif report_type == "payroll":
        if fmt == "csv":
            content = await export_payroll_report_csv(org_id, period, db)
        else:
            # Payroll PDF: reuse CSV data converted to PDF
            csv_bytes = await export_payroll_report_csv(org_id, period, db)
            content = _csv_bytes_to_simple_pdf("Báo cáo Quỹ Lương", period, csv_bytes)
        filename = f"payroll_report_{period}_{today}.{fmt}"

    else:  # products
        if fmt == "csv":
            content = await export_products_report_csv(org_id, db)
        else:
            content = await export_products_report_pdf(org_id, db)
        filename = f"products_report_{today}.{fmt}"

    return content, filename


def _csv_bytes_to_simple_pdf(title: str, period: str, csv_bytes: bytes) -> bytes:
    """Convert CSV content to a simple PDF table."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        raise ImportError("reportlab is not installed")

    rows = list(csv.reader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm,
                             topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(title, styles["Heading1"]),
        Paragraph(f"Kỳ: {period}", styles["Normal"]),
        Spacer(1, 0.5 * cm),
    ]

    if rows:
        col_count = len(rows[0])
        col_width = 18 * cm / max(col_count, 1)
        table = Table(rows[:201], colWidths=[col_width] * col_count)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("PADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(table)

    doc.build(story)
    return buffer.getvalue()
