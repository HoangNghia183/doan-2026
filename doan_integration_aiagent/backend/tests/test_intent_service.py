"""
Nhóm 4: Intent Detection + Tool Runtime Unit Tests

quick_intent_check giờ là fallback-only:
- chỉ match một số intent deterministic (explicit command, greeting exact, product_count)
- phần còn lại để prompt-match/LLM xử lý.
"""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.intent_service import IntentDetectionService
from app.services.tool_runtime import execute_tool_calls
from app.services.contact_confirmation_service import (
    classify_contact_trigger,
    _parse_contact_trigger_label,
    _parse_contact_analyzer_payload,
)


# ---------------------------------------------------------------------------
# TC_INTENT_01 — Greeting detection
# ---------------------------------------------------------------------------

class TestGreetingIntent:
    """Nhận diện intent chào hỏi."""

    @pytest.mark.parametrize("msg", [
        "Xin chào",
        "xin chào",
        "Hi",
        "hello",
        "Hey",
        "alo",
        "chào",
    ])
    def test_greeting_detected(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is not None, f"Expected greeting intent for: '{msg}'"
        assert result.intent == "greeting"
        assert result.needs_products is False
        assert result.needs_knowledge_base is False
        assert result.source == "regex"
        assert result.confidence >= 0.9


# ---------------------------------------------------------------------------
# TC_INTENT_02 — Product query detection
# ---------------------------------------------------------------------------

class TestProductQueryIntent:
    """product_query không còn hardcode trong quick check."""

    @pytest.mark.parametrize("msg", [
        "Giá sản phẩm áo khoác bao nhiêu?",
        "Tôi muốn mua laptop",
        "Có bán điện thoại không?",
        "Tìm sản phẩm giày",
        "Gợi ý sản phẩm cho tôi",
        "Sản phẩm này còn hàng không?",
    ])
    def test_product_query_goes_to_llm_path(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None, f"Expected None (LLM path) for: '{msg}'"


# ---------------------------------------------------------------------------
# TC_INTENT_03 — Escalate detection (highest priority)
# ---------------------------------------------------------------------------

class TestEscalateIntent:
    """Chỉ explicit command mới match quick escalate."""

    @pytest.mark.parametrize("msg", [
        "/escalate",
        "/staff",
        "/nguoi",
    ])
    def test_escalate_detected(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is not None, f"Expected escalate intent for: '{msg}'"
        assert result.intent == "escalate"
        assert result.confidence == 0.1  # Very low → force escalation
        assert result.needs_products is False
        assert result.source == "regex"


# ---------------------------------------------------------------------------
# TC_INTENT_04 — Order query detection
# ---------------------------------------------------------------------------

class TestOrderQueryIntent:
    """order_query không còn hardcode trong quick check."""

    @pytest.mark.parametrize("msg", [
        "Kiểm tra đơn hàng ORD-12345",
        "Đơn hàng của tôi ở đâu?",
        "Tracking giao hàng",
        "Trạng thái đơn hàng",
        "Theo dõi đơn hàng",
    ])
    def test_order_query_goes_to_llm_path(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None, f"Expected None (LLM path) for: '{msg}'"


# ---------------------------------------------------------------------------
# TC_INTENT_05 — Complaint detection
# ---------------------------------------------------------------------------

class TestComplaintIntent:
    """complaint không còn hardcode trong quick check."""

    @pytest.mark.parametrize("msg", [
        "Tôi không hài lòng",
        "Tôi khiếu nại",
        "Tôi muốn trả hàng",
        "Hoàn tiền cho tôi",
        "Phàn nàn về dịch vụ",
    ])
    def test_complaint_goes_to_llm_path(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None, f"Expected None (LLM path) for: '{msg}'"


# ---------------------------------------------------------------------------
# TC_INTENT_EXTRA — Product Count detection
# ---------------------------------------------------------------------------

class TestProductCountIntent:
    """Nhận diện intent hỏi số lượng sản phẩm."""

    @pytest.mark.parametrize("msg", [
        "Có bao nhiêu sản phẩm?",
        "Bao nhiêu sản phẩm?",
        "Số lượng sản phẩm",
        "Tổng số sản phẩm trong hệ thống",
        "Bao nhiêu mặt hàng?",
        "Tất cả sản phẩm là gì?",
    ])
    def test_product_count_detected(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is not None, f"Expected product_count for: '{msg}'"
        assert result.intent == "product_count"
        assert result.needs_products is False  # Just need count, no embedding search


# ---------------------------------------------------------------------------
# TC_INTENT_EXTRA — Promotion detection
# ---------------------------------------------------------------------------

class TestPromotionIntent:
    """promotion_query không còn hardcode trong quick check."""

    @pytest.mark.parametrize("msg", [
        "Có khuyến mãi gì không?",
        "Sản phẩm nào đang sale?",
        "Cho tôi mã giảm giá",
        "Có voucher không?",
        "Ưu đãi hôm nay là gì?",
    ])
    def test_promotion_goes_to_llm_path(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None, f"Expected None (LLM path) for: '{msg}'"


# ---------------------------------------------------------------------------
# TC_INTENT_06 — Ambiguous messages → return None (needs LLM fallback)
# ---------------------------------------------------------------------------

class TestAmbiguousIntent:
    """Messages không match regex → cần LLM để phân loại."""

    @pytest.mark.parametrize("msg", [
        "Tôi muốn biết thêm về chính sách bảo hành",
        "Làm thế nào để sử dụng ứng dụng này?",
        "Bạn có thể giúp tôi không?",
        "Thời tiết hôm nay thế nào?",
    ])
    def test_ambiguous_returns_none(self, msg):
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None, f"Expected None (ambiguous) for: '{msg}', got: {result}"


# ---------------------------------------------------------------------------
# TC_INTENT_PRIORITY — Escalate has higher priority than product_query
# ---------------------------------------------------------------------------

class TestIntentPriority:
    """Explicit command still has priority."""

    def test_escalate_over_product(self):
        """Explicit command luôn được bắt."""
        msg = "/escalate tôi muốn tư vấn sản phẩm"
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is not None
        assert result.intent == "escalate", \
            "Escalate phải có priority cao hơn product_query"

    def test_contact_patterns(self):
        """Contact phrase không còn hardcode quick check."""
        msg = "cho tôi số điện thoại hotline"
        result = IntentDetectionService.quick_intent_check(msg)
        assert result is None


# ---------------------------------------------------------------------------
# TC_CSAT — CSAT trigger phrase detection
# ---------------------------------------------------------------------------

class TestCSATTrigger:
    """Test CSAT trigger regex from chatbot_service."""

    def test_csat_trigger_phrases(self):
        from app.services.chatbot_service import _CSAT_RE

        positive_cases = [
            "Cảm ơn bạn rất nhiều!",
            "Thanks for helping!",
            "Ok rồi, tôi hiểu",
            "Tạm biệt nhé",
            "bye bye",
            "Xong rồi, cảm ơn",
        ]
        for msg in positive_cases:
            assert _CSAT_RE.search(msg), f"Expected CSAT trigger for: '{msg}'"

    def test_non_csat_phrases(self):
        from app.services.chatbot_service import _CSAT_RE

        negative_cases = [
            "Tôi muốn mua thêm sản phẩm",
            "Giá bao nhiêu?",
            "Cho tôi xem hình ảnh",
        ]
        for msg in negative_cases:
            assert not _CSAT_RE.search(msg), f"Unexpected CSAT trigger for: '{msg}'"


# ---------------------------------------------------------------------------
# TC_HANDOFF — [HANDOFF] marker detection
# ---------------------------------------------------------------------------

class TestHandoffMarker:
    """Test [HANDOFF] marker regex from chatbot_service."""

    def test_handoff_marker_detection(self):
        from app.services.chatbot_service import _HANDOFF_RE

        assert _HANDOFF_RE.search("Tôi không thể giúp thêm. [HANDOFF]")
        assert _HANDOFF_RE.search("[handoff] please wait")
        assert not _HANDOFF_RE.search("Normal response without marker")

    def test_handoff_marker_stripping(self):
        from app.services.chatbot_service import _HANDOFF_RE

        content = "Tôi không thể giải quyết vấn đề này. [HANDOFF] Xin lỗi bạn."
        cleaned = _HANDOFF_RE.sub("", content).strip()
        assert "[HANDOFF]" not in cleaned
        assert "Xin lỗi bạn" in cleaned


class TestContactConfirmationTrigger:
    """Guard false-positive trigger for product names containing 'phone'."""

    def test_iphone_is_not_phone_support(self):
        assert classify_contact_trigger("iphone13") is None
        assert classify_contact_trigger("iphone 13 pro max") is None

    def test_phone_support_is_detected_when_explicit(self):
        assert classify_contact_trigger("goi lai cho toi") == "phone_support"
        assert classify_contact_trigger("cho toi so dien thoai hotline") == "phone_support"

    def test_product_shipping_question_does_not_trigger_contact_flow(self):
        assert (
            classify_contact_trigger("gia iphone 13 va ship ve ha noi duoc khong?")
            is None
        )

    def test_parse_ai_label_payload(self):
        assert _parse_contact_trigger_label('{"label":"place_order","confidence":0.91}') == "place_order"
        assert _parse_contact_trigger_label("```json\n{\"label\":\"phone_support\"}\n```") == "phone_support"
        assert _parse_contact_trigger_label('{"label":"none","confidence":0.8}') is None

    def test_parse_ai_analyzer_payload(self):
        label, contact = _parse_contact_analyzer_payload(
            '{"label":"place_order","contact":{"name":"Nguyen Van A","phone":"+84901234567","email":null,"address":"Ha Noi"}}'
        )
        assert label == "place_order"
        assert contact.get("name") == "Nguyen Van A"


class TestToolRuntimeExecution:
    @pytest.mark.asyncio
    async def test_execute_tool_calls_returns_results(self):
        async def _tool_a(db=None, organization_id=None, query=""):
            return {"ok": True, "q": query}

        registry = {
            "tool_a": {
                "fn": _tool_a,
                "description": "demo tool",
                "parameters": {"query": {"type": "string"}},
                "required": [],
            }
        }
        executed, context_parts, rejected = await execute_tool_calls(
            tool_calls=[{"name": "tool_a", "params": {"query": "iphone"}}],
            tool_registry=registry,
            shared_kwargs={"db": None, "organization_id": "org-1"},
        )
        assert len(executed) == 1
        assert executed[0]["tool"] == "tool_a"
        assert executed[0]["result"]["q"] == "iphone"
        assert len(context_parts) == 1
        assert rejected == []
