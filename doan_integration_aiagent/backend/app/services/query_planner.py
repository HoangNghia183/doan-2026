"""Query Planner — analyze user question to determine which data groups to retrieve.

Supplements intent routing. When intent = product_inquiry, QueryPlan specifies
which of the 7 canonical groups are needed and any filters to apply.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Keywords for each data group
_GROUP_SIGNALS = {
    "need_pricing": [
        "giá", "bao nhiêu", "price", "cost", "rẻ", "đắt", "khuyến mãi",
        "sale", "discount", "giảm giá", "mắc", "tiền", "budget", "tầm",
    ],
    "need_category": [
        "danh mục", "loại", "category", "nhóm", "chủng loại", "dòng",
        "phân loại", "hạng mục",
    ],
    "need_variants": [
        "size", "kích thước", "màu", "color", "phiên bản", "variant",
        "sku", "lựa chọn", "biến thể", "cỡ",
    ],
    "need_detail": [
        "bảo hành", "vận chuyển", "ship", "giao hàng", "đổi trả",
        "warranty", "shipping", "return", "thông số", "spec", "trọng lượng",
    ],
    "need_reviews": [
        "đánh giá", "review", "rating", "sao", "star", "nhận xét",
        "feedback", "tốt không", "có nên mua",
    ],
}

# Filter patterns
_PRICE_FILTER_PATTERNS = {
    "max_price": [
        "dưới", "under", "below", "tối đa", "max", "không quá", "<=", "<",
    ],
    "min_price": [
        "trên", "above", "over", "tối thiểu", "min", "từ", ">=", ">",
    ],
}


@dataclass
class QueryPlan:
    """Plan for what data to retrieve for a product query."""
    search_query: str
    need_category: bool = False
    need_variants: bool = False
    need_pricing: bool = True  # Default: always include pricing
    need_detail: bool = False
    need_reviews: bool = False
    filters: Dict[str, Any] = field(default_factory=dict)
    answer_type: str = "list"  # list, single, comparison, advice


def plan_product_query(query: str) -> QueryPlan:
    """Analyze query to determine needed data groups (rule-based, no LLM).

    For fast, deterministic routing. LLM-based planning can be added later.
    """
    q_lower = query.lower()

    plan = QueryPlan(search_query=query)

    for group_key, signals in _GROUP_SIGNALS.items():
        if any(signal in q_lower for signal in signals):
            setattr(plan, group_key, True)

    # Detect answer type
    comparison_signals = ["so sánh", "compare", "vs", "hay", "nên chọn", "khác gì"]
    advice_signals = ["nên mua", "gợi ý", "recommend", "suggest", "tư vấn"]
    single_signals = ["chi tiết", "detail", "thông tin về", "about"]

    if any(s in q_lower for s in comparison_signals):
        plan.answer_type = "comparison"
        plan.need_pricing = True
        plan.need_reviews = True
    elif any(s in q_lower for s in advice_signals):
        plan.answer_type = "advice"
        plan.need_pricing = True
        plan.need_reviews = True
    elif any(s in q_lower for s in single_signals):
        plan.answer_type = "single"
        plan.need_detail = True

    # Extract price filters (basic number extraction)
    import re
    numbers = re.findall(r"(\d[\d.,]*)\s*(?:k|nghìn|ngàn|đ|dong|vnd)?", q_lower)
    if numbers:
        plan.need_pricing = True
        for pattern_key, signals in _PRICE_FILTER_PATTERNS.items():
            if any(s in q_lower for s in signals):
                try:
                    value = float(numbers[0].replace(",", "").replace(".", ""))
                    # Handle 'k' multiplier
                    if "k" in q_lower or "nghìn" in q_lower or "ngàn" in q_lower:
                        value *= 1000
                    plan.filters[pattern_key] = value
                except ValueError:
                    pass
                break

    return plan
