from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.api.v1 import chat
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.services.llm_router import LLMRouter
from app.services import widget_inbound_flush as widget
from tests.conftest import FakeConversation, FakeMessage


@pytest.mark.asyncio
@pytest.mark.parametrize("has_usage", [False, True])
async def test_gemini_chat_returns_text_with_optional_token_usage(monkeypatch, has_usage):
    response = SimpleNamespace(text="Xin chào!")
    if has_usage:
        response.usage_metadata = SimpleNamespace(prompt_token_count=11, candidates_token_count=3)

    router = LLMRouter()
    model = SimpleNamespace(generate_content_async=AsyncMock(return_value=response))
    monkeypatch.setattr(router, "_get_gemini_model", lambda *args: model)

    result = await router.generate(
        model="gemini-test",
        messages=[{"role": "user", "content": "Hi"}],
        api_key="test-key",
        provider="gemini",
    )

    assert result.content == "Xin chào!"
    assert (result.tokens_input, result.tokens_output) == ((11, 3) if has_usage else (0, 0))


@pytest.mark.asyncio
async def test_batched_widget_delivers_a_saved_reply_when_generation_fails(monkeypatch):
    conversation = FakeConversation(org_id=uuid4(), status=ConversationStatus.AI_HANDLING)
    customer = FakeMessage(sender="customer", conversation_id=conversation.id)
    fallback = FakeMessage(sender="ai", content="Temporary error", conversation_id=conversation.id)
    fallback.extra_data = {"type": "error"}
    db = AsyncMock()
    db.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: conversation)
    add_message = AsyncMock(side_effect=[customer, fallback])
    monkeypatch.setattr(widget.ConversationService, "add_message", add_message)
    monkeypatch.setattr(
        widget.ConversationService,
        "get_conversation_messages",
        AsyncMock(return_value=[customer, fallback]),
    )
    monkeypatch.setattr(
        widget.ChatbotService, "process_message", AsyncMock(side_effect=ValueError("No response"))
    )
    broadcast = AsyncMock()
    monkeypatch.setattr(chat.manager, "broadcast_to_conversation", broadcast)
    monkeypatch.setattr(widget.NotificationService, "notify_new_message", AsyncMock())

    await widget._flush_widget_merged_lines_with_session(
        db, conversation.organization_id, conversation.guest_id, "Hello", ["Hello"]
    )

    db.rollback.assert_awaited_once()
    assert db.commit.await_count == 2
    assert add_message.await_args.kwargs["metadata"] == {"type": "error"}
    assert broadcast.await_args.args[1]["message"]["id"] == str(fallback.id)
    assert broadcast.await_args.args[1]["message"]["sender"] == MessageSender.AI.value
