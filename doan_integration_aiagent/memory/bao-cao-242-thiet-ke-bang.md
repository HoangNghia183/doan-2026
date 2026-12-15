# 2.4.2. Thiết kế bảng

Phần này mô tả các nhóm bảng của hệ thống chatbot thương mại điện tử đa tenant: đồng bộ catalog và đơn hàng từ nền tảng bán hàng bên ngoài, vận hành hội thoại đa kênh và tích hợp AI. Cấu trúc trình bày theo dạng báo cáo (nhóm chủ đề, câu dẫn, gạch đầu dòng); **danh sách bảng và cột lấy từ thiết kế CSDL trong mã nguồn** (`docs/clean_schema.dbml`, mô tả chi tiết tại `docs/bao-cao-mo-ta-bang-clean-schema.md`).

**Nhóm Người dùng và Phân quyền:** Đây là nhóm bảng quản lý thông tin định danh và bảo mật của hệ thống

- **Organizations:** Bảng neo đa tenant: định danh tổ chức, `slug`, `settings`, `product_sync_config` và `order_sync_config` (cấu hình gọi API nguồn, ánh xạ trường, lịch đồng bộ và metadata vận hành), làm cơ sở phân tách dữ liệu cho các bảng nghiệp vụ.
- **Users:** Bảng trung tâm tài khoản dashboard: `email`, `password_hash`, họ tên, `organization_id`, cột `**role`** (ENUM) xác định vai trò vận hành, kèm trạng thái hoạt động, trạng thái online phục vụ chat và thông tin liên hệ (`phone`, `address`, `avatar_url`, …).
- **Global_config:** Lưu tham số cấu hình toàn hệ thống dạng cặp `key`–`value` (JSON), có `updated_by` tham chiếu người cập nhật.

**Nhóm Khách hàng và liên hệ (CRM trên dashboard):** Đây là nhóm bảng lưu hồ sơ khách và liên hệ trích từ kênh chat; **ứng dụng quản trị Vue** có module **Quản lý khách hàng** đường dẫn `/dashboard/customers` (danh sách phân trang, tạo/sửa qua dialog, xem chi tiết và đơn hàng liên quan — `client/src/views/customers/`) và module **Liên hệ** tại `/dashboard/contacts`.

- **Customers:** Hồ sơ khách theo tổ chức: `external_id`, tên, email, `phone`, `extra_data` (JSON), `first_contact` / `last_contact`; đồng bộ thao tác với API `/api/v1/customers` theo tenant đang chọn.
- **Contacts:** Thông tin liên hệ gắn hội thoại: `conversation_id`, tên, email, `phone`, `address`, `is_verified`, `verified_by`, `source`; hỗ trợ quản lý trên trang Liên hệ của dashboard.

**Nhóm Sản phẩm và Thương hiệu:** Quản lý toàn bộ thông số kỹ thuật (vốn rất phức tạp của đồ công nghệ) và phân loại

- **Products:** Bản ghi sản phẩm sau đồng bộ: tên, mô tả, `**brand`**, `**base_price**`, `**average_rating**`, `**images**` (mảng URL), `**thumbnail_url**`, `**embedding**` phục vụ RAG/chat, `**extra_data**` chứa snapshot thông số từ nguồn (CPU, RAM, pin, GPU, màn hình, trọng lượng, … tùy payload API), liên kết `**category_id**`, `external_id`, `synced_at`.
- **Product_categories:** Cây danh mục theo tổ chức: `name`, `full_path`, `parent_id`, `source_cat_id`, `embedding`, `raw_data`.
- **Product_variants:** Biến thể SKU: `sku`, `price`, `stock`, `**attributes`** (JSON), liên kết `product_id`, tùy chọn `embedding`.
- **Product_field_definitions** và **product_field_values:** Định nghĩa trường động theo tenant (`field_key`, `field_label`, `field_type`, `include_in_ai`, `external_mapping_path`, …) và giá trị gắn từng sản phẩm (`value` JSON), phục vụ thông số mở rộng và ngữ cảnh AI.

**Nhóm Bán hàng và Thanh toán:** Xử lý quy trình dòng tiền và luồng vận hành đơn hàng

- **Orders:** Đơn đồng bộ từ hệ thống nguồn: `external_order_id`, `organization_id`, `customer_id`, tổng tiền và tạm tính (`total_amount`, `subtotal`), `**discount_amount`**, `**shipping_fee**`, `**currency**`, `**status**`, `**payment_status**`, thông tin khách snapshot (`customer_name`, `customer_phone`, `customer_email`), `**shipping_address**`, `**items**` (JSON — chi tiết từng dòng hàng, đơn giá và số lượng tại thời điểm đồng bộ), `**extra_data**` (JSON cho metadata bổ sung từ nguồn), vận chuyển (`tracking_code`, `tracking_url`, `carrier`), `order_date`, `synced_at`.

**Nhóm Tiện ích khách hàng:**

- **Conversations:** Phiên chat theo tổ chức và kênh: `customer_id`, `assigned_staff_id`, `status`, `channel`, đếm tin AI/nhân viên, handoff, CSAT, `extra_data` cho luồng nghiệp vụ trên chat; **UI** xem và xử lý tại `/dashboard/conversations` và `/dashboard/staff-live-chat` (live chat nhân viên).
- **Messages:** Từng tin nhắn: `conversation_id`, `sender`, `content`, `extra_data`, token và `model_used` khi có, `external_message_id`, `raw_payload`.
- **Canned_responses:** Câu trả lời mẫu cho nhân viên: `shortcut`, `title`, `content`, `tags`, `usage_count`, `is_active`.

**Nhóm Kênh tương tác, tri thức và vận hành AI:**

- **Channel_connections:** Kết nối Facebook / Zalo / widget: token và bí mật mã hóa, `channel`, `channel_external_id`, `config`, trạng thái kết nối.
- **Knowledge_bases** và **kb_documents:** Kho tài liệu RAG; tài liệu có `content`, `embedding`, `tags`, `source_url` / `file_path`.
- **Api_keys** và **api_usage:** Khóa nhà cung cấp LLM (đã mã hóa, ưu tiên chat/embedding) và bản ghi token–chi phí theo lần gọi.
- **Prompt_templates:** Mẫu prompt theo tổ chức: `template`, `category`, `embedding`, cờ `needs_products`, `needs_knowledge_base`, `trigger_mode`, `priority`.
- **System_logs:** Nhật ký vận hành theo `log_type`, `level`, `message`, `extra_data`.

---

Để minh họa kỹ thuật, dưới đây là cấu trúc của hai bảng quan trọng nhất trong hệ thống: **organizations** (nền đa tenant và cấu hình đồng bộ) và **products** (catalog phục vụ chat và RAG).cy

**Bảng 2.1 — organizations**


| Thuộc tính          | Kiểu dữ liệu | Mô tả                                           |
| ------------------- | ------------ | ----------------------------------------------- |
| id                  | uuid         | Mã định danh tổ chức (tenant)                   |
| name                | string       | Tên tổ chức                                     |
| slug                | string       | Định danh URL / mã ngắn duy nhất                |
| product_sync_config | json         | Cấu hình đồng bộ sản phẩm (API, mapping, lịch…) |
| settings            | json         | Cài đặt chung theo tổ chức                      |
| created_at          | datetime     | Thời điểm tạo bản ghi                           |
| updated_at          | datetime     | Thời điểm cập nhật cuối                         |
| order_sync_config   | json         | Cấu hình đồng bộ đơn hàng                       |


**Bảng 2.2 — products**


| Thuộc tính      | Kiểu dữ liệu | Mô tả                                                   |
| --------------- | ------------ | ------------------------------------------------------- |
| id              | uuid         | Mã định danh sản phẩm                                   |
| organization_id | uuid         | Tổ chức                                                 |
| external_id     | string       | Mã sản phẩm nguồn (đồng bộ)                             |
| name            | string       | Tên sản phẩm                                            |
| description     | string       | Mô tả                                                   |
| images          | string[]     | Danh sách URL ảnh                                       |
| embedding       | vector       | Vector nhúng phục vụ RAG / chat                         |
| extra_data      | json         | Thuộc tính mở rộng / snapshot (thông số kỹ thuật, v.v.) |
| is_active       | boolean      | Còn bán / hiển thị                                      |
| synced_at       | datetime     | Lần đồng bộ gần nhất                                    |
| created_at      | datetime     | Ngày tạo                                                |
| updated_at      | datetime     | Ngày cập nhật                                           |
| thumbnail_url   | string       | Ảnh đại diện                                            |
| brand           | string       | Thương hiệu                                             |
| base_price      | decimal      | Giá tham chiếu                                          |
| average_rating  | decimal      | Đánh giá trung bình (nếu có)                            |
| category_id     | uuid         | Liên kết danh mục                                       |


