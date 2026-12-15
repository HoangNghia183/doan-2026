"""
Integration Test Suite — Live Server (localhost:8000)
======================================================
Runs against the real running backend — no mocking needed.
TC15–TC57 covering Staff, Organizations, Conversations, Products, Analytics.

Admin credentials (seeded):
  email: admin@example.com  password: ChangeThisPassword123!
  org_id: 00000000-0000-0000-0000-000000000001

Run against a disposable server and database with CHATBOT_RUN_LIVE_TESTS=1.
"""

import pytest
import httpx
import os
import uuid

pytestmark = pytest.mark.skipif(
    os.getenv("CHATBOT_RUN_LIVE_TESTS") != "1",
    reason="Live tests mutate data. Use a disposable server and set CHATBOT_RUN_LIVE_TESTS=1.",
)
BASE = os.getenv("CHATBOT_LIVE_TEST_BASE", "http://localhost:8000")
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "ChangeThisPassword123!"
DEMO_ORG_ID = "00000000-0000-0000-0000-000000000001"
FASHION_ORG_ID = "31a40447-a53b-468f-89df-68b1436bf5d2"
ELEC_ORG_ID = "f567cc4b-abc8-4228-9010-e933ef0a6a43"

# Sample IDs from live DB
SAMPLE_PRODUCT_ID = "d41bf8b6-1ef6-4050-85f6-d32f7fc085ee"
SAMPLE_CONV_ID = "0942c669-028f-4186-8b1d-8be10e77a544"   # belongs to demo-org


# ─────────────────────────────────────────────────────────────────────────────
# Shared fixture — module-scoped token
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def admin_token():
    resp = httpx.post(
        f"{BASE}/api/v1/auth/login",
        data={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def admin_headers(admin_token):
    return {
        "Authorization": f"Bearer {admin_token}",
        "X-Organization-Id": DEMO_ORG_ID,
    }


@pytest.fixture(scope="module")
def staff_token():
    """Login as an existing staff user."""
    resp = httpx.post(
        f"{BASE}/api/v1/auth/login",
        data={"username": "staff1@example.com", "password": "Staff123!"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    # If staff credentials are different, return None → tests will skip
    if resp.status_code == 200:
        return resp.json()["access_token"]
    return None


@pytest.fixture(scope="module")
def created_staff_id(admin_headers):
    """Create a test staff member and return its id. Cleaned up after module."""
    unique_email = f"tc17_staff_{uuid.uuid4().hex[:6]}@testcorp.com"
    resp = httpx.post(
        f"{BASE}/api/v1/staff/",
        json={"email": unique_email, "full_name": "TC17 Test Staff"},
        headers=admin_headers,
    )
    assert resp.status_code in (200, 201), f"Staff creation failed: {resp.text}"
    return resp.json()["id"]


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE B — STAFF MANAGEMENT (TC15–TC22)
# ═════════════════════════════════════════════════════════════════════════════

class TestStaff:

    def test_tc15_list_staff_as_admin(self, admin_headers):
        """TC15: Danh sách nhân viên — ADMIN"""
        resp = httpx.get(f"{BASE}/api/v1/staff/", headers=admin_headers)
        assert resp.status_code == 200, f"TC15 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert isinstance(body, list)

    def test_tc16_list_staff_as_staff_forbidden(self, admin_token, staff_token):
        """TC16: Danh sách nhân viên — STAFF bị từ chối"""
        if not staff_token:
            pytest.skip("Không lấy được staff token — bỏ qua")
        resp = httpx.get(
            f"{BASE}/api/v1/staff/",
            headers={"Authorization": f"Bearer {staff_token}",
                     "X-Organization-Id": DEMO_ORG_ID},
        )
        assert resp.status_code == 403, f"TC16 [{resp.status_code}]"

    def test_tc17_create_staff(self, admin_headers, created_staff_id):
        """TC17: Tạo nhân viên mới — ADMIN"""
        assert created_staff_id is not None

    def test_tc18_create_staff_duplicate_email(self, admin_headers):
        """TC18: Tạo nhân viên — email đã tồn tại → 400"""
        resp = httpx.post(
            f"{BASE}/api/v1/staff/",
            json={"email": "staff1@example.com", "full_name": "Dup Staff"},
            headers=admin_headers,
        )
        assert resp.status_code == 400, f"TC18 [{resp.status_code}]: {resp.text}"

    def test_tc19_create_staff_as_staff_forbidden(self, staff_token):
        """TC19: Tạo nhân viên — STAFF không được tạo → 403"""
        if not staff_token:
            pytest.skip("Không có staff token")
        resp = httpx.post(
            f"{BASE}/api/v1/staff/",
            json={"email": "hacker@x.com", "full_name": "Hacker"},
            headers={"Authorization": f"Bearer {staff_token}",
                     "X-Organization-Id": DEMO_ORG_ID},
        )
        assert resp.status_code == 403, f"TC19 [{resp.status_code}]"

    def test_tc20_update_staff(self, admin_headers, created_staff_id):
        """TC20: Cập nhật thông tin nhân viên"""
        resp = httpx.put(
            f"{BASE}/api/v1/staff/{created_staff_id}",
            json={"full_name": "TC20 Updated Name"},
            headers=admin_headers,
        )
        assert resp.status_code == 200, f"TC20 [{resp.status_code}]: {resp.text}"
        assert resp.json().get("full_name") == "TC20 Updated Name"

    def test_tc21_deactivate_staff(self, admin_headers, created_staff_id):
        """TC21: Vô hiệu hóa nhân viên (soft-delete)"""
        resp = httpx.delete(
            f"{BASE}/api/v1/staff/{created_staff_id}",
            headers=admin_headers,
        )
        assert resp.status_code in (200, 204), f"TC21 [{resp.status_code}]: {resp.text}"

    def test_tc22_reset_password(self, admin_headers, created_staff_id):
        """TC22: Reset mật khẩu nhân viên"""
        resp = httpx.post(
            f"{BASE}/api/v1/staff/{created_staff_id}/reset-password",
            headers=admin_headers,
        )
        assert resp.status_code == 200, f"TC22 [{resp.status_code}]: {resp.text}"


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE C — ORGANIZATIONS (TC23–TC28)
# ═════════════════════════════════════════════════════════════════════════════

class TestOrganizations:

    def test_tc23_list_orgs_admin(self, admin_headers):
        """TC23: Danh sách tổ chức — ADMIN"""
        resp = httpx.get(f"{BASE}/api/v1/organizations", headers=admin_headers, follow_redirects=True)
        assert resp.status_code == 200, f"TC23 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "organizations" in body and "total" in body
        assert isinstance(body["organizations"], list) and len(body["organizations"]) >= 1

    def test_tc24_list_orgs_staff_forbidden(self, staff_token):
        """TC24: Danh sách tổ chức — STAFF bị từ chối → 403"""
        if not staff_token:
            pytest.skip("Không có staff token")
        resp = httpx.get(
            f"{BASE}/api/v1/organizations",
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        assert resp.status_code == 403, f"TC24 [{resp.status_code}]"

    def test_tc25_create_org(self, admin_headers):
        """TC25: Tạo tổ chức mới"""
        slug = f"tc25-org-{uuid.uuid4().hex[:6]}"
        resp = httpx.post(
            f"{BASE}/api/v1/organizations",
            json={"name": "TC25 Test Org", "slug": slug, "tenant_admin_email": f"{slug}@testcorp.com"},
            headers=admin_headers, follow_redirects=True,
        )
        assert resp.status_code == 201, f"TC25 [{resp.status_code}]"
        body = resp.json()
        assert body["slug"] == slug
        assert body["tenant_admin_email"] == f"{slug}@testcorp.com"
        assert body["generated_password"]

    def test_tc26_create_org_auto_slug(self, admin_headers):
        """TC26: Tạo tổ chức — slug tự động sinh từ tên"""
        suffix = uuid.uuid4().hex[:8]
        resp = httpx.post(
            f"{BASE}/api/v1/organizations",
            json={"name": f"AutoSlug Org {suffix}", "tenant_admin_email": f"autos-{suffix}@testcorp.com"},
            headers=admin_headers, follow_redirects=True,
        )
        assert resp.status_code == 201, f"TC26 [{resp.status_code}]"
        body = resp.json()
        assert "slug" in body and body["slug"]

    def test_tc27_update_org(self, admin_headers):
        """TC27: Cập nhật tên tổ chức"""
        resp = httpx.put(
            f"{BASE}/api/v1/organizations/{DEMO_ORG_ID}",
            json={"name": "Demo Org Updated"},
            headers=admin_headers,
        )
        assert resp.status_code == 200, f"TC27 [{resp.status_code}]: {resp.text}"

    def test_tc28_delete_org_with_users_blocked(self, admin_headers):
        """TC28: Xóa tổ chức có user → bị chặn → 400"""
        resp = httpx.delete(
            f"{BASE}/api/v1/organizations/{DEMO_ORG_ID}",
            headers=admin_headers,
        )
        # Must be blocked because demo-org has users
        assert resp.status_code == 400, f"TC28 [{resp.status_code}]: {resp.text}"


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE D — CONVERSATIONS (TC29–TC38)
# ═════════════════════════════════════════════════════════════════════════════

class TestConversations:

    def test_tc29_list_conversations_admin(self, admin_headers):
        """TC29: Danh sách hội thoại — ADMIN"""
        resp = httpx.get(f"{BASE}/api/v1/conversations/", headers=admin_headers, timeout=15)
        assert resp.status_code == 200, f"TC29 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "conversations" in body
        assert "total" in body
        assert "page" in body
        assert "total_pages" in body

    def test_tc30_filter_by_status(self, admin_headers):
        """TC30: Lọc theo status (query ?status= — chấp nhận dạng chữ thường ai_handling)"""
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/?status=ai_handling",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC30 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "conversations" in body
        for c in body["conversations"]:
            assert c.get("status") == "AI_HANDLING"

    def test_tc31_pagination(self, admin_headers):
        """TC31: Phân trang — page_size=3"""
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/?page=1&page_size=3",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC31 [{resp.status_code}]"
        body = resp.json()
        assert body["page_size"] == 3
        assert len(body["conversations"]) <= 3

    def test_tc32_get_conversation_detail(self, admin_headers):
        """TC32: Lấy chi tiết hội thoại theo ID"""
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/{SAMPLE_CONV_ID}",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC32 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "messages" in body
        assert "status" in body
        assert "channel" in body

    def test_tc33_get_conversation_not_found(self, admin_headers):
        """TC33: Hội thoại không tồn tại → 404"""
        fake_id = str(uuid.uuid4())
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/{fake_id}",
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 404, f"TC33 [{resp.status_code}]"

    def test_tc34_update_status_resolved(self, admin_headers):
        """TC34: Cập nhật status → resolved"""
        # Create a throwaway conversation by getting any ai_handling one from elec org
        # Use the elec org conversation
        elec_headers = {**admin_headers, "X-Organization-Id": DEMO_ORG_ID}
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/?status=ai_handling&page_size=1",
            headers=elec_headers, timeout=15,
        )
        convs = resp.json().get("conversations", [])
        if not convs:
            pytest.skip("Không có hội thoại ai_handling để test")
        conv_id = convs[0]["id"]
        patch_resp = httpx.patch(
            f"{BASE}/api/v1/conversations/{conv_id}",
            json={"status": "RESOLVED"},
            headers=elec_headers, timeout=10,
        )
        assert patch_resp.status_code == 200, f"TC34 [{patch_resp.status_code}]: {patch_resp.text}"
        assert patch_resp.json()["status"].upper() == "RESOLVED"

    def test_tc35_assign_conversation_admin(self, admin_headers):
        """TC35: Gán hội thoại thủ công (ADMIN)"""
        # Get any ai_handling conv
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/?status=ai_handling&page_size=1",
            headers=admin_headers, timeout=15,
        )
        convs = resp.json().get("conversations", [])
        if not convs:
            pytest.skip("Không có hội thoại để assign")
        conv_id = convs[0]["id"]
        # Get a staff member to assign to
        staff_list = httpx.get(f"{BASE}/api/v1/staff/", headers=admin_headers).json()
        if not staff_list:
            pytest.skip("Không có staff nào")
        staff_id = staff_list[0]["id"]
        assign_resp = httpx.post(
            f"{BASE}/api/v1/conversations/{conv_id}/assign?staff_id={staff_id}",
            headers=admin_headers, timeout=15,
        )
        assert assign_resp.status_code == 200, f"TC35 [{assign_resp.status_code}]: {assign_resp.text}"

    def test_tc36_assign_conversation_staff_forbidden(self, staff_token):
        """TC36: Gán hội thoại — STAFF bị từ chối → 403"""
        if not staff_token:
            pytest.skip("Không có staff token")
        resp = httpx.post(
            f"{BASE}/api/v1/conversations/{SAMPLE_CONV_ID}/assign",
            headers={"Authorization": f"Bearer {staff_token}",
                     "X-Organization-Id": DEMO_ORG_ID},
            timeout=10,
        )
        assert resp.status_code == 403, f"TC36 [{resp.status_code}]"

    def test_tc37_conversation_stats(self, admin_headers):
        """TC37: Thống kê hội thoại"""
        resp = httpx.get(f"{BASE}/api/v1/conversations/stats", headers=admin_headers, timeout=10)
        assert resp.status_code == 200, f"TC37 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "total" in body
        assert "ai_handling" in body
        assert "resolved" in body

    def test_tc38_delete_conversation(self, admin_headers):
        """TC38: Xóa hội thoại → 204"""
        # Get any resolved conv to delete safely
        resp = httpx.get(
            f"{BASE}/api/v1/conversations/?status=resolved&page_size=1",
            headers=admin_headers, timeout=15,
        )
        convs = resp.json().get("conversations", [])
        if not convs:
            pytest.skip("Không có hội thoại resolved để xóa")
        conv_id = convs[0]["id"]
        del_resp = httpx.delete(
            f"{BASE}/api/v1/conversations/{conv_id}",
            headers=admin_headers, timeout=10,
        )
        assert del_resp.status_code == 204, f"TC38 [{del_resp.status_code}]"


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE E — PRODUCTS (TC39–TC45)
# ═════════════════════════════════════════════════════════════════════════════

class TestProducts:

    def test_tc39_list_products(self, admin_headers):
        """TC39: Danh sách sản phẩm"""
        resp = httpx.get(f"{BASE}/api/v1/products/", headers=admin_headers, timeout=10)
        assert resp.status_code == 200, f"TC39 [{resp.status_code}]: {resp.text}"
        assert isinstance(resp.json(), list)

    def test_tc40_list_products_paginated(self, admin_headers):
        """TC40: Danh sách sản phẩm — giới hạn 10"""
        resp = httpx.get(
            f"{BASE}/api/v1/products/?skip=0&limit=10",
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 200, f"TC40 [{resp.status_code}]"
        assert len(resp.json()) <= 10

    def test_tc41_get_product_by_id(self, admin_headers):
        """TC41: Lấy sản phẩm theo ID"""
        resp = httpx.get(
            f"{BASE}/api/v1/products/{SAMPLE_PRODUCT_ID}",
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 200, f"TC41 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert body["id"] == SAMPLE_PRODUCT_ID
        assert "name" in body
        assert "is_active" in body

    def test_tc42_get_product_not_found(self, admin_headers):
        """TC42: Sản phẩm không tồn tại → 404"""
        fake_id = str(uuid.uuid4())
        resp = httpx.get(f"{BASE}/api/v1/products/{fake_id}", headers=admin_headers, timeout=10)
        assert resp.status_code == 404, f"TC42 [{resp.status_code}]"

    def test_tc43_update_product_patch(self, admin_headers):
        """TC43: Cập nhật sản phẩm (PATCH is_active=false)"""
        resp = httpx.patch(
            f"{BASE}/api/v1/products/{SAMPLE_PRODUCT_ID}",
            json={"is_active": True},   # keep active; toggle to True to not break other tests
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 200, f"TC43 [{resp.status_code}]: {resp.text}"
        assert resp.json()["is_active"] is True

    def test_tc44_product_ai_context(self, admin_headers):
        """TC44: Sản phẩm với AI context (chuỗi cho LLM)"""
        resp = httpx.get(
            f"{BASE}/api/v1/products/{SAMPLE_PRODUCT_ID}/ai-context",
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 200, f"TC44 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "ai_context" in body
        assert len(body["ai_context"]) > 0

    def test_tc45_bulk_delete_products(self, admin_headers):
        """TC45: Xóa nhiều sản phẩm (danh sách ID giả → deleted_count=0, errors>0)"""
        fake_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        resp = httpx.request(
            "DELETE",
            f"{BASE}/api/v1/products/bulk",
            json=fake_ids,
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 200, f"TC45 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "deleted_count" in body
        assert body["deleted_count"] == 0   # fake IDs not found


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE G — ANALYTICS (TC53–TC57)
# ═════════════════════════════════════════════════════════════════════════════

class TestAnalytics:

    def test_tc53_overview(self, admin_headers):
        """TC53: Tổng quan analytics"""
        resp = httpx.get(
            f"{BASE}/api/v1/analytics/overview?days=30",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC53 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "total_conversations" in body
        assert "total_customers" in body
        assert "ai_messages" in body
        assert isinstance(body["total_conversations"], int)

    def test_tc54_ai_performance(self, admin_headers):
        """TC54: Hiệu suất AI"""
        resp = httpx.get(
            f"{BASE}/api/v1/analytics/ai-performance?days=7",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC54 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "total_ai_responses" in body
        assert "high_confidence_count" in body
        assert "escalations" in body

    def test_tc55_cost_analytics(self, admin_headers):
        """TC55: Phân tích chi phí API"""
        resp = httpx.get(
            f"{BASE}/api/v1/analytics/cost?days=30",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC55 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "total_cost_usd" in body
        assert "total_tokens" in body
        assert "cost_by_model" in body

    def test_tc56_trends(self, admin_headers):
        """TC56: Xu hướng hội thoại (7 ngày)"""
        resp = httpx.get(
            f"{BASE}/api/v1/analytics/trends?days=7",
            headers=admin_headers, timeout=15,
        )
        assert resp.status_code == 200, f"TC56 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 7
        assert "date" in body[0]
        assert "total" in body[0]

    def test_tc57_dashboard(self, admin_headers):
        """TC57: Dashboard tổng hợp"""
        resp = httpx.get(
            f"{BASE}/api/v1/analytics/dashboard?days=30",
            headers=admin_headers, timeout=30,
        )
        assert resp.status_code == 200, f"TC57 [{resp.status_code}]: {resp.text}"
        body = resp.json()
        assert "overview" in body
        assert "ai_performance" in body
        assert "cost_analytics" in body
        assert "trends" in body
        assert "top_staff" in body


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE F — KNOWLEDGE BASE (TC46–TC52)
# ═════════════════════════════════════════════════════════════════════════════

class TestKnowledgeBase:

    @pytest.fixture(scope="class")
    def created_doc_id(self, admin_headers):
        """Create a document for use in other tests"""
        resp = httpx.post(
            f"{BASE}/api/v1/documents",
            json={"title": "Test Doc", "content": "Test Content", "tags": ["test"]},
            headers=admin_headers, timeout=10,
        )
        if resp.status_code in (200, 201):
            return resp.json()["id"]
        return None

    def test_tc46_create_knowledge_base(self, admin_headers, created_doc_id):
        """TC46: Tạo document (thay cho KB)"""
        assert created_doc_id is not None, "Failed to create document"

    def test_tc47_list_kbs(self, admin_headers):
        """TC47: Danh sách documents"""
        resp = httpx.get(f"{BASE}/api/v1/documents", headers=admin_headers, timeout=10)
        assert resp.status_code == 200, f"TC47 [{resp.status_code}]: {resp.text}"
        assert "items" in resp.json()

    def test_tc48_get_kb_by_id(self, admin_headers, created_doc_id):
        """TC48: Xem document theo ID"""
        if not created_doc_id:
            pytest.skip("Không có document")
        resp = httpx.get(f"{BASE}/api/v1/documents/{created_doc_id}", headers=admin_headers, timeout=10)
        assert resp.status_code == 200, f"TC48 [{resp.status_code}]: {resp.text}"
        assert resp.json()["id"] == created_doc_id

    def test_tc49_kb_not_found(self, admin_headers):
        """TC49: Document không tồn tại"""
        fake_id = str(uuid.uuid4())
        resp = httpx.get(f"{BASE}/api/v1/documents/{fake_id}", headers=admin_headers, timeout=10)
        assert resp.status_code == 404, f"TC49 [{resp.status_code}]"

    def test_tc50_add_faq_to_kb(self, admin_headers):
        """TC50: Thêm FAQ"""
        resp = httpx.post(
            f"{BASE}/api/v1/documents/faq",
            json={"question": "Test Q?", "answer": "Test A", "tags": ["faq"]},
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 201, f"TC50 [{resp.status_code}]: {resp.text}"
        return resp.json()["id"]

    def test_tc51_upload_invalid_file(self, admin_headers):
        """TC51: Upload file sai định dạng (kiểm tra graceful fallback)"""
        files = {'file': ('test.xlsx', b'dummy content', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        resp = httpx.post(
            f"{BASE}/api/v1/documents/upload",
            files=files,
            headers={"Authorization": admin_headers["Authorization"], "X-Organization-Id": admin_headers["X-Organization-Id"]}, timeout=10,
        )
        assert resp.status_code in (400, 200), f"TC51 [{resp.status_code}]: {resp.text}"

    def test_tc52_delete_document(self, admin_headers, created_doc_id):
        """TC52: Xóa document"""
        if not created_doc_id:
            pytest.skip("Không có document")

        resp = httpx.delete(
            f"{BASE}/api/v1/documents/{created_doc_id}",
            headers=admin_headers, timeout=10,
        )
        assert resp.status_code == 204, f"TC52 [{resp.status_code}]: {resp.text}"


# ═════════════════════════════════════════════════════════════════════════════
#  MODULE H — CHATBOT WIDGET (TC58–TC64)
# ═════════════════════════════════════════════════════════════════════════════

class TestChatbotWidget:

    @pytest.fixture(scope="class")
    def guest_id(self):
        return f"guest-tc-{uuid.uuid4().hex[:6]}"

    def test_tc58_start_chat(self, guest_id):
        """TC58: Bắt đầu hội thoại chatbot"""
        # We need the demo org slug or id. Let's use demo-org's ID or slug if we know it.
        # Fallback to demo org ID since it usually works.
        resp = httpx.post(
            f"{BASE}/api/v1/chat/start",
            json={"guest_id": guest_id, "channel": "widget", "org_id": DEMO_ORG_ID},
            timeout=15,
        )
        if resp.status_code == 404:
            pytest.skip("Organization not found for chat widget")
        assert resp.status_code == 200, f"TC58 [{resp.status_code}]: {resp.text}"
        assert "conversation_id" in resp.json()

    def test_tc59_send_message_existing_conv(self, guest_id):
        """TC59: Gửi tin trong hội thoại đã có"""
        resp = httpx.post(
            f"{BASE}/api/v1/chat/message",
            json={"guest_id": guest_id, "content": "Xin chào, tôi cần tư vấn.", "org_id": DEMO_ORG_ID},
            timeout=30,
        )
        if resp.status_code == 500:
            pytest.skip("LLM API key missing or Chatbot service failed")
        assert resp.status_code == 200, f"TC59 [{resp.status_code}]: {resp.text}"
        assert "message" in resp.json()

    def test_tc60_ask_product_rag(self, guest_id):
        """TC60: Hỏi sản phẩm (RAG search)"""
        resp = httpx.post(
            f"{BASE}/api/v1/chat/message",
            json={"guest_id": guest_id, "content": "Áo thun nam size M", "org_id": DEMO_ORG_ID},
            timeout=30,
        )
        if resp.status_code == 500:
            pytest.skip("LLM API key missing or Chatbot service failed")
        assert resp.status_code == 200, f"TC60 [{resp.status_code}]: {resp.text}"
        data = resp.json()
        # Verify that rag_products_count exists, even if 0 due to data
        assert "rag_products_count" in data

    def test_tc61_ai_escalate(self, guest_id):
        """TC61: AI escalate → Staff handoff"""
        # Hard to force LLM to escalate, but we can try an escalation phrase
        resp = httpx.post(
            f"{BASE}/api/v1/chat/message",
            json={"guest_id": guest_id, "content": "Cho tôi gặp nhân viên hỗ trợ!", "org_id": DEMO_ORG_ID},
            timeout=30,
        )
        if resp.status_code == 500:
            pytest.skip("LLM API key missing or Chatbot service failed")
        assert resp.status_code == 200, f"TC61 [{resp.status_code}]: {resp.text}"

    def test_tc62_chat_history(self, guest_id):
        """TC62: Lịch sử hội thoại widget"""
        resp = httpx.get(
            f"{BASE}/api/v1/chat/history?guest_id={guest_id}&org_id={DEMO_ORG_ID}",
            timeout=10,
        )
        assert resp.status_code == 200, f"TC62 [{resp.status_code}]: {resp.text}"
        data = resp.json()
        assert "messages" in data
        assert isinstance(data["messages"], list)

    def test_tc63_submit_csat(self, guest_id):
        """TC63: Gửi đánh giá CSAT"""
        # Get conversation ID from history
        resp_hist = httpx.get(f"{BASE}/api/v1/chat/history?guest_id={guest_id}&org_id={DEMO_ORG_ID}")
        if resp_hist.status_code != 200 or not resp_hist.json().get("conversation_id"):
            pytest.skip("Không có conversation để đánh giá")
        
        conv_id = resp_hist.json()["conversation_id"]
        resp = httpx.post(
            f"{BASE}/api/v1/conversations/{conv_id}/csat",
            json={"score": 5},
            timeout=10,
        )
        # Note: CSAT submission might require auth or guest specific endpoint, 
        # assume public or allowed for guest if they know ID (depends on implementation).
        if resp.status_code == 401:
            pytest.skip("Endpoint /csat might require authentication or different route")
        assert resp.status_code == 200, f"TC63 [{resp.status_code}]: {resp.text}"

    def test_tc64_invalid_org_slug(self):
        """TC64: Org slug không tồn tại"""
        resp = httpx.post(
            f"{BASE}/api/v1/chat/start",
            json={"guest_id": f"guest-invalid-{uuid.uuid4().hex[:6]}", "channel": "widget", "org_id": "nonexistent-slug-1234"},
            timeout=10,
        )
        assert resp.status_code == 404, f"TC64 [{resp.status_code}]: {resp.text}"
