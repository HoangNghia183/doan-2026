# Thuộc tính đầy đủ các bảng ORM (`backend/app/models/`)

Tài liệu được trích **trực tiếp từ định nghĩa SQLAlchemy** trong repo (PostgreSQL). Cột chỉ xuất hiện trên **bảng** (Column), không liệt kê `relationship()` vì không map thành cột DB.

**Phạm vi đồ án (báo cáo):** Bảng `customers` và mọi cột FK tới `customers` **không** liệt kê dưới đây — xem `backend/app/models/` cho định nghĩa đầy đủ.

**Ghi chú kiểu:**

- `UUID` = `sqlalchemy.dialects.postgresql.UUID(as_uuid=True)` → PostgreSQL `UUID`.
- `DateTime(tz)` = `DateTime(timezone=True)`.
- `DateTime` (không tz) = timezone-naive (ví dụ `contacts.created_at`).
- `Vector()` = `pgvector.sqlalchemy.Vector` (chiều vector theo cấu hình embedding).
- `JSON` / `JSONB` = PostgreSQL `json` / `jsonb`.
- `ARRAY(String)` = PostgreSQL `text[]` (hoặc tương đương).
- Enum Python (`SQLEnum`) lưu theo giá trị enum (thường là chuỗi value).

---

## `organizations` — `Organization`

| Thuộc tính | Kiểu | Nullable | Mặc định / Ghi chú |
|------------|------|----------|-------------------|
| `id` | UUID | PK | `uuid4` |
| `name` | String(255) | NOT NULL | |
| `slug` | String(100) | NOT NULL | unique, index |
| `product_sync_config` | JSON | NULL | |
| `order_sync_config` | JSON | NULL | |
| `settings` | JSON | NOT NULL | default `{}` (callable) |
| `created_at` | DateTime(tz) | NOT NULL | `server_default=now()` |
| `updated_at` | DateTime(tz) | NOT NULL | `now()`, onupdate |

---

## `users` — `User`

**Enum `UserRole`:** `admin`, `staff`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `email` | String(255) | NOT NULL | unique, index |
| `username` | String(100) | NULL | index |
| `password_hash` | String(255) | NOT NULL | |
| `full_name` | String(255) | NULL | |
| `role` | SQLEnum(UserRole) | NOT NULL | default `STAFF` |
| `phone` | String(50) | NULL | |
| `address` | Text | NULL | |
| `facebook_url` | String(500) | NULL | |
| `avatar_url` | String(1000) | NULL | |
| `is_active` | Boolean | NOT NULL | default `True` |
| `is_online` | Boolean | NOT NULL | default `False` |
| `last_online_at` | DateTime(tz) | NULL | |
| `last_login` | DateTime(tz) | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `orders` — `Order`

**Ràng buộc:** `UniqueConstraint(organization_id, external_order_id)`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `external_order_id` | String(255) | NOT NULL | index |
| `customer_phone` | String(50) | NULL | index |
| `customer_name` | String(255) | NULL | |
| `customer_email` | String(255) | NULL | index |
| `total_amount` | String(50) | NULL | |
| `subtotal` | String(50) | NULL | |
| `discount_amount` | String(50) | NULL | |
| `shipping_fee` | String(50) | NULL | |
| `currency` | String(10) | NULL | default `VND` |
| `payment_status` | String(50) | NULL | |
| `status` | String(100) | NULL | index |
| `shipping_address` | String(1000) | NULL | |
| `tracking_code` | String(255) | NULL | |
| `tracking_url` | String(1000) | NULL | |
| `carrier` | String(100) | NULL | |
| `items` | JSON | default `[]` | |
| `extra_data` | JSON | default `{}` | |
| `order_date` | DateTime(tz) | NULL | |
| `synced_at` | DateTime(tz) | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `conversations` — `Conversation`

**Enum `ConversationStatus`:** `AI_HANDLING`, `STAFF_HANDLING`, `RESOLVED`, `CLOSED` (giá trị chuỗi trùng PostgreSQL enum)

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `assigned_staff_id` | UUID → `users.id` | NULL | FK SET NULL, index |
| `guest_id` | String(100) | NULL | index |
| `status` | SQLEnum(ConversationStatus) | NOT NULL | default `AI_HANDLING`, index |
| `channel` | String(50) | NOT NULL | default `widget` |
| `ai_messages_count` | Integer | NOT NULL | default `0` |
| `staff_messages_count` | Integer | NOT NULL | default `0` |
| `ai_confidence_avg` | Float | NULL | |
| `needs_human_review` | Boolean | NOT NULL | default `False`, index |
| `handoff_reason` | Text | NULL | |
| `handoff_at` | DateTime(tz) | NULL | |
| `csat_score` | Integer | NULL | 1–5 |
| `csat_comment` | Text | NULL | |
| `csat_submitted_at` | DateTime(tz) | NULL | |
| `detected_language` | String(10) | NULL | |
| `extra_data` | JSONB | NOT NULL | server default `'{}'::jsonb` |
| `created_at` | DateTime(tz) | NOT NULL | `now()`, index |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |
| `resolved_at` | DateTime(tz) | NULL | |

---

## `messages` — `Message`

**Enum `MessageSender`:** `customer`, `ai`, `staff`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `conversation_id` | UUID → `conversations.id` | NOT NULL | FK CASCADE, index |
| `sender` | SQLEnum(MessageSender) | NOT NULL | |
| `content` | Text | NOT NULL | |
| `extra_data` | JSON | default `{}` | |
| `confidence` | Float | NULL | |
| `model_used` | String(100) | NULL | |
| `external_message_id` | String(255) | NULL | index |
| `raw_payload` | JSONB | NULL | |
| `tokens_input` | Integer | NULL | |
| `tokens_output` | Integer | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()`, index |

---

## `contacts` — `Contact`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | `uuid4` |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK |
| `conversation_id` | UUID → `conversations.id` | NOT NULL | FK |
| `name` | String(255) | NULL | |
| `email` | String(255) | NULL | |
| `phone` | String(50) | NULL | |
| `address` | Text | NULL | |
| `is_verified` | Boolean | default `False` | |
| `verified_by` | UUID → `users.id` | NULL | FK |
| `source` | String(50) | default `extracted` | |
| `created_at` | DateTime | default `utcnow` | naive |
| `updated_at` | DateTime | onupdate | naive |

---

## `products` — `Product`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `external_id` | String(255) | NOT NULL | index |
| `name` | String(500) | NOT NULL | |
| `description` | Text | NULL | |
| `thumbnail_url` | String(2000) | NULL | |
| `brand` | String(500) | NULL | |
| `images` | ARRAY(String) | default `[]` | |
| `base_price` | Numeric | NULL | |
| `average_rating` | Numeric | NULL | |
| `category_id` | UUID → `product_categories.id` | NULL | FK SET NULL, index |
| `embedding` | Vector | NULL | RAG |
| `extra_data` | JSON | default `{}` | |
| `is_active` | Boolean | NOT NULL | default `True` |
| `synced_at` | DateTime(tz) | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `product_variants` — `ProductVariant`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `product_id` | UUID → `products.id` | NOT NULL | FK CASCADE, index |
| `sku` | String(255) | NULL | index |
| `price` | String(50) | NULL | |
| `stock` | String(50) | NULL | |
| `attributes` | JSON | default `{}` | |
| `embedding` | Vector | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `product_categories` — `ProductCategory`

**Ràng buộc:** `UniqueConstraint(organization_id, source_cat_id)` tên `uq_org_source_cat`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `source_cat_id` | String(255) | NULL | |
| `name` | String(500) | NOT NULL | |
| `full_path` | String(2000) | NULL | |
| `description` | Text | NULL | |
| `parent_id` | UUID → `product_categories.id` | NULL | FK SET NULL, cây phân cấp |
| `embedding` | Vector | NULL | |
| `raw_data` | JSON | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `prompt_templates` — `PromptTemplate`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `name` | String(255) | NOT NULL | |
| `type` | String(50) | NOT NULL | default `system` (`system` \| `assistant`) |
| `template` | Text | NOT NULL | |
| `category` | String(100) | NOT NULL | default `general`, index |
| `needs_products` | Boolean | NOT NULL | default `True` |
| `needs_knowledge_base` | Boolean | NOT NULL | default `False` |
| `variables` | JSON | default `[]` | |
| `embedding` | Vector | NULL | |
| `trigger_mode` | String(50) | NOT NULL | default `semantic` |
| `trigger_intent` | String(100) | NULL | index |
| `priority` | Integer | NOT NULL | default `100` |
| `is_default` | Boolean | NOT NULL | default `False` |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `kb_documents` — `KBDocument`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `title` | String(500) | NOT NULL | |
| `content` | Text | NOT NULL | |
| `tags` | ARRAY(String) | NOT NULL | default `[]` |
| `source_url` | String(500) | NULL | |
| `file_path` | String(500) | NULL | |
| `embedding` | Vector | NULL | |
| `is_active` | Boolean | NOT NULL | default `True` |
| `extra_data` | JSON | default `{}` | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `canned_responses` — `CannedResponse`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `shortcut` | String(50) | NOT NULL | index |
| `title` | String(255) | NOT NULL | |
| `content` | Text | NOT NULL | |
| `tags` | ARRAY(String) | default `[]` | |
| `usage_count` | Integer | NOT NULL | default `0` |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `api_keys` — `ApiKey`

**Enum `AIProvider`:** `openai`, `gemini`, `deepseek`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `provider` | SQLEnum(AIProvider) | NOT NULL | |
| `display_name` | String(255) | NULL | |
| `model_name` | String(100) | NULL | |
| `base_url` | String(500) | NULL | |
| `key_encrypted` | Text | NOT NULL | |
| `model_type` | Integer | NULL | 1=chat, 2=embedding |
| `is_active` | Boolean | NOT NULL | default `True` |
| `is_primary` | Boolean | NOT NULL | default `False` (legacy) |
| `is_primary_chat` | Boolean | NOT NULL | default `False` |
| `is_primary_embedding` | Boolean | NOT NULL | default `False` |
| `priority_chat` | Integer | NULL | |
| `priority_embedding` | Integer | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `api_usage` — `ApiUsage`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `api_key_id` | UUID → `api_keys.id` | NULL | FK SET NULL, index |
| `conversation_id` | UUID → `conversations.id` | NULL | FK SET NULL, index |
| `model` | String(100) | NOT NULL | |
| `tokens_input` | Integer | NOT NULL | default `0` |
| `tokens_output` | Integer | NOT NULL | default `0` |
| `cost_usd` | Numeric(10,6) | NOT NULL | default `0` |
| `created_at` | DateTime(tz) | NOT NULL | `now()`, index |

---

## `system_logs` — `SystemLog`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `log_type` | String(50) | NOT NULL | index |
| `level` | String(20) | NOT NULL | index |
| `message` | Text | NOT NULL | |
| `extra_data` | JSON | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()`, index |

---

## `channel_connections` — `ChannelConnection`

**Enum `ChannelType`:** `facebook`, `widget`  
**Enum `ChannelConnectionStatus`:** `connected`, `disconnected`, `error`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `channel` | SQLEnum(ChannelType) | NOT NULL | index |
| `channel_external_id` | String(255) | NULL | index |
| `channel_app_id` | String(255) | NULL | |
| `access_token_encrypted` | Text | NULL | |
| `refresh_token_encrypted` | Text | NULL | |
| `app_secret_encrypted` | Text | NULL | |
| `verify_token` | String(255) | NULL | |
| `token_expires_at` | DateTime(tz) | NULL | |
| `status` | SQLEnum(ChannelConnectionStatus) | NOT NULL | default `DISCONNECTED`, index |
| `last_error` | Text | NULL | |
| `config` | JSONB | NOT NULL | default `{}` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `global_config` — `GlobalConfig`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `key` | String(100) | NOT NULL | unique, index |
| `value` | JSONB | NULL | |
| `description` | Text | NULL | |
| `updated_by` | UUID → `users.id` | NULL | FK SET NULL |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `business_hours` — `BusinessHours`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `day_of_week` | Integer | NOT NULL | 0=CN … 6=T7 |
| `start_time` | Time | NOT NULL | |
| `end_time` | Time | NOT NULL | |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |

---

## `auto_replies` — `AutoReply`

**Enum `AutoReplyType`:** `outside_hours`, `holiday`, `busy`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `type` | SQLEnum(AutoReplyType) | NOT NULL | **unique=True** (theo model) |
| `message` | Text | NOT NULL | |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `staff_schedules` — `StaffSchedule`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `user_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `work_shift_id` | UUID → `work_shifts.id` | NULL | FK CASCADE, index |
| `day_of_week` | Integer | NOT NULL | |
| `start_time` | Time | NOT NULL | |
| `end_time` | Time | NOT NULL | |
| `status` | String(20) | NOT NULL | default `pending` (RegistrationStatus) |
| `week_start_date` | Date | NULL | index |
| `auto_assigned` | Boolean | NOT NULL | default `False` |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `work_shifts` — `WorkShift`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `name` | String(100) | NOT NULL | |
| `day_of_week` | Integer | NOT NULL | |
| `start_time` | Time | NOT NULL | |
| `end_time` | Time | NOT NULL | |
| `max_staff` | Integer | NOT NULL | default `1` |
| `registration_deadline_day` | Integer | NOT NULL | default `5` |
| `registration_deadline_time` | Time | NOT NULL | default 22:00 |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_by` | UUID → `users.id` | NULL | FK SET NULL |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `shift_swap_requests` — `ShiftSwapRequest`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `requester_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `requester_schedule_id` | UUID → `staff_schedules.id` | NOT NULL | FK CASCADE |
| `target_user_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `target_schedule_id` | UUID → `staff_schedules.id` | NOT NULL | FK CASCADE |
| `week_start_date` | Date | NULL | |
| `status` | String(20) | NOT NULL | default `pending` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `holidays` — `Holiday`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `date` | Date | NOT NULL | index |
| `name` | String(255) | NOT NULL | |
| `source` | String(50) | NOT NULL | default `manual` |
| `is_active` | Boolean | NOT NULL | default `True` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `staff_online_sessions` — `StaffOnlineSession`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `user_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `online_at` | DateTime(tz) | NOT NULL | server default `now()` |
| `offline_at` | DateTime(tz) | NULL | NULL = đang online |
| `duration_minutes` | Integer | NULL | |

---

## `tax_events` — `TaxEvent`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `title` | String(255) | NOT NULL | |
| `description` | Text | NULL | |
| `due_date` | Date | NOT NULL | index |
| `is_recurring` | Boolean | NOT NULL | default `False` |
| `recurrence_rule` | String(100) | NULL | |
| `is_completed` | Boolean | NOT NULL | default `False` |
| `category` | String(50) | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `leave_requests` — `LeaveRequest`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `user_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `org_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `leave_type` | String(20) | NOT NULL | default `annual` |
| `start_date` | Date | NOT NULL | |
| `end_date` | Date | NOT NULL | |
| `reason` | Text | NULL | |
| `status` | String(20) | NOT NULL | default `pending` |
| `reviewed_by` | UUID → `users.id` | NULL | FK SET NULL |
| `reviewed_at` | DateTime(tz) | NULL | |
| `review_note` | Text | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `attendance_logs` — `AttendanceLog`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `user_id` | UUID → `users.id` | NOT NULL | FK CASCADE, index |
| `org_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `shift_id` | UUID → `work_shifts.id` | NULL | FK SET NULL, index |
| `check_in_at` | DateTime(tz) | NOT NULL | |
| `check_out_at` | DateTime(tz) | NULL | |
| `ip_address` | String(45) | NULL | |
| `method` | String(10) | NOT NULL | default `manual` |
| `note` | Text | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |

---

## `external_user_identities` — `ExternalUserIdentity`

**Ràng buộc:** `UniqueConstraint(organization_id, channel, external_user_id)`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `channel` | SQLEnum(ChannelType) | NOT NULL | index |
| `external_user_id` | String(255) | NOT NULL | index |
| `channel_external_id` | String(255) | NULL | index |
| `profile` | JSONB | NOT NULL | default `{}` |
| `notes` | Text | NULL | |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## `identity_suggestions` — `IdentitySuggestion`

**Enum `IdentitySuggestionStatus`:** `pending`, `confirmed`, `rejected`

| Thuộc tính | Kiểu | Nullable | Ghi chú |
|------------|------|----------|---------|
| `id` | UUID | PK | |
| `organization_id` | UUID → `organizations.id` | NOT NULL | FK CASCADE, index |
| `conversation_id` | UUID → `conversations.id` | NOT NULL | FK CASCADE, index |
| `source_channel` | SQLEnum(ChannelType) | NOT NULL | index |
| `suggested_name` | String(255) | NULL | |
| `suggested_email` | String(255) | NULL | index |
| `suggested_phone` | String(50) | NULL | index |
| `extracted_from_message_id` | UUID → `messages.id` | NULL | FK SET NULL, index |
| `status` | SQLEnum(IdentitySuggestionStatus) | NOT NULL | default `PENDING`, index |
| `review_note` | Text | NULL | |
| `reviewed_by_user_id` | UUID → `users.id` | NULL | FK SET NULL, index |
| `reviewed_at` | DateTime(tz) | NULL | |
| `raw_extraction` | JSONB | NOT NULL | default `{}` |
| `created_at` | DateTime(tz) | NOT NULL | `now()` |
| `updated_at` | DateTime(tz) | NOT NULL | onupdate |

---

## Liên kết tài liệu ERD phạm vi UI

Bản sơ đồ quan hệ (đã lọc theo phạm vi đồ án UI): [`erd-ui-scope.md`](./erd-ui-scope.md).
