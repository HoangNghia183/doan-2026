# Mô tả bảng cơ sở dữ liệu (theo `docs/clean_schema.dbml`)

> Nguồn cột và kiểu: file DBML sinh từ `clean_sql.py` (PostgreSQL; trong DBML các cột kiểu ENUM gốc được thể hiện là `json` phục vụ sơ đồ báo cáo).  
> Cột **Thuộc tính** dùng `snake_case` như trong CSDL.

**Chú thích số bảng:** dùng **Bảng 2.1 … 2.20** (giả định thuộc **Chương 2**). Nếu đặt mục này ở chương khác, chỉ cần đổi tiền tố **2.** cho khớp danh mục hình trong Word.

---

**Bảng 2.1 — Mô tả bảng organizations**

Lưu thông tin tổ chức (tenant): đơn vị tách dữ liệu đa khách hàng; chứa cấu hình đồng bộ sản phẩm, đơn hàng và cài đặt chung.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh tổ chức (tenant) |
| name | string | Tên tổ chức |
| slug | string | Định danh URL / mã ngắn duy nhất |
| product_sync_config | json | Cấu hình đồng bộ sản phẩm (API, mapping, lịch…) |
| settings | json | Cài đặt chung theo tổ chức |
| created_at | datetime | Thời điểm tạo bản ghi |
| updated_at | datetime | Thời điểm cập nhật cuối |
| order_sync_config | json | Cấu hình đồng bộ đơn hàng |

---

**Bảng 2.2 — Mô tả bảng users**

Quản lý tài khoản đăng nhập dashboard (admin/nhân viên): xác thực, vai trò, trạng thái và thông tin liên hệ phục vụ chat/handoff.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh người dùng |
| organization_id | uuid | Khóa ngoại tới tổ chức |
| email | string | Email đăng nhập |
| password_hash | string | Mật khẩu đã băm |
| full_name | string | Họ tên hiển thị |
| role | json | Vai trò (trong DB thực tế là ENUM; báo cáo gom kiểu json theo sơ đồ) |
| is_active | boolean | Tài khoản còn hoạt động hay không |
| last_login | datetime | Lần đăng nhập gần nhất |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| is_online | boolean | Trạng thái online (dashboard) |
| last_online_at | datetime | Thời điểm online gần nhất |
| phone | string | Số điện thoại |
| address | string | Địa chỉ |
| facebook_url | string | Liên kết Facebook |
| avatar_url | string | Ảnh đại diện |
| username | string | Tên người dùng (hiển thị / đăng nhập phụ) |

---

**Bảng 2.3 — Mô tả bảng global_config**

Lưu các tham số cấu hình toàn hệ thống (key–value), có thể ghi đè hoặc bổ sung cho cấu hình theo tổ chức.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh |
| key | string | Khóa cấu hình toàn cục |
| value | json | Giá trị (JSON) |
| description | string | Mô tả ý nghĩa tham số |
| updated_by | uuid | Người cập nhật cuối (`users.id`) |
| updated_at | datetime | Thời điểm cập nhật |

---

**Bảng 2.4 — Mô tả bảng api_keys**

Lưu khóa API nhà cung cấp AI (chat/embedding) đã mã hóa theo tổ chức, kèm ưu tiên và model mặc định.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh khóa API |
| organization_id | uuid | Tổ chức sở hữu khóa |
| provider | json | Nhà cung cấp AI (ENUM → json trên sơ đồ báo cáo) |
| display_name | string | Tên hiển thị trong UI |
| key_encrypted | string | Chuỗi khóa đã mã hóa |
| is_active | boolean | Khóa còn được dùng |
| is_primary | boolean | Khóa mặc định (legacy/tổng quát) |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| model_name | string | Model chat/embedding mặc định gắn khóa |
| base_url | string | Base URL OpenAI-compatible (nếu có) |
| is_primary_chat | boolean | Khóa ưu tiên cho chat |
| is_primary_embedding | boolean | Khóa ưu tiên cho embedding |
| model_type | int | Phân loại model (theo hệ thống) |
| priority_chat | int | Độ ưu tiên khi chọn khóa chat |
| priority_embedding | int | Độ ưu tiên khi chọn khóa embedding |

---

**Bảng 2.5 — Mô tả bảng api_usage**

Ghi nhận mức sử dụng API (token, chi phí ước tính) phục vụ thống kê và kiểm soát chi phí LLM.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh bản ghi sử dụng |
| organization_id | uuid | Tổ chức |
| api_key_id | uuid | Khóa API đã dùng (nullable) |
| conversation_id | uuid | Hội thoại liên quan (nullable) |
| model | string | Tên model gọi thực tế |
| tokens_input | int | Số token đầu vào |
| tokens_output | int | Số token đầu ra |
| cost_usd | decimal | Chi phí ước tính (USD) |
| created_at | datetime | Thời điểm ghi nhận |

---

**Bảng 2.6 — Mô tả bảng prompt_templates**

Lưu mẫu prompt (system/assistant), nhúng vector để gợi ý/tìm kiếm và cờ kích hoạt ngữ cảnh sản phẩm/KB.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh mẫu prompt |
| organization_id | uuid | Tổ chức |
| name | string | Tên mẫu |
| type | string | Loại (system / assistant…) |
| template | string | Nội dung prompt |
| variables | json | Biến thay thế trong mẫu |
| is_default | boolean | Mẫu mặc định cho loại |
| is_active | boolean | Còn được dùng |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| category | string | Nhóm / danh mục mẫu |
| embedding | vector | Vector nhúng mẫu (tìm kiếm ngữ nghĩa) |
| needs_products | boolean | Mẫu cần ngữ cảnh sản phẩm |
| needs_knowledge_base | boolean | Mẫu cần KB |
| trigger_mode | string | Cách kích hoạt mẫu |
| trigger_intent | string | Intent kích hoạt (nếu có) |
| priority | int | Độ ưu tiên áp dụng |

---

**Bảng 2.7 — Mô tả bảng system_logs**

Nhật ký vận hành theo tổ chức (đồng bộ, lỗi API, v.v.) phục vụ gỡ lỗi và hiển thị trên trang cài đặt khóa API.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh log |
| organization_id | uuid | Tổ chức |
| log_type | string | Loại log (sync, api, …) |
| level | string | Mức (info, warning, error…) |
| message | string | Nội dung thông báo |
| extra_data | json | Dữ liệu bổ sung (JSON) |
| created_at | datetime | Thời điểm ghi log |

---

**Bảng 2.8 — Mô tả bảng knowledge_bases**

Định nghĩa từng kho tri thức (KB) trong một tổ chức; nhóm tài liệu phục vụ RAG.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh kho KB |
| organization_id | uuid | Tổ chức |
| name | string | Tên kho tri thức |
| type | json | Loại KB (ENUM → json trên sơ đồ báo cáo) |
| is_active | boolean | Kho còn hoạt động |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

**Bảng 2.9 — Mô tả bảng kb_documents**

Lưu từng tài liệu KB (nội dung, nhúng vector, nhãn); là đơn vị tra cứu ngữ nghĩa trong chat.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh tài liệu |
| title | string | Tiêu đề |
| content | string | Nội dung đầy đủ (text) |
| source_url | string | URL nguồn (nếu có) |
| file_path | string | Đường dẫn file lưu trữ (nếu có) |
| embedding | vector | Vector nhúng (vd. 768 chiều) |
| extra_data | json | Metadata bổ sung |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| organization_id | uuid | Tổ chức |
| tags | string[] | Nhãn phân loại / lọc KB |
| is_active | boolean | Tài liệu còn được RAG sử dụng |

---

**Bảng 2.10 — Mô tả bảng channel_connections**

Lưu thông tin kết nối kênh (Facebook, Zalo OA, widget…): token, trạng thái và cấu hình webhook/API.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh kết nối kênh |
| organization_id | uuid | Tổ chức |
| channel | json | Loại kênh (ENUM → json trên sơ đồ báo cáo) |
| channel_external_id | string | ID kênh trên nền tảng (page OA, …) |
| access_token_encrypted | string | Token truy cập (mã hóa) |
| refresh_token_encrypted | string | Refresh token (mã hóa) |
| verify_token | string | Token xác minh webhook |
| token_expires_at | datetime | Hết hạn token |
| status | json | Trạng thái kết nối (ENUM → json) |
| last_error | string | Lỗi gần nhất |
| config | json | Cấu hình bổ sung (JSONB) |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| channel_app_id | string | App ID ứng dụng (Facebook/Zalo…) |
| app_secret_encrypted | string | App secret (mã hóa) |

---

**Bảng 2.11 — Mô tả bảng contacts**

Lưu thông tin liên hệ đã trích hoặc xác nhận từ hội thoại (tên, SĐT, địa chỉ), phục vụ CRM và tra cứu sau chat.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh liên hệ đã trích/xác nhận |
| organization_id | uuid | Tổ chức |
| conversation_id | uuid | Hội thoại nguồn |
| name | string | Họ tên |
| email | string | Email |
| phone | string | Số điện thoại |
| address | string | Địa chỉ |
| is_verified | boolean | Đã xác minh hay chưa |
| verified_by | uuid | Người xác minh (tham chiếu `users.id`, có thể null) |
| source | string | Nguồn (widget, fanpage, …) |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

**Bảng 2.12 — Mô tả bảng conversations**

Quản lý phiên chat đa kênh theo tổ chức: trạng thái (AI/nhân viên), handoff, CSAT và siêu dữ liệu luồng xử lý.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh hội thoại |
| organization_id | uuid | Tổ chức |
| assigned_staff_id | uuid | Nhân viên phụ trách (nullable) |
| status | json | Trạng thái (ENUM → json trên sơ đồ báo cáo) |
| channel | string | Kênh (widget, facebook, zalo_oa…) |
| ai_messages_count | int | Số tin từ AI |
| staff_messages_count | int | Số tin từ nhân viên |
| ai_confidence_avg | double | Độ tin trung bình AI (nếu có) |
| created_at | datetime | Mở hội thoại |
| updated_at | datetime | Cập nhật cuối |
| resolved_at | datetime | Thời điểm đóng/xử lý xong |
| guest_id | string | Định danh khách ẩn danh theo kênh |
| needs_human_review | boolean | Cần can thiệp người |
| handoff_reason | string | Lý do chuyển nhân viên |
| handoff_at | datetime | Thời điểm handoff |
| csat_score | int | Điểm hài lòng |
| csat_comment | string | Góp ý CSAT |
| csat_submitted_at | datetime | Thời điểm gửi CSAT |
| detected_language | string | Ngôn ngữ phát hiện |
| extra_data | json | Trạng thái luồng (xác nhận liên hệ, …) |

---

**Bảng 2.13 — Mô tả bảng messages**

Lưu từng tin nhắn trong hội thoại (khách, AI, nhân viên), kèm metadata model/token và tin gốc từ kênh ngoài nếu có.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh tin nhắn |
| conversation_id | uuid | Hội thoại chứa tin |
| sender | json | Người gửi: khách / AI / nhân viên (ENUM → json) |
| content | string | Nội dung tin |
| extra_data | json | Metadata (công cụ gọi, nguồn RAG…) |
| confidence | double | Độ tin (AI) |
| model_used | string | Model sinh câu trả lời |
| tokens_input | int | Token đầu vào (lượt này) |
| tokens_output | int | Token đầu ra |
| created_at | datetime | Thời điểm gửi |
| external_message_id | string | ID tin trên kênh ngoài |
| raw_payload | json | Payload gốc webhook (nếu lưu) |

---

**Bảng 2.14 — Mô tả bảng product_categories**

Cây danh mục sản phẩm theo tổ chức (đồng bộ từ nguồn), có nhúng vector để hỗ trợ phân loại và tìm kiếm.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh danh mục |
| organization_id | uuid | Tổ chức |
| source_cat_id | string | Mã danh mục nguồn đồng bộ |
| name | string | Tên danh mục |
| full_path | string | Đường dẫn phân cấp đầy đủ |
| description | string | Mô tả |
| parent_id | uuid | Danh mục cha (cây) |
| embedding | vector | Vector nhúng (tìm kiếm) |
| raw_data | json | Dữ liệu thô từ nguồn |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

**Bảng 2.15 — Mô tả bảng products**

Danh mục sản phẩm cốt lõi: thông tin hiển thị, ảnh, nhúng vector phục vụ RAG/chat, liên kết danh mục và thời điểm đồng bộ.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh sản phẩm |
| organization_id | uuid | Tổ chức |
| external_id | string | Mã sản phẩm nguồn (đồng bộ) |
| name | string | Tên sản phẩm |
| description | string | Mô tả |
| images | string[] | Danh sách URL ảnh |
| embedding | vector | Vector nhúng phục vụ RAG |
| extra_data | json | Thuộc tính mở rộng / snapshot |
| is_active | boolean | Còn bán / hiển thị |
| synced_at | datetime | Lần đồng bộ gần nhất |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| thumbnail_url | string | Ảnh đại diện |
| brand | string | Thương hiệu |
| base_price | decimal | Giá tham chiếu |
| average_rating | decimal | Đánh giá trung bình (nếu có) |
| category_id | uuid | Liên kết danh mục |

---

**Bảng 2.16 — Mô tả bảng product_variants**

Biến thể SKU (giá, tồn, thuộc tính) của từng sản phẩm; đồng bộ từ shop nguồn, có thể có vector phụ trợ.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh biến thể |
| product_id | uuid | Sản phẩm cha |
| sku | string | Mã SKU |
| price | string | Giá (chuỗi theo nguồn đồng bộ) |
| stock | string | Tồn kho (chuỗi theo nguồn) |
| attributes | json | Thuộc tính biến thể (màu, size…) |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |
| embedding | vector | Vector nhúng (nếu có) |

---

**Bảng 2.17 — Mô tả bảng product_field_definitions**

Định nghĩa trường động (EAV) theo tổ chức: kiểu dữ liệu, validate, ánh xạ API và có đưa vào ngữ cảnh AI hay không.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh định nghĩa trường động |
| organization_id | uuid | Tổ chức |
| field_key | string | Khóa kỹ thuật (slug) |
| field_label | string | Nhãn hiển thị |
| field_type | json | Kiểu dữ liệu trường (ENUM PG → json trên sơ đồ) |
| is_required | boolean | Bắt buộc khi nhập liệu |
| include_in_ai | boolean | Đưa vào ngữ cảnh AI |
| display_order | int | Thứ tự hiển thị |
| validation_rules | json | Quy tắc validate (min, max, options…) |
| default_value | json | Giá trị mặc định |
| external_mapping_path | string | JSONPath / path ánh xạ từ API nguồn |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

**Bảng 2.18 — Mô tả bảng product_field_values**

Giá trị trường động gắn với từng sản phẩm và một định nghĩa trường (kiểu JSON linh hoạt).

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh giá trị trường |
| product_id | uuid | Sản phẩm |
| field_definition_id | uuid | Định nghĩa trường |
| value | json | Giá trị (đa kiểu) |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

**Bảng 2.19 — Mô tả bảng orders**

Đơn hàng đồng bộ từ hệ thống ngoài: mã đơn nguồn, giá trị, trạng thái, vận chuyển và snapshot khách/dòng hàng.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh đơn nội bộ |
| external_order_id | string | Mã đơn trên hệ thống nguồn |
| total_amount | string | Tổng tiền (chuỗi theo đồng bộ) |
| status | string | Trạng thái đơn |
| items | json | Danh sách dòng hàng / snapshot |
| extra_data | json | Dữ liệu mở rộng |
| order_date | datetime | Thời điểm đặt (nguồn) |
| created_at | datetime | Ngày tạo bản ghi |
| organization_id | uuid | Tổ chức |
| synced_at | datetime | Lần đồng bộ gần nhất |
| updated_at | datetime | Ngày cập nhật |
| customer_phone | string | SĐT khách trên đơn |
| customer_name | string | Tên khách |
| customer_email | string | Email khách |
| subtotal | string | Tạm tính |
| discount_amount | string | Giảm giá |
| shipping_fee | string | Phí ship |
| currency | string | Đơn vị tiền |
| payment_status | string | Trạng thái thanh toán |
| shipping_address | string | Địa chỉ giao |
| tracking_code | string | Mã vận đơn |
| tracking_url | string | URL tra cứu vận chuyển |
| carrier | string | Đơn vị vận chuyển |

---

**Bảng 2.20 — Mô tả bảng canned_responses**

Câu trả lời mẫu nhanh cho nhân viên (shortcut, nội dung, thống kê dùng), theo tổ chức.

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|------------|---------------|--------|
| id | uuid | Mã định danh câu trả lời mẫu |
| organization_id | uuid | Tổ chức |
| shortcut | string | Từ khóa / lệnh tắt gọi nhanh |
| title | string | Tiêu đề hiển thị |
| content | string | Nội dung gửi cho khách |
| tags | string[] | Nhãn phân loại |
| usage_count | int | Số lần đã dùng |
| is_active | boolean | Còn hiển thị trong danh sách |
| created_at | datetime | Ngày tạo |
| updated_at | datetime | Ngày cập nhật |

---

*Tổng cộng **20** bảng (**Bảng 2.1–2.20**), khớp các khối `Table` trong `docs/clean_schema.dbml` (không gồm `TableGroup` và `Ref`). Mỗi mục gồm **caption**, **một dòng giải thích vai trò bảng**, rồi bảng chi tiết thuộc tính.*
