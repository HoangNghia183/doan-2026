"""Staff Chat API - Internal chat channel for staff assistant

Provides an authenticated, internal chat endpoint for staff to query:
  - Their work schedule and shifts
  - Deadline status for shift registration
  - Swap request status
  - Available shifts for next week
  - Staff policies and onboarding knowledge (via KB tags: staff, policy, onboarding)

Auth: Bearer JWT token required (require_auth dependency)
Scope: KB search is restricted to staff-tagged documents
Tool dispatch: STAFF_TOOLS registry
Logging: every chat turn written to SystemLog (log_type=staff-chat)
Feedback: POST /feedback to submit thumbs up/down + comment per reply
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.kb_tags import STAFF_KB_TAGS
from app.core.auth import require_auth
from app.config import APP_AUTHOR, APP_AUTHOR_SHORT
from app.db.database import get_db
from app.models import User
from app.models.system_log import LogLevel, LogType, SystemLog
from app.services.api_key_service import ApiKeyService
from app.services.embedding import EmbeddingService
from app.services.llm_router import llm_router
from app.services.rag_engine import RAGEngine
from app.services.staff_tools import STAFF_TOOLS
from app.services.tool_runtime import decide_tools_with_llm, execute_tool_calls

logger = logging.getLogger(__name__)

router = APIRouter()

# ─────────────────────────────────────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────────────────────────────────────

class StaffChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, str]]] = None  # [{"role": "user"|"assistant", "content": "..."}]


class ToolCallResult(BaseModel):
    tool: str
    result: Dict[str, Any]


class KBDocSource(BaseModel):
    id: str
    title: str
    similarity: float
    tags: List[str] = []
    source_url: Optional[str] = None


class StaffChatResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    reply: str
    tools_called: List[ToolCallResult] = []
    kb_docs_used: int = 0
    kb_sources: List[KBDocSource] = []
    model_used: Optional[str] = None
    log_id: Optional[str] = None
    author: str = APP_AUTHOR
    powered_by: str = f"{APP_AUTHOR_SHORT} AI Chatbot"


class StaffChatFeedbackRequest(BaseModel):
    """Feedback on a single staff-chat reply."""
    log_id: str = Field(..., description="ID of the SystemLog entry returned by /staff-chat")
    rating: Literal["up", "down"] = Field(..., description="thumbs up or down")
    comment: Optional[str] = Field(None, max_length=500, description="Optional free-text comment")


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
    """Write a STAFF_CHAT log entry and flush it (non-blocking on error)."""
    try:
        log = SystemLog(
            organization_id=organization_id,
            log_type=LogType.STAFF_CHAT.value,
            level=level.value,
            message=message,
            extra_data=extra_data or {},
        )
        db.add(log)
        await db.flush()  # get log.id without full commit
        return log
    except Exception as exc:
        logger.warning("Failed to write staff-chat log: %s", exc)
        return None


# ─────────────────────────────────────────────────────────────────────────────
# System prompt builder
# ─────────────────────────────────────────────────────────────────────────────

_STAFF_SYSTEM_PROMPT = """Bạn là trợ lý nội bộ cho nhân viên (staff assistant).
Trọng tâm của bạn:
- Tra cứu quy định, hướng dẫn nội bộ, onboarding, SOP, chính sách (qua tài liệu KB)
- Thống kê hội thoại khách mà nhân viên này được gán / đã hỗ trợ (qua tool dữ liệu)

Bạn cũng có thể hỗ trợ thêm khi nhân viên hỏi rõ: lịch ca, hạn đăng ký ca, đổi ca, đơn nghỉ, chấm công — chỉ dùng tool tương ứng khi câu hỏi đi vào các chủ đề đó.

Nguyên tắc trả lời:
- Luôn trả lời bằng tiếng Việt, ngắn gọn, rõ ràng
- Ưu tiên dữ liệu từ tools (thống kê hội thoại, lịch, v.v.) và nội dung KB khi tra cứu quy định
- Không tự bịa số liệu; nếu không có dữ liệu từ tool, nói rõ
- Với thao tác lịch/ca, có thể nhắc nhân viên dùng các trang lịch trong hệ thống nếu cần

Hiện tại bạn đang trò chuyện với: {staff_name} ({staff_email})
"""

# ─────────────────────────────────────────────────────────────────────────────
# Helper: call LLM for tool decision
# ─────────────────────────────────────────────────────────────────────────────

async def _decide_tools(
    message: str,
    chat_key,
    provider: str,
) -> List[Dict[str, Any]]:
    """Ask LLM to decide which tools to call based on user message."""
    return await decide_tools_with_llm(
        message=message,
        tool_registry=STAFF_TOOLS,
        chat_key=chat_key,
        provider=provider,
        decision_instruction=(
            "Ưu tiên get_my_conversation_support_stats khi hỏi thống kê/số hội thoại đã hỗ trợ. "
            "Chỉ gọi tool lịch/ca/nghỉ/chấm công khi câu hỏi rõ về các chủ đề đó. "
            "Câu hỏi quy định/SOP: có thể tools=[] và dùng ngữ cảnh KB trong prompt."
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Endpoint
# ─────────────────────────────────────────────────────────────────────────────

@router.post("", response_model=StaffChatResponse)
async def staff_chat(
    body: StaffChatRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
) -> StaffChatResponse:
    """
    Internal staff assistant chat endpoint.

    Flow:
    1. Decide which staff tools to call (via LLM)
    2. Execute tools to fetch live scheduling data
    3. Retrieve staff-tagged KB docs (RAG)
    4. Build final answer with full context
    """
    org_id: UUID = current_user.organization_id
    if not org_id:
        raise HTTPException(status_code=400, detail="Người dùng không thuộc tổ chức nào")

    # ── 1. Get chat keys ──────────────────────────────────────────────────────
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=org_id, decrypt=True
    )
    if not chat_keys:
        raise HTTPException(
            status_code=503,
            detail="No AI chat key configured for this organization",
        )
    chat_key = chat_keys[0]
    provider_val = chat_key.provider.value if hasattr(chat_key.provider, "value") else str(chat_key.provider)

    # ── 2. Tool dispatch ─────────────────────────────────────────────────────
    tool_calls_requested = await _decide_tools(body.message, chat_key, provider_val)

    tool_results: List[ToolCallResult] = []
    tool_context_parts: List[str] = []

    executed, context_parts, _ = await execute_tool_calls(
        tool_calls=tool_calls_requested,
        tool_registry=STAFF_TOOLS,
        shared_kwargs={
            "db": db,
            "user_id": current_user.id,
            "organization_id": org_id,
        },
    )
    tool_results = [ToolCallResult(tool=e["tool"], result=e["result"]) for e in executed]
    tool_context_parts.extend(context_parts)

    # ── 3. KB RAG (staff-scoped) ─────────────────────────────────────────────
    kb_docs: List[Dict] = []
    kb_context = ""

    try:
        embedding_keys = await ApiKeyService.get_embedding_keys_by_priority(
            db=db, organization_id=org_id, decrypt=True
        )
        if embedding_keys:
            emb_key = embedding_keys[0]
            emb_provider = emb_key.provider.value if hasattr(emb_key.provider, "value") else str(emb_key.provider)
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
                top_k=3,
                similarity_threshold=0.45,
                embedding_service=embedding_service,
                tags_filter=list(STAFF_KB_TAGS),
            )
            if kb_docs:
                parts = []
                for doc in kb_docs:
                    content_preview = doc["content"][:400] if doc["content"] else ""
                    parts.append(f"**{doc['title']}**\n{content_preview}")
                kb_context = "\n\n".join(parts)
    except Exception as e:
        logger.warning("Staff KB RAG failed: %s", e)

    # ── 4. Build final prompt and call LLM ───────────────────────────────────
    system_prompt = _STAFF_SYSTEM_PROMPT.format(
        staff_name=current_user.full_name or current_user.email,
        staff_email=current_user.email,
    )

    # Inject tool results and KB into system context
    context_sections: List[str] = []
    if tool_context_parts:
        context_sections.append("## Dữ liệu từ hệ thống\n\n" + "\n\n".join(tool_context_parts))
    if kb_context:
        context_sections.append("## Tài liệu nội bộ liên quan\n\n" + kb_context)

    if context_sections:
        system_prompt += "\n\n" + "\n\n".join(context_sections)

    # Build message list
    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

    # Add conversation history (last 8 turns)
    if body.history:
        for turn in body.history[-8:]:
            role = turn.get("role", "user")
            content = turn.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": body.message})

    try:
        llm_resp = await llm_router.chat_completion(
            provider=provider_val,
            api_key=chat_key.key_plain,
            model=chat_key.model_name or "gpt-4o-mini",
            base_url=chat_key.base_url,
            messages=messages,
            temperature=0.4,
            max_tokens=1024,
        )
        reply = llm_resp.content
        model_used = llm_resp.model
    except Exception as e:
        logger.error("Staff chat LLM call failed: %s", e)
        # Log the error before raising
        await _write_log(
            db, org_id, LogLevel.ERROR,
            f"Staff chat LLM lỗi: {str(e)[:200]}",
            {
                "user_id": str(current_user.id),
                "user_email": current_user.email,
                "message_preview": body.message[:100],
                "error": str(e),
            },
        )
        await db.commit()
        raise HTTPException(status_code=502, detail=f"AI service error: {e}")

    # ── 5. Log the successful turn ────────────────────────────────────────────
    tools_called_names = [tc.tool for tc in tool_results]
    log_entry = await _write_log(
        db, org_id, LogLevel.SUCCESS,
        f"Staff chat: {current_user.email} — {body.message[:80]}",
        {
            "user_id": str(current_user.id),
            "user_email": current_user.email,
            "message_preview": body.message[:200],
            "reply_preview": reply[:200],
            "tools_called": tools_called_names,
            "kb_docs_used": len(kb_docs),
            "model_used": model_used,
            "tokens_input": getattr(llm_resp, "tokens_input", 0),
            "tokens_output": getattr(llm_resp, "tokens_output", 0),
            "feedback": None,  # will be updated by /feedback endpoint
        },
    )
    await db.commit()

    return StaffChatResponse(
        reply=reply,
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
    )


@router.get("/tools", summary="List available staff assistant tools")
async def list_staff_tools(
    current_user: User = Depends(require_auth),
) -> Dict[str, Any]:
    """Return the staff tool registry metadata (without fn callables)."""
    return {
        name: {
            "description": meta["description"],
            "parameters": meta["parameters"],
            "required": meta["required"],
        }
        for name, meta in STAFF_TOOLS.items()
    }


@router.post("/feedback", summary="Submit feedback for a staff-chat reply")
async def submit_feedback(
    body: StaffChatFeedbackRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Update the SystemLog entry for a staff-chat turn with user feedback.

    The frontend passes the `log_id` returned by POST /staff-chat, along with
    a rating ("up" or "down") and an optional comment. The feedback is merged
    into the log's `extra_data` so analysts can review reply quality.
    """
    from uuid import UUID as _UUID
    from sqlalchemy import select

    # Validate log_id
    try:
        log_uuid = _UUID(body.log_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid log_id format")

    result = await db.execute(
        select(SystemLog).where(
            SystemLog.id == log_uuid,
            SystemLog.organization_id == current_user.organization_id,
            SystemLog.log_type == LogType.STAFF_CHAT.value,
        )
    )
    log_entry = result.scalar_one_or_none()

    if not log_entry:
        raise HTTPException(status_code=404, detail="Log entry not found")

    # Merge feedback into extra_data
    extra = dict(log_entry.extra_data or {})
    extra["feedback"] = {
        "rating": body.rating,
        "comment": body.comment,
        "rated_by": current_user.email,
    }
    log_entry.extra_data = extra
    await db.commit()

    logger.info(
        "Staff chat feedback: log=%s rating=%s user=%s",
        body.log_id, body.rating, current_user.email,
    )
    return {"success": True, "log_id": body.log_id, "rating": body.rating}
