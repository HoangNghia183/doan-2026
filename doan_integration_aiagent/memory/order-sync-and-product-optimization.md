# Hướng đi: Tối ưu Product + Order Sync API (tích hợp self-host)

## Bối cảnh

- **Product:** Đã có cơ chế sync từ API bên ngoài (self-host cung cấp API → chatbot gọi, map theo path, lưu Product + field definitions). Cần tối ưu trường sản phẩm và thống nhất cách dùng.
- **Order:** Cần người self-host **cung cấp API** để đồng bộ đơn hàng (giống product), sau này chatbot (và người dùng) mới tra cứu/chốt đơn dễ dàng.

Hướng đi dưới đây đáp ứng hai mục tiêu:

1. **Tối ưu các trường sản phẩm** – rõ ràng trường core vs mở rộng, sync chuẩn một nguồn, dễ RAG và tích hợp.
2. **Order sync + API contract** – thiết kế Order sync giống Product sync, và định nghĩa rõ **API contract** để người dùng self-host dễ tích hợp.

---

## Phần 1: Tối ưu trường sản phẩm (Product)

### 1.1. Chuẩn hóa model Product

- **Trường core (bắt buộc cho sync/RAG):**
  - `external_id` – ID từ hệ thống ngoài (unique per org).
  - `name`, `description` – dùng cho embedding và hiển thị.
  - `images` – array URL (optional nhưng nên có).
  - `embedding` – vector từ name+description (và có thể mở rộng từ field_values).
  - `is_active`, `synced_at`, `created_at`, `updated_at`.

- **Trường mở rộng (tùy API ngoài):**
  - **Cách 1 (hiện tại):** `extra_data` (JSON) – sync ghi các field map từ API vào đây (path → value). RAG/UI đọc từ đây hoặc từ ProductFieldValue.
  - **Cách 2 (đã có trong codebase):** `ProductFieldDefinition` + `ProductFieldValue` – mapping trong sync config trỏ `json_path` → `field_definition_id`; sync ghi vào ProductFieldValue, không chỉ extra_data.

**Đề xuất:**

- **Một nguồn sự thật:** Sync ghi dữ liệu mở rộng vào **ProductFieldValue** (theo field_mappings trong config); đồng thời có thể giữ **extra_data** như bản “flat” nhanh cho RAG (copy từ field_values hoặc từ mapping). Tránh hai nơi lệch nhau.
- **Tên cột:** Model Product dùng `extra_data` (không có cột `metadata`). Code sync hiện đang ghi `product.metadata` → cần sửa thành `product.extra_data` để tránh lỗi runtime.

### 1.2. Cấu hình sync (product_sync_config)

Giữ nguyên cấu trúc:

- `api_url`, `auth`, `products_path`, `product_id_path`, `product_name_path`, `product_description_path`.
- `field_mappings`: mỗi item có `json_path` và `field_definition_id` (hoặc tạo mới qua `create_new_field` + `new_field_label` / `new_field_type`).

Sync flow:

1. Lấy danh sách từ API theo `products_path`.
2. Với mỗi item: trích `external_id`, `name`, `description` theo path; tạo/update Product, ghi thêm field vào **extra_data** (và nếu có FieldMapper → ProductFieldValue).
3. Tạo embedding từ name + description (và có thể nối thêm các field include_in_ai).
4. Variants: nếu API trả `variants`, dùng path cấu hình (ví dụ `variants`) để sync ProductVariant (đã có trong code, cần đảm bảo biến `mapped`/data lấy đúng từ product_data).

### 1.3. Sửa lỗi trong product_sync.py (gợi ý)

- Thay mọi `product.metadata` bằng `product.extra_data`.
- Trong `_sync_single_product`, biến `mapped` không tồn tại; lấy variants từ `product_data` theo config (ví dụ connector có `variants_path` hoặc dùng path cố định `variants`). Ví dụ: `variants_data = connector._get_nested_value(product_data, "variants") or []`.

Sau khi sửa, sync vừa tối ưu trường core, vừa thống nhất mở rộng qua extra_data (và/hoặc field_values).

---

## Phần 2: Order sync – thiết kế giống Product

### 2.1. Mục tiêu

- Self-host **cung cấp API** (list orders, optional get by id).
- Chatbot backend **đồng bộ** orders vào bảng `orders` (và gắn với `customers`).
- Sau khi sync, chatbot (và sau này người dùng) có thể **tra cứu đơn**, **chốt đơn** (cập nhật status) dễ dàng.

### 2.2. Order model hiện tại (giữ nguyên)

- `customer_id` (FK → customers).
- `external_order_id` – mã đơn từ hệ thống ngoài (unique per customer hoặc per org).
- `total_amount`, `status`, `items` (JSON), `order_date`, `extra_data`, `created_at`.

Cần thêm (đề xuất):

- `synced_at` (DateTime, nullable) – lần sync cuối; `updated_at` (optional) để biết cập nhật lần cuối.

### 2.3. Order sync config (order_sync_config)

Lưu trong Organization (cột JSON mới `order_sync_config`), cấu trúc **tương tự** product_sync_config:

```json
{
  "api_url": "https://self-host.example.com/api/orders",
  "auth": { "type": "api_key", "header": "X-API-Key", "value": "..." },
  "orders_path": "data.orders",
  "order_id_path": "id",
  "customer_identifier_path": "customer.email",
  "status_path": "status",
  "total_amount_path": "total",
  "items_path": "items",
  "order_date_path": "created_at",
  "field_mappings": [
    { "json_path": "shipping_address", "internal_key": "shipping_address" }
  ]
}
```

- **customer_identifier_path:** Email hoặc phone hoặc `customer.id` từ API – dùng để **tìm hoặc tạo** Customer trong chatbot (match theo email/phone/external_id).
- **order_id_path:** Trường làm `external_order_id` (mã đơn bên ngoài).
- Các path còn lại map vào trường Order tương ứng; field_mappings ghi thêm vào `extra_data`.

### 2.4. Luồng Order sync

1. Gọi API (GET list orders, pagination nếu có).
2. Với mỗi order:
   - Lấy `customer_identifier` (email/phone/id) theo `customer_identifier_path`.
   - Tìm Customer trong org theo email/phone/external_id; không có thì tạo (nếu có đủ email hoặc phone).
   - Tìm Order theo `organization_id` + `customer_id` + `external_order_id` (hoặc chỉ external_order_id unique toàn org nếu API không phân customer).
   - Cập nhật hoặc tạo Order: status, total_amount, items, order_date, extra_data, synced_at.
3. Commit theo batch (giống product).

Dịch vụ: `OrderSyncService` + `ExternalOrderAPIConnector` (tương tự ProductSyncService / ExternalAPIConnector).

### 2.5. API contract – Self-host cung cấp gì để tích hợp dễ

Để người dùng self-host dễ tích hợp, chatbot backend **công bố contract** (trong docs hoặc trong UI cấu hình):

**Product Sync API (đã có, có thể chuẩn hóa lại):**

- **Endpoint:** GET list sản phẩm (có pagination: page, limit hoặc skip/limit).
- **Response:** JSON có mảng sản phẩm (hoặc nằm trong path cấu hình, ví dụ `data.products`).
- Mỗi item có ít nhất: **id**, **name**; nên có: **description**, **images** (array), và các field tùy chọn (price, sku, …) map qua field_mappings.

**Order Sync API (đề xuất):**

- **Endpoint:** GET list đơn hàng (có pagination: page, limit hoặc tương đương).
- **Response:** JSON có mảng đơn (hoặc path cấu hình, ví dụ `data.orders`).
- Mỗi item có ít nhất:
  - **id** (hoặc mã đơn) → `external_order_id`.
  - **customer** (object hoặc string): chứa **email** hoặc **phone** hoặc **id** để chatbot match/tạo Customer.
  - **status** (string).
  - **total** hoặc **total_amount** (số hoặc string).
  - **items** (array): danh sách sản phẩm trong đơn.
  - **created_at** hoặc **order_date** (datetime).
- Optional: GET `/orders/{id}` để sync chi tiết một đơn.

Khi self-host implement đúng contract này, người dùng chỉ cần nhập **API URL + auth** và cấu hình **path** (orders_path, order_id_path, customer_identifier_path, …) là có thể đồng bộ; tra cứu/chốt đơn sau này chỉ đọc/ghi trên DB đã sync.

---

## Phần 3: Thứ tự triển khai gợi ý

1. **Product:** Sửa lỗi sync (`extra_data` thay `metadata`, lấy variants đúng từ product_data); (optional) thống nhất ghi mở rộng qua ProductFieldValue + extra_data.
2. **Order:** Thêm cột `order_sync_config` (và nếu cần `synced_at`/`updated_at` trên Order); migration.
3. **Order:** Implement schema OrderSyncConfig, OrderSyncService, ExternalOrderAPIConnector; API GET/PUT config, POST sync (giống product_sync_config).
4. **Docs/UI:** Cập nhật tài liệu “API contract” cho Product và thêm “Order Sync API contract” để người self-host biết cần expose API như thế nào; trong UI cấu hình sync có thể link đến doc.
5. **Chatbot tools:** Khi đã có Order sync, tools `get_order_status` / `confirm_order` trong chatbot dùng dữ liệu từ bảng orders (và có thể gọi lại sync nếu cần “làm mới” trước khi tra/chốt).

Kết quả: trường sản phẩm rõ ràng, sync product ổn định; Order có cơ chế sync và contract API rõ ràng, người dùng có API order để tra cứu và tích hợp dễ dàng.
