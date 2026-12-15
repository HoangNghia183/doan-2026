import json

import httpx
import pytest

from app.api.v1 import models
from app.services import embedding, llm_router
from app.utils import external_ai_providers as endpoints


ACCOUNT_ID = "a" * 32
TOKEN = "test-provider-token"
GROQ_MODEL = "llama-3.3-70b-versatile"
CLOUDFLARE_MODEL = "@cf/meta/llama-3.1-8b-instruct"
EMBEDDING_MODEL = endpoints.CLOUDFLARE_DEFAULT_EMBEDDING
MESSAGES = [{"role": "user", "content": "Hello"}]


def provider_response(request):
    assert request.headers["Authorization"] == f"Bearer {TOKEN}"
    path = request.url.path
    if request.url.host == "api.groq.com":
        assert path.startswith("/openai/v1/")
        model = GROQ_MODEL
    else:
        assert request.url.host == "api.cloudflare.com"
        assert path.startswith(f"/client/v4/accounts/{ACCOUNT_ID}/ai/")
        model = CLOUDFLARE_MODEL

    if path == "/openai/v1/models":
        return httpx.Response(200, json={
            "data": [{"id": name, "active": active} for name, active in (
                (GROQ_MODEL, True), ("whisper-large-v3", True), ("old-model", False),
            )],
        })
    if path.endswith("/models/search"):
        task = request.url.params["task"]
        assert task in {"Text Generation", "Text Embeddings"}
        page = int(request.url.params["page"])
        names = {
            ("Text Generation", 1): CLOUDFLARE_MODEL,
            ("Text Generation", 2): "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            ("Text Embeddings", 1): EMBEDDING_MODEL,
        }
        return httpx.Response(200, json={
            "success": True,
            "result": [{"name": names[task, page]}],
            "result_info": {"total_pages": 2 if task == "Text Generation" else 1},
        })

    payload = json.loads(request.content)
    if path.endswith("/v1/embeddings"):
        assert payload["model"] == EMBEDDING_MODEL
        assert payload["encoding_format"] == "float"
        inputs = payload["input"]
        values = [0.1, 0.2] if isinstance(inputs, list) and len(inputs) == 2 else [0.1]
        return httpx.Response(200, json={
            "data": [{"index": i, "embedding": [values[i]] * 768}
                     for i in reversed(range(len(values)))],
        })

    assert path.endswith("/v1/chat/completions")
    assert payload["model"] == model
    assert "stream_options" not in payload
    assert payload["max_tokens"] > 0
    usage = {"prompt_tokens": 4, "completion_tokens": 2, "total_tokens": 6}
    if payload.get("stream"):
        chunk = {"choices": [{"index": 0, "delta": {"content": "Hello"}}]}
        final = {"choices": [], "x_groq": {"usage": usage}} if model == GROQ_MODEL else {"choices": [], "usage": usage}
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            text=f"data: {json.dumps(chunk)}\n\ndata: {json.dumps(final)}\n\ndata: [DONE]\n\n",
        )
    return httpx.Response(200, json={
        "choices": [{"message": {"role": "assistant", "content": "Hello"}}],
        "usage": usage,
    })


@pytest.mark.asyncio
@pytest.mark.parametrize(("provider", "model", "base_url", "expected"), [
    ("groq", GROQ_MODEL, None, {GROQ_MODEL: "chat"}),
    ("cloudflare", CLOUDFLARE_MODEL, ACCOUNT_ID, {
        CLOUDFLARE_MODEL: "chat",
        "@cf/meta/llama-3.3-70b-instruct-fp8-fast": "chat",
        EMBEDDING_MODEL: "embedding",
    }),
])
async def test_model_discovery_validation_and_inference(monkeypatch, provider, model, base_url, expected):
    async with httpx.AsyncClient(transport=httpx.MockTransport(provider_response)) as client:
        for module in (models, llm_router, embedding, endpoints):
            monkeypatch.setattr(module, "get_shared_openai_compatible_http_client", lambda: client)

        available = await models._fetch_available_models(provider, TOKEN, base_url)
        assert {item.id: item.model_type for item in available.models} == expected
        validation = await models.validate_model(models.ValidateModelRequest(
            provider=provider, api_key=TOKEN, model_name=model, base_url=base_url,
        ))
        assert validation.success, validation.message

        router = llm_router.LLMRouter()
        response = await router.generate(model, MESSAGES, TOKEN, provider=provider, base_url=base_url, max_tokens=32)
        assert response.content == "Hello"
        chunks = [chunk async for chunk in router.generate_stream(
            model, MESSAGES, TOKEN, provider=provider, base_url=base_url, max_tokens=32,
        )]
        assert chunks == [
            {"type": "content", "text": "Hello"},
            {"type": "done", "usage": {"tokens_input": 4, "tokens_output": 2}},
        ]

        if provider == "cloudflare":
            validation = await models.validate_model(models.ValidateModelRequest(
                provider=provider, api_key=TOKEN, model_name=EMBEDDING_MODEL, base_url=base_url,
            ))
            assert validation.success, validation.message
            service = embedding.EmbeddingService(provider, TOKEN, base_url, EMBEDDING_MODEL)
            assert await service.generate_embeddings_batch(["One", "Two"]) == [[0.1] * 768, [0.2] * 768]


@pytest.mark.parametrize(("provider", "base_url"), [
    ("cloudflare", "invalid-account"),
    ("cloudflare", f"https://example.com/{ACCOUNT_ID}/ai/v1"),
    ("groq", "https://example.com/openai/v1"),
])
def test_rejects_non_official_endpoints(provider, base_url):
    with pytest.raises(ValueError):
        endpoints.external_ai_base_url(provider, base_url)
