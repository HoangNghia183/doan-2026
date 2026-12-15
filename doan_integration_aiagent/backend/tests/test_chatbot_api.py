"""
Chatbot API Endpoint Tests (Nhóm 1, 2, 3, 5, 6)

Uses httpx.AsyncClient against the FastAPI app.
Database dependency is overridden via app.dependency_overrides.
ChatbotService and NotificationService are patched via unittest.mock.
"""
import json
import sys
import os
import re
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from httpx import AsyncClient, ASGITransport
from app.main import app
from app.config import settings
from app.core.org_context import get_current_org_id
from app.db.database import get_db
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.services.chatbot_service import ChatbotResponse

# Re-use stubs from conftest
from tests.conftest import (
    FakeOrganization,
    FakeConversation,
    FakeMessage,
    FakeChatbotResponse,
)

BASE_URL = "http://testserver/api/v1/chat"


@pytest.fixture(autouse=True)
def disable_widget_debounce(monkeypatch):
    monkeypatch.setattr(settings, "INBOUND_MESSAGE_DEBOUNCE_SECONDS", 0)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_db_session():
    """Create a mock AsyncSession."""
    db = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    db.get = AsyncMock(return_value=None)
    return db


def _override_db(mock_db):
    """Create a dependency override for get_db."""
    async def _get_db_override():
        yield mock_db
    return _get_db_override


# ---------------------------------------------------------------------------
# Nhóm 1: Start & Resume Conversation
# ---------------------------------------------------------------------------

class TestStartConversation:
    """POST /api/v1/chat/start"""

    @pytest.mark.asyncio
    async def test_start_new_conversation(self):
        """TC_START_01: Tạo conversation mới thành công."""
        org = FakeOrganization()
        conv = FakeConversation(org_id=org.id, guest_id="guest-new-001")

        mock_db = _mock_db_session()
        # execute returns no existing conversation
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=org.id), \
                 patch("app.api.v1.chat.ConversationService") as mock_cs:
                mock_cs.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(None, False))
                mock_cs.create_conversation = AsyncMock(return_value=conv)

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/start", json={
                        "guest_id": "guest-new-001",
                        "channel": "widget",
                    })

            assert response.status_code == 200
            data = response.json()
            assert "conversation_id" in data
            assert data["status"] in ["AI_HANDLING", "ai_handling"]
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_resume_existing_conversation(self):
        """TC_START_02: Resume conversation đã tồn tại."""
        org = FakeOrganization()
        existing = FakeConversation(org_id=org.id, guest_id="guest-resume-001")

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=existing))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=org.id):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/start", json={
                        "guest_id": "guest-resume-001",
                    })

            assert response.status_code == 200
            data = response.json()
            assert data["is_new"] is False
            assert data["conversation_id"] == str(existing.id)
            assert data["message"] == "Conversation resumed"
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_start_with_org_slug(self):
        """TC_START_04: Gửi kèm org_id bằng slug."""
        org = FakeOrganization(slug="shop-abc")
        conv = FakeConversation(org_id=org.id)

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=org.id) as mock_get_org, \
                 patch("app.api.v1.chat.ConversationService") as mock_cs:
                mock_cs.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(None, False))
                mock_cs.create_conversation = AsyncMock(return_value=conv)

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/start", json={
                        "guest_id": "guest-slug-test",
                        "org_id": "shop-abc",
                    })

            assert response.status_code == 200
            mock_get_org.assert_called_once()
        finally:
            app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Nhóm 2: Gửi tin nhắn — Thông tin sản phẩm (RAG)
# ---------------------------------------------------------------------------

class TestSendMessageProducts:
    """POST /api/v1/chat/message — Product info retrieval tests."""

    async def _send_message(self, conv, content, chatbot_response):
        """Helper: send message with all standard mocks."""
        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=conv))
        )

        user_msg = FakeMessage(sender="customer", content=content, conversation_id=conv.id)
        ai_msg = FakeMessage(sender="ai", content=chatbot_response.content, conversation_id=conv.id)
        ai_msg.confidence = chatbot_response.confidence
        ai_msg.model_used = chatbot_response.model_used
        ai_msg.extra_data = {}

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.ChatbotService") as mock_chatbot, \
                 patch("app.services.notification_service.NotificationService") as mock_notif:

                mock_conv_svc.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(conv, False))
                mock_conv_svc.add_message = AsyncMock(return_value=user_msg)
                mock_conv_svc.get_conversation_messages = AsyncMock(return_value=[user_msg, ai_msg])
                mock_chatbot.process_message = AsyncMock(return_value=chatbot_response)
                mock_notif.notify_new_message = AsyncMock()

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message", json={
                        "guest_id": conv.guest_id,
                        "content": content,
                    })
            return response
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_product_info_response(self):
        """TC_MSG_PRODUCT_01: Hỏi thông tin sản phẩm → response có product data."""
        conv = FakeConversation(guest_id="guest-prod-01")

        class FakeP:
            id = uuid.uuid4()
            name = "Áo Thun"
            similarity = 0.92

        resp = await self._send_message(conv, "Cho tôi xem áo thun nam", FakeChatbotResponse(
            content="**Áo Thun Nam Premium**\nMô tả: cotton 100%",
            rag_products=[FakeP()],
        ))

        assert resp.status_code == 200
        data = resp.json()
        assert data["rag_products_count"] >= 1
        assert data["should_escalate"] is False

    @pytest.mark.asyncio
    async def test_product_price_in_response(self):
        """TC_MSG_PRODUCT_02: Hỏi giá → response chứa giá VNĐ."""
        conv = FakeConversation(guest_id="guest-price-01")

        class FakeP:
            id = uuid.uuid4()
            name = "Áo"
            similarity = 0.9

        resp = await self._send_message(conv, "Giá sản phẩm bao nhiêu?", FakeChatbotResponse(
            content="Giá: 250,000 VNĐ",
            rag_products=[FakeP()],
        ))

        assert resp.status_code == 200
        data = resp.json()
        content = data["message"]["content"]
        assert re.search(r"\d{1,3}(,\d{3})*\s*(VNĐ|đ|vnđ)", content), \
            f"Response should contain VND price, got: {content}"

    @pytest.mark.asyncio
    async def test_product_image_in_response(self):
        """TC_MSG_PRODUCT_03: Hỏi hình ảnh → response chứa markdown image."""
        conv = FakeConversation(guest_id="guest-img-01")

        class FakeP:
            id = uuid.uuid4()
            name = "Dép"
            similarity = 0.88

        resp = await self._send_message(conv, "Cho xem hình ảnh", FakeChatbotResponse(
            content="![Dép quai hậu](https://example.com/dep.jpg)\nĐây là hình ảnh.",
            rag_products=[FakeP()],
        ))

        assert resp.status_code == 200
        content = resp.json()["message"]["content"]
        has_md_image = re.search(r"!\[.*\]\(https?://.*\)", content)
        has_url = re.search(r"https?://\S+\.(jpg|jpeg|png|webp|gif)", content)
        assert has_md_image or has_url, \
            f"Response should contain image, got: {content}"

    @pytest.mark.asyncio
    async def test_product_rating_in_response(self):
        """TC_MSG_PRODUCT_04: Hỏi đánh giá → response chứa rating."""
        conv = FakeConversation(guest_id="guest-rating-01")

        class FakeP:
            id = uuid.uuid4()
            name = "Laptop"
            similarity = 0.85

        resp = await self._send_message(conv, "Laptop này được đánh giá sao?", FakeChatbotResponse(
            content="Rating: 4.5/5 ⭐ (120 đánh giá)",
            rag_products=[FakeP()],
        ))

        assert resp.status_code == 200
        content = resp.json()["message"]["content"]
        assert re.search(r"\d+(\.\d+)?/5|⭐|\bsao\b|\bstar\b", content), \
            f"Response should contain rating, got: {content}"

    @pytest.mark.asyncio
    async def test_no_product_found(self):
        """TC_MSG_PRODUCT_05: Sản phẩm không tồn tại → rag_products_count=0."""
        conv = FakeConversation(guest_id="guest-noproduct-01")

        resp = await self._send_message(conv, "Cho tôi thông tin máy bay Boeing 747", FakeChatbotResponse(
            content="Xin lỗi, không tìm thấy sản phẩm phù hợp.",
            confidence=0.4,
            rag_products=[],
            should_escalate=True,
        ))

        assert resp.status_code == 200
        data = resp.json()
        assert data["rag_products_count"] == 0


# ---------------------------------------------------------------------------
# Nhóm 3: Edge Cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """Edge cases cho chat API."""

    @pytest.mark.asyncio
    async def test_message_without_start_chat(self):
        """TC_EDGE_02: Gửi message mà chưa start chat → HTTP 404."""
        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=uuid.uuid4()):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message", json={
                        "guest_id": "brand-new-guest-never-started",
                        "content": "Hello!",
                    })

            assert response.status_code == 404
            data = response.json()
            assert "detail" in data
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_staff_handling_no_ai(self):
        """TC_EDGE_03: Conversation status=STAFF_HANDLING → AI không được gọi."""
        conv = FakeConversation(guest_id="guest-staff-01")
        conv.status = ConversationStatus.STAFF_HANDLING
        conv.assigned_staff_id = uuid.uuid4()
        user_msg = FakeMessage(sender="customer", content="Help", conversation_id=conv.id)

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=conv))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.ChatbotService") as mock_chatbot, \
                 patch("app.services.notification_service.NotificationService") as mock_notif:

                mock_conv_svc.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(conv, False))
                mock_conv_svc.add_message = AsyncMock(return_value=user_msg)
                mock_notif.notify_new_message = AsyncMock()

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message", json={
                        "guest_id": "guest-staff-01",
                        "content": "Tôi cần hỗ trợ thêm",
                    })

            assert response.status_code == 200
            data = response.json()
            assert data["conversation_status"] in ["STAFF_HANDLING", "staff_handling"]
            assert data["escalated"] is True
            # CRITICAL: AI should NOT have been called
            mock_chatbot.process_message.assert_not_called()
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_llm_error_fallback(self):
        """TC_EDGE_04: LLM error → fallback error message + should_escalate."""
        conv = FakeConversation(guest_id="guest-error-01")
        user_msg = FakeMessage(sender="customer", content="Test", conversation_id=conv.id)
        error_msg = FakeMessage(sender="ai", content="I'm having trouble...", conversation_id=conv.id)

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=conv))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.ChatbotService") as mock_chatbot, \
                 patch("app.services.notification_service.NotificationService") as mock_notif:

                mock_conv_svc.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(conv, False))
                mock_conv_svc.add_message = AsyncMock(side_effect=[user_msg, error_msg])
                mock_chatbot.process_message = AsyncMock(side_effect=Exception("API key expired"))
                mock_notif.notify_new_message = AsyncMock()

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message", json={
                        "guest_id": "guest-error-01",
                        "content": "Test message",
                    })

            assert response.status_code == 200
            data = response.json()
            assert data["should_escalate"] is True
            assert "trouble" in data["message"]["content"].lower()
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_xss_in_guest_id(self):
        """TC_EDGE_06: XSS trong guest_id → API xử lý an toàn."""
        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=uuid.uuid4()), \
                 patch("app.api.v1.chat.ConversationService") as mock_cs:
                fake_conv = FakeConversation(guest_id="<script>alert(1)</script>")
                mock_cs.create_conversation = AsyncMock(return_value=fake_conv)
                mock_cs.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(None, False))

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/start", json={
                        "guest_id": "<script>alert('xss')</script>",
                        "channel": "widget",
                    })

            # Should not crash
            assert response.status_code == 200
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_sql_injection_in_content(self):
        """TC_EDGE_06b: SQL injection trong content → API xử lý an toàn."""
        conv = FakeConversation(guest_id="guest-sqli")
        user_msg = FakeMessage(sender="customer", content="'; DROP TABLE--", conversation_id=conv.id)

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=conv))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.ChatbotService") as mock_chatbot, \
                 patch("app.services.notification_service.NotificationService") as mock_notif:

                mock_conv_svc.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(conv, False))
                ai_msg = FakeMessage(sender="ai", content="Xin lỗi...", conversation_id=conv.id)
                ai_msg.confidence = 0.5
                ai_msg.model_used = "gpt-4o-mini"
                ai_msg.extra_data = {}
                mock_conv_svc.add_message = AsyncMock(return_value=user_msg)
                mock_conv_svc.get_conversation_messages = AsyncMock(return_value=[user_msg, ai_msg])
                mock_chatbot.process_message = AsyncMock(return_value=FakeChatbotResponse(content="Xin lỗi..."))
                mock_notif.notify_new_message = AsyncMock()

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message", json={
                        "guest_id": "guest-sqli",
                        "content": "'; DROP TABLE conversations; --",
                    })

            assert response.status_code == 200
        finally:
            app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Nhóm 4b: Message stream — early reply
# ---------------------------------------------------------------------------

class TestMessageStream:
    """POST /api/v1/chat/message-stream returns early replies as SSE."""

    @pytest.mark.asyncio
    async def test_message_stream_returns_early_reply_from_chat_preparation(self):
        conv = FakeConversation(guest_id="guest-stream-contact-01")
        message = "Tôi là Nam ở Hà Nội"
        user_msg = FakeMessage(sender="customer", content=message, conversation_id=conv.id)
        mock_db = _mock_db_session()
        stream_db = _mock_db_session()
        stream_session = MagicMock()
        stream_session.return_value.__aenter__ = AsyncMock(return_value=stream_db)
        early_reply = ChatbotResponse(
            content="Vui lòng xác nhận thông tin liên hệ.",
            confidence=1.0,
            model_used="contact_confirmation",
            tokens_input=0,
            tokens_output=0,
            cost_usd=0.0,
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.AsyncSessionLocal", stream_session), \
                 patch("app.services.notification_service.NotificationService.notify_new_message", new_callable=AsyncMock), \
                 patch("app.api.v1.chat.ChatbotService.prepare_customer_chat", new_callable=AsyncMock, return_value=early_reply) as prepare, \
                 patch("app.api.v1.chat.ChatbotService.stream_customer_llm") as stream_llm:
                mock_conv_svc.get_latest_guest_conversation_or_reopen = AsyncMock(return_value=(conv, False))
                mock_conv_svc.add_message = AsyncMock(return_value=user_msg)

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/message-stream", json={
                        "guest_id": conv.guest_id,
                        "content": message,
                    })

            assert response.status_code == 200
            prepare.assert_awaited_once_with(
                db=stream_db,
                organization_id=conv.organization_id,
                conversation_id=conv.id,
                message_content=message,
            )
            stream_llm.assert_not_called()
            events = [
                json.loads(line.removeprefix("data: "))
                for line in response.text.splitlines()
                if line.startswith("data: ")
            ]
            assert [event["type"] for event in events] == ["content", "done"]
            assert events[0]["text"] == early_reply.content
        finally:
            app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Nhóm 5: Conversation Lifecycle — History
# ---------------------------------------------------------------------------

class TestConversationHistory:
    """GET /history and GET /{conversation_id}/history."""

    @pytest.mark.asyncio
    async def test_history_no_conversation(self):
        """TC_HISTORY_02: Guest chưa có conversation → empty result."""
        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=uuid.uuid4()):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.get("/history", params={
                        "guest_id": "never-existed-guest",
                    })

            assert response.status_code == 200
            data = response.json()
            assert data["conversation_id"] == ""
            assert data["status"] == "none"
            assert data["messages"] == []
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_history_with_messages(self):
        """TC_HISTORY_01: Guest có conversation → trả về messages."""
        conv = FakeConversation(guest_id="guest-hist-01")
        msg1 = FakeMessage(sender="customer", content="Xin chào", conversation_id=conv.id)
        msg2 = FakeMessage(sender="ai", content="Chào bạn!", conversation_id=conv.id)
        msg3 = FakeMessage(sender="customer", content="Giá?", conversation_id=conv.id)

        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=conv))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=conv.organization_id), \
                 patch("app.api.v1.chat.ConversationService") as mock_conv_svc:
                mock_conv_svc.get_conversation_messages = AsyncMock(return_value=[msg1, msg2, msg3])

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.get("/history", params={
                        "guest_id": "guest-hist-01",
                    })

            assert response.status_code == 200
            data = response.json()
            assert len(data["messages"]) == 3
            assert data["messages"][0]["sender"] == "customer"
            assert data["messages"][1]["sender"] == "ai"
            for msg in data["messages"]:
                assert "id" in msg
                assert "content" in msg
                assert "created_at" in msg
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_history_by_conversation_id(self):
        """TC_HISTORY_03: Lấy history theo conversation_id."""
        conv = FakeConversation()
        msg1 = FakeMessage(sender="customer", content="Hello", conversation_id=conv.id)

        mock_db = _mock_db_session()
        mock_db.get = AsyncMock(return_value=conv)

        app.dependency_overrides[get_db] = _override_db(mock_db)
        app.dependency_overrides[get_current_org_id] = lambda: conv.organization_id
        try:
            with patch("app.api.v1.chat.ConversationService") as mock_conv_svc:
                mock_conv_svc.get_conversation_messages = AsyncMock(return_value=[msg1])

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.get(f"/{conv.id}/history")

            assert response.status_code == 200
            data = response.json()
            assert data["conversation_id"] == str(conv.id)
            assert len(data["messages"]) >= 1
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_history_invalid_conversation_id(self):
        """TC_HISTORY_EXTRA: conversation_id không tồn tại → 404."""
        mock_db = _mock_db_session()
        mock_db.get = AsyncMock(return_value=None)

        app.dependency_overrides[get_db] = _override_db(mock_db)
        app.dependency_overrides[get_current_org_id] = uuid.uuid4
        try:
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                response = await client.get(f"/{uuid.uuid4()}/history")

            assert response.status_code == 404
        finally:
            app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Nhóm 5: Escalate & Resolve
# ---------------------------------------------------------------------------

class TestEscalateAndResolve:
    """POST /escalate and POST /{id}/resolve."""

    @pytest.mark.asyncio
    async def test_escalate_no_conversation(self):
        """TC_ESCALATE_EXTRA: Escalate khi không có conversation → 404."""
        mock_db = _mock_db_session()
        mock_db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        )

        app.dependency_overrides[get_db] = _override_db(mock_db)
        try:
            with patch("app.api.v1.chat.get_organization_id", new_callable=AsyncMock, return_value=uuid.uuid4()):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post("/escalate", json={
                        "guest_id": "non-existent-guest",
                        "reason": "Need help",
                    })

            assert response.status_code == 404
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_resolve_conversation(self):
        """TC_RESOLVE_01: Đánh dấu conversation resolved."""
        conv = FakeConversation()
        mock_db = _mock_db_session()
        mock_db.get = AsyncMock(return_value=conv)

        app.dependency_overrides[get_db] = _override_db(mock_db)
        app.dependency_overrides[get_current_org_id] = lambda: conv.organization_id
        try:
            with patch("app.api.v1.chat.ConversationService") as mock_conv_svc, \
                 patch("app.api.v1.chat.manager") as mock_manager:
                mock_conv_svc.resolve_conversation = AsyncMock()
                mock_manager.broadcast_to_conversation = AsyncMock()

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
                    response = await client.post(f"/{conv.id}/resolve")

            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Conversation resolved"
            mock_conv_svc.resolve_conversation.assert_called_once()
        finally:
            app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Nhóm 6: Confidence & Escalation Logic (Unit Tests)
# ---------------------------------------------------------------------------

class TestConfidenceLogic:
    """Unit tests cho confidence/escalation config."""

    def test_chatbot_config_thresholds(self):
        """Verify threshold constants are sensible."""
        from app.services.chatbot_service import ChatbotConfig
        assert ChatbotConfig.MIN_CONFIDENCE_THRESHOLD == 0.6
        assert ChatbotConfig.HIGH_CONFIDENCE_THRESHOLD == 0.85
        assert ChatbotConfig.MIN_CONFIDENCE_THRESHOLD < ChatbotConfig.HIGH_CONFIDENCE_THRESHOLD

    def test_chatbot_response_defaults(self):
        """ChatbotResponse values sane."""
        resp = FakeChatbotResponse()
        assert resp.should_escalate is False
        assert resp.escalated is False
        assert resp.cost_usd >= 0

    def test_escalation_when_low_confidence(self):
        """FakeChatbotResponse khi confidence thấp."""
        resp = FakeChatbotResponse(confidence=0.3, should_escalate=True)
        assert resp.should_escalate is True
        assert resp.confidence < 0.6
