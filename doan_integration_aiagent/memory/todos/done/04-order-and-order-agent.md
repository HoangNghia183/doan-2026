# Epic 04 - Order And Order Agent

## Status

- Epic status: `done`
- Priority: `high`

## Muc tieu

Mo rong he thong de agent co the thuc su lam viec voi don hang:

- dong bo order
- tra cuu order
- chot don
- theo doi trang thai

## Hien trang

- Da co model `Order` va `Customer`
- Da co customer context co recent orders
- [x] Da nang cap model `Order`: them `organization_id`, `synced_at`, `updated_at`, `UniqueConstraint(org+external_id)`
- [x] Da them `order_sync_config` vao `Organization`
- [x] Da tao `OrderSyncService` + `ExternalOrderAPIConnector`
- [x] Da tao schema `order_sync.py` (Pydantic)
- [x] Da tao API router `order_sync_config.py` (GET/PUT config, POST test, POST sync, GET stats, GET history, GET/PATCH orders)
- [x] Da tao `order_tools.py` (tool layer cho agent)
- [x] Da dang ky router `/api/v1/order-sync` trong main.py
- [x] Da them `ORDER_SYNC` LogType vao `SystemLog`
- [x] Da tao migration `e4a9f2c10b35_add_order_sync_and_order_updates.py` (da chay thanh cong)
- [x] Frontend UI cho order sync config (OrderSyncSettingsView.vue)
- [x] Tich hop ORDER_TOOLS vao chat engine (Step 2.5 trong chatbot_service.py)

## TODO lon

- [x] Xay order sync foundation
- [x] Xay order integration contract
- [x] Tao tool layer cho order agent
- [x] Tach agent use-case cho order (tich hop vao chat engine)

## TODO nho

### 1. Order sync foundation

- [x] Them `order_sync_config` vao Organization
- [x] Tao `OrderSyncService`
- [x] Ho tro manual sync
- [ ] Ho tro scheduled sync (can wire vao sync_scheduler tuong tu product)

### 2. Order integration contract

- [x] Chot payload `order.created` / `order.updated` (qua ExternalOrderAPIConnector.extract_order_fields)
- [x] Chot quy tac map `status` (ghi vao Order.status)
- [x] Chot identifier cho tra cuu order (external_order_id, customer email/phone/external_id)

### 3. Tool layer

- [x] Tao `get_order_status`
- [x] Tao `lookup_customer_orders`
- [x] Tao `confirm_order`
- [x] Tao `cancel_order`
- [x] Tao `search_orders`

### 4. Agent behavior

- [x] Xac dinh agent nao duoc phep chot don — chi dung tools search/status trong chatbot, khong confirm/cancel
- [x] Xac dinh luong xac minh — Step 2.5 extract order ID, fallback to search_orders
- [ ] Them handoff sang staff neu confidence thap (defer)
- [x] Frontend: trang cau hinh order sync (OrderSyncSettingsView.vue)

## Notes

- Order agent chi that su manh khi co tools, khong chi dua vao prompt.
- Migration e4a9f2c10b35 da chay thanh cong tren DB.
- `_get_nested` duoc export tu `order_sync.py` de dung trong router (test connection endpoint).
- Tool registry `ORDER_TOOLS` trong `order_tools.py` cho phep agent dispatch loop goi theo ten.
- scheduled sync cho order chua duoc wire vao APScheduler — can lam them o buoc sau.
- Session 2026-03-08: Da tich hop ORDER_TOOLS vao chatbot_service.py (Step 2.5).
  - Detect order_query/order_tracking intent → extract order ID bang regex → goi get_order_status hoac search_orders.
  - Inject ket qua vao system prompt duoi dang JSON block.
  - Chatbot chi READ order (search + status), khong confirm/cancel de an toan.
- Da tao OrderSyncSettingsView.vue: config, test, sync, history, orders table.
- Da them sidebar entry "Order Sync" trong Tich hop group.
- Da them route settings-order-sync.
