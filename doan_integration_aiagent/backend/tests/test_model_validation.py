from types import SimpleNamespace
from unittest.mock import AsyncMock

import google.generativeai as genai
import httpx
import openai
from google.api_core import exceptions
import pytest

from app.api.v1.models import (
    ValidateModelRequest,
    _fetch_available_models,
    validate_model,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("provider_error", "message"),
    [
        (exceptions.NotFound("This model is no longer available"), "không còn khả dụng"),
        (exceptions.ResourceExhausted("Quota exceeded"), "chạm giới hạn sử dụng API"),
        (exceptions.InvalidArgument("API_KEY_EXPIRED"), "API key đã hết hạn"),
    ],
)
async def test_gemini_errors_report_the_provider_reason(monkeypatch, provider_error, message):
    def generate_content(*args, **kwargs):
        raise provider_error

    monkeypatch.setattr(genai, "configure", lambda **kwargs: None)
    monkeypatch.setattr(
        genai, "GenerativeModel", lambda name: SimpleNamespace(generate_content=generate_content)
    )
    result = await validate_model(
        ValidateModelRequest(provider="gemini", api_key="test-key", model_name="gemini-test")
    )

    assert not result.success
    assert message in result.message


@pytest.mark.asyncio
async def test_openai_insufficient_quota_points_to_project_billing(monkeypatch):
    upstream = httpx.Response(429, request=httpx.Request("POST", "https://mock.test/v1/chat/completions"))
    error = openai.RateLimitError(
        "insufficient_quota", response=upstream, body={"code": "insufficient_quota"}
    )
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock(side_effect=error)))
    )
    monkeypatch.setattr(openai, "AsyncOpenAI", lambda **kwargs: client)

    result = await validate_model(
        ValidateModelRequest(provider="openai", api_key="test-key", model_name="gpt-4o")
    )
    assert not result.success
    assert "chạm giới hạn sử dụng API" in result.message
    assert result.hint and "thanh toán" in result.hint


@pytest.mark.asyncio
async def test_openai_image_model_is_not_offered_or_validated_as_chat(monkeypatch):
    list_models = AsyncMock(return_value=SimpleNamespace(data=[
        SimpleNamespace(id="gpt-4o"),
        SimpleNamespace(id="chatgpt-image-latest"),
        SimpleNamespace(id="text-embedding-3-small"),
    ]))
    create_chat = AsyncMock()
    client = SimpleNamespace(
        models=SimpleNamespace(list=list_models),
        chat=SimpleNamespace(completions=SimpleNamespace(create=create_chat)),
    )
    monkeypatch.setattr(openai, "AsyncOpenAI", lambda **kwargs: client)

    available = await _fetch_available_models("openai", "test-key")
    assert [(model.id, model.model_type) for model in available.models] == [
        ("gpt-4o", "chat"),
        ("text-embedding-3-small", "embedding"),
    ]
    result = await validate_model(
        ValidateModelRequest(provider="openai", api_key="test-key", model_name="chatgpt-image-latest")
    )
    assert not result.success
    assert "không hỗ trợ chat văn bản" in result.message
    create_chat.assert_not_awaited()


@pytest.mark.asyncio
async def test_gemini_models_are_classified_by_supported_methods(monkeypatch):
    models = [
        SimpleNamespace(name=f"models/{name}", display_name=name, supported_generation_methods=methods)
        for name, methods in [
            ("gemini-chat-test", ["generateContent"]),
            ("gemini-embedding-test", ["embedContent"]),
            ("gemini-video-test", ["predictLongRunning"]),
            ("gemini-computer-use-preview", ["generateContent"]),
        ]
    ]
    monkeypatch.setattr(genai, "configure", lambda **kwargs: None)
    monkeypatch.setattr(genai, "list_models", lambda: models)

    available = await _fetch_available_models("gemini", "test-key")
    assert [(model.id, model.model_type) for model in available.models] == [
        ("gemini-chat-test", "chat"),
        ("gemini-embedding-test", "embedding"),
    ]
