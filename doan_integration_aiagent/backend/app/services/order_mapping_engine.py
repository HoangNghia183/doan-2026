"""Order Mapping Engine.

Maps raw JSON order data from external API into 6 canonical groups
using JMESPath expressions configured by admin via UI.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List

import jmespath

logger = logging.getLogger(__name__)


@dataclass
class MappedOrder:
    """Output after mapping — 6 canonical groups."""
    identify: Dict[str, Any] = field(default_factory=dict)
    customer: Dict[str, Any] = field(default_factory=dict)
    financials: Dict[str, Any] = field(default_factory=dict)
    status: Dict[str, Any] = field(default_factory=dict)
    items: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)
    _raw: Dict[str, Any] = field(default_factory=dict)


def _safe_jmespath(expression: str, data: Any) -> Any:
    """JMESPath search with fallback to dot-notation for simple paths."""
    if not expression or not data:
        return None
    try:
        return jmespath.search(expression, data)
    except jmespath.exceptions.ParseError:
        # Fallback: simple dot-notation
        current = data
        for key in expression.split("."):
            key = key.strip()
            if not key:
                continue
            if isinstance(current, dict):
                current = current.get(key)
            elif isinstance(current, list):
                try:
                    current = current[int(key)]
                except (ValueError, IndexError):
                    return None
            else:
                return None
        return current


class OrderMappingEngine:
    """Map raw JSON to 6 canonical groups using admin-configured JMESPath mappings."""

    def __init__(self, mappings: Dict[str, Any]):
        self.mappings = mappings or {}

    @classmethod
    def from_org_config(cls, order_sync_config: Dict[str, Any]) -> "OrderMappingEngine":
        """Create engine from Organization.order_sync_config."""
        return cls(mappings=order_sync_config.get("mappings", {}))

    def run(self, raw: Dict[str, Any]) -> MappedOrder:
        """Map raw order data to canonical groups."""
        return MappedOrder(
            identify=self._extract_group(raw, self.mappings.get("identify", {})),
            customer=self._extract_group(raw, self.mappings.get("customer", {})),
            financials=self._extract_group(raw, self.mappings.get("financials", {})),
            status=self._extract_group(raw, self.mappings.get("status", {})),
            items=self._extract_items(raw, self.mappings.get("items", {})),
            extra=self._extract_group(raw, self.mappings.get("extra", {})),
            _raw=raw,
        )

    def _extract_group(self, raw: Dict, mapping: Dict[str, str]) -> Dict[str, Any]:
        """Extract key-value pairs using JMESPath expressions."""
        result = {}
        if not isinstance(mapping, dict):
            return result
            
        for canonical_field, jmespath_expr in mapping.items():
            if canonical_field == "array_path":
                continue
            if not jmespath_expr:
                continue
            value = _safe_jmespath(str(jmespath_expr), raw)
            if value is not None:
                result[canonical_field] = value
        return result

    def _extract_items(self, raw: Dict, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract order items using an array path."""
        if not isinstance(config, dict):
            return []
            
        arr_path = config.get("array_path", "")
        array_data = _safe_jmespath(arr_path, raw) if arr_path else None
        
        if not isinstance(array_data, list):
            return []
            
        items = []
        for v_item in array_data:
            if not isinstance(v_item, dict):
                continue
            item = {}
            for key in ("product_id", "name", "quantity", "price"):
                field_expr = config.get(key, "")
                if field_expr:
                    item[key] = _safe_jmespath(str(field_expr), v_item)
            if item:
                items.append(item)
        return items


def build_default_order_mappings_for_sample(sample: Dict[str, Any]) -> Dict[str, Any]:
    """Build a naive default mapping from sample order JSON keys."""
    keys = set(sample.keys()) if isinstance(sample, dict) else set()

    def _pick(candidates: List[str]) -> str:
        for c in candidates:
            if c in keys:
                return c
        return ""

    customer = sample.get("customer") if isinstance(sample.get("customer"), dict) else {}
    items_key = _pick(["line_items", "items", "products"])
    items = sample.get(items_key)
    first_item = items[0] if isinstance(items, list) and items and isinstance(items[0], dict) else {}

    return {
        "identify": {
            "external_order_id": _pick(["id", "order_id", "orderId", "name", "number"]),
            "created_at": _pick(["created_at", "createdAt", "date"]),
        },
        "customer": {
            "external_id": "customer.id" if "id" in customer else "",
            "phone": "customer.phone" if "phone" in customer else _pick(["phone", "customer_phone"]),
            "name": "customer.name" if "name" in customer else _pick(["customer_name", "name"]),
            "email": "customer.email" if "email" in customer else _pick(["email", "customer_email"]),
            "address": "customer.address" if "address" in customer else _pick(["shipping_address", "address"]),
        },
        "financials": {
            "total_amount": _pick(["total_price", "total", "totalAmount"]),
            "subtotal": _pick(["subtotal_price", "subtotal", "subTotal"]),
            "discount_amount": _pick(["discount_amount", "total_discounts", "discount"]),
            "shipping_fee": _pick(["total_shipping_price_set", "shipping_fee", "shipping"]),
            "currency": _pick(["currency", "currencyCode"]),
            "payment_status": _pick(["financial_status", "payment_status"]),
        },
        "status": {
            "status": _pick(["fulfillment_status", "status"]),
            "tracking_code": _pick(["tracking_code", "tracking_number"]),
            "tracking_url": _pick(["tracking_url"]),
            "carrier": _pick(["carrier", "shipping_company"]),
        },
        "items": {
            "array_path": items_key,
            "product_id": "product_id",
            "name": "name" if "name" in first_item else "title",
            "quantity": "quantity",
            "price": "price",
        },
        "extra": {
            "notes": _pick(["note", "customer_note"]),
            "coupon_code": _pick(["coupon_code"]),
            "payment_method": _pick(["payment_method"]),
            "address_status": _pick(["address_status"]),
        }
    }
