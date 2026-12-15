"""Configure and verify sync for the dedicated Mach Mobile tenant."""

import json
import sys
import time
from uuid import NAMESPACE_URL, uuid5

import httpx

from app.config import settings


TENANT_NAME = "Mạch Mobile Demo"
TENANT_SLUG = "mach-mobile-demo"


def call(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if not response.is_success:
        raise RuntimeError(f"{method} {path}: HTTP {response.status_code}")
    return response.json() if response.content else None


def update_mapping(client, path, payload, keep_existing):
    if keep_existing:
        current = call(client, "GET", path)
        mappings = dict(current.get("mappings") or {})
        for group, fields in payload["mappings"].items():
            mappings[group] = {**mappings.get(group, {}), **fields}
        payload = {**current, **payload, "mappings": mappings}
    call(client, "PUT", path, json=payload)


def configure(client, config):
    if config["setup"]:
        configure_widget(client)
    auth = {"auth_type": "bearer", "auth_value": config["token"]}
    origin = config["origin"].rstrip("/")
    keep_existing = not config["setup"]
    update_mapping(client, "/product-sync/config", {
        **auth, "api_url": origin + "/integration/products", "products_path": "products", "product_id_path": "id",
        "mappings": {
            "search": {"name": "name", "description": "description", "brand": "brand"},
            "category": {"strategy": "flat_string", "category_name": "category"},
            "pricing": {"base_price": "price", "stock": "stock"},
            "variants": {"strategy": "from_product", "sku": "id", "price": "price",
                         "stock": "stock", "attributes": "variant_attributes"},
            "detail": {"product_url": "url", "specs": "specs"},
            "media": {"images": "images", "thumbnail": "images[0]"},
        },
    }, keep_existing)
    update_mapping(client, "/order-sync/config", {
        **auth, "api_url": origin + "/integration/orders", "orders_path": "orders",
        "mappings": {
            "identify": {"external_order_id": "id", "created_at": "created_at"},
            "customer": {"external_id": "customer.id", "name": "customer.name", "email": "customer.email",
                         "phone": "customer.phone", "address": "customer.address"},
            "financials": {"total_amount": "total", "subtotal": "subtotal", "discount_amount": "discount_amount",
                           "shipping_fee": "shipping_fee", "currency": "currency", "payment_status": "payment_status"},
            "status": {"status": "status"},
            "items": {"array_path": "items", "product_id": "product_id", "name": "name",
                      "quantity": "quantity", "price": "price"},
            "extra": {"payment_method": "payment_method", "coupon_code": "coupon_code", "address_status": "address_status"},
        },
    }, keep_existing)


WIDGET_THEME = {
    "primary_color": "#913b2b",
    "background_theme": "minimal",
    "animation": "fade",
    "ai_bubble_bg": "#efe3d3",
    "ai_bubble_text": "#302218",
    "customer_bubble_bg": "#913b2b",
    "customer_bubble_text": "#ffffff",
    "staff_bubble_bg": "#efe3d3",
    "staff_bubble_text": "#302218",
}


def refresh_widget_theme(client):
    widget = call(client, "GET", "/settings/widget")["widget_settings"]
    widget["theme"] = {**(widget.get("theme") or {}), **WIDGET_THEME}
    call(client, "PUT", "/settings/widget", json=widget)
    print("Updated theme for Mạch Mobile widget.", flush=True)


def configure_widget(client):
    call(client, "PUT", "/settings/widget", json={
        "welcome_message": "Chào bạn! Mạch Mobile có thể giúp tư vấn điện thoại và tra cứu đơn hàng.",
        "placeholder_text": "Hỏi Mạch Mobile…",
        "theme": WIDGET_THEME,
    })


def configure_local_models(client):
    models = httpx.get("http://ollama:11434/api/tags", timeout=8)
    if not models.is_success:
        raise RuntimeError("Local Ollama is unavailable")
    installed = {item["name"] for item in models.json()["models"]}
    keys = call(client, "GET", "/models/api-keys")
    for model, kind in (("qwen2.5:0.5b", 1), ("nomic-embed-text:latest", 2)):
        if model not in installed or any(key["is_active"] and key["model_type"] == kind for key in keys):
            continue
        call(client, "POST", "/models/api-keys", json={
            "provider": "openai",
            "key_value": "ollama-local",
            "display_name": model + " (Ollama cục bộ)",
            "model_name": model,
            "base_url": "http://ollama:11434/v1",
        })
        print(f"Configured local model {model}.", flush=True)


def configure_checkout(client, config):
    path = "/settings/lookup-integration"
    current = call(client, "GET", path)
    desired = {
        "enabled": True,
        "website_origin": current["website_origin"] or config["publicOrigin"],
        "session_endpoint": current["session_endpoint"] or "/api/shop/me",
        "commerce_endpoint": current["commerce_endpoint"] or "/api/shop/chat/commerce",
    }
    if any(current[key] != value for key, value in desired.items()):
        call(client, "PUT", path, json=desired)
    print("Storefront-only order lookup enabled.", flush=True)


def sync(client, source_products, source_orders):
    previous = call(client, "GET", "/product-sync/history", params={"limit": 1})["items"]
    job = call(client, "POST", "/product-sync/sync")
    if not job["success"]:
        raise RuntimeError("Product sync could not be started")
    result = call(client, "POST", "/order-sync/sync")
    if not result["success"] or result["errors"]:
        raise RuntimeError(f"Order sync failed with {result['errors']} row error(s)")
    for _ in range(45):
        history = call(client, "GET", "/product-sync/history", params={"limit": 1})["items"]
        if history and (not previous or history[0]["id"] != previous[0]["id"]):
            if history[0]["errors"] or history[0]["level"] == "error":
                raise RuntimeError("Product sync reported row errors")
            break
        time.sleep(2)
    else:
        raise RuntimeError("Product sync did not finish within 90 seconds")

    products = call(client, "GET", "/products/", params={"limit": 1000})
    orders = call(client, "GET", "/order-sync/orders", params={"limit": 500})
    customers = {}
    for offset in range(0, 500, 100):
        page = call(client, "GET", "/customers", params={"limit": 100, "offset": offset})
        customers.update({item["id"]: item["external_id"] for item in page})
        if len(page) < 100:
            break
    expected_products = {product["id"] for product in source_products if product["catalog_active"]}
    if {item["external_id"] for item in products if item["is_active"]} != expected_products:
        raise RuntimeError("Active product IDs differ between the store and tenant")
    by_id = {item["external_order_id"]: item for item in orders}
    for source in source_orders:
        order = by_id.get(source["id"])
        if not order or customers.get(order["customer_id"]) != source["customer"]["id"]:
            raise RuntimeError(f"Order {source['id']} is missing or linked to the wrong customer")
        for source_key, order_key in (("subtotal", "subtotal"), ("discount_amount", "discount_amount"),
                                      ("shipping_fee", "shipping_fee"), ("total", "total_amount")):
            value = source.get(source_key)
            if order.get(order_key) != (None if value is None else str(value)):
                raise RuntimeError(f"Order {source['id']} has mismatched {source_key}")
    print(f"Verified {len(expected_products)} products and {len(source_orders)} orders with matching customer accounts.", flush=True)


def install_accessory_templates(client):
    groups = {"Tai nghe":{"fields":["Kiểu đeo","Kết nối","Chống ồn","Thời lượng nghe","Bảo hành"],"ids":["MM-HW-SE4","MM-RB6","MM-CH520"]},"Sạc dự phòng":{"fields":["Dung lượng pin","Công suất đầu ra","Cổng sạc","Bảo hành"],"ids":["MM-A1695","MM-BEL20"]}}
    templates = call(client, "GET", "/products/manage/templates")["templates"]
    for name, group in groups.items():
        template_id = str(uuid5(NAMESPACE_URL, TENANT_SLUG + "/catalog/" + name))
        template = next((t for t in templates if t["id"] == template_id or t["name"] == name), None)
        if template is None:
            fields = [{"id": str(uuid5(NAMESPACE_URL, template_id + key)), "label": key, "source": key} for key in group["fields"]]
            template = call(client, "PUT", "/products/manage/templates", json={"id": template_id, "name": name, "fields": fields})
        for sku in group["ids"]:
            params = {"external_id": sku}
            meta = call(client, "GET", "/products/manage/attributes", params=params)
            if not meta["revision"]:
                call(client, "PUT", "/products/manage/attributes", params=params, json={**meta, "template": template["id"]})


def configure_customers(client, config):
    setup = {"api_url": config["origin"].rstrip("/") + "/integration/customers",
             "bearer_token": config["token"], "customers_path": "customers"}
    preview = call(client, "POST", "/customers/sync/test", json=setup)
    call(client, "PUT", "/customers/sync/config", json=setup)
    result = call(client, "POST", "/customers/sync/run")
    again = call(client, "POST", "/customers/sync/run")
    if result["total"] != preview["total"] or again["created"] or again["updated"]:
        raise RuntimeError("Customer import counts changed unexpectedly when re-run")
    print(f"Verified {again['total']} customers and repeat import with no duplicates.", flush=True)


def main():
    config = json.load(sys.stdin)
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=40) as client:
        login = call(client, "POST", "/auth/login", data={"username": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD})
        client.headers["Authorization"] = "Bearer " + login["access_token"]
        tenants = call(client, "GET", "/organizations", params={"limit": 1000})["organizations"]
        tenant = next((item for item in tenants if item["slug"] == TENANT_SLUG), None)
        if tenant is None and config["setup"]:
            raise RuntimeError(
                f"Create '{TENANT_NAME}' with slug '{TENANT_SLUG}' and a tenant administrator "
                "in the dashboard, then run setup again"
            )
        if tenant is None or tenant["name"] != TENANT_NAME:
            raise RuntimeError("Dedicated storefront tenant not found")
        print(f"Tenant {tenant['slug']}: {tenant['id']}", flush=True)
        client.headers["X-Organization-Id"] = tenant["id"]
        if config.get("widgetTheme"):
            refresh_widget_theme(client)
            return
        if config["setup"] or config.get("customersOnly"):
            configure_customers(client, config)
        if config.get("customersOnly"):
            return
        if config["setup"] or config.get("refreshMappings"):
            configure(client, config)
        if config.get("checkout") or config["setup"]:
            configure_checkout(client, config)
        if config["localAi"]:
            configure_local_models(client)
        if config.get("checkout") and not config["setup"] and not config["localAi"]:
            return
        with httpx.Client(timeout=40, base_url=config["origin"], headers={"Authorization": "Bearer " + config["token"]}) as store:
            products = call(store, "GET", "/integration/products")["products"]
            orders = call(store, "GET", "/integration/orders")["orders"]
        sync(client, products, orders)
        if config.get('accessories'):
            install_accessory_templates(client)


if __name__ == "__main__":
    main()
