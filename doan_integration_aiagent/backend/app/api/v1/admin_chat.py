"""Admin Chat API - Internal chat channel for admin assistant (ops + legal)

Provides an authenticated, admin-only chat endpoint for:
  - Operational queries: doanh thu, lợi nhuận, sản phẩm, nhân sự, quỹ lương
  - Legal / policy queries: tra cứu KB với tag legal, tax, compliance, labor-law
  - Governance: mọi câu trả lời pháp lý có disclaimer rõ ràng

Auth: Bearer JWT token required for a system or tenant administrator.
Scope: KB search restricted to admin/legal/compliance-tagged documents
Tool dispatch: ADMIN_TOOLS registry (admin_tools.py)
Logging: every turn written to SystemLog (log_type=admin-chat)
Feedback: POST /feedback to submit thumbs up/down + comment per reply
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from datetime import date
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.auth import require_auth
from app.config import APP_AUTHOR, APP_AUTHOR_SHORT
from app.db.database import get_db
from app.models import User
from app.models.user import TENANT_ADMIN_ROLES, UserRole
from app.core.org_context import get_current_org_id
from app.models.organization import Organization
from app.api.v1.order_drafts import send as send_draft_request
from app.services.demo_shop_write import shop_connection
from app.services.storefront_advice import folded
from app.models.customer import Customer
from app.models.product import Product
from urllib.parse import urlencode
from app.models.system_log import LogLevel, LogType, SystemLog
from app.services.admin_tools import ADMIN_TOOLS, calculate_profit, get_sales_summary, get_upcoming_tax_deadlines
from app.services.api_key_service import ApiKeyService
from app.services.embedding import EmbeddingService
from app.services.llm_router import llm_router
from app.services.rag_engine import RAGEngine
from app.schemas.pydantic_compat import SchemaWithModelFields
from app.services.tool_runtime import decide_tools_with_llm, execute_tool_calls

logger = logging.getLogger(__name__)

router = APIRouter()
_STREAM_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}

# ─────────────────────────────────────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────────────────────────────────────


class AdminChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, str]]] = None
    # Hint to choose agent mode; frontend can pass "ops" or "legal"
    agent: Literal["ops", "legal", "auto"] = "auto"


class ToolCallResult(BaseModel):
    tool: str
    result: Dict[str, Any]


class KBDocSource(BaseModel):
    id: str
    title: str
    similarity: float
    tags: List[str] = []
    source_url: Optional[str] = None


class AdminChatResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    reply: str
    agent_used: str  # "ops" or "legal"
    tools_called: List[ToolCallResult] = []
    kb_docs_used: int = 0
    kb_sources: List[KBDocSource] = []
    model_used: Optional[str] = None
    log_id: Optional[str] = None
    has_disclaimer: bool = False
    author: str = APP_AUTHOR
    powered_by: str = f"{APP_AUTHOR_SHORT} AI Chatbot"


class AdminChatFeedbackRequest(BaseModel):
    log_id: str = Field(..., description="ID of the SystemLog entry returned by /admin-chat")
    rating: Literal["up", "down"] = Field(...)
    comment: Optional[str] = Field(None, max_length=500)


# ─────────────────────────────────────────────────────────────────────────────
# System prompts
# ─────────────────────────────────────────────────────────────────────────────

_OPS_SYSTEM_PROMPT = """Bạn là trợ lý vận hành nội bộ (admin ops assistant) của tổ chức.
Bạn hỗ trợ ban quản lý về:
- Doanh thu, số đơn hàng, trạng thái kinh doanh theo kỳ
- Ước tính lợi nhuận gộp và biên lợi nhuận
- Tổng hợp nhân sự, ca làm, quỹ lương ước tính
- Danh mục sản phẩm, tình trạng đồng bộ
- Chính sách vận hành nội bộ từ tài liệu KB

Nguyên tắc trả lời:
- Luôn trả lời bằng tiếng Việt, ngắn gọn, chuyên nghiệp
- Ưu tiên dùng dữ liệu thực từ tools
- Khi có mục "## Dữ liệu từ hệ thống" bên dưới: bắt buộc phải viết 1–3 câu tóm tắt bằng lời (ví dụ: "Dựa trên dữ liệu hệ thống, tổng số nhân sự hiện tại là X...") trước khi nêu chi tiết; không chỉ trả về số liệu thô.
- Với số liệu tài chính: nêu rõ đây là ước tính
- Không bịa số liệu — nếu không có dữ liệu, hãy nói rõ
- Trình bày số liệu theo định dạng dễ đọc (có đơn vị, phân cách hàng nghìn)

Đang trò chuyện với: {admin_name} ({admin_email})
"""

_LEGAL_SYSTEM_PROMPT = """Bạn là trợ lý pháp lý nội bộ (admin legal assistant) của tổ chức.
Bạn hỗ trợ ban quản lý về:
- Tra cứu quy định pháp luật liên quan đến e-commerce, thuế, lao động
- Tóm tắt chính sách, nghị định mới nhất từ tài liệu nội bộ
- Giải thích điều khoản pháp lý theo ngữ cảnh doanh nghiệp

Nguyên tắc bắt buộc:
- Luôn trả lời bằng tiếng Việt
- MỌI câu trả lời pháp lý PHẢI có disclaimer ở cuối:
  "⚠️ Lưu ý: Thông tin trên chỉ mang tính tham khảo dựa trên tài liệu nội bộ,
   không thay thế tư vấn pháp lý chính thức từ luật sư hoặc cơ quan có thẩm quyền."
- Ghi rõ nguồn tài liệu nếu có (tên document, ngày ban hành)
- Nếu không có tài liệu liên quan, thừa nhận và khuyến nghị tìm kiếm tư vấn chuyên nghiệp
- Đánh dấu mức độ chắc chắn: [Chắc chắn / Cần xác nhận thêm / Không rõ]

Đang trò chuyện với: {admin_name} ({admin_email})
"""

_TOOL_DECISION_PROMPT = """Dựa vào tin nhắn sau của admin, hãy quyết định TOOL nào cần gọi (nếu có).
Chỉ trả về JSON, không giải thích thêm.

Tin nhắn: {message}

Tools có sẵn:
- get_sales_summary: Tổng hợp doanh thu & đơn hàng (params: period)
- calculate_profit: Ước tính lợi nhuận gộp (params: period, cost_ratio)
- get_staff_summary: Tổng hợp nhân sự & ca làm
- calculate_staff_payroll: Ước tính quỹ lương (params: hourly_rate, period)
- get_product_summary: Tổng hợp sản phẩm. Khi admin hỏi theo NHÓM/DANH MỤC CỤ THỂ (vd "nhóm Máy tính", "danh mục Điện thoại") thì bắt buộc truyền params: {{"product_group": "Tên nhóm đúng như user nói"}}. Chỉ khi hỏi chung "có bao nhiêu sản phẩm" thì params rỗng.
- search_products_by_description: Khi admin MÔ TẢ sản phẩm và cần LIỆT KÊ sản phẩm tương đồng (vd "tìm sản phẩm laptop gaming", "có sản phẩm nào giống áo thun nam không") thì gọi tool này với params: {{"query": "mô tả đầy đủ lấy từ câu admin"}}.
- get_anomaly_alerts: Xem cảnh báo bất thường gần nhất (params: limit)
- get_upcoming_tax_deadlines: Xem các deadline thuế sắp tới (params: days_ahead)
- get_csat_summary: Tổng hợp chỉ số hài lòng khách hàng (CSAT) — điểm trung bình, số lượt đánh giá, phân bổ theo điểm (params: period = "this_week" | "this_month" | "last_month")

Trả về JSON theo format:
{{
  "tools": [
    {{"name": "tool_name", "params": {{"key": "value"}}}}
  ]
}}

Nếu không cần tool nào (câu hỏi pháp lý, chính sách, KB), trả về: {{"tools": []}}
"""

_AGENT_DETECT_PROMPT = """Phân tích tin nhắn sau và xác định loại câu hỏi:

Tin nhắn: {message}

Loại câu hỏi:
- "ops": câu hỏi về vận hành (doanh thu, lợi nhuận, nhân sự, quỹ lương, sản phẩm, đơn hàng, số liệu)
- "legal": câu hỏi về pháp lý (luật, nghị định, quy định, thuế, hợp đồng, compliance, lao động)

Chỉ trả về JSON: {{"agent": "ops"}} hoặc {{"agent": "legal"}}
"""

# KB tags per agent mode
_KB_TAGS_OPS = ["admin", "policy", "operations", "internal", "sop"]
_KB_TAGS_LEGAL = ["legal", "tax", "labor-law", "compliance", "regulation", "law"]


# ─────────────────────────────────────────────────────────────────────────────
# Logging helper
# ─────────────────────────────────────────────────────────────────────────────


async def _write_log(
    db: AsyncSession,
    organization_id: UUID,
    level: LogLevel,
    message: str,
    extra_data: Optional[Dict[str, Any]] = None,
) -> Optional[SystemLog]:
    try:
        log = SystemLog(
            organization_id=organization_id,
            log_type=LogType.ADMIN_CHAT.value,
            level=level.value,
            message=message,
            extra_data=extra_data or {},
        )
        db.add(log)
        await db.flush()
        return log
    except Exception as exc:
        logger.warning("Failed to write admin-chat log: %s", exc)
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Admin role guard
# ─────────────────────────────────────────────────────────────────────────────


def _require_admin(user: User) -> None:
    if user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Cần quyền quản trị viên")


def _allowed_tools(user: User) -> Dict[str, Any]:
    if user.role == UserRole.ADMIN:
        return ADMIN_TOOLS
    return {name: tool for name, tool in ADMIN_TOOLS.items() if name != "get_org_comparison"}


def _tax_calendar_days(message: str) -> int | None:
    text = unicodedata.normalize("NFD", message.lower().replace("đ", "d"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    tax = re.search(r"\b(thue|gtgt|tndn|tncn|vat|tax|bhxh|to khai|le phi mon bai)\b", text)
    deadline = re.search(r"\b(lich thue|tax calendar|deadline|han (nop|khai|dong|cuoi|thue)|tax due)\b", text)
    upcoming = re.search(r"\b(sap (toi|den)|tiep theo|hom nay|tuan (nay|toi)|upcoming|next|(?:ngay|tuan) (?:ke )?toi)\b", text)
    if not (tax and deadline):
        return None
    if not upcoming and not re.search(r"\b(lich thue|tax calendar)\b", text):
        return None
    if not upcoming and re.search(r"\b(quy dinh|phap luat|theo luat|qua han|20\d{2})\b", text):
        return None
    span = re.search(r"\b(\d{1,6})\s*(ngay|tuan|days?|weeks?)\b", text)
    if span:
        multiplier = 7 if span[2] in ("tuan", "week", "weeks") else 1
        return min(int(span[1]) * multiplier, 366)
    if re.search(r"\b(hom nay|today)\b", text):
        return 0
    return 7 if re.search(r"\b(tuan (nay|toi)|next week)\b", text) else 30


async def _answer_from_order_queue(body, db, org_id, current_user) -> AdminChatResponse | None:
    text = folded(body.message)
    if body.agent == "legal" or not re.search(r"\bdon(?: hang)?\b.*\bcho duyet\b", text):
        return None
    org = await db.get(Organization, org_id)
    if not org or not shop_connection(org.slug):
        return None
    try:
        data = await send_draft_request(org, current_user, "queue")
    except HTTPException as exc:
        return AdminChatResponse(reply=str(exc.detail), agent_used="ops")
    links = [
        f"- [Nháp {row['id'][:8]}](/dashboard/orders?draft={row['id']}) · Gửi duyệt {row['submitted_at']} UTC"
        for row in data["drafts"]
    ]
    reply = "\n\n".join(("**Các đơn chờ duyệt lâu nhất theo dữ liệu shop hiện tại**", "\n".join(links))) if links else (
        "Shop hiện chưa có đơn nhân viên nào chờ duyệt."
    )
    return AdminChatResponse(reply=reply, agent_used="ops",
                             tools_called=[ToolCallResult(tool="order_approval_queue", result=data)])


async def _prepare_order_draft(body, db, org_id) -> AdminChatResponse | None:
    if body.agent == "legal" or not re.search(r"\b(?:lap|tao) don nhap\b", folded(body.message)):
        return None
    org = await db.get(Organization, org_id)
    if not org or not shop_connection(org.slug):
        return AdminChatResponse(reply="Tenant chưa có kết nối ghi đơn với shop.", agent_used="ops")
    match = re.search(r"\bcho khach (.+?)\s+(?:gom|voi)\s+(.+)", folded(body.message))
    if not match:
        return AdminChatResponse(
            reply="Cho mình tên khách và mã SKU. Bạn có thể nhập theo mẫu “Lập đơn nháp cho khách Nguyễn Minh An gồm 2 × MM-A56”.",
            agent_used="ops",
        )
    name, item_text = match.groups()
    customers = (await db.scalars(select(Customer).where(
        Customer.organization_id == org_id, Customer.external_id.is_not(None),
    ).order_by(Customer.id).limit(500))).all()
    matching = [customer for customer in customers if customer.name and folded(customer.name) == name.strip()]
    skus = re.findall(r"(?:(\d{1,2})\s*(?:x|×|may|chiec)\s*)?\b([a-z0-9]+(?:-[a-z0-9]+)+)\b", item_text)
    if len(matching) != 1 or not skus:
        return AdminChatResponse(
            reply="Cần xác nhận đúng một khách bằng họ tên đầy đủ và ít nhất một mã SKU. Bạn cũng có thể chọn trên [trang Đơn hàng](/dashboard/orders).",
            agent_used="ops",
        )
    sku_ids = [sku.upper() for _, sku in skus]
    products = (await db.scalars(select(Product).where(
        Product.organization_id == org_id, Product.external_id.in_(sku_ids), Product.is_active.is_(True),
        Product.deleted_at.is_(None), Product.source_removed_at.is_(None),
    ))).all()
    if {product.external_id for product in products} != set(sku_ids) or any(
        not 1 <= int(quantity or 1) <= 20 for quantity, _ in skus
    ):
        return AdminChatResponse(reply="Hãy kiểm tra các mã SKU còn bán và số lượng từ 1 đến 20 mỗi dòng.", agent_used="ops")
    items = [f"{int(quantity or 1)} × {sku.upper()}" for quantity, sku in skus]
    params = [("newDraft", "1"), ("customer", str(matching[0].id))] + [
        ("item", f"{sku.upper()}:{int(quantity or 1)}") for quantity, sku in skus
    ]
    return AdminChatResponse(
        reply=f"**Dự thảo cho {matching[0].name}** · {', '.join(items)}\n\n"
              f"[Mở biểu mẫu để kiểm tra địa chỉ, lấy giá hiện tại và lưu nháp](/dashboard/orders?{urlencode(params)})",
        agent_used="ops",
    )


async def _answer_from_shop_report(body, db, org_id) -> AdminChatResponse | None:
    if body.agent == "legal":
        return None
    text = folded(body.message)
    org = await db.get(Organization, org_id)
    if not org or not shop_connection(org.slug):
        return None
    if re.search(r"\b(?:gia nhap uoc tinh|gia von|loi nhuan)\b", text):
        period = "last_week" if "tuan truoc" in text else "this_week" if "tuan nay" in text else "this_month"
        data = await calculate_profit(db, org_id, period)
        value = data["estimated_cogs"]
        estimate = f"Giá nhập ước tính theo giả định demo trong kỳ là **{value:,.0f} ₫**.".replace(",", ".") if value is not None else (
            "Chưa đủ đơn giá và số lượng đã lưu để ước tính giá nhập trong kỳ."
        )
        return AdminChatResponse(
            reply=f"{estimate}\n\n{data['disclaimer']} [Xem danh sách đơn](/dashboard/orders)",
            agent_used="ops", tools_called=[ToolCallResult(tool="calculate_profit", result=data)],
        )
    if "doanh thu" not in text or not (
        "tuan nay" in text and ("tuan truoc" in text or re.search(r"\b(?:giam|tang|vi sao|tai sao)\b", text))
    ):
        return None
    current = await get_sales_summary(db, org_id, "this_week")
    previous = await get_sales_summary(db, org_id, "last_week")
    delta = current["confirmed_revenue"] - previous["confirmed_revenue"]
    amount = lambda value: f"{value:,.0f} ₫".replace(",", ".")
    reply = (
        f"**Doanh thu tuần này là {amount(current['confirmed_revenue'])}** "
        f"({current['period_start']} đến {current['period_end']}). Tuần trước là "
        f"**{amount(previous['confirmed_revenue'])}** ({previous['period_start']} đến {previous['period_end']}). "
        f"Chênh lệch **{amount(delta)}**.\n\n"
        "Số liệu cộng tổng tiền của các đơn đủ trạng thái doanh thu và đã thanh toán. "
        "Để xác định nguyên nhân thay đổi, cần đối chiếu đơn và lượng bán trong từng kỳ. "
        "[Xem các đơn trong dashboard](/dashboard/orders)."
    )
    return AdminChatResponse(reply=reply, agent_used="ops",
                             tools_called=[ToolCallResult(tool="get_sales_summary", result=row)
                                           for row in (current, previous)])


async def _answer_from_tax_calendar(body, db, org_id, current_user) -> AdminChatResponse | None:
    days = _tax_calendar_days(body.message)
    if days is None:
        return None
    tool = "get_upcoming_tax_deadlines"
    data = await get_upcoming_tax_deadlines(db, org_id, days_ahead=days)
    start = date.fromisoformat(data["period_start"]).strftime("%d/%m/%Y")
    end = date.fromisoformat(data["period_end"]).strftime("%d/%m/%Y")
    period = f"từ **{start}** đến **{end}**"
    if data["events"]:
        lines = [f"**Lịch thuế của khách thuê** có {data['total']} mục chưa hoàn thành {period}:"]
        for event in data["events"]:
            due = date.fromisoformat(event["due_date"]).strftime("%d/%m/%Y")
            title = re.sub(r"([\\\x60*_\[\]<>])", r"\\\1", " ".join(event["title"].split()))
            lines.append(f"- **{due}** — {title}")
        reply = "\n\n".join((lines[0], "\n".join(lines[1:])))
    else:
        reply = f"Lịch thuế của khách thuê chưa có mục nào chưa hoàn thành {period}."
    reply += "\n\nKết quả dựa trên các mục đã nhập trong Lịch thuế. Nghĩa vụ chưa được nhập sẽ không xuất hiện ở đây."
    agent = "ops" if body.agent == "auto" else body.agent
    entry = await _write_log(db, org_id, LogLevel.SUCCESS, "Tra cứu Lịch thuế", {
        "user_id": str(current_user.id), "user_email": current_user.email, "agent": agent,
        "user_message": body.message, "assistant_reply": reply, "tools_called": [tool], "kb_docs_used": 0,
    })
    await db.commit()
    return AdminChatResponse(reply=reply, agent_used=agent, tools_called=[ToolCallResult(tool=tool, result=data)],
                             has_disclaimer=True, log_id=str(entry.id) if entry else None)


# ─────────────────────────────────────────────────────────────────────────────
# LLM helper: auto-detect agent & decide tools
# ─────────────────────────────────────────────────────────────────────────────


async def _detect_agent(message: str, chat_key: Any, provider: str) -> str:
    prompt = _AGENT_DETECT_PROMPT.format(message=message)
    try:
        resp = await llm_router.chat_completion(
            provider=provider,
            api_key=chat_key.key_plain,
            model=chat_key.model_name or "gpt-4o-mini",
            base_url=chat_key.base_url,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=50,
        )
        raw = resp.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
        return data.get("agent", "ops")
    except Exception as e:
        logger.warning("Agent detection failed: %s", e)
        return "ops"


async def _decide_tools(message: str, chat_key: Any, provider: str, tools: Dict[str, Any]) -> List[Dict[str, Any]]:
    return await decide_tools_with_llm(
        message=message,
        tool_registry=tools,
        chat_key=chat_key,
        provider=provider,
        decision_instruction=(
            "Nếu câu hỏi pháp lý/chính sách thì ưu tiên không gọi tool vận hành. "
            "Nếu hỏi dữ liệu định lượng vận hành thì chọn tool phù hợp."
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────


@router.post("", response_model=AdminChatResponse)
async def admin_chat(
    body: AdminChatRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> AdminChatResponse:
    """
    Admin assistant chat endpoint (ops + legal).

    Flow:
    1. Verify admin role
    2. Auto-detect agent mode (ops vs legal) if not specified
    3. For ops: dispatch admin tools to fetch live data
    4. KB RAG scoped to agent's tag set
    5. Build final answer with context + governance rules
    6. Add disclaimer for legal answers
    """
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    calendar_answer = await _prepare_order_draft(body, db, org_id)
    if calendar_answer is None:
        calendar_answer = await _answer_from_order_queue(body, db, org_id, current_user)
    if calendar_answer is None:
        calendar_answer = await _answer_from_shop_report(body, db, org_id)
    if calendar_answer is None:
        calendar_answer = await _answer_from_tax_calendar(body, db, org_id, current_user)
    if calendar_answer is not None:
        return calendar_answer

    # ── 1. Get chat key ────────────────────────────────────────────────────
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=org_id, decrypt=True
    )
    if not chat_keys:
        raise HTTPException(
            status_code=503,
            detail="No AI chat key configured for this organization",
        )
    chat_key = chat_keys[0]
    provider_val = (
        chat_key.provider.value
        if hasattr(chat_key.provider, "value")
        else str(chat_key.provider)
    )

    # ── 2. Auto-detect agent mode ─────────────────────────────────────────
    agent_mode = body.agent
    if agent_mode == "auto":
        agent_mode = await _detect_agent(body.message, chat_key, provider_val)

    # ── 3. Tool dispatch (ops only) ───────────────────────────────────────
    tool_results: List[ToolCallResult] = []
    tool_context_parts: List[str] = []

    if agent_mode == "ops":
        tools = _allowed_tools(current_user)
        tool_calls_requested = await _decide_tools(body.message, chat_key, provider_val, tools)
        executed, context_parts, _ = await execute_tool_calls(
            tool_calls=tool_calls_requested,
            tool_registry=tools,
            shared_kwargs={"db": db, "organization_id": org_id},
        )
        tool_results = [ToolCallResult(tool=e["tool"], result=e["result"]) for e in executed]
        tool_context_parts.extend(context_parts)

    # ── 4. KB RAG (scoped by agent) ───────────────────────────────────────
    kb_docs: List[Dict] = []
    kb_context = ""
    kb_tags = _KB_TAGS_LEGAL if agent_mode == "legal" else _KB_TAGS_OPS

    try:
        embedding_keys = await ApiKeyService.get_embedding_keys_by_priority(
            db=db, organization_id=org_id, decrypt=True
        )
        if embedding_keys:
            emb_key = embedding_keys[0]
            emb_provider = (
                emb_key.provider.value
                if hasattr(emb_key.provider, "value")
                else str(emb_key.provider)
            )
            embedding_service = EmbeddingService(
                provider=emb_provider,
                api_key=emb_key.key_plain,
                base_url=emb_key.base_url,
                model_name=emb_key.model_name,
            )
            kb_docs = await RAGEngine.search_knowledge_base(
                db=db,
                organization_id=org_id,
                query=body.message,
                top_k=4,
                similarity_threshold=0.45,
                embedding_service=embedding_service,
                tags_filter=kb_tags,
            )
            if kb_docs:
                parts = []
                for doc in kb_docs:
                    content_preview = doc["content"][:500] if doc["content"] else ""
                    source_info = ""
                    if doc.get("title"):
                        source_info = f"**Nguồn: {doc['title']}**\n"
                    parts.append(f"{source_info}{content_preview}")
                kb_context = "\n\n---\n\n".join(parts)
    except Exception as e:
        logger.warning("Admin KB RAG failed: %s", e)

    # ── 5. Build system prompt ────────────────────────────────────────────
    if agent_mode == "legal":
        system_prompt = _LEGAL_SYSTEM_PROMPT.format(
            admin_name=current_user.full_name or current_user.email,
            admin_email=current_user.email,
        )
    else:
        system_prompt = _OPS_SYSTEM_PROMPT.format(
            admin_name=current_user.full_name or current_user.email,
            admin_email=current_user.email,
        )

    context_sections: List[str] = []
    if tool_context_parts:
        context_sections.append("## Dữ liệu từ hệ thống\n\n" + "\n\n".join(tool_context_parts))
    if kb_context:
        label = "## Tài liệu pháp lý liên quan" if agent_mode == "legal" else "## Tài liệu nội bộ liên quan"
        context_sections.append(f"{label}\n\n{kb_context}")

    if context_sections:
        system_prompt += "\n\n" + "\n\n".join(context_sections)

    system_prompt += "\nChỉ nêu ngày đến hạn trong lịch của khách thuê khi có dữ liệu Lịch thuế. Không suy đoán ngày hoặc thuế suất."
    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

    if body.history:
        for turn in body.history[-8:]:
            role = turn.get("role", "user")
            content = turn.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": body.message})

    # ── 6. Call LLM ──────────────────────────────────────────────────────
    try:
        llm_resp = await llm_router.chat_completion(
            provider=provider_val,
            api_key=chat_key.key_plain,
            model=chat_key.model_name or "gpt-4o-mini",
            base_url=chat_key.base_url,
            messages=messages,
            temperature=0.3,
            max_tokens=1500,
        )
        reply = llm_resp.content
        model_used = llm_resp.model
    except Exception as e:
        logger.error("Admin chat LLM call failed: %s", e)
        await _write_log(
            db, org_id, LogLevel.ERROR,
            f"Admin chat LLM lỗi: {str(e)[:200]}",
            {
                "user_id": str(current_user.id),
                "user_email": current_user.email,
                "message_preview": body.message[:100],
                "agent": agent_mode,
                "error": str(e),
            },
        )
        await db.commit()
        raise HTTPException(status_code=502, detail=f"AI service error: {e}")

    # Detect disclaimer presence
    has_disclaimer = "⚠️" in reply or "disclaimer" in reply.lower() or "tham khảo" in reply.lower()

    # ── 7. Log the turn ──────────────────────────────────────────────────
    tools_called_names = [tc.tool for tc in tool_results]
    log_entry = await _write_log(
        db, org_id, LogLevel.SUCCESS,
        f"Admin chat [{agent_mode}]: {current_user.email} — {body.message[:80]}",
        {
            "user_id": str(current_user.id),
            "user_email": current_user.email,
            "agent": agent_mode,
            "user_message": body.message,
            "assistant_reply": reply,
            "message_preview": body.message[:200],
            "reply_preview": reply[:200],
            "tools_called": tools_called_names,
            "kb_docs_used": len(kb_docs),
            "model_used": model_used,
            "tokens_input": getattr(llm_resp, "tokens_input", 0),
            "tokens_output": getattr(llm_resp, "tokens_output", 0),
            "feedback": None,
        },
    )
    await db.commit()

    return AdminChatResponse(
        reply=reply,
        agent_used=agent_mode,
        tools_called=tool_results,
        kb_docs_used=len(kb_docs),
        kb_sources=[
            KBDocSource(
                id=doc["id"],
                title=doc["title"],
                similarity=round(doc["similarity"], 4),
                tags=doc.get("tags", []),
                source_url=doc.get("source_url"),
            )
            for doc in kb_docs
        ],
        model_used=model_used,
        log_id=str(log_entry.id) if log_entry else None,
        has_disclaimer=has_disclaimer,
    )


@router.post("/stream")
async def admin_chat_stream(
    body: AdminChatRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """
    Admin assistant chat endpoint (ops + legal) with **streaming text response**.

    Stream format (Server-Sent Events):
    - `data: {"type":"content","text":"..."}`  — từng chunk nội dung
    - `data: {"type":"done", ...}`             — metadata + log_id sau khi hoàn tất
    - `data: {"type":"error","text":"..."}`    — nếu có lỗi
    """
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    calendar_answer = await _prepare_order_draft(body, db, org_id)
    if calendar_answer is None:
        calendar_answer = await _answer_from_order_queue(body, db, org_id, current_user)
    if calendar_answer is None:
        calendar_answer = await _answer_from_shop_report(body, db, org_id)
    if calendar_answer is None:
        calendar_answer = await _answer_from_tax_calendar(body, db, org_id, current_user)
    if calendar_answer is not None:
        async def calendar_events():
            yield f"data: {json.dumps({'type': 'content', 'text': calendar_answer.reply}, ensure_ascii=False)}\n\n"
            done = {"type": "done", **calendar_answer.model_dump(exclude={"reply"})}
            yield f"data: {json.dumps(done, ensure_ascii=False)}\n\n"

        return StreamingResponse(calendar_events(), media_type="text/event-stream", headers=_STREAM_HEADERS)

    # ── 1. Get chat key ────────────────────────────────────────────────────
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=org_id, decrypt=True
    )
    if not chat_keys:
        raise HTTPException(
            status_code=503,
            detail="No AI chat key configured for this organization",
        )
    chat_key = chat_keys[0]
    provider_val = (
        chat_key.provider.value
        if hasattr(chat_key.provider, "value")
        else str(chat_key.provider)
    )

    # ── 2. Auto-detect agent mode ─────────────────────────────────────────
    agent_mode = body.agent
    if agent_mode == "auto":
        agent_mode = await _detect_agent(body.message, chat_key, provider_val)

    # ── 3. Tool dispatch (ops only) ───────────────────────────────────────
    tool_results: List[ToolCallResult] = []
    tool_context_parts: List[str] = []

    if agent_mode == "ops":
        tools = _allowed_tools(current_user)
        tool_calls_requested = await _decide_tools(body.message, chat_key, provider_val, tools)
        executed, context_parts, _ = await execute_tool_calls(
            tool_calls=tool_calls_requested,
            tool_registry=tools,
            shared_kwargs={"db": db, "organization_id": org_id},
        )
        tool_results = [ToolCallResult(tool=e["tool"], result=e["result"]) for e in executed]
        tool_context_parts.extend(context_parts)

    # ── 4. KB RAG (scoped by agent) ───────────────────────────────────────
    kb_docs: List[Dict] = []
    kb_context = ""
    kb_tags = _KB_TAGS_LEGAL if agent_mode == "legal" else _KB_TAGS_OPS

    try:
        embedding_keys = await ApiKeyService.get_embedding_keys_by_priority(
            db=db, organization_id=org_id, decrypt=True
        )
        if embedding_keys:
            emb_key = embedding_keys[0]
            emb_provider = (
                emb_key.provider.value
                if hasattr(emb_key.provider, "value")
                else str(emb_key.provider)
            )
            embedding_service = EmbeddingService(
                provider=emb_provider,
                api_key=emb_key.key_plain,
                base_url=emb_key.base_url,
                model_name=emb_key.model_name,
            )
            kb_docs = await RAGEngine.search_knowledge_base(
                db=db,
                organization_id=org_id,
                query=body.message,
                top_k=4,
                similarity_threshold=0.45,
                embedding_service=embedding_service,
                tags_filter=kb_tags,
            )
            if kb_docs:
                parts = []
                for doc in kb_docs:
                    content_preview = doc["content"][:500] if doc["content"] else ""
                    source_info = ""
                    if doc.get("title"):
                        source_info = f"**Nguồn: {doc['title']}**\n"
                    parts.append(f"{source_info}{content_preview}")
                kb_context = "\n\n---\n\n".join(parts)
    except Exception as e:
        logger.warning("Admin KB RAG failed (stream): %s", e)

    # ── 5. Build system prompt ────────────────────────────────────────────
    if agent_mode == "legal":
        system_prompt = _LEGAL_SYSTEM_PROMPT.format(
            admin_name=current_user.full_name or current_user.email,
            admin_email=current_user.email,
        )
    else:
        system_prompt = _OPS_SYSTEM_PROMPT.format(
            admin_name=current_user.full_name or current_user.email,
            admin_email=current_user.email,
        )

    context_sections: List[str] = []
    if tool_context_parts:
        context_sections.append("## Dữ liệu từ hệ thống\n\n" + "\n\n".join(tool_context_parts))
    if kb_context:
        label = "## Tài liệu pháp lý liên quan" if agent_mode == "legal" else "## Tài liệu nội bộ liên quan"
        context_sections.append(f"{label}\n\n{kb_context}")

    if context_sections:
        system_prompt += "\n\n" + "\n\n".join(context_sections)

    system_prompt += "\nChỉ nêu ngày đến hạn trong lịch của khách thuê khi có dữ liệu Lịch thuế. Không suy đoán ngày hoặc thuế suất."
    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

    if body.history:
        for turn in body.history[-8:]:
            role = turn.get("role", "user")
            content = turn.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": body.message})

    async def event_generator():
        full_reply = ""
        tokens_input = 0
        tokens_output = 0
        model_used = chat_key.model_name or "gpt-4o-mini"

        try:
            # Stream from LLM
            async for chunk in llm_router.generate_stream(
                model=model_used,
                messages=messages,
                api_key=chat_key.key_plain,
                temperature=0.3,
                provider=chat_key.provider,
                base_url=chat_key.base_url,
            ):
                if chunk.get("type") == "content":
                    text = chunk.get("text", "")
                    if not text:
                        continue
                    full_reply += text
                    yield f"data: {json.dumps({'type': 'content', 'text': text}, ensure_ascii=False)}\n\n"
                elif chunk.get("type") == "done":
                    usage = chunk.get("usage") or {}
                    tokens_input = usage.get("tokens_input", 0)
                    tokens_output = usage.get("tokens_output", 0)

            # Detect disclaimer presence
            has_disclaimer = "⚠️" in full_reply or "disclaimer" in full_reply.lower() or "tham khảo" in full_reply.lower()

            # Log the turn (similar to non-stream endpoint)
            tools_called_names = [tc.tool for tc in tool_results]
            log_entry = await _write_log(
                db,
                org_id,
                LogLevel.SUCCESS,
                f"Admin chat stream [{agent_mode}]: {current_user.email} — {body.message[:80]}",
                {
                    "user_id": str(current_user.id),
                    "user_email": current_user.email,
                    "agent": agent_mode,
                    "user_message": body.message,
                    "assistant_reply": full_reply,
                    "message_preview": body.message[:200],
                    "reply_preview": full_reply[:200],
                    "tools_called": tools_called_names,
                    "kb_docs_used": len(kb_docs),
                    "model_used": model_used,
                    "tokens_input": tokens_input,
                    "tokens_output": tokens_output,
                    "feedback": None,
                },
            )
            await db.commit()

            done_payload = {
                "type": "done",
                "agent_used": agent_mode,
                "kb_docs_used": len(kb_docs),
                "kb_sources": [
                    {
                        "id": doc["id"],
                        "title": doc["title"],
                        "similarity": round(doc["similarity"], 4),
                        "tags": doc.get("tags", []),
                        "source_url": doc.get("source_url"),
                    }
                    for doc in kb_docs
                ],
                "model_used": model_used,
                "has_disclaimer": has_disclaimer,
                "log_id": str(log_entry.id) if log_entry else None,
                "tools_called": [tc.model_dump() for tc in tool_results],
            }
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"

        except Exception as e:  # noqa: BLE001
            logger.error("Admin chat LLM stream failed: %s", e)
            await _write_log(
                db,
                org_id,
                LogLevel.ERROR,
                f"Admin chat stream LLM lỗi: {str(e)[:200]}",
                {
                    "user_id": str(current_user.id),
                    "user_email": current_user.email,
                    "message_preview": body.message[:100],
                    "agent": agent_mode,
                    "error": str(e),
                },
            )
            await db.commit()
            error_payload = {"type": "error", "text": str(e)[:200]}
            yield f"data: {json.dumps(error_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=_STREAM_HEADERS,
    )


@router.get("/tools", summary="List available admin assistant tools")
async def list_admin_tools(
    current_user: User = Depends(require_auth),
) -> Dict[str, Any]:
    """Return the admin tool registry metadata."""
    _require_admin(current_user)
    return {
        name: {
            "description": meta["description"],
            "parameters": meta["parameters"],
            "required": meta["required"],
        }
        for name, meta in _allowed_tools(current_user).items()
    }


@router.post("/legal-ingestion/run", summary="Trigger legal ingestion manually")
async def run_legal_ingestion(
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    """Manually trigger legal ingestion pipeline for this organization."""
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.legal_ingestion import run_ingestion_for_org
    try:
        result = await run_ingestion_for_org(organization_id=org_id, db=db)
        return {"success": True, "result": result}
    except Exception as exc:
        logger.error("Legal ingestion API error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/legal-ingestion/status", summary="Get legal ingestion last run status")
async def legal_ingestion_status(
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    """Return status and stats of the last legal ingestion run."""
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.legal_ingestion import (
        get_ingestion_status,
        get_ingested_documents,
        get_pending_documents,
    )
    status = await get_ingestion_status(organization_id=org_id, db=db)
    documents = await get_ingested_documents(organization_id=org_id, db=db)
    pending_documents = await get_pending_documents(organization_id=org_id, db=db)
    return {
        **status,
        "documents": documents,
        "pending_documents": pending_documents,
        "total_documents": len(documents),
        "pending_total": len(pending_documents),
    }


@router.post("/legal-ingestion/review/{doc_id}/approve", summary="Approve pending legal document")
async def approve_legal_document(
    doc_id: UUID,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.legal_ingestion import approve_pending_document
    ok = await approve_pending_document(document_id=doc_id, organization_id=org_id, db=db)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu chờ duyệt")
    return {"success": True}


@router.post("/legal-ingestion/review/{doc_id}/reject", summary="Reject pending legal document")
async def reject_legal_document(
    doc_id: UUID,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.legal_ingestion import reject_pending_document
    ok = await reject_pending_document(document_id=doc_id, organization_id=org_id, db=db)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu chờ duyệt")
    return {"success": True}


@router.get("/anomaly-alerts", summary="Get recent anomaly alerts")
async def get_anomaly_alerts_endpoint(
    limit: int = 20,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Return recent anomaly alerts for this organization."""
    _require_admin(current_user)
    org_id: UUID = current_user.organization_id
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.anomaly_service import get_recent_alerts
    alerts = await get_recent_alerts(organization_id=org_id, db=db, limit=limit)
    return {"alerts": alerts, "total": len(alerts)}


@router.get("/reports/export", summary="Export report as PDF or CSV")
async def export_report(
    type: str = "sales",
    period: str = "this_month",
    format: str = "csv",
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Export admin report in PDF or CSV format.

    Args:
        type   : "sales" | "payroll" | "products"
        period : "today" | "this_week" | "last_week" | "this_month" | "last_month"
        format : "csv" | "pdf"
    """
    from fastapi.responses import Response
    _require_admin(current_user)
    org_id: UUID = current_user.organization_id
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    from app.services.report_export import export_report as do_export, REPORT_CONTENT_TYPES

    try:
        content, filename = await do_export(
            org_id=org_id,
            report_type=type,
            period=period,
            fmt=format,
            db=db,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error("Report export error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    content_type = REPORT_CONTENT_TYPES.get(format, "application/octet-stream")
    return Response(
        content=content,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/feedback", summary="Submit feedback for an admin-chat reply")
async def submit_feedback(
    body: AdminChatFeedbackRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    """Update the SystemLog entry for an admin-chat turn with user feedback."""
    _require_admin(current_user)

    from uuid import UUID as _UUID
    from sqlalchemy import select

    try:
        log_uuid = _UUID(body.log_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid log_id format")

    result = await db.execute(
        select(SystemLog).where(
            SystemLog.id == log_uuid,
            SystemLog.organization_id == org_id,
            SystemLog.log_type == LogType.ADMIN_CHAT.value,
        )
    )
    log_entry = result.scalar_one_or_none()

    if not log_entry:
        raise HTTPException(status_code=404, detail="Log entry not found")

    extra = dict(log_entry.extra_data or {})
    extra["feedback"] = {
        "rating": body.rating,
        "comment": body.comment,
        "rated_by": current_user.email,
    }
    log_entry.extra_data = extra
    await db.commit()

    return {"success": True, "log_id": body.log_id, "rating": body.rating}


# ─────────────────────────────────────────────────────────────────────────────
# Chat history
# ─────────────────────────────────────────────────────────────────────────────


class AdminChatHistoryItem(SchemaWithModelFields):
    id: str
    user_message: str
    assistant_reply: str
    agent: str
    tools_called: List[str] = []
    model_used: Optional[str] = None
    feedback: Optional[Dict[str, Any]] = None
    created_at: str


@router.get("/history", summary="Get admin chat history for current org")
async def get_admin_chat_history(
    limit: int = 30,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> List[AdminChatHistoryItem]:
    """Return the last `limit` admin-chat turns for the current organization."""
    from sqlalchemy import select, desc

    _require_admin(current_user)
    limit = min(max(limit, 1), 100)

    result = await db.execute(
        select(SystemLog)
        .where(
            SystemLog.organization_id == org_id,
            SystemLog.log_type == LogType.ADMIN_CHAT.value,
            SystemLog.level == LogLevel.SUCCESS.value,
        )
        .order_by(desc(SystemLog.created_at))
        .limit(limit)
    )
    logs = result.scalars().all()

    items: List[AdminChatHistoryItem] = []
    for log in reversed(logs):
        ed = log.extra_data or {}
        user_msg = ed.get("user_message") or ed.get("message_preview") or ""
        asst_reply = ed.get("assistant_reply") or ed.get("reply_preview") or ""
        if not user_msg and not asst_reply:
            continue
        items.append(
            AdminChatHistoryItem(
                id=str(log.id),
                user_message=user_msg,
                assistant_reply=asst_reply,
                agent=ed.get("agent", "ops"),
                tools_called=ed.get("tools_called") or [],
                model_used=ed.get("model_used"),
                feedback=ed.get("feedback"),
                created_at=log.created_at.isoformat() if log.created_at else "",
            )
        )
    return items
