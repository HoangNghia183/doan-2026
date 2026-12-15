# ERD — phạm vi UI đồ án (đối chiếu app)

Tài liệu này mô tả **các bảng ORM (models) có mặt trên UI dashboard hiện tại** hoặc **được màn hình cụ thể gọi API trực tiếp**, để dùng trong đồ án và tránh nhầm với phần đã ẩn / redirect / chỉ bật khi feature flag.

**Nguyên tắc đồ án:** Bảng mà **chỉ** phục vụ màn hình **đã ẩn khỏi menu** (không còn trong phạm vi UI báo cáo) thì **không cần mô tả chi tiết** trong chương thiết kế và **không vẽ** thành thực thể trên ERD mặc định (ví dụ `customers` khi mục Khách hàng đã gỡ khỏi sidebar). Trên sơ đồ và bảng thuộc tính phạm vi đồ án, **không** liệt kê cột FK trỏ tới bảng đã loại (cột tương ứng có thể vẫn tồn tại trong CSDL thật).

**Bảng kê menu và route:** [ui-scope-dong-an.md](./ui-scope-dong-an.md).

**Thuộc tính đầy đủ từng bảng (theo `backend/app/models/`):** xem [`orm-models-attributes.md`](./orm-models-attributes.md).

**Nguồn rà soát:** `client/src/components/Sidebar.vue`, `client/src/router/index.ts`, `client/src/composables/useFeatureFlags.ts`, và các view tương ứng dưới `client/src/views/`.

---

## Quy tắc đưa vào / loại khỏi ERD đồ án

| Tiêu chí | Đưa vào ERD đồ án | Loại khỏi ERD đồ án |
|-----------|------------------|---------------------|
| Có route trong `/dashboard/...` **và** có mục menu (hoặc nhúng trong trang đang có menu) | Có | — |
| Có route nhưng **không** có trong sidebar (deep-link / đã ẩn cho đồ án) | **Không** mô tả / **không** vẽ entity tương ứng trong ERD mặc định | Loại |
| Route **redirect** (không còn màn hình) | Không | Có |
| Chỉ hiện khi `VITE_FEATURE_STAFF_MODULE === 'true'` | Không (vẽ bản mở rộng riêng) | Mặc định loại |
| Chỉ admin (`meta.adminOnly`) | Vẫn thuộc UI đồ án nếu đồ án mô tả admin | Staff không thấy |

---

## Kết luận rà soát nhanh (các model hay nhầm)

- **`channel_connections` — GIỮ trong ERD:** màn **Cài đặt → Facebook Fanpage** (`/dashboard/settings/channels`) gọi `GET/PUT /channel-connections` (`client/src/views/settings/channels/index.vue`, `client/src/services/channelConnections.ts`).
- **`business_hours` + `auto_replies` — LOẠI khỏi ERD UI đồ án:** API backend vẫn có (`/business-hours`, …) nhưng **không có view nào trong router dashboard** đang mount UI quản lý; file `client/src/views/SettingsView.vue` (có tab Giờ làm việc / Tự động trả lời) **không được import trong `router/index.ts`** → coi như **không thuộc UI sản phẩm hiện tại**.
- **`system_logs` — THÊM vào ERD:** trang **Khóa API** (`/dashboard/settings/api-keys`) tải nhật ký qua `GET /models/logs` (`client/src/views/settings/api-keys/index.vue`).

**Staff module** (`VITE_FEATURE_STAFF_MODULE`): khi **tắt**, router chặn các route `meta.staffModule` và sidebar ẩn lịch nhân viên / nghỉ phép / chấm công / … — các model tương ứng **không** nằm trong ERD mặc định bên dưới.

---

## Phụ lục — models có trong code nhưng ngoài phạm vi ERD mặc định

| Model / bảng | Lý do ngoài ERD mặc định |
|----------------|---------------------------|
| `StaffSchedule`, `WorkShift`, `ShiftSwapRequest`, `Holiday`, `LeaveRequest`, `AttendanceLog`, `StaffOnlineSession` | Chỉ menu/route khi `VITE_FEATURE_STAFF_MODULE=true` |
| `TaxEvent` | Route `tax-calendar` redirect về `/dashboard` |
| `ExternalUserIdentity`, `IdentitySuggestion` | Không có màn quản trị riêng; xử lý nền webhook / staff workflow |
| `BusinessHours`, `AutoReply` | Không còn màn dashboard tương ứng (xem trên) |
| `Customer` / bảng `customers` | Màn `/dashboard/customers` **đã ẩn** khỏi sidebar → **không** vẽ trong ERD mặc định; **không** mô tả trong chương thiết kế bảng phạm vi đồ án |

---

## ERD (Mermaid) — phạm vi UI đồ án mặc định

**Không** gồm thực thể `customers` và **không** ghi cột `customer_id` (FK tới `customers`) trên `conversations` / `orders` — khớp phạm vi đồ án. Các khối còn lại **map đủ thuộc tính (Column)** còn lại theo `backend/app/models/` (không rút gọn). Kiểu `vector` = embedding pgvector; `json` / `jsonb` = PostgreSQL JSON; `datetime` = `DateTime(timezone=True)` trừ `contacts.created_at` / `updated_at` là `DateTime` naive trong model.

```mermaid
erDiagram
    organizations {
        uuid id PK
        string name
        string slug
        json product_sync_config
        json order_sync_config
        json settings
        datetime created_at
        datetime updated_at
    }

    users {
        uuid id PK
        uuid organization_id FK
        string email
        string username
        string password_hash
        string full_name
        string role
        string phone
        text address
        string facebook_url
        string avatar_url
        bool is_active
        bool is_online
        datetime last_online_at
        datetime last_login
        datetime created_at
        datetime updated_at
    }

    conversations {
        uuid id PK
        uuid organization_id FK
        uuid assigned_staff_id FK
        string guest_id
        string status
        string channel
        int ai_messages_count
        int staff_messages_count
        float ai_confidence_avg
        bool needs_human_review
        text handoff_reason
        datetime handoff_at
        int csat_score
        text csat_comment
        datetime csat_submitted_at
        string detected_language
        jsonb extra_data
        datetime created_at
        datetime updated_at
        datetime resolved_at
    }

    messages {
        uuid id PK
        uuid conversation_id FK
        string sender
        text content
        json extra_data
        float confidence
        string model_used
        string external_message_id
        jsonb raw_payload
        int tokens_input
        int tokens_output
        datetime created_at
    }

    contacts {
        uuid id PK
        uuid organization_id FK
        uuid conversation_id FK
        string name
        string email
        string phone
        text address
        bool is_verified
        uuid verified_by FK
        string source
        datetime created_at
        datetime updated_at
    }

    products {
        uuid id PK
        uuid organization_id FK
        string external_id
        string name
        text description
        string thumbnail_url
        string brand
        json images
        decimal base_price
        decimal average_rating
        uuid category_id FK
        vector embedding
        json extra_data
        bool is_active
        datetime synced_at
        datetime created_at
        datetime updated_at
    }

    product_variants {
        uuid id PK
        uuid product_id FK
        string sku
        string price
        string stock
        json attributes
        vector embedding
        datetime created_at
        datetime updated_at
    }

    product_categories {
        uuid id PK
        uuid organization_id FK
        string source_cat_id
        string name
        string full_path
        text description
        uuid parent_id FK
        vector embedding
        json raw_data
        datetime created_at
        datetime updated_at
    }

    orders {
        uuid id PK
        uuid organization_id FK
        string external_order_id
        string customer_phone
        string customer_name
        string customer_email
        string total_amount
        string subtotal
        string discount_amount
        string shipping_fee
        string currency
        string payment_status
        string status
        string shipping_address
        string tracking_code
        string tracking_url
        string carrier
        json items
        json extra_data
        datetime order_date
        datetime synced_at
        datetime created_at
        datetime updated_at
    }

    kb_documents {
        uuid id PK
        uuid organization_id FK
        string title
        text content
        json tags
        string source_url
        string file_path
        vector embedding
        bool is_active
        json extra_data
        datetime created_at
        datetime updated_at
    }

    prompt_templates {
        uuid id PK
        uuid organization_id FK
        string name
        string type
        text template
        string category
        bool needs_products
        bool needs_knowledge_base
        json variables
        vector embedding
        string trigger_mode
        string trigger_intent
        int priority
        bool is_default
        bool is_active
        datetime created_at
        datetime updated_at
    }

    canned_responses {
        uuid id PK
        uuid organization_id FK
        string shortcut
        string title
        text content
        json tags
        int usage_count
        bool is_active
        datetime created_at
        datetime updated_at
    }

    api_keys {
        uuid id PK
        uuid organization_id FK
        string provider
        string display_name
        string model_name
        string base_url
        text key_encrypted
        int model_type
        bool is_active
        bool is_primary
        bool is_primary_chat
        bool is_primary_embedding
        int priority_chat
        int priority_embedding
        datetime created_at
        datetime updated_at
    }

    api_usage {
        uuid id PK
        uuid organization_id FK
        uuid api_key_id FK
        uuid conversation_id FK
        string model
        int tokens_input
        int tokens_output
        decimal cost_usd
        datetime created_at
    }

    system_logs {
        uuid id PK
        uuid organization_id FK
        string log_type
        string level
        text message
        json extra_data
        datetime created_at
    }

    channel_connections {
        uuid id PK
        uuid organization_id FK
        string channel
        string channel_external_id
        string channel_app_id
        text access_token_encrypted
        text refresh_token_encrypted
        text app_secret_encrypted
        string verify_token
        datetime token_expires_at
        string status
        text last_error
        jsonb config
        datetime created_at
        datetime updated_at
    }

    global_config {
        uuid id PK
        string key
        jsonb value
        text description
        uuid updated_by FK
        datetime updated_at
    }

    organizations ||--o{ users : có nhiều người dùng
    organizations ||--o{ conversations : có nhiều hội thoại
    organizations ||--o{ contacts : có nhiều liên hệ
    organizations ||--o{ products : có nhiều sản phẩm
    organizations ||--o{ product_categories : có nhiều danh mục
    organizations ||--o{ orders : có nhiều đơn hàng
    organizations ||--o{ kb_documents : có nhiều tài liệu KB
    organizations ||--o{ prompt_templates : có nhiều mẫu prompt
    organizations ||--o{ canned_responses : có nhiều câu trả lời mẫu
    organizations ||--o{ api_keys : có nhiều khóa API
    organizations ||--o{ api_usage : có nhiều bản ghi sử dụng API
    organizations ||--o{ system_logs : có nhiều nhật ký hệ thống
    organizations ||--o{ channel_connections : có nhiều kết nối kênh

    conversations ||--o{ messages : chứa nhiều tin nhắn
    conversations ||--o{ contacts : có nhiều liên hệ trích xuất
    conversations ||--o{ api_usage : ghi nhận sử dụng API

    users ||--o{ conversations : được gán xử lý hội thoại
    users ||--o{ contacts : xác minh liên hệ
    users ||--o{ global_config : cập nhật cấu hình chung

    products ||--o{ product_variants : có nhiều biến thể
    product_categories ||--o{ products : phân loại sản phẩm
    product_categories ||--o{ product_categories : cấp cha con

    api_keys ||--o{ api_usage : ghi nhận theo khóa API
```

**Ghi chú:** Đồng bộ sản phẩm / đơn hàng cấu hình qua JSON `organizations.product_sync_config` và `organizations.order_sync_config` (không có bảng riêng trong ORM).

---

## ERD mở rộng — khi bật `VITE_FEATURE_STAFF_MODULE=true`

Chỉ thêm vào sơ đồ khi đồ án mô tả đủ module nhân sự: `work_shifts`, `staff_schedules`, `shift_swap_requests`, `holidays`, `leave_requests`, `attendance_logs`, `staff_online_sessions` (quan hệ chi tiết theo `ForeignKey` trong `backend/app/models/*.py`).
