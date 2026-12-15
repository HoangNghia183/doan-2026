"""Normalize base URL for the OpenAI Python SDK (AsyncOpenAI).

The SDK expects ``base_url`` to be the API root including ``/v1`` (default
``https://api.openai.com/v1``). Endpoints are called as ``{base_url}/models``,
``{base_url}/chat/completions``, etc.

If the user sets only ``https://proxy.example.com`` (no path), requests go to
``https://proxy.example.com/models`` instead of ``.../v1/models`` (404).
"""
from __future__ import annotations

import ipaddress
from typing import Optional
from urllib.parse import urlparse


def _should_upgrade_http_to_https(hostname: Optional[str]) -> bool:
    """Public internet hostnames should use https (http often hits wrong origin / 404)."""
    if not hostname:
        return False
    h = hostname.lower()
    if h in ("localhost", "127.0.0.1") or h.endswith(".localhost"):
        return False
    if h in ("host.docker.internal", "ollama") or h.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(h)
        return not (ip.is_private or ip.is_loopback or ip.is_link_local)
    except ValueError:
        return True


def sanitize_openai_base_url_input(raw: Optional[str]) -> Optional[str]:
    """
    - ``httpx://`` typo → ``https://``
    - ``http://`` for public DNS names → ``https://`` (keep HTTP for local hosts and Compose Ollama)
    """
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    low = s.lower()
    if low.startswith("httpx://"):
        s = "https://" + s[8:]
        low = s.lower()
    if low.startswith("http://"):
        host = urlparse(s).hostname
        if _should_upgrade_http_to_https(host):
            s = "https://" + s[7:]
    return s


def normalize_openai_sdk_base_url(base_url: Optional[str]) -> Optional[str]:
    base_url = sanitize_openai_base_url_input(base_url)
    if base_url is None:
        return None
    s = str(base_url).strip()
    if not s:
        return None
    s = s.rstrip("/")
    if s.lower().endswith("/v1"):
        return s
    return f"{s}/v1"
