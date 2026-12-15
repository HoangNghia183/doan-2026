"""
FAQ Suggestions API Endpoints
=============================================
Author: Agent
Create date: 08/03/2026
Description: Admin endpoints to view, approve, or dismiss AI-generated FAQ suggestions
=============================================
"""
from html import escape
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.models import CannedResponse, FAQSuggestion, KBDocument, User
from app.models.user import TENANT_ADMIN_ROLES
from app.services.faq_generator import (
    FAQConfigurationError,
    FAQGenerationError,
    generate_faq_suggestions,
)

router = APIRouter(prefix="/admin/faq-suggestions", tags=["FAQ Suggestions"])


# =============================================
# Schemas
# =============================================

FAQStatus = Literal["pending", "approved", "dismissed"]


class FAQSuggestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question: str
    suggested_answer: str
    frequency: int
    cluster_questions: list[str]
    status: FAQStatus


class FAQApproveRequest(BaseModel):
    target: Literal["kb", "canned_response"] = "kb"
    title: str | None = Field(default=None, max_length=255)
    edited_question: str | None = Field(default=None, max_length=255)
    edited_answer: str | None = Field(default=None, max_length=16000)


class FAQRegenerationResponse(BaseModel):
    generated_count: int
    suggestions: list[FAQSuggestionResponse]


# =============================================
# Endpoints
# =============================================

def _require_admin(current_user: User) -> None:
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")


async def _list_suggestions(db: AsyncSession, org_id: UUID, status: FAQStatus | None = None):
    query = select(FAQSuggestion).where(FAQSuggestion.organization_id == org_id)
    if status:
        query = query.where(FAQSuggestion.status == status)
    return (await db.scalars(query.order_by(FAQSuggestion.frequency.desc(), FAQSuggestion.id))).all()


async def _get_pending_suggestion(db: AsyncSession, org_id: UUID, suggestion_id: UUID):
    suggestion = await db.scalar(select(FAQSuggestion).where(
        FAQSuggestion.organization_id == org_id,
        FAQSuggestion.id == suggestion_id,
    ).with_for_update())
    if suggestion is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy gợi ý")
    if suggestion.status != "pending":
        raise HTTPException(status_code=409, detail="Gợi ý này đã được xử lý")
    return suggestion


@router.get("", response_model=list[FAQSuggestionResponse])
@router.get("/", response_model=list[FAQSuggestionResponse], include_in_schema=False)
async def list_faq_suggestions(
    status: FAQStatus | None = None,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    _require_admin(current_user)
    return await _list_suggestions(db, org_id, status)


@router.post("/regenerate", response_model=FAQRegenerationResponse)
async def regenerate_faq_suggestions(
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    _require_admin(current_user)
    try:
        generated = await generate_faq_suggestions(db, org_id)
    except FAQConfigurationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FAQGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"generated_count": len(generated), "suggestions": await _list_suggestions(db, org_id)}


@router.post("/{suggestion_id}/approve", response_model=dict)
async def approve_faq_suggestion(
    suggestion_id: UUID,
    data: FAQApproveRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Approve a FAQ suggestion and add it to the Knowledge Base or Canned Responses.
    """
    _require_admin(current_user)

    suggestion = await _get_pending_suggestion(db, org_id, suggestion_id)
    question = (data.edited_question if data.edited_question is not None else suggestion.question).strip()
    answer = (data.edited_answer if data.edited_answer is not None else suggestion.suggested_answer).strip()
    title = (data.title if data.title is not None else question[:255]).strip()
    if not question or not answer or not title:
        raise HTTPException(status_code=422, detail="Nhập câu hỏi và câu trả lời trước khi duyệt")

    if data.target == "kb":
        # Add to KBDocument (with embedding so RAG can retrieve it)
        from app.services.embedding import get_embedding_service
        from app.services.knowledge_base_service import kb_text_for_embedding

        try:
            emb = await get_embedding_service(db, org_id)
            vector = await emb.generate_embedding(kb_text_for_embedding(title, answer))
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Không thể lập chỉ mục FAQ. Hãy kiểm tra khóa Embedding rồi thử lại.") from exc

        formatted_answer = escape(answer).replace("\n", "<br>")
        target = KBDocument(
            organization_id=org_id,
            title=title,
            content=f"<p><strong>{escape(question)}</strong></p><p>{formatted_answer}</p>",
            tags=["faq", "auto-generated", "customer"],
            embedding=vector,
        )
        target_type = "kb_document"
    else:
        target = CannedResponse(
            organization_id=org_id,
            shortcut=f"/faq-{suggestion.id.hex}",
            title=title,
            content=answer,
            tags=["faq", "auto-generated"],
        )
        target_type = "canned_response"

    db.add(target)
    suggestion.question = question
    suggestion.suggested_answer = answer
    suggestion.status = "approved"
    await db.flush()
    target_id = str(target.id)
    await db.commit()

    return {
        "message": "FAQ suggestion approved",
        "suggestion_id": suggestion_id,
        "target_type": target_type,
        "target_id": target_id,
    }


@router.post("/{suggestion_id}/dismiss", response_model=dict)
async def dismiss_faq_suggestion(
    suggestion_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Dismiss a FAQ suggestion (mark as irrelevant)."""
    _require_admin(current_user)

    suggestion = await _get_pending_suggestion(db, org_id, suggestion_id)
    suggestion.status = "dismissed"
    await db.commit()
    return {"message": "Suggestion dismissed", "suggestion_id": suggestion_id}
