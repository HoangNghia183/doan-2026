"""
Optional CORS wrapper in front of an OpenAI-compatible / model HTTP server (e.g. port 8041).
Use when the upstream does not send Access-Control-Allow-Origin and the browser calls it
directly via the Cloudflare tunnel hostname.

  cd backend
  set MODEL_UPSTREAM=http://127.0.0.1:8041
  python -m uvicorn scripts.model_cors_proxy:app --host 0.0.0.0 --port 8043

Point tunnel model-chatbot.hoangg04.io.vn -> localhost:8043 (not 8041).

Override allowed origins (comma-separated):
  set CORS_ORIGINS=https://client-chatbot.hoangg04.io.vn,http://localhost:3000
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

_default_origins = (
    "http://localhost:3000,http://127.0.0.1:3000,"
    "https://client-chatbot.hoangg04.io.vn,"
    "https://api-chatbot.hoangg04.io.vn,"
    "https://model-chatbot.hoangg04.io.vn"
)
_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", _default_origins).split(",") if o.strip()]

UPSTREAM = os.environ.get("MODEL_UPSTREAM", "http://127.0.0.1:8041").rstrip("/")


@asynccontextmanager
async def _lifespan(app: FastAPI):
    client = httpx.AsyncClient(base_url=UPSTREAM, timeout=httpx.Timeout(600.0))
    app.state.model_proxy_client = client
    yield
    await client.aclose()


app = FastAPI(title="Model CORS proxy", lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def proxy(path: str, request: Request) -> Response:
    _client: httpx.AsyncClient = request.app.state.model_proxy_client
    url = f"/{path}"
    if request.url.query:
        url = f"{url}?{request.url.query}"
    skip = {"host", "connection", "content-length", "transfer-encoding"}
    headers = {k: v for k, v in request.headers.items() if k.lower() not in skip}
    body = await request.body()
    r = await _client.request(request.method, url, content=body, headers=headers)
    out_headers = {
        k: v
        for k, v in r.headers.items()
        if k.lower() not in {"connection", "transfer-encoding", "content-encoding"}
    }
    return Response(content=r.content, status_code=r.status_code, headers=out_headers)
