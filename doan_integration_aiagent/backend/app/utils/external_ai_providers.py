"""Endpoints for the Groq and Cloudflare Workers AI integrations."""

import re

from app.utils.openai_httpx import get_shared_openai_compatible_http_client


EXTERNAL_AI_PROVIDERS = frozenset({"groq", "cloudflare"})
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
CLOUDFLARE_ACCOUNTS_URL = "https://api.cloudflare.com/client/v4/accounts"
CLOUDFLARE_DEFAULT_EMBEDDING = "@cf/baai/bge-base-en-v1.5"


def external_ai_base_url(provider: str, value: str | None) -> str:
    raw = (value or "").strip().rstrip("/")
    if provider == "groq":
        if raw and raw != GROQ_BASE_URL:
            raise ValueError("Groq sử dụng Base URL chính thức của GroqCloud.")
        return GROQ_BASE_URL
    if provider != "cloudflare":
        raise ValueError("Nhà cung cấp không được hỗ trợ.")
    match = re.fullmatch(
        rf"(?:{re.escape(CLOUDFLARE_ACCOUNTS_URL)}/([0-9a-fA-F]{{32}})/ai(?:/v1)?|([0-9a-fA-F]{{32}}))",
        raw,
    )
    if not match:
        raise ValueError("Nhập Cloudflare Account ID gồm 32 ký tự hệ thập lục phân.")
    account = (match.group(1) or match.group(2)).lower()
    return f"{CLOUDFLARE_ACCOUNTS_URL}/{account}/ai/v1"


def is_embedding_model_name(model: str) -> bool:
    normalized = model.lower()
    return "embed" in normalized or (
        normalized.startswith("@cf/baai/bge-") and "reranker" not in normalized
    )


async def list_cloudflare_models(api_key: str, base_url: str) -> list[tuple[str, str]]:
    # The Workers AI catalog is part of the Cloudflare REST API, outside /ai/v1.
    url = base_url.removesuffix("/v1") + "/models/search"
    client = get_shared_openai_compatible_http_client()
    found: dict[str, str] = {}
    for task, model_type in (("Text Generation", "chat"), ("Text Embeddings", "embedding")):
        for page in range(1, 21):
            response = await client.get(
                url, headers={"Authorization": f"Bearer {api_key}"},
                params={"task": task, "page": page, "per_page": 50},
            )
            response.raise_for_status()
            payload = response.json()
            rows = payload.get("result")
            if payload.get("success") is False or not isinstance(rows, list):
                raise ValueError("Cloudflare không trả về danh sách mô hình hợp lệ.")
            for row in rows:
                name = row.get("name")
                if isinstance(name, str) and name:
                    found[name] = model_type
            total_pages = (payload.get("result_info") or {}).get("total_pages")
            if (isinstance(total_pages, int) and page >= total_pages) or not rows or (
                total_pages is None and len(rows) < 50
            ):
                break
    return list(found.items())
