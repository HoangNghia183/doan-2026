"""Unit tests for ExternalAPIConnector detail fetch + SimpleAsyncRateLimiter."""
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services.product_sync import ExternalAPIConnector, SimpleAsyncRateLimiter


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_connector(**overrides):
    """Build a connector with sensible defaults for testing."""
    config = {
        "api_url": "https://api.test/products",
        "product_id_path": "id",
        "detail_api_url": "https://api.test/products/{id}",
        "detail_enabled": True,
        "detail_path": "",
        "detail_id_path": "id",
        "detail_timeout_sec": 5,
        "detail_retry_max": 2,
        "detail_rate_limit_rps": 10.0,
        **overrides,
    }
    return ExternalAPIConnector(config)


def _mock_response(status_code=200, json_data=None):
    """Create a mock httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            f"{status_code}", request=MagicMock(), response=resp,
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


# ---------------------------------------------------------------------------
# Tests: fetch_product_detail_http
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize(("payload", "complete"), [
    ({"products": []}, True),
    ({"products": [{"id": "1"}], "meta": {"total": 2}}, False),
    ({"products": [{"id": "1"}], "pagination": {"next_cursor": "more"}}, False),
])
async def test_catalog_completeness(payload, complete):
    connector = _make_connector(products_path="products")
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=payload))) as client:
        assert await connector.fetch_products_with_client(client) == payload["products"]
        assert connector.complete_snapshot is complete


@pytest.mark.asyncio
async def test_invalid_catalog_is_not_treated_as_empty():
    connector = _make_connector(products_path="products")
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"products": None}))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(ValueError):
            await connector.fetch_products_with_client(client)


@pytest.mark.asyncio
async def test_detail_fetch_success():
    """Successful detail fetch returns unwrapped product dict."""
    connector = _make_connector()
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = _mock_response(200, {"id": "42", "title": "Widget"})

    result = await connector.fetch_product_detail_http(mock_client, "42")

    assert result == {"id": "42", "title": "Widget"}
    mock_client.get.assert_awaited_once()


@pytest.mark.asyncio
async def test_detail_fetch_with_detail_path_unwrap():
    """When detail_path is set, unwrap from nested key."""
    connector = _make_connector(detail_path="data.product")
    payload = {"data": {"product": {"id": "1", "name": "Foo"}}}
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = _mock_response(200, payload)

    result = await connector.fetch_product_detail_http(mock_client, "1")

    assert result == {"id": "1", "name": "Foo"}


@pytest.mark.asyncio
async def test_detail_fetch_retry_on_http_error():
    """Retries on HTTP 500, succeeds on final attempt."""
    connector = _make_connector(detail_retry_max=2)
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.side_effect = [
        _mock_response(500),
        _mock_response(500),
        _mock_response(200, {"id": "1", "ok": True}),
    ]

    result = await connector.fetch_product_detail_http(mock_client, "1")

    assert result == {"id": "1", "ok": True}
    assert mock_client.get.await_count == 3


@pytest.mark.asyncio
async def test_detail_fetch_max_retry_returns_none():
    """Returns None when all retries are exhausted."""
    connector = _make_connector(detail_retry_max=1)
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.side_effect = [
        _mock_response(500),
        _mock_response(500),
    ]

    result = await connector.fetch_product_detail_http(mock_client, "1")

    assert result is None
    assert mock_client.get.await_count == 2  # initial + 1 retry


@pytest.mark.asyncio
async def test_detail_fetch_timeout_returns_none():
    """Timeout during detail fetch returns None after retries."""
    connector = _make_connector(detail_retry_max=1)
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.side_effect = httpx.ReadTimeout("timed out")

    result = await connector.fetch_product_detail_http(mock_client, "1")

    assert result is None


@pytest.mark.asyncio
async def test_detail_disabled_returns_none():
    """When detail_api_url is empty, returns None immediately."""
    connector = _make_connector(detail_api_url="", detail_enabled=False)
    mock_client = AsyncMock(spec=httpx.AsyncClient)

    result = await connector.fetch_product_detail_http(mock_client, "1")

    assert result is None
    mock_client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_detail_url_template_substitution():
    """Verify {id} placeholder is replaced in URL."""
    connector = _make_connector(detail_api_url="https://api.test/items/{id}/detail")
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = _mock_response(200, {"sku": "ABC"})

    await connector.fetch_product_detail_http(mock_client, "product-99")

    call_args = mock_client.get.call_args
    assert "product-99" in call_args[0][0]
    assert "{id}" not in call_args[0][0]


# ---------------------------------------------------------------------------
# Tests: SimpleAsyncRateLimiter
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rate_limiter_throttle_spacing():
    """Verify rate limiter enforces minimum interval between calls."""
    limiter = SimpleAsyncRateLimiter(rps=100)  # 10ms interval
    loop = asyncio.get_event_loop()

    t0 = loop.time()
    await limiter.throttle()
    await limiter.throttle()
    elapsed = loop.time() - t0

    # At least ~10ms should have passed for 2 calls at 100 RPS
    assert elapsed >= 0.008  # small margin for timing


@pytest.mark.asyncio
async def test_rate_limiter_zero_rps_no_delay():
    """RPS=0 means no throttle."""
    limiter = SimpleAsyncRateLimiter(rps=0)
    loop = asyncio.get_event_loop()

    t0 = loop.time()
    for _ in range(5):
        await limiter.throttle()
    elapsed = loop.time() - t0

    assert elapsed < 0.1  # effectively instant
