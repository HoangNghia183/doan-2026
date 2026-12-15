"""
Shared httpx.AsyncClient for OpenAI-compatible APIs (AsyncOpenAI).

Cloudflare / some TLS fronts can raise SSLEOFError / UNEXPECTED_EOF_WHILE_READING when
the client negotiates HTTP/2. Forcing http2=False avoids that class of failures.

Docker / WSL: ``curl`` on the host can work while Python inside the container fails TLS.
Often ``HTTP_PROXY`` / ``HTTPS_PROXY`` is set in the container; httpx defaults to
``trust_env=True`` and tunnels HTTPS through a broken proxy → EOF. We default to
``trust_env=False`` so outbound HTTPS goes direct. Set env ``HTTPX_TRUST_ENV=1`` if you
must use a corporate proxy.
"""
from __future__ import annotations

import os
from typing import Optional

import httpx

_client: Optional[httpx.AsyncClient] = None


def _httpx_trust_env() -> bool:
    return os.environ.get("HTTPX_TRUST_ENV", "").strip().lower() in ("1", "true", "yes")


def get_shared_openai_compatible_http_client() -> httpx.AsyncClient:
    """Singleton AsyncClient: http2=False, long-lived (do not aclose from callers)."""
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            http2=False,
            trust_env=_httpx_trust_env(),
            timeout=httpx.Timeout(120.0, connect=60.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=30),
        )
    return _client
