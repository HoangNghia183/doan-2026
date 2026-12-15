"""
Pytest configuration and fixtures for chatbot API tests.

Uses httpx.AsyncClient with FastAPI TestClient pattern.
Mocks database session and external services (LLM, Embedding).
"""
import sys
import os
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Ensure backend root is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ---------------------------------------------------------------------------
# Fake models — lightweight stand-ins used when we don't need a real database
# ---------------------------------------------------------------------------

class FakeOrganization:
    """Minimal Organization stub."""
    def __init__(self, org_id=None, name="Test Organization", slug="test-org"):
        self.id = org_id or uuid.uuid4()
        self.name = name
        self.slug = slug


class FakeConversation:
    """Minimal Conversation stub."""
    def __init__(
        self,
        org_id=None,
        guest_id="test-guest-001",
        status=None,
        assigned_staff_id=None,
    ):
        from app.models.conversation import ConversationStatus
        self.id = uuid.uuid4()
        self.organization_id = org_id or uuid.uuid4()
        self.guest_id = guest_id
        self.status = status or ConversationStatus.AI_HANDLING
        self.assigned_staff_id = assigned_staff_id
        self.customer_id = None
        self.customer = None
        self.channel = "widget"
        self.ai_messages_count = 0
        self.staff_messages_count = 0
        self.ai_confidence_avg = None
        self.needs_human_review = False
        self.handoff_reason = None
        self.handoff_at = None
        self.csat_score = None
        self.csat_comment = None
        self.csat_submitted_at = None
        self.detected_language = None
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
        self.resolved_at = None


class FakeMessage:
    """Minimal Message stub."""
    def __init__(self, sender="customer", content="Hello", conversation_id=None):
        from app.models.message import MessageSender
        self.id = uuid.uuid4()
        self.conversation_id = conversation_id or uuid.uuid4()
        self.sender = MessageSender(sender)
        self.content = content
        self.extra_data = {}
        self.confidence = None
        self.model_used = None
        self.tokens_input = None
        self.tokens_output = None
        self.created_at = datetime.now(timezone.utc)


class FakeChatbotResponse:
    """Mimics ChatbotResponse from chatbot_service."""
    def __init__(
        self,
        content="Xin chào! Tôi có thể giúp gì cho bạn?",
        confidence=0.9,
        model_used="gpt-4o-mini",
        rag_products=None,
        should_escalate=False,
        escalated=False,
        cost_usd=0.001,
    ):
        self.content = content
        self.confidence = confidence
        self.model_used = model_used
        self.tokens_input = 100
        self.tokens_output = 50
        self.cost_usd = cost_usd
        self.rag_products = rag_products or []
        self.should_escalate = should_escalate
        self.escalated = escalated


# ---------------------------------------------------------------------------
# Pytest fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_org():
    """Return a FakeOrganization usable in tests."""
    return FakeOrganization()


@pytest.fixture
def sample_conversation(sample_org):
    """Return a FakeConversation linked to sample_org."""
    return FakeConversation(org_id=sample_org.id)


@pytest.fixture
def sample_message(sample_conversation):
    """Return a FakeMessage linked to sample_conversation."""
    return FakeMessage(conversation_id=sample_conversation.id)


@pytest.fixture
def chatbot_response_product():
    """Fake ChatbotResponse with product info."""
    class FakeRAGResult:
        def __init__(self):
            self.id = uuid.uuid4()
            self.name = "Áo Thun Nam Premium"
            self.similarity = 0.92
    
    return FakeChatbotResponse(
        content=(
            "**Áo Thun Nam Premium**\n"
            "**Mô tả**: Áo thun nam cao cấp, chất liệu cotton 100%\n"
            "**Phân loại 1**: SKU: ATN-001 | Giá: 250,000 VNĐ | Kho: 50\n"
            "**Hình ảnh**: ![Áo Thun Nam Premium](https://example.com/img/ao-thun.jpg)\n"
            "**Rating**: 4.5/5 ⭐ (120 đánh giá)\n"
            "(Độ liên quan: 92.00%)"
        ),
        confidence=0.92,
        rag_products=[FakeRAGResult()],
    )
