"""Intent Detection Service - Hybrid approach: regex → prompt match → LLM fallback"""
from typing import Dict, Optional, List
from dataclasses import dataclass
import json
import re

from app.services.llm_router import llm_router
from app.constants.intents import CANONICAL_INTENTS, normalize_intent


@dataclass
class IntentResult:
    """Result of intent detection"""
    intent: str  # canonical intent slug
    needs_products: bool
    needs_knowledge_base: bool
    confidence: float
    source: str = "unknown"  # regex, prompt_match, llm
    matched_prompt_id: Optional[str] = None


# Build CATEGORY_DEFAULTS from canonical intents (single source of truth)
CATEGORY_DEFAULTS: dict[str, dict] = {
    i["slug"]: {
        "needs_products": i["needs_products"],
        "needs_knowledge_base": i["needs_knowledge_base"],
    }
    for i in CANONICAL_INTENTS
}

# Build intent list string for LLM prompt
_INTENT_LIST = "\n".join(
    f"- {i['slug']}: {i['description_vi']}"
    for i in CANONICAL_INTENTS
)

INTENT_DETECTION_PROMPT = f"""Bạn là hệ thống phân loại intent cho chatbot e-commerce.

Phân loại câu hỏi của khách hàng vào MỘT trong các loại sau:
{_INTENT_LIST}
out_of_scope: Yêu cầu ngoài việc mua hàng và hỗ trợ khách của cửa hàng, ví dụ giải đố, viết bài tập, tin tức.
Hỏi chọn sản phẩm để chơi game là product_query. Hỏi lời giải của game là out_of_scope.

Trả lời CHÍNH XÁC theo format JSON:
{{{{
  "intent": "<intent_slug>",
  "needs_products": true/false,
  "needs_knowledge_base": true/false,
  "confidence": 0.0-1.0
}}}}

Câu hỏi khách hàng: {{message}}

JSON Response:"""

_INTENT_RETRY_SUFFIX = """

YÊU CẦU LẶP LẠI (BẮT BUỘC):
- Chỉ trả về JSON một dòng hợp lệ.
- Không dùng markdown/code fence.
- Không thêm giải thích.
"""


class IntentDetectionService:
    """
    Hybrid Intent Detection Service
    
    Flow:
    1. Quick regex check (instant, free)
    2. If prompt matched with semantic search → use prompt's needs_products/needs_kb
    3. Fallback to LLM for complex/ambiguous cases
    """
    
    @staticmethod
    def quick_intent_check(message: str) -> Optional[IntentResult]:
        """
        Lightweight fallback-only check.
        Keep only deterministic/high-precision intents here; let LLM handle the rest.
        """
        msg_lower = message.lower().strip()

        # 1) Explicit escalation commands only (high precision).
        if msg_lower in {"/escalate", "/staff", "/nguoi"} or msg_lower.startswith("/escalate "):
            return IntentResult(
                intent="escalate",
                needs_products=False,
                needs_knowledge_base=False,
                confidence=0.1,  # Very low = force escalation
                source="regex",
            )

        # 2) Greeting exact forms (cheap, deterministic).
        greetings = {"hi", "hello", "xin chào", "chao", "chào", "hey", "alo", "good morning", "good afternoon"}
        if msg_lower in greetings:
            return IntentResult(
                intent="greeting",
                needs_products=False,
                needs_knowledge_base=False,
                confidence=0.95,
                source="regex",
            )

        # 3) Product count high-confidence forms.
        count_patterns = [
            "bao nhiêu sản phẩm",
            "có bao nhiêu sản phẩm",
            "số lượng sản phẩm",
            "tổng số sản phẩm",
            "mấy sản phẩm",
            "bao nhiêu mặt hàng",
            "tổng cộng có gì",
            "liệt kê hết sản phẩm",
            "tất cả sản phẩm",
            "toàn bộ sản phẩm",
            "hệ thống có gì",
        ]
        if any(p in msg_lower for p in count_patterns):
            return IntentResult(
                intent="product_count",
                needs_products=False,
                needs_knowledge_base=False,
                confidence=0.9,
                source="regex",
            )

        # 4) Shipping/COD policy questions are general business-policy intent,
        # not product lookup intent.
        shipping_policy_signals = (
            "ship cod",
            "nhận ship",
            "nhan ship",
            "cod",
            "phí ship",
            "phi ship",
            "vận chuyển",
            "van chuyen",
            "giao tận nơi",
            "giao tan noi",
            "ship về",
            "ship ve",
        )
        if any(p in msg_lower for p in shipping_policy_signals):
            return IntentResult(
                intent="general",
                needs_products=False,
                needs_knowledge_base=True,
                confidence=0.9,
                source="regex",
            )

        # Everything else goes through prompt-match / LLM classifier.
        return None

    @staticmethod
    def _fallback_from_message(message: str, source: str = "heuristic_fallback") -> IntentResult:
        """Deterministic fallback when LLM response cannot be parsed."""
        msg = message.lower()

        shipping_policy_signals = (
            "ship cod",
            "nhận ship",
            "nhan ship",
            "cod",
            "phí ship",
            "phi ship",
            "vận chuyển",
            "van chuyen",
            "giao tận nơi",
            "giao tan noi",
            "ship về",
            "ship ve",
        )
        if any(k in msg for k in shipping_policy_signals):
            d = CATEGORY_DEFAULTS["general"]
            return IntentResult(
                intent="general",
                needs_products=False,
                needs_knowledge_base=True,
                confidence=0.8,
                source=source,
            )

        product_signals = (
            "giá", "bao nhiêu", "size", "màu", "mau", "còn hàng", "con hang",
            "sản phẩm", "san pham", "áo", "ao", "quần", "quan", "váy", "vay",
            "giày", "giay", "túi", "tui", "sku", "bán chạy", "ban chay",
            "best seller", "hot nhất", "hot nhat",
        )
        if any(k in msg for k in product_signals):
            d = CATEGORY_DEFAULTS["product_query"]
            return IntentResult(
                intent="product_query",
                needs_products=d["needs_products"],
                needs_knowledge_base=d["needs_knowledge_base"],
                confidence=0.75,
                source=source,
            )

        order_tracking_signals = ("đơn hàng", "don hang", "vận đơn", "van don", "khi nào giao", "đến đâu")
        if any(k in msg for k in order_tracking_signals):
            d = CATEGORY_DEFAULTS["order_tracking"]
            return IntentResult(
                intent="order_tracking",
                needs_products=d["needs_products"],
                needs_knowledge_base=d["needs_knowledge_base"],
                confidence=0.7,
                source=source,
            )

        d = CATEGORY_DEFAULTS["general"]
        return IntentResult(
            intent="general",
            needs_products=d["needs_products"],
            needs_knowledge_base=d["needs_knowledge_base"],
            confidence=0.5,
            source=source,
        )
    
    @staticmethod
    def from_matched_prompt(prompt) -> IntentResult:
        """
        Create IntentResult from a matched PromptTemplate.
        Uses prompt's needs_products/needs_knowledge_base if set,
        otherwise falls back to category defaults.
        """
        category = prompt.category or "general"
        defaults = CATEGORY_DEFAULTS.get(category, CATEGORY_DEFAULTS["general"])
        
        # Use prompt's explicit flags if available, otherwise use category defaults
        needs_products = getattr(prompt, 'needs_products', None)
        needs_kb = getattr(prompt, 'needs_knowledge_base', None)
        
        if needs_products is None:
            needs_products = defaults["needs_products"]
        if needs_kb is None:
            needs_kb = defaults["needs_knowledge_base"]
        
        return IntentResult(
            intent=category,
            needs_products=needs_products,
            needs_knowledge_base=needs_kb,
            confidence=0.85,
            source="prompt_match",
            matched_prompt_id=str(prompt.id),
        )
    
    @staticmethod
    async def detect_with_llm(
        message: str,
        api_key: str,
        provider: str = "gemini",
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> IntentResult:
        """
        Detect intent using LLM (fallback for complex cases).
        """
        prompt_text = INTENT_DETECTION_PROMPT.format(message=message)

        def _log_raw_block(label: str, text: str) -> None:
            # Print full raw response body for debugging parser issues.
            print(f"   [{label}] --- BEGIN ---")
            print(text)
            print(f"   [{label}] --- END ---")

        async def _call_intent_llm(prompt: str):
            return await llm_router.generate(
                model=model_name or ("gemini-1.5-flash" if "gemini" in str(provider).lower() else "gpt-4o-mini"),
                messages=[{"role": "user", "content": prompt}],
                api_key=api_key,
                provider=provider,
                base_url=base_url,
                # Do not cap completion length for intent classifier.
                max_tokens=None,
                temperature=0.0,
            )

        try:
            response = await _call_intent_llm(prompt_text)
            
            # Parse JSON response — robust extraction regardless of LLM formatting
            raw = response.content.strip()
            _log_raw_block("Intent LLM raw", raw)

            # Strip markdown code fences if present (```json ... ``` or ``` ... ```)
            fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
            if fence_match:
                raw = fence_match.group(1).strip()
            else:
                # Extract the first JSON object {...} from the raw string
                obj_match = re.search(r"\{[\s\S]*\}", raw)
                if obj_match:
                    raw = obj_match.group(0)

            try:
                data = json.loads(raw)
            except json.JSONDecodeError as parse_err:
                # One retry for malformed/incomplete JSON like "{".
                print(f"   [Intent] JSON parse failed ({parse_err}), retrying once...")
                retry_response = await _call_intent_llm(
                    prompt_text + _INTENT_RETRY_SUFFIX
                )
                retry_raw = retry_response.content.strip()
                _log_raw_block("Intent LLM raw retry", retry_raw)
                try:
                    retry_fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", retry_raw)
                    if retry_fence:
                        retry_raw = retry_fence.group(1).strip()
                    else:
                        retry_obj = re.search(r"\{[\s\S]*\}", retry_raw)
                        if retry_obj:
                            retry_raw = retry_obj.group(0)
                    data = json.loads(retry_raw)
                except Exception as retry_err:
                    print(f"   [Intent] Retry parse failed ({retry_err}), applying heuristic fallback")
                    return IntentDetectionService._fallback_from_message(
                        message=message,
                        source="llm_parse_fallback",
                    )

            label = data.get("intent", "general")
            raw_intent = "out_of_scope" if label == "out_of_scope" else normalize_intent(label)
            defaults = CATEGORY_DEFAULTS.get(raw_intent, CATEGORY_DEFAULTS["general"])
            return IntentResult(
                intent=raw_intent,
                needs_products=data.get("needs_products", defaults["needs_products"]),
                needs_knowledge_base=data.get("needs_knowledge_base", defaults["needs_knowledge_base"]),
                confidence=data.get("confidence", 0.7),
                source="llm",
            )

        except Exception as e:
            print(f"   [Intent] LLM call error ({e}), applying heuristic fallback")
            return IntentDetectionService._fallback_from_message(
                message=message,
                source="llm_error_fallback",
            )


# Singleton for easy import
intent_service = IntentDetectionService()
