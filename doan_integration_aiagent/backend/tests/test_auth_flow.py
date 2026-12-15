"""
Auth Flow Test Suite — TC01 to TC14
=============================================
Covers: Login, Register, Refresh, Logout, /me, Change-Password
Strategy:
  - FastAPI app with the routes needed to test authentication and tenant access
  - Real Postgres chatbot_test DB — module-scoped create/drop
  - TRUNCATE between tests for isolation (faster than DROP+CREATE each time)
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, text

from app.db.database import Base, get_db
from app.models.user import User, UserRole
from app.models import ApiUsage, Conversation, Customer, Message, Organization, Product
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.core.security import get_password_hash
from app.api.v1.auth import router as auth_router
from app.api.v1 import admin_chat, analytics, faq, global_config, models, org_settings, organizations, products, staff, superadmin_analytics, tax_calendar
from app.models import CannedResponse, KBDocument
from app.services import admin_tools
from app.services.api_key_service import ApiKeyService
from app.services.embedding import EmbeddingService
from app.services.llm_router import llm_router
from app.services.product_sync import ExternalAPIConnector, ProductSyncService
from app.services.tool_runtime import execute_tool_calls

# ─────────────────────────────────────────────────────────────────────────────
# Minimal FastAPI app
# ─────────────────────────────────────────────────────────────────────────────

minimal_app = FastAPI()
minimal_app.include_router(auth_router, prefix="/api/v1/auth")
minimal_app.include_router(organizations.router, prefix="/api/v1/organizations")
minimal_app.include_router(org_settings.router, prefix="/api/v1/settings")
minimal_app.include_router(staff.router, prefix="/api/v1/staff")
minimal_app.include_router(models.router, prefix="/api/v1/models")
minimal_app.include_router(faq.router, prefix="/api/v1")
minimal_app.include_router(admin_chat.router, prefix="/api/v1/admin-chat")
minimal_app.include_router(global_config.router, prefix="/api/v1/admin/global-config")
minimal_app.include_router(products.router, prefix="/api/v1/products")
minimal_app.include_router(analytics.router, prefix="/api/v1/analytics")
minimal_app.include_router(superadmin_analytics.router, prefix="/api/v1")
minimal_app.include_router(tax_calendar.router, prefix="/api/v1")

# ─────────────────────────────────────────────────────────────────────────────
# Real Postgres test database
# ─────────────────────────────────────────────────────────────────────────────

TEST_DB_URL = os.getenv("CHATBOT_TEST_DATABASE_URL", "postgresql+asyncpg://chatbot:chatbot_password@localhost:5432/chatbot_test")

# Use NullPool to avoid connection reuse issues between tests
from sqlalchemy.pool import NullPool

test_engine = create_async_engine(TEST_DB_URL, echo=False, poolclass=NullPool)
TestSession = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)


# ─────────────────────────────────────────────────────────────────────────────
# Module-level setup: create tables once; drop after all tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def event_loop():
    """Provide a module-scoped event loop."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_schema():
    """Create all tables at module start; drop all after module ends."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


# ─────────────────────────────────────────────────────────────────────────────
# Function-level fixtures: truncate tables + fresh session per test
# ─────────────────────────────────────────────────────────────────────────────

TRUNCATE_SQL = text(
    "TRUNCATE TABLE users, organizations RESTART IDENTITY CASCADE;"
)


@pytest_asyncio.fixture
async def db():
    """Fresh DB session, tables truncated before use."""
    async with test_engine.begin() as conn:
        await conn.execute(TRUNCATE_SQL)
    async with TestSession() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    """HTTP client wired to the minimal FastAPI app + test DB."""
    async def _override_db():
        async with TestSession() as s:
            yield s

    minimal_app.dependency_overrides[get_db] = _override_db
    async with AsyncClient(transport=ASGITransport(app=minimal_app), base_url="http://test") as ac:
        yield ac
    minimal_app.dependency_overrides.clear()


# ─────────────────────────────────────────────────────────────────────────────
# Seed helper
# ─────────────────────────────────────────────────────────────────────────────

async def seed(session: AsyncSession) -> dict:
    org = Organization(name="Test Corp", slug="test-corp", settings={})
    session.add(org)
    await session.flush()

    admin = User(
        organization_id=org.id, email="admin@testcorp.com",
        password_hash=get_password_hash("Admin@12345"),
        full_name="Admin User", role=UserRole.ADMIN, is_active=True,
    )
    staff = User(
        organization_id=org.id, email="staff@testcorp.com", username="staffuser",
        password_hash=get_password_hash("Staff@12345"),
        full_name="Staff User", role=UserRole.STAFF, is_active=True,
    )
    inactive = User(
        organization_id=org.id, email="inactive@testcorp.com",
        password_hash=get_password_hash("Inactive@123"),
        full_name="Inactive User", role=UserRole.STAFF, is_active=False,
    )
    session.add_all([admin, staff, inactive])
    await session.commit()

    return {
        "admin":    {"email": "admin@testcorp.com",    "password": "Admin@12345"},
        "staff":    {"email": "staff@testcorp.com",    "password": "Staff@12345", "username": "staffuser"},
        "inactive": {"email": "inactive@testcorp.com", "password": "Inactive@123"},
    }


async def do_login(client: AsyncClient, identifier: str, password: str):
    return await client.post(
        "/api/v1/auth/login",
        data={"username": identifier, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )


async def test_faq_regeneration_and_review_workflow(client, db, monkeypatch):
    accounts = await seed(db)
    org_id = await db.scalar(select(Organization.id).where(Organization.slug == "test-corp"))
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    endpoint = "/api/v1/admin/faq-suggestions"
    assert (await client.get(endpoint, headers=headers)).json() == []

    for model_name in ("gpt-4o-mini", "text-embedding-3-small"):
        response = await client.post("/api/v1/models/api-keys", headers=headers, json={
            "provider": "openai", "model_name": model_name, "display_name": model_name, "key_value": "fixture-only",
        })
        assert response.status_code == 200

    topics = ["Bao hanh", "Thanh toan", "Giao hang"]
    for i in range(3):
        conversation = Conversation(organization_id=org_id, guest_id=f"faq-test-{i}")
        db.add(conversation)
        await db.flush()
        db.add_all(Message(conversation_id=conversation.id, sender=MessageSender.CUSTOMER,
                           content=f"{topic} o cua hang duoc xu ly the nao?") for topic in topics)
    await db.commit()

    async def embed_fixture(_service, texts):
        return [[float(text.startswith(topic)) for topic in topics] for text in texts]

    monkeypatch.setattr(EmbeddingService, "generate_embeddings_batch", embed_fixture)
    generate = AsyncMock(return_value=SimpleNamespace(content='{"question":"Cau hoi mau?","answer":"Cau tra loi mau."}'))
    monkeypatch.setattr(llm_router, "generate", generate)
    refreshed = await client.post(endpoint + "/regenerate", headers=headers)
    assert refreshed.status_code == 200
    assert refreshed.json()["generated_count"] == 3
    canned, knowledge, ignored = [row["id"] for row in refreshed.json()["suggestions"]]

    duplicate = await client.post(endpoint + "/regenerate", headers=headers)
    assert {row["id"] for row in duplicate.json()["suggestions"]} == {canned, knowledge, ignored}
    approved = await client.post(f"{endpoint}/{canned}/approve", headers=headers, json={
        "target": "canned_response", "edited_question": "Tieu de da sua", "edited_answer": "Noi dung da sua",
    })
    assert approved.status_code == 200
    row = await db.scalar(select(CannedResponse).where(CannedResponse.organization_id == org_id))
    assert row.shortcut.startswith("/faq-") and (row.title, row.content) == ("Tieu de da sua", "Noi dung da sua")

    embed = AsyncMock(side_effect=RuntimeError("fixture embedding failed"))
    monkeypatch.setattr(EmbeddingService, "generate_embedding", embed)
    kb_payload = {"target": "kb", "edited_question": "Cau hoi KB", "edited_answer": "Noi dung KB"}
    kb_url = f"{endpoint}/{knowledge}/approve"
    assert (await client.post(kb_url, headers=headers, json=kb_payload)).status_code == 502
    assert await db.scalar(select(KBDocument).where(KBDocument.organization_id == org_id)) is None
    embed.side_effect = None
    embed.return_value = [1.0, 0.0, 0.0]
    assert (await client.post(kb_url, headers=headers, json=kb_payload)).status_code == 200
    doc = await db.scalar(select(KBDocument).where(KBDocument.organization_id == org_id))
    assert doc.title == "Cau hoi KB" and "Noi dung KB" in doc.content

    assert (await client.post(f"{endpoint}/{ignored}/dismiss", headers=headers)).status_code == 200
    assert (await client.post(f"{endpoint}/{canned}/dismiss", headers=headers)).status_code == 409
    repeated = await client.post(endpoint + "/regenerate", headers=headers)
    assert repeated.json()["generated_count"] == 0
    assert {row["id"]: row["status"] for row in repeated.json()["suggestions"]} == {
        canned: "approved", knowledge: "approved", ignored: "dismissed",
    }


async def test_tenant_product_counts_exclude_deleted_and_source_removed(client, db):
    accounts = await seed(db)
    org_id = await db.scalar(select(Organization.id).where(Organization.slug == "test-corp"))
    now = datetime.now(timezone.utc)
    db.add_all([
        Product(organization_id=org_id, external_id="visible", name="Visible", is_active=True),
        Product(organization_id=org_id, external_id="inactive", name="Inactive", is_active=False),
        Product(organization_id=org_id, external_id="deleted", name="Deleted", deleted_at=now, is_active=False),
        Product(organization_id=org_id, external_id="removed", name="Removed", source_removed_at=now, is_active=False),
    ])
    await db.commit()

    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    response = await client.get("/api/v1/superadmin/analytics/orgs", headers={
        "Authorization": "Bearer " + login.json()["access_token"],
    })
    assert response.status_code == 200
    row = next(row for row in response.json()["organizations"] if row["org_id"] == str(org_id))
    assert row["total_products"] == 2
    assert row["active_products"] == 1


async def test_api_key_settings_and_runtime_share_saved_priority(client, db):
    accounts = await seed(db)
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    endpoint = "/api/v1/models/api-keys"
    org_id = await db.scalar(select(Organization.id).where(Organization.slug == "test-corp"))

    async def add_key(provider, model):
        response = await client.post(endpoint, headers=headers, json={
            "provider": provider, "model_name": model, "display_name": model, "key_value": "fixture-only",
        })
        assert response.status_code == 200
        return response.json()["id"]

    ollama = await add_key("openai", "qwen2.5:0.5b")
    gemini = await add_key("gemini", "gemini-3.1-flash-lite")
    embedding = await add_key("openai", "nomic-embed-text:latest")

    async def assert_chat_order(expected):
        response = await client.get(endpoint, headers=headers)
        assert response.status_code == 200
        rows = response.json()
        assert [row["id"] for row in rows if row["model_type"] == 1] == expected
        runtime_keys = await ApiKeyService.get_chat_keys_by_priority(db, org_id, decrypt=False)
        assert [str(key.id) for key in runtime_keys] == expected

    await assert_chat_order([gemini, ollama])
    reorder = await client.put(endpoint + "/reorder", headers=headers, json={"key_type": "chat", "key_ids": [ollama, gemini]})
    assert reorder.status_code == 200
    await assert_chat_order([ollama, gemini])
    invalid = await client.put(endpoint + "/reorder", headers=headers, json={"key_type": "chat", "key_ids": [gemini, embedding]})
    assert invalid.status_code == 409
    await assert_chat_order([ollama, gemini])


async def test_analytics_uses_selected_tenant_and_local_reporting_days(client, db, monkeypatch):
    accounts = await seed(db)
    home_org = await db.scalar(select(Organization).where(Organization.slug == "test-corp"))
    home_staff = await db.scalar(select(User).where(User.email == accounts["staff"]["email"]))
    selected_org = Organization(name="Selected tenant", slug="analytics-tenant", settings={})
    db.add(selected_org)
    await db.flush()
    author = User(
        organization_id=selected_org.id, email="author@analytics.test", full_name="Actual author",
        password_hash=home_staff.password_hash, role=UserRole.STAFF, is_active=True,
    )
    replacement = User(
        organization_id=selected_org.id, email="replacement@analytics.test", full_name="Current assignee",
        password_hash=home_staff.password_hash, role=UserRole.STAFF, is_active=True,
    )
    owner = User(
        organization_id=selected_org.id, email="owner@analytics.test",
        password_hash=home_staff.password_hash, role=UserRole.TENANT_ADMIN, is_active=True,
    )
    db.add_all([author, replacement, owner])
    await db.flush()

    zone = ZoneInfo("Asia/Ho_Chi_Minh")
    now = datetime(2026, 1, 7, 18, tzinfo=timezone.utc)
    today = now.astimezone(zone).date()
    boundary = datetime(2026, 1, 7, 17, tzinfo=timezone.utc)
    before = boundary - timedelta(seconds=1)
    monkeypatch.setattr(analytics, "_period", lambda days: analytics.AnalyticsPeriod(
        today - timedelta(days=days - 1), today, zone, now,
    ))
    old = Conversation(
        organization_id=selected_org.id, channel="api", created_at=before,
        csat_score=4, csat_submitted_at=boundary,
    )
    ai_only = Conversation(
        organization_id=selected_org.id, channel="widget", created_at=boundary,
        status=ConversationStatus.RESOLVED,
    )
    handed_off = Conversation(
        organization_id=selected_org.id, channel="widget", created_at=boundary,
        status=ConversationStatus.RESOLVED, assigned_staff_id=replacement.id,
    )
    greeting_only = Conversation(
        organization_id=selected_org.id, channel="widget", created_at=boundary,
        status=ConversationStatus.RESOLVED,
    )
    db.add_all([old, ai_only, handed_off, greeting_only, Conversation(
        organization_id=home_org.id, created_at=boundary,
    )])
    await db.flush()
    db.add_all([
        Customer(organization_id=selected_org.id, created_at=before),
        Customer(organization_id=selected_org.id, created_at=boundary),
        Message(conversation_id=old.id, sender=MessageSender.CUSTOMER, content="Follow-up", created_at=boundary),
        Message(
            conversation_id=ai_only.id, sender=MessageSender.AI, content="Model reply", created_at=boundary,
            model_used="fixture-model", confidence=0.0, extra_data={"timing_ms": {"total_ms": 250}},
        ),
        Message(
            conversation_id=greeting_only.id, sender=MessageSender.AI, content="Welcome", created_at=boundary,
            extra_data={"type": "greeting"},
        ),
        Message(
            conversation_id=handed_off.id, sender=MessageSender.STAFF, content="New reply", created_at=boundary,
            extra_data={"staff_id": str(author.id)},
        ),
        Message(
            conversation_id=handed_off.id, sender=MessageSender.STAFF, content="Legacy reply", created_at=boundary,
        ),
        ApiUsage(
            organization_id=selected_org.id, conversation_id=old.id, model="fixture-model",
            created_at=before, tokens_input=500, tokens_output=100, cost_usd=0.6,
        ),
        ApiUsage(
            organization_id=selected_org.id, conversation_id=ai_only.id, model="fixture-model",
            created_at=boundary, tokens_input=10, tokens_output=5, cost_usd=0.05,
        ),
    ])
    await db.commit()

    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    selected = {**headers, "X-Organization-Id": str(selected_org.id)}
    endpoint = "/api/v1/analytics/dashboard"
    response = await client.get(endpoint, params={"days": 1}, headers=selected)
    assert response.status_code == 200, response.text
    dashboard = response.json()
    overview = dashboard["overview"]
    assert dashboard["timezone"] == "Asia/Ho_Chi_Minh"
    assert overview["total_conversations"] == overview["resolved_conversations"] == 3
    assert overview["total_customers"] == 2
    assert overview["new_customers_in_period"] == overview["new_customers_today"] == 1
    assert overview["total_messages"] == 5
    assert (overview["customer_messages"], overview["ai_messages"], overview["system_messages"]) == (1, 1, 1)
    assert (overview["staff_messages"], overview["unattributed_staff_messages"]) == (2, 1)
    assert (overview["csat_avg"], overview["csat_submissions"]) == (4, 1)
    assert overview["avg_ai_response_ms"] == 250
    ai = dashboard["ai_performance"]
    assert (ai["auto_resolved"], ai["escalations"], ai["avg_confidence"], ai["low_confidence_count"]) == (1, 1, 0, 1)
    assert dashboard["trends"] == [{"date": str(today), "total": 3, "ai_handled": 1, "staff_handled": 1, "resolved": 3}]
    assert {row["channel"]: (row["conversations"], row["messages"]) for row in dashboard["channels"]} == {
        "widget": (3, 4), "api": (0, 1),
    }
    assert [(row["staff_name"], row["messages_sent"]) for row in dashboard["top_staff"]] == [("Actual author", 1)]
    cost = dashboard["cost_analytics"]
    assert (cost["total_requests"], cost["total_tokens"], cost["total_cost_usd"]) == (1, 15, 0.05)
    assert cost["avg_cost_per_conversation"] == 0.05
    assert cost["has_recorded_cost"] is True

    longer = (await client.get(endpoint, params={"days": 60}, headers=selected)).json()
    assert len(longer["trends"]) == 60
    assert longer["trends"][-2]["total"] == 1
    assert longer["cost_analytics"]["total_requests"] == 2
    assert (await client.get(endpoint, params={"days": 1}, headers=headers)).json()["overview"]["total_conversations"] == 1

    owner_login = await do_login(client, owner.email, accounts["staff"]["password"])
    owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}
    assert (await client.get(endpoint, params={"days": 1}, headers=owner_headers)).json()["overview"] == overview
    foreign = {**owner_headers, "X-Organization-Id": str(home_org.id)}
    assert (await client.get(endpoint, headers=foreign)).status_code == 403


async def test_product_crud_is_scoped_and_soft_deletes(client, db):
    accounts = await seed(db)
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    admin = {"Authorization": "Bearer " + login.json()["access_token"]}
    login = await do_login(client, accounts["staff"]["email"], accounts["staff"]["password"])
    staff_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    other = Organization(name="Other warehouse", slug="other-warehouse")
    db.add(other)
    await db.commit()
    other_tenant = {**admin, "X-Organization-Id": str(other.id)}

    path = "/api/v1/products/"
    payload = {"external_id": "PHONE-1", "name": "Phone", "description": "First",
               "images": ["https://example.com/first.png"]}
    assert (await client.post(path, headers=staff_headers, json=payload)).status_code == 403
    created = await client.post(path, headers=admin, json=payload)
    assert created.status_code == 201
    product = created.json()
    assert product["images"] == payload["images"] and product["synced_at"] is None
    assert (await client.post(path, headers=admin, json=payload)).status_code == 409
    assert (await client.post(path, headers=other_tenant, json=payload)).status_code == 201

    item = path + product["id"]
    edited = await client.patch(item, headers=admin, json={"name": "New name", "description": None, "images": [], "is_active": False})
    assert edited.status_code == 200
    assert edited.json()["name"] == "New name" and edited.json()["description"] is None
    assert edited.json()["images"] == [] and not edited.json()["is_active"]
    assert (await client.delete(item, headers=other_tenant)).status_code == 404
    assert (await client.delete(item, headers=staff_headers)).status_code == 403
    assert (await client.delete(item, headers=admin)).status_code == 204
    assert (await client.get(item, headers=admin)).status_code == 404
    assert (await client.get(path, headers=admin)).json() == []
    assert len((await client.get(path, headers=other_tenant)).json()) == 1
    row = await db.scalar(select(Product).where(Product.id == product["id"]))
    assert row.deleted_at is not None and not row.is_active


async def test_queued_sync_reconciles_source_without_hiding_manual_products(client, db, monkeypatch):
    accounts = await seed(db)
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    org = await db.scalar(select(Organization).where(Organization.slug == "test-corp"))
    org.product_sync_config = {"api_url": "https://example.com/products"}
    synced_at = datetime(2024, 1, 1, tzinfo=timezone.utc)
    db.add_all([
        Product(organization_id=org.id, external_id="keep", name="Kept product", synced_at=synced_at),
        Product(organization_id=org.id, external_id="gone", name="Previously inactive", synced_at=synced_at, is_active=False),
        Product(organization_id=org.id, external_id="manual", name="Manual product"),
    ])
    await db.commit()

    source = [{"id": "keep", "name": "Kept product"}]
    fetch = AsyncMock(return_value=source)
    redis = AsyncMock()
    redis.get.return_value = json.dumps({"idx": 1, "snapshot": sha256(json.dumps(source, sort_keys=True).encode()).hexdigest()})
    monkeypatch.setattr(ExternalAPIConnector, "fetch_products_with_client", fetch)
    monkeypatch.setattr("app.core.redis.get_redis", AsyncMock(return_value=redis))
    monkeypatch.setattr("app.services.product_sync.get_embedding_service", AsyncMock())
    stats = await ProductSyncService.sync_organization_products(db, org.id, job_id="test-job")
    assert stats["deactivated"] == 1 and not stats["errors"]
    catalog = (await client.get("/api/v1/products/", headers=headers)).json()
    assert {item["external_id"] for item in catalog} == {"keep", "manual"}

    fetch.return_value = []
    stats = await ProductSyncService.sync_organization_products(db, org.id, job_id="empty-list")
    assert stats["deactivated"] == 1
    catalog = (await client.get("/api/v1/products/", headers=headers)).json()
    assert [item["external_id"] for item in catalog] == ["manual"]


async def test_admin_tax_deadlines_use_selected_tenant_without_model(client, db, monkeypatch):
    accounts = await seed(db)
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    selected = Organization(name="Tax tenant", slug="tax-tenant")
    db.add(selected)
    await db.commit()
    tenant_headers = {**headers, "X-Organization-Id": str(selected.id)}
    today = date(2026, 11, 27)
    monkeypatch.setattr(admin_tools, "tax_calendar_today", lambda: today)
    monkeypatch.setattr(tax_calendar, "tax_calendar_today", lambda: today)
    get_keys = AsyncMock(side_effect=AssertionError("Calendar lookup should not call a model"))
    monkeypatch.setattr(admin_chat.ApiKeyService, "get_chat_keys_by_priority", get_keys)

    calendar = "/api/v1/admin/tax-calendar"
    for title, offset, target in [
        ("Old", -1, tenant_headers), ("Today", 0, tenant_headers),
        ("Last day", 30, tenant_headers), ("Outside period", 31, tenant_headers),
        ("Completed", 5, tenant_headers), ("Other tenant", 4, headers),
    ]:
        created = await client.post(calendar, headers=target, json={
            "title": title, "due_date": (today + timedelta(days=offset)).isoformat(),
        })
        assert created.status_code == 200, created.text
        if title == "Completed":
            path = f"{calendar}/{created.json()['event']['id']}/complete"
            assert (await client.post(path, headers=tenant_headers)).status_code == 200

    answer = await client.post("/api/v1/admin-chat", headers=tenant_headers, json={
        "agent": "legal", "message": "Các deadline thuế sắp đến trong 30 ngày tới là gì?",
        "history": [{"role": "assistant", "content": "31/06/2023 thuế suất 25%"}],
    })
    assert answer.status_code == 200, answer.text
    payload = answer.json()
    events = payload["tools_called"][0]["result"]["events"]
    assert [event["title"] for event in events] == ["Today", "Last day"]
    assert "27/11/2026" in payload["reply"] and "27/12/2026" in payload["reply"]
    assert all(value not in payload["reply"] for value in ("2023", "25%", "Other tenant", "Completed"))
    listed = await client.get(calendar, headers=tenant_headers, params={"upcoming_days": 30})
    assert [event["title"] for event in listed.json()["events"]] == ["Today", "Last day"]

    stream = await client.post("/api/v1/admin-chat/stream", headers=tenant_headers, json={
        "agent": "auto", "message": "Hạn nộp thuế trong 7 ngày tới?",
    })
    chunks = [json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
    assert [chunk["type"] for chunk in chunks] == ["content", "done"]
    assert [event["title"] for event in chunks[1]["tools_called"][0]["result"]["events"]] == ["Today"]
    empty = await client.post("/api/v1/admin-chat", headers=headers, json={"message": "Lịch thuế hôm nay?"})
    assert "chưa có mục nào" in empty.json()["reply"]
    get_keys.assert_not_awaited()


async def test_delete_tenant_after_deactivating_staff(client, db):
    accounts = await seed(db)
    login = await do_login(client, accounts["admin"]["email"], accounts["admin"]["password"])
    admin_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    home_admin = await db.scalar(select(User).where(User.email == accounts["admin"]["email"]))
    tenant = Organization(name="Disposable tenant", slug="delete-tenant-test")
    protected = Organization(name="Protected tenant", slug="protected-tenant-test")
    db.add_all([tenant, protected])
    await db.flush()
    staff_user = User(organization_id=tenant.id, email="deactivate@testcorp.com",
                      role=UserRole.STAFF, password_hash=home_admin.password_hash, is_active=True)
    owner = User(organization_id=tenant.id, email="owner-delete@testcorp.com",
                 role=UserRole.TENANT_ADMIN, password_hash=home_admin.password_hash, is_active=True)
    other_admin = User(organization_id=protected.id, email="admin-protected@testcorp.com",
                       role=UserRole.ADMIN, password_hash=home_admin.password_hash, is_active=False)
    product = Product(organization_id=tenant.id, external_id="delete-test", name="Disposable product")
    db.add_all([staff_user, owner, other_admin, product])
    await db.commit()

    url = f"/api/v1/organizations/{tenant.id}"
    tenant_headers = {**admin_headers, "X-Organization-Id": str(tenant.id)}
    owner_login = await do_login(client, owner.email, accounts["admin"]["password"])
    owner_headers = {"Authorization": "Bearer " + owner_login.json()["access_token"]}
    assert (await client.delete(url, headers=owner_headers)).status_code == 403
    for protected_id in (home_admin.organization_id, protected.id):
        assert (await client.delete(f"/api/v1/organizations/{protected_id}", headers=admin_headers)).status_code == 400

    blocked = await client.delete(url, headers=tenant_headers)
    assert blocked.status_code == 409
    assert blocked.json()["detail"]["active_staff_count"] == 1
    assert (await client.delete(f"/api/v1/staff/{staff_user.id}", headers=tenant_headers)).status_code == 200
    await db.refresh(staff_user)
    assert staff_user.is_active is False

    assert (await client.delete(url, headers=tenant_headers)).status_code == 204
    assert (await client.delete(url, headers=admin_headers)).status_code == 404
    assert await db.scalar(select(User.id).where(User.organization_id == tenant.id)) is None
    assert await db.scalar(select(Product.id).where(Product.organization_id == tenant.id)) is None
    assert await db.scalar(select(User.id).where(User.id == other_admin.id)) == other_admin.id


async def test_create_tenant_admin_and_limit_access(client, db):
    seed_accounts = await seed(db)
    login = await do_login(client, seed_accounts["admin"]["email"], seed_accounts["admin"]["password"])
    system_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    system_org = (await client.get("/api/v1/auth/me", headers=system_headers)).json()["organization_id"]
    org_api = "/api/v1/organizations"
    assert (await client.post(org_api, headers=system_headers, json={"name": "Missing email"})).status_code == 422
    create = await client.post(org_api, headers=system_headers, json={
        "name": "Tenant Test", "tenant_admin_email": "Owner@TestCorp.com",
    })
    assert create.status_code == 201
    assert create.headers["Cache-Control"] == "no-store"
    org = create.json()
    assert org["tenant_admin_email"] == "owner@testcorp.com"
    stored_user = await db.scalar(select(User).where(User.email == org["tenant_admin_email"]))
    assert stored_user.role == UserRole.TENANT_ADMIN
    assert stored_user.password_hash != org["generated_password"]

    duplicate = await client.post(org_api, headers=system_headers, json={
        "name": "Duplicate Test", "tenant_admin_email": "OWNER@testcorp.com",
    })
    assert duplicate.status_code == 409
    assert await db.scalar(select(Organization.id).where(Organization.name == "Duplicate Test")) is None
    detail = (await client.get(f"{org_api}/{org['id']}", headers=system_headers)).json()
    assert "generated_password" not in detail

    owner_login = await do_login(client, org["tenant_admin_email"], org["generated_password"])
    assert owner_login.status_code == 200
    owner = {"Authorization": "Bearer " + owner_login.json()["access_token"]}
    me = (await client.get("/api/v1/auth/me", headers=owner)).json()
    assert (me["role"], me["organization_id"]) == ("tenant_admin", org["id"])
    assert me["organization_name"] == org["name"]
    widget_api = "/api/v1/settings/widget"
    widget = await client.get(widget_api, headers=owner)
    assert widget.status_code == 200
    assert widget.json()["organization"]["id"] == org["id"]
    assert (await client.put(widget_api, headers=owner, json=widget.json())).status_code == 200
    assert (await client.get(widget_api, headers={**owner, "X-Organization-Id": system_org})).status_code == 403
    assert (await client.get(org_api, headers=owner)).status_code == 403
    assert (await client.get("/api/v1/admin/global-config", headers=owner)).status_code == 403

    assistant = await client.get("/api/v1/admin-chat/tools", headers=owner)
    assert assistant.status_code == 200
    assert "get_sales_summary" in assistant.json()
    assert "get_org_comparison" not in assistant.json()
    assert (await client.post("/api/v1/admin-chat/stream", headers={**owner, "X-Organization-Id": system_org},
                              json={"message": "Test"})).status_code == 403
    employee = await client.post("/api/v1/staff/", headers=owner, json={
        "email": "tenant-staff@testcorp.com", "full_name": "Tenant Staff",
        "generate_password": True,
    })
    assert employee.status_code == 200
    assert employee.headers["Cache-Control"] == "no-store"
    employee_data = employee.json()
    assert employee_data["role"] == "staff"
    assert (await do_login(client, employee_data["email"], employee_data["generated_password"])).status_code == 200
    staff_list = (await client.get("/api/v1/staff/", headers=owner)).json()
    assert any(row["id"] == employee_data["id"] for row in staff_list)
    assert all("generated_password" not in row for row in staff_list)
    assert (await client.post(f"/api/v1/staff/{me['id']}/reset-password", headers=owner)).status_code == 403
    foreign_staff = await db.scalar(select(User).where(User.email == seed_accounts["staff"]["email"]))
    assert (await client.put(f"/api/v1/staff/{foreign_staff.id}", headers=owner,
                             json={"full_name": "Out of scope"})).status_code == 403

    source = await db.scalar(select(Organization).where(Organization.slug == org["slug"]))
    source.product_sync_config = {"auth": {"value": "fixture-only"}, "api_url": "https://example.com", "products_path": "items"}
    source.order_sync_config = {"auth": {"value": "fixture-only"}, "schedule": {"enabled": True}, "orders_path": "orders"}
    await db.commit()
    clone = await client.post(f"{org_api}/{org['id']}/clone", headers=system_headers, json={
        "name": "Cloned tenant", "tenant_admin_email": "clone@testcorp.com",
    })
    assert clone.status_code == 201
    cloned_org = await db.scalar(select(Organization).where(Organization.slug == clone.json()["slug"]))
    assert cloned_org.product_sync_config == {"products_path": "items"}
    assert cloned_org.order_sync_config == {"orders_path": "orders"}

    async def inspect_org(organization_id):
        return organization_id

    executed, _, _ = await execute_tool_calls(
        tool_calls=[{"name": "scope", "params": {"organization_id": system_org}}],
        tool_registry={"scope": {"fn": inspect_org}},
        shared_kwargs={"organization_id": org["id"]},
    )
    assert executed[0]["result"] == org["id"]


# ═════════════════════════════════════════════════════════════════════════════
#  TEST CASES
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_tc01_login_success_admin(client, db):
    """TC01: Đăng nhập thành công → nhận JWT đầy đủ (ADMIN)."""
    users = await seed(db)
    resp = await do_login(client, users["admin"]["email"], users["admin"]["password"])

    assert resp.status_code == 200, f"TC01 FAIL [{resp.status_code}]: {resp.text}"
    body = resp.json()
    assert "access_token"  in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0


@pytest.mark.asyncio
async def test_tc02_login_by_username(client, db):
    """TC02: Đăng nhập bằng username → thành công."""
    users = await seed(db)
    creds = users["staff"]
    resp = await do_login(client, creds["username"], creds["password"])

    assert resp.status_code == 200, f"TC02 FAIL [{resp.status_code}]: {resp.text}"
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_tc03_login_wrong_password(client, db):
    """TC03: Mật khẩu sai → HTTP 401."""
    users = await seed(db)
    resp = await do_login(client, users["admin"]["email"], "WrongPassword!")

    assert resp.status_code == 401, f"TC03 FAIL [{resp.status_code}]"
    assert "detail" in resp.json()


@pytest.mark.asyncio
async def test_tc04_login_email_not_found(client, db):
    """TC04: Email không tồn tại → HTTP 401."""
    await seed(db)
    resp = await do_login(client, "ghost@nowhere.com", "AnyPass@123")

    assert resp.status_code == 401, f"TC04 FAIL [{resp.status_code}]"


@pytest.mark.asyncio
async def test_tc05_login_inactive_account(client, db):
    """TC05: Tài khoản vô hiệu hóa (is_active=False) → HTTP 400."""
    users = await seed(db)
    creds = users["inactive"]
    resp = await do_login(client, creds["email"], creds["password"])

    assert resp.status_code == 400, f"TC05 FAIL [{resp.status_code}]: {resp.text}"
    detail = resp.json().get("detail", "").lower()
    assert "vô hiệu hóa" in detail or "inactive" in detail or "disabled" in detail


@pytest.mark.asyncio
async def test_tc06_login_empty_body(client, db):
    """TC06: Form rỗng → HTTP 422 validation error."""
    resp = await client.post(
        "/api/v1/auth/login",
        data={},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert resp.status_code == 422, f"TC06 FAIL [{resp.status_code}]"


@pytest.mark.asyncio
async def test_tc07_get_me_valid_token(client, db):
    """TC07: GET /me với token hợp lệ → trả về profile chính xác."""
    users = await seed(db)
    creds = users["admin"]
    login_resp = await do_login(client, creds["email"], creds["password"])
    token = login_resp.json()["access_token"]

    resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200, f"TC07 FAIL [{resp.status_code}]: {resp.text}"
    body = resp.json()
    assert body["email"] == creds["email"]
    assert body["role"] == "admin"
    assert "id" in body
    assert "organization_id" in body


@pytest.mark.asyncio
async def test_tc08_get_me_invalid_token(client, db):
    """TC08: Token giả → HTTP 401."""
    resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert resp.status_code == 401, f"TC08 FAIL [{resp.status_code}]"


@pytest.mark.asyncio
async def test_tc09_get_me_no_token(client, db):
    """TC09: Không có Authorization header → HTTP 401."""
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401, f"TC09 FAIL [{resp.status_code}]"


@pytest.mark.asyncio
async def test_tc10_refresh_token_valid(client, db):
    """TC10: POST /refresh với refresh_token → access_token mới."""
    users = await seed(db)
    login_resp = await do_login(client, users["admin"]["email"], users["admin"]["password"])
    refresh_token = login_resp.json()["refresh_token"]

    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})

    assert resp.status_code == 200, f"TC10 FAIL [{resp.status_code}]: {resp.text}"
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_tc11_refresh_with_access_token(client, db):
    """TC11: Dùng access_token (sai type) vào /refresh → HTTP 401."""
    users = await seed(db)
    login_resp = await do_login(client, users["admin"]["email"], users["admin"]["password"])
    access_token = login_resp.json()["access_token"]

    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})

    assert resp.status_code == 401, f"TC11 FAIL [{resp.status_code}]: {resp.text}"


@pytest.mark.asyncio
async def test_tc12_logout(client, db):
    """TC12: POST /logout → HTTP 200 + message."""
    users = await seed(db)
    login_resp = await do_login(client, users["admin"]["email"], users["admin"]["password"])
    token = login_resp.json()["access_token"]

    resp = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resp.status_code == 200, f"TC12 FAIL [{resp.status_code}]"
    assert "message" in resp.json()


@pytest.mark.asyncio
async def test_tc13_change_password_success(client, db):
    """TC13: Đổi mật khẩu thành công → mật khẩu mới đăng nhập được."""
    users = await seed(db)
    creds = users["staff"]
    login_resp = await do_login(client, creds["email"], creds["password"])
    token = login_resp.json()["access_token"]

    resp = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": creds["password"], "new_password": "NewStaff@999"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, f"TC13 FAIL [{resp.status_code}]: {resp.text}"

    # Verify new password works
    resp2 = await do_login(client, creds["email"], "NewStaff@999")
    assert resp2.status_code == 200, "TC13 FAIL — mật khẩu mới không hoạt động"


@pytest.mark.asyncio
async def test_tc14_change_password_wrong_current(client, db):
    """TC14: current_password sai → HTTP 400."""
    users = await seed(db)
    creds = users["admin"]
    login_resp = await do_login(client, creds["email"], creds["password"])
    token = login_resp.json()["access_token"]

    resp = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "WrongOldPass!", "new_password": "NewAdmin@999"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400, f"TC14 FAIL [{resp.status_code}]: {resp.text}"
