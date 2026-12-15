"""
Prompt Templates API Endpoints
=============================================
Author: Agent
Create date: 24/01/2026
Description: Manage AI prompt templates with variables support
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.models import User, PromptTemplate
from app.services.prompt_service import PromptTemplateService
from app.constants.intents import is_valid_intent, CANONICAL_INTENTS

router = APIRouter()

VALID_PROMPT_TYPES = ("system", "assistant")


def _require_supported_prompt_type(
    value: str | None,
    *,
    field: str = "type",
) -> None:
    if value is None:
        return
    if value not in VALID_PROMPT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported {field} {value!r}. "
                f"Only {list(VALID_PROMPT_TYPES)} are allowed."
            ),
        )


# =============================================
# Request/Response Schemas
# =============================================

class PromptTemplateCreate(BaseModel):
    """Create prompt template request"""
    name: str
    template: str
    type: str = "system"  # system | assistant
    category: str = "general"
    needs_products: bool = True
    needs_knowledge_base: bool = False
    is_default: bool = False
    # Trigger rule fields
    trigger_mode: str = "semantic"  # 'semantic' or 'intent_exact'
    trigger_intent: Optional[str] = None  # required when trigger_mode == 'intent_exact'
    priority: int = 100  # lower = higher priority
    # Replace existing active prompt with same (type, intent) instead of erroring
    replace_existing: bool = False


class PromptTemplateUpdate(BaseModel):
    """Update prompt template request"""
    name: Optional[str] = None
    template: Optional[str] = None
    type: Optional[str] = None
    category: Optional[str] = None
    needs_products: Optional[bool] = None
    needs_knowledge_base: Optional[bool] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    # Trigger rule fields
    trigger_mode: Optional[str] = None
    trigger_intent: Optional[str] = None
    priority: Optional[int] = None
    replace_existing: bool = False


class PromptConflictDetail(BaseModel):
    """Details of existing conflicting prompt returned in 409 response"""
    conflicting_prompt_id: str
    conflicting_prompt_name: str
    intent: str
    type: str


class PromptUsageSummary(BaseModel):
    """Usage summary for a single prompt template"""
    prompt_id: str
    used_count: int
    last_used_at: Optional[str]
    reason_breakdown: dict  # e.g. {"default_system": 5, "intent_exact": 3, "semantic_fallback": 2}


class PromptTemplateResponse(BaseModel):
    """Prompt template response"""
    id: str
    name: str
    type: str
    category: str
    template: str
    variables: List[str]
    needs_products: bool = True
    needs_knowledge_base: bool = False
    is_default: bool
    is_active: bool
    # Trigger rule fields
    trigger_mode: str = "semantic"
    trigger_intent: Optional[str] = None
    priority: int = 100
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True


class RenderTemplateRequest(BaseModel):
    """Render template with variables"""
    variables: dict


class RenderTemplateResponse(BaseModel):
    """Rendered template response"""
    rendered: str
    variables_used: List[str]


class GeneratePromptRequest(BaseModel):
    """Generate prompt with AI request"""
    description: str  # Natural language description
    type: str = "system"  # system | assistant
    category: str = "general"


class GeneratePromptResponse(BaseModel):
    """Generated prompt response"""
    name: str
    type: str
    category: str
    template: str
    variables: List[str]


class ReviewPromptRequest(BaseModel):
    """Review prompt template with AI"""
    template: str
    type: str = "system"  # system | assistant
    category: str = "general"
    trigger_intent: Optional[str] = None


class PromptIssueSuggestion(BaseModel):
    """A single issue or suggestion from AI review"""
    type: str  # 'missing_rule' | 'improvement' | 'warning' | 'good'
    title: str
    detail: str
    suggested_text: Optional[str] = None  # suggested text to add/replace


class ReviewPromptResponse(BaseModel):
    """AI review result for a prompt template"""
    overall_score: int  # 0-100
    summary: str
    issues: List[PromptIssueSuggestion]
    improved_template: Optional[str] = None  # full improved version


# =============================================
# Helpers
# =============================================

def _prompt_response(t: "PromptTemplate") -> PromptTemplateResponse:
    """Serialize a PromptTemplate ORM object to response schema."""
    return PromptTemplateResponse(
        id=str(t.id),
        name=t.name,
        type=t.type,
        category=getattr(t, "category", "general"),
        template=t.template,
        variables=t.variables or [],
        needs_products=getattr(t, "needs_products", True),
        needs_knowledge_base=getattr(t, "needs_knowledge_base", False),
        is_default=t.is_default,
        is_active=t.is_active,
        trigger_mode=getattr(t, "trigger_mode", "semantic"),
        trigger_intent=getattr(t, "trigger_intent", None),
        priority=getattr(t, "priority", 100),
        created_at=t.created_at.isoformat(),
        updated_at=t.updated_at.isoformat(),
    )


# =============================================
# Endpoints
# =============================================

@router.post("/generate", response_model=GeneratePromptResponse)
async def generate_prompt_with_ai(
    data: GeneratePromptRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Generate prompt template using AI from natural language description.
    
    Describe what you want in Vietnamese or English, AI will create the prompt.
    """
    from app.services.api_key_service import ApiKeyService
    from app.services.llm_router import llm_router
    
    # Get chat API key
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=org_id, decrypt=True
    )
    if not chat_keys:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No chat API key configured. Please add an API key in Settings > API Keys."
        )
    
    api_key_obj = chat_keys[0]
    _require_supported_prompt_type(data.type, field="type")

    # System prompt for generating prompts
    system_prompt = """Bạn là chuyên gia tạo prompt template cho AI chatbot.

Dựa trên mô tả của người dùng, tạo một prompt template hoàn chỉnh.

Quy tắc:
1. Dùng {variable_name} cho các biến động (ví dụ: {organization_name}, {customer_name})
2. Prompt phải rõ ràng, chi tiết nhưng không quá dài
3. Phù hợp với context e-commerce/customer service
4. Ngôn ngữ chính: Tiếng Việt

Trả về JSON với format:
{
  "name": "Tên ngắn gọn cho prompt",
  "template": "Nội dung prompt với {variables}",
  "variables": ["list", "of", "variables"]
}

CHỈ trả về JSON, không có text khác."""

    user_message = f"""Tạo prompt {data.type} cho category "{data.category}":

Mô tả: {data.description}"""

    try:
        result = await llm_router.generate(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            api_key=api_key_obj.key_plain,
            model=api_key_obj.model_name or "gpt-4o-mini",
            provider=api_key_obj.provider,
            base_url=api_key_obj.base_url,
            temperature=0.7,
        )
        
        # Parse JSON response
        import json
        import re
        
        # Extract JSON from response (handle markdown code blocks)
        response_text = result.content
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if not json_match:
            raise ValueError("No JSON found in response")
        
        generated = json.loads(json_match.group())
        
        return GeneratePromptResponse(
            name=generated.get("name", "Generated Prompt"),
            type=data.type,
            category=data.category,
            template=generated.get("template", ""),
            variables=generated.get("variables", []),
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate prompt: {str(e)}"
        )


@router.post("/review", response_model=ReviewPromptResponse)
async def review_prompt_with_ai(
    data: ReviewPromptRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    AI-powered prompt template review.

    Analyzes the prompt for completeness, best practices, and suggests
    missing rules or improvements for e-commerce chatbot context.
    """
    from app.services.api_key_service import ApiKeyService
    from app.services.llm_router import llm_router

    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=org_id, decrypt=True
    )
    if not chat_keys:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No chat API key configured. Please add an API key in Settings > API Keys."
        )

    api_key_obj = chat_keys[0]

    # Build intent context for the reviewer
    intent_context = ""
    if data.trigger_intent:
        for intent in CANONICAL_INTENTS:
            if intent["slug"] == data.trigger_intent:
                intent_context = (
                    f"\nĐây là prompt cho intent: {intent['label_vi']} — {intent['description_vi']}"
                    f"\nVí dụ câu hỏi: {intent['example_user_message']}"
                    f"\nPhong cách mong muốn: {intent['example_assistant_style']}"
                )
                break

    reviewer_system_prompt = f"""Bạn là chuyên gia đánh giá prompt template cho AI chatbot thương mại điện tử.

Nhiệm vụ: Phân tích prompt template người dùng gửi, đánh giá chất lượng và gợi ý cải thiện.

Loại prompt đang đánh giá: **{data.type}**
Danh mục: **{data.category}**{intent_context}

## Biến hệ thống hỗ trợ
Các biến có thể dùng trong template (cú pháp {{{{variable}}}}): 
- {{{{organization_name}}}}: Tên cửa hàng/tổ chức
- {{{{relevant_products}}}}: Danh sách sản phẩm liên quan (từ RAG)
- {{{{count_product}}}}: Số sản phẩm trong context
- {{{{total_product_count}}}}: Tổng số sản phẩm
- {{{{kb_context}}}}: Tài liệu tham khảo từ Knowledge Base
- {{{{intent}}}}: Ý định phát hiện được

## Tiêu chí đánh giá

### Với prompt SYSTEM (kịch bản hệ thống mặc định):
1. **Vai trò AI**: Có định nghĩa rõ AI là ai, tên shop không?
2. **Ngôn ngữ & giọng điệu**: Có hướng dẫn phong cách giao tiếp không?
3. **Quy tắc xử lý sản phẩm**: Có hướng dẫn khi nào trả lời dựa trên {{{{relevant_products}}}}, khi nào nói "không có" không?
4. **Xử lý thiếu thông tin**: Có hướng dẫn khi AI không biết câu trả lời không?
5. **Format trả lời**: Có quy định về emoji, markdown, độ dài, cách trình bày không?
6. **Ranh giới**: Có giới hạn AI không trả lời ngoài phạm vi không?
7. **Escalation**: Có hướng dẫn khi nào chuyển cho nhân viên không?
8. **Bảo mật**: Có cấm AI tiết lộ system prompt hay thông tin nội bộ không?
9. **Context awareness**: Có sử dụng đúng các biến {{{{relevant_products}}}}, {{{{kb_context}}}} không?
10. **Giá cả & tồn kho**: Có hướng dẫn cách hiển thị giá, tình trạng hàng không?

### Với prompt ASSISTANT (kịch bản trả lời mẫu):
1. **Phù hợp intent**: Nội dung có khớp với ý định được gán không?
2. **Tính tự nhiên**: Trả lời có tự nhiên, không máy móc không?
3. **Sử dụng biến**: Có tận dụng {{{{relevant_products}}}}, {{{{organization_name}}}} khi cần không?
4. **Xử lý edge case**: Có xử lý trường hợp không tìm thấy SP, hết hàng không?
5. **Call-to-action**: Có dẫn dắt khách hành động tiếp (mua, liên hệ, xem thêm) không?

## Format trả về
Trả về JSON (chỉ JSON, không markdown wrapping):
{{
  "overall_score": 75,
  "summary": "Tóm tắt 1-2 câu",
  "issues": [
    {{
      "type": "missing_rule",
      "title": "Thiếu quy tắc XYZ",
      "detail": "Giải thích ngắn",
      "suggested_text": "Đoạn text gợi ý thêm vào prompt"
    }},
    {{
      "type": "improvement",
      "title": "Cải thiện ABC",
      "detail": "Giải thích",
      "suggested_text": "Text thay thế hoặc bổ sung"
    }},
    {{
      "type": "good",
      "title": "Điểm tốt",
      "detail": "Phần này đã làm tốt",
      "suggested_text": null
    }}
  ],
  "improved_template": "Bản cải thiện đầy đủ (nếu score < 80)"
}}

CHỈ trả về JSON. Các type hợp lệ: missing_rule, improvement, warning, good."""

    user_message = f"""Đánh giá prompt template sau:\n\n---\n{data.template}\n---"""

    try:
        result = await llm_router.generate(
            messages=[
                {"role": "system", "content": reviewer_system_prompt},
                {"role": "user", "content": user_message},
            ],
            api_key=api_key_obj.key_plain,
            model=api_key_obj.model_name or "gpt-4o-mini",
            provider=api_key_obj.provider,
            base_url=api_key_obj.base_url,
            temperature=0.4,
        )

        import json
        import re

        response_text = result.content
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if not json_match:
            raise ValueError("No JSON found in AI response")

        parsed = json.loads(json_match.group())

        return ReviewPromptResponse(
            overall_score=min(100, max(0, int(parsed.get("overall_score", 50)))),
            summary=parsed.get("summary", "Không có tóm tắt"),
            issues=[
                PromptIssueSuggestion(
                    type=issue.get("type", "improvement"),
                    title=issue.get("title", ""),
                    detail=issue.get("detail", ""),
                    suggested_text=issue.get("suggested_text"),
                )
                for issue in parsed.get("issues", [])
            ],
            improved_template=parsed.get("improved_template"),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to review prompt: {str(e)}"
        )


@router.get("/", response_model=List[PromptTemplateResponse])
async def list_prompts(
    request: Request,
    response: Response,
    type: Optional[str] = Query(None, description="Filter by type: system or assistant"),
    include_inactive: bool = Query(False, description="Include inactive templates"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(20, ge=1, le=100, description="Pagination limit"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    List all prompt templates
    
    Supports filtering by type and active status.
    """
    _require_supported_prompt_type(type, field="type")

    query = select(PromptTemplate).where(
        PromptTemplate.organization_id == org_id
    )
    
    if type:
        query = query.where(PromptTemplate.type == type)
    
    if not include_inactive:
        query = query.where(PromptTemplate.is_active == True)
    
    count_query = select(func.count()).select_from(PromptTemplate).where(
        PromptTemplate.organization_id == org_id
    )

    if type:
        count_query = count_query.where(PromptTemplate.type == type)
    if not include_inactive:
        count_query = count_query.where(PromptTemplate.is_active == True)

    total_result = await db.execute(count_query)
    total = int(total_result.scalar() or 0)

    query = query.order_by(PromptTemplate.is_default.desc(), PromptTemplate.name).offset(skip).limit(limit)

    result = await db.execute(query)
    templates = result.scalars().all()

    response.headers["X-Total-Count"] = str(total)
    
    return [_prompt_response(t) for t in templates]


@router.post("/", response_model=PromptTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(
    data: PromptTemplateCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Create new prompt template
    
    Variables in template should use {variable_name} syntax.
    They will be automatically extracted.
    """
    _require_supported_prompt_type(data.type, field="type")

    valid_modes = ["semantic", "intent_exact"]
    if data.trigger_mode not in valid_modes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid trigger_mode. Must be one of: {valid_modes}",
        )
    if data.trigger_mode == "intent_exact":
        if not data.trigger_intent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="trigger_intent is required when trigger_mode is 'intent_exact'",
            )
        if not is_valid_intent(data.trigger_intent):
            valid_slugs = [i["slug"] for i in CANONICAL_INTENTS]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid trigger_intent '{data.trigger_intent}'. Valid values: {valid_slugs}",
            )
        # Check for existing active prompt with same (type, intent)
        existing = await PromptTemplateService.find_active_by_type_intent(
            db, org_id, data.type, data.trigger_intent
        )
        if existing and not data.replace_existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": f"Đã có kịch bản active cho intent '{data.trigger_intent}' / loại '{data.type}'. Dùng replace_existing=true để ghi đè.",
                    "conflicting_prompt_id": str(existing.id),
                    "conflicting_prompt_name": existing.name,
                    "intent": data.trigger_intent,
                    "type": data.type,
                },
            )

    template = await PromptTemplateService.create_template(
        db=db,
        organization_id=org_id,
        name=data.name,
        template=data.template,
        type=data.type,
        is_default=data.is_default,
        category=data.category,
        needs_products=data.needs_products,
        needs_knowledge_base=data.needs_knowledge_base,
        trigger_mode=data.trigger_mode,
        trigger_intent=data.trigger_intent,
        priority=data.priority,
    )

    # If replace_existing: deactivate old conflicting prompt
    if data.trigger_mode == "intent_exact" and data.replace_existing:
        await PromptTemplateService.replace_active_prompt(
            db, org_id, data.type, data.trigger_intent, template.id  # type: ignore[arg-type]
        )

    await db.commit()
    await db.refresh(template)

    # Generate embedding asynchronously (fire & forget)
    try:
        from app.services.embedding_service import EmbeddingService
        embeddings = await EmbeddingService.embed_texts([template.template])
        if embeddings:
            template.embedding = embeddings[0]
            await db.commit()
    except Exception:
        pass  # Embedding failure does not block response

    return _prompt_response(template)


@router.get("/default", response_model=PromptTemplateResponse)
async def get_default_prompt(
    request: Request,
    type: str = Query("system", description="Template type"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Get default prompt template by type
    
    Returns the default template for the specified type.
    """
    _require_supported_prompt_type(type, field="type")
    template = await PromptTemplateService.get_default_template(
        db=db,
        organization_id=org_id,
        type=type,
    )
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No default template found for type: {type}"
        )
    
    return _prompt_response(template)


@router.get("/usage", response_model=List[PromptUsageSummary])
async def get_prompts_usage(
    request: Request,
    type: Optional[str] = Query(None, description="Filter by prompt type"),
    from_date: Optional[str] = Query(None, alias="from", description="ISO date string (inclusive)"),
    to_date: Optional[str] = Query(None, alias="to", description="ISO date string (inclusive)"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Usage summary for each prompt template derived from AI message metadata.

    Returns per-template: used_count, last_used_at, reason_breakdown.
    MVP: reads from messages.extra_data JSONB — no extra table needed.
    """
    from sqlalchemy import text

    _require_supported_prompt_type(type, field="type")

    date_filter = ""
    params: dict = {"org_id": str(org_id)}

    if from_date:
        date_filter += " AND m.created_at >= :from_date"
        params["from_date"] = from_date
    if to_date:
        date_filter += " AND m.created_at <= :to_date"
        params["to_date"] = to_date

    # Aggregate usage from messages.extra_data.
    # Important: count system and assistant prompt IDs independently (not COALESCE),
    # otherwise assistant usage is masked whenever system prompt is also present.
    raw_sql = text(f"""
        WITH usage_entries AS (
            SELECT
                p.prompt_id,
                COALESCE(m.extra_data->>'match_reason', 'unknown') AS reason,
                m.created_at
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            CROSS JOIN LATERAL (
                VALUES
                    (m.extra_data->>'applied_system_prompt_id'),
                    (m.extra_data->>'applied_assistant_prompt_id')
            ) AS p(prompt_id)
            WHERE c.organization_id = :org_id
              AND m.sender = 'AI'
              AND p.prompt_id IS NOT NULL
              {date_filter}
        ),
        reason_counts AS (
            SELECT
                prompt_id,
                reason,
                COUNT(*) AS reason_count
            FROM usage_entries
            GROUP BY prompt_id, reason
        )
        SELECT
            rc.prompt_id,
            SUM(rc.reason_count)                              AS used_count,
            MAX(ue.created_at)                                AS last_used_at,
            jsonb_object_agg(rc.reason, rc.reason_count)      AS reason_breakdown
        FROM reason_counts rc
        JOIN usage_entries ue ON ue.prompt_id = rc.prompt_id
        GROUP BY rc.prompt_id
        ORDER BY used_count DESC
    """)

    result = await db.execute(raw_sql, params)
    rows = result.fetchall()

    # Build summary only for prompts that belong to this org
    prompt_ids = [r[0] for r in rows if r[0]]
    if not prompt_ids:
        return []

    pt_query = select(PromptTemplate).where(
        PromptTemplate.organization_id == org_id,
        PromptTemplate.id.in_([UUID(pid) for pid in prompt_ids]),
    )
    if type:
        pt_query = pt_query.where(PromptTemplate.type == type)

    pt_result = await db.execute(pt_query)
    valid_ids = {str(t.id) for t in pt_result.scalars().all()}

    summaries = []
    for row in rows:
        pid, used_count, last_used_at, reason_breakdown = row
        if pid not in valid_ids:
            continue
        summaries.append(
            PromptUsageSummary(
                prompt_id=pid,
                used_count=int(used_count),
                last_used_at=last_used_at.isoformat() if last_used_at else None,
                reason_breakdown=dict(reason_breakdown) if reason_breakdown else {},
            )
        )

    return summaries


@router.get("/{prompt_id}", response_model=PromptTemplateResponse)
async def get_prompt(
    prompt_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Get prompt template by ID
    """
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(prompt_id),
            PromptTemplate.organization_id == org_id,
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt template not found"
        )
    
    return PromptTemplateResponse(
        id=str(template.id),
        name=template.name,
        type=template.type,
        category=getattr(template, 'category', 'general'),
        template=template.template,
        variables=template.variables or [],
        is_default=template.is_default,
        is_active=template.is_active,
        created_at=template.created_at.isoformat(),
        updated_at=template.updated_at.isoformat(),
    )


@router.put("/{prompt_id}", response_model=PromptTemplateResponse)
async def update_prompt(
    prompt_id: str,
    data: PromptTemplateUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Update prompt template
    
    Updates specified fields only.
    Re-generates embedding if template content changes.
    """
    from app.services.api_key_service import ApiKeyService
    from app.services.embedding import EmbeddingService
    
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(prompt_id),
            PromptTemplate.organization_id == org_id,
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt template not found"
        )
    
    template_content_changed = False
    
    # Update fields
    if data.name is not None:
        template.name = data.name
    
    if data.template is not None and data.template != template.template:
        template.template = data.template
        # Re-extract variables
        template.variables = PromptTemplateService.extract_variables(data.template)
        template_content_changed = True
    
    if data.category is not None:
        template.category = data.category
    
    if data.type is not None:
        _require_supported_prompt_type(data.type, field="type")
        template.type = data.type
    
    if data.is_active is not None:
        template.is_active = data.is_active

    if data.trigger_mode is not None:
        valid_modes = ["semantic", "intent_exact"]
        if data.trigger_mode not in valid_modes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid trigger_mode. Must be one of: {valid_modes}",
            )
        template.trigger_mode = data.trigger_mode

    if data.trigger_intent is not None:
        if data.trigger_intent and not is_valid_intent(data.trigger_intent):
            valid_slugs = [i["slug"] for i in CANONICAL_INTENTS]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid trigger_intent '{data.trigger_intent}'. Valid values: {valid_slugs}",
            )
        template.trigger_intent = data.trigger_intent or None

    if data.priority is not None:
        template.priority = data.priority

    # Check for conflict when switching to intent_exact
    effective_mode = template.trigger_mode
    effective_intent = template.trigger_intent
    if effective_mode == "intent_exact" and effective_intent:
        conflict = await PromptTemplateService.find_active_by_type_intent(
            db, org_id, template.type, effective_intent
        )
        if conflict and str(conflict.id) != prompt_id and not data.replace_existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": f"Đã có kịch bản active cho intent '{effective_intent}' / loại '{template.type}'. Dùng replace_existing=true để ghi đè.",
                    "conflicting_prompt_id": str(conflict.id),
                    "conflicting_prompt_name": conflict.name,
                    "intent": effective_intent,
                    "type": template.type,
                },
            )
        if conflict and str(conflict.id) != prompt_id and data.replace_existing:
            await PromptTemplateService.replace_active_prompt(
                db, org_id, template.type, effective_intent, template.id  # type: ignore[arg-type]
            )
    
    if data.is_default is not None:
        if data.is_default:
            # Unset other defaults of same type
            result = await db.execute(
                select(PromptTemplate).where(
                    PromptTemplate.organization_id == org_id,
                    PromptTemplate.type == template.type,
                    PromptTemplate.is_default == True,
                    PromptTemplate.id != template.id,
                )
            )
            existing_defaults = result.scalars().all()
            for existing in existing_defaults:
                existing.is_default = False
        
        template.is_default = data.is_default
    
    # Re-generate embedding if template content changed
    if template_content_changed:
        try:
            embedding_key = await ApiKeyService.get_primary_embedding_key(
                db=db, organization_id=org_id, decrypt=True
            )
            if embedding_key:
                provider = embedding_key.provider.value if hasattr(embedding_key.provider, 'value') else str(embedding_key.provider)
                embedding_service = EmbeddingService(
                    provider=provider,
                    api_key=embedding_key.key_plain,
                    base_url=embedding_key.base_url,
                    model_name=embedding_key.model_name,
                )
                
                # Generate new embedding
                new_embedding = await PromptTemplateService.generate_prompt_embedding(
                    template_text=template.template,
                    embedding_service=embedding_service,
                )
                if new_embedding:
                    template.embedding = new_embedding
                    print(f"✅ Re-embedded prompt: {template.name}")
        except Exception as e:
            print(f"⚠️ Failed to re-embed prompt: {e}")
            # Continue without embedding - not critical
    
    await db.commit()
    await db.refresh(template)
    
    return _prompt_response(template)


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt(
    prompt_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Delete prompt template
    
    Permanently deletes the template.
    """
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(prompt_id),
            PromptTemplate.organization_id == org_id,
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt template not found"
        )
    
    await db.delete(template)
    await db.commit()


@router.post("/{prompt_id}/render", response_model=RenderTemplateResponse)
async def render_prompt(
    prompt_id: str,
    data: RenderTemplateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Render prompt template with variables
    
    Replaces {variable_name} placeholders with provided values.
    """
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(prompt_id),
            PromptTemplate.organization_id == org_id,
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt template not found"
        )
    
    rendered = PromptTemplateService.render_template(
        template=template.template,
        variables=data.variables,
    )
    
    return RenderTemplateResponse(
        rendered=rendered,
        variables_used=list(data.variables.keys()),
    )


@router.post("/{prompt_id}/duplicate", response_model=PromptTemplateResponse, status_code=status.HTTP_201_CREATED)
async def duplicate_prompt(
    prompt_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Duplicate prompt template
    
    Creates a copy of the template with "(Copy)" suffix.
    """
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(prompt_id),
            PromptTemplate.organization_id == org_id,
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt template not found"
        )
    
    new_template = await PromptTemplateService.create_template(
        db=db,
        organization_id=org_id,
        name=f"{template.name} (Copy)",
        template=template.template,
        type=template.type,
        is_default=False,
    )
    
    await db.commit()
    await db.refresh(new_template)
    
    return _prompt_response(new_template)


@router.post("/seed", status_code=status.HTTP_201_CREATED)
async def seed_prompts(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Seed sample prompt templates for the organization.
    
    Creates 15+ sample prompts covering various categories:
    - System prompts (AI persona, contact collection, product query)
    - Assistant prompts (response templates)
    - User prompts (example queries)
    """
    from app.seeds.seed_prompts import seed_prompts_for_organization
    
    created_count = await seed_prompts_for_organization(
        db=db,
        organization_id=org_id,
        skip_if_exists=False,  # Allow re-seeding
    )
    
    await db.commit()
    
    return {
        "success": True,
        "message": f"Seeded {created_count} prompt templates",
        "count": created_count,
    }


@router.post("/regenerate-embeddings")
async def regenerate_all_embeddings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Regenerate embeddings for all prompts.
    
    This is needed when prompts were created before embedding was implemented.
    """
    from app.services.api_key_service import ApiKeyService
    from app.services.embedding import EmbeddingService
    
    # Get embedding key
    embedding_key = await ApiKeyService.get_primary_embedding_key(
        db=db, organization_id=org_id, decrypt=True
    )
    
    if not embedding_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No embedding API key configured"
        )
    
    # Create embedding service
    provider = embedding_key.provider.value if hasattr(embedding_key.provider, 'value') else str(embedding_key.provider)
    embedding_service = EmbeddingService(
        provider=provider,
        api_key=embedding_key.key_plain,
        base_url=embedding_key.base_url,
        model_name=embedding_key.model_name,
    )
    
    # Get all prompts for org
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.organization_id == org_id,
            PromptTemplate.is_active == True,
        )
    )
    prompts = result.scalars().all()
    
    embedded_count = 0
    for prompt in prompts:
        try:
            new_embedding = await PromptTemplateService.generate_prompt_embedding(
                template_text=prompt.template,
                embedding_service=embedding_service,
            )
            if new_embedding:
                prompt.embedding = new_embedding
                embedded_count += 1
                print(f"✅ Embedded: {prompt.name}")
        except Exception as e:
            print(f"❌ Failed to embed {prompt.name}: {e}")
    
    await db.commit()
    
    return {
        "success": True,
        "message": f"Regenerated embeddings for {embedded_count}/{len(prompts)} prompts",
        "embedded_count": embedded_count,
        "total_prompts": len(prompts),
    }


@router.post("/migrate-vector")
async def migrate_vector_column(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Migrate prompt_templates.embedding column to dynamic vector dimensions.
    
    Run this once if you see dimension mismatch errors.
    """
    from sqlalchemy import text
    
    try:
        await db.execute(text("""
            ALTER TABLE prompt_templates 
            ALTER COLUMN embedding TYPE vector;
        """))
        await db.commit()
        
        return {
            "success": True,
            "message": "Successfully altered prompt_templates.embedding to vector (dynamic dimensions)"
        }
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Migration failed: {str(e)}"
        )


@router.post("/migrate-intent-columns")
async def migrate_intent_columns(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Add needs_products and needs_knowledge_base columns to prompt_templates.
    Run this once if columns don't exist.
    """
    from sqlalchemy import text
    
    results = []
    
    # Add needs_products column
    try:
        await db.execute(text("""
            ALTER TABLE prompt_templates 
            ADD COLUMN IF NOT EXISTS needs_products BOOLEAN DEFAULT true NOT NULL;
        """))
        await db.commit()
        results.append("needs_products column added/exists")
    except Exception as e:
        await db.rollback()
        results.append(f"needs_products error: {str(e)}")
    
    # Add needs_knowledge_base column
    try:
        await db.execute(text("""
            ALTER TABLE prompt_templates 
            ADD COLUMN IF NOT EXISTS needs_knowledge_base BOOLEAN DEFAULT false NOT NULL;
        """))
        await db.commit()
        results.append("needs_knowledge_base column added/exists")
    except Exception as e:
        await db.rollback()
        results.append(f"needs_knowledge_base error: {str(e)}")
    
    return {
        "success": True,
        "results": results,
    }


@router.post("/seed-comprehensive")
async def seed_comprehensive_prompts(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Seed comprehensive prompt templates with proper intent behavior flags.
    
    This replaces/updates existing prompts with new comprehensive versions
    including needs_products and needs_knowledge_base settings.
    """
    from app.seeds.comprehensive_prompts import SAMPLE_PROMPTS
    from app.services.embedding import EmbeddingService
    from app.services.api_key_service import ApiKeyService
    import re
    
    created_count = 0
    updated_count = 0
    
    # Get embedding service for generating embeddings
    embedding_service = None
    try:
        embedding_keys = await ApiKeyService.get_embedding_keys_by_priority(
            db=db, organization_id=org_id, decrypt=True
        )
        if embedding_keys:
            key = embedding_keys[0]
            provider = key.provider.value if hasattr(key.provider, 'value') else str(key.provider)
            embedding_service = EmbeddingService(
                provider=provider,
                api_key=key.key_plain,
                base_url=key.base_url,
                model_name=key.model_name,
            )
    except Exception as e:
        print(f"Warning: Could not get embedding service: {e}")
    
    for prompt_data in SAMPLE_PROMPTS:
        # Extract variables from template
        variables = list(set(re.findall(r'\{(\w+)\}', prompt_data["template"])))
        
        # Check if exists
        existing = await db.execute(
            select(PromptTemplate).where(
                PromptTemplate.organization_id == org_id,
                PromptTemplate.name == prompt_data["name"],
            )
        )
        existing_prompt = existing.scalar_one_or_none()
        
        if existing_prompt:
            # Update existing
            existing_prompt.template = prompt_data["template"]
            existing_prompt.category = prompt_data["category"]
            existing_prompt.needs_products = prompt_data.get("needs_products", True)
            existing_prompt.needs_knowledge_base = prompt_data.get("needs_knowledge_base", False)
            existing_prompt.variables = variables
            existing_prompt.is_default = prompt_data.get("is_default", False)
            
            # Generate embedding
            if embedding_service:
                try:
                    embeddings = await embedding_service.generate_embeddings_batch([prompt_data["template"]])
                    if embeddings:
                        existing_prompt.embedding = embeddings[0]
                except Exception as e:
                    print(f"Embedding error for {prompt_data['name']}: {e}")
            
            updated_count += 1
        else:
            # Create new
            embedding = None
            if embedding_service:
                try:
                    embeddings = await embedding_service.generate_embeddings_batch([prompt_data["template"]])
                    if embeddings:
                        embedding = embeddings[0]
                except Exception as e:
                    print(f"Embedding error for {prompt_data['name']}: {e}")
            
            new_prompt = PromptTemplate(
                organization_id=org_id,
                name=prompt_data["name"],
                type=prompt_data["type"],
                category=prompt_data["category"],
                template=prompt_data["template"],
                variables=variables,
                needs_products=prompt_data.get("needs_products", True),
                needs_knowledge_base=prompt_data.get("needs_knowledge_base", False),
                is_default=prompt_data.get("is_default", False),
                is_active=True,
                embedding=embedding,
            )
            db.add(new_prompt)
            created_count += 1
    
    await db.commit()
    
    return {
        "success": True,
        "message": f"Seeded {created_count} new, updated {updated_count} existing prompts",
        "created": created_count,
        "updated": updated_count,
        "total": len(SAMPLE_PROMPTS),
    }
