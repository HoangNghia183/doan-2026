# Phạm vi UI dashboard — đối chiếu đồ án

Tài liệu **rà soát một lần** theo mã nguồn hiện tại: menu sidebar (`client/src/components/Sidebar.vue`), router (`client/src/router/index.ts`), cờ `VITE_FEATURE_STAFF_MODULE` (`client/src/composables/useFeatureFlags.ts`). Mục đích: **không lan man** — phân biệt rõ trang **có trên menu**, **chỉ deep-link / đã ẩn**, **chỉ khi feature flag**, **admin-only**, **redirect**.

Cập nhật gần nhất: đối chiếu cấu trúc `Sidebar.vue` (nhóm Trợ giúp → Hệ thống).

---

## 1. Menu sidebar — luôn hiển thị (tenant đã chọn, role thông thường)

Các mục sau **luôn có** trong điều hướng khi người dùng đã đăng nhập và (đối với non-admin) đã chọn tổ chức.

| Nhóm menu | Đường dẫn | Ghi chú |
|-----------|-----------|---------|
| Trợ giúp | `/dashboard/docs` | Tài liệu hướng dẫn |
| Công việc | `/dashboard/conversations` | Hội thoại |
| Quản lý | `/dashboard/contacts` | Liên hệ |
| Nội dung | `/dashboard/products` | Gồm tab/component **đồng bộ sản phẩm** (`ProductSyncSettings` nhúng trong trang) |
| Nội dung | `/dashboard/knowledge-base` | Cơ sở tri thức |
| Báo cáo | `/dashboard/analytics` | Phân tích |
| Hệ thống → Cài đặt | `/dashboard/settings/*` | Xem mục 3 |

**Không còn trên sidebar:** `/dashboard/customers` — route vẫn tồn tại nhưng **đã gỡ khỏi menu** để thu hẹp phạm vi đồ án; vào trực tiếp URL vẫn mở được (deep-link).

---

## 2. Theo vai trò

### Staff (`userRole === 'staff'`)

Thêm nhóm **Trợ lý** (chỉ khi role là staff):

| Đường dẫn | Điều kiện thêm |
|-----------|----------------|
| `/dashboard/staff-live-chat` | Luôn trong nhóm Trợ lý cho staff |
| `/dashboard/staff-assistant` | Chỉ khi `VITE_FEATURE_STAFF_MODULE === 'true'` |
| `/dashboard/leave-requests` | Chỉ khi staff module bật |
| `/dashboard/attendance` | Chỉ khi staff module bật |

### Admin (`userRole === 'admin'`)

Thêm nhóm **Admin**:

| Đường dẫn |
|-----------|
| `/dashboard/admin-assistant` |
| `/dashboard/faq-suggestions` |

**Lưu ý:** Admin **không** vào `/dashboard/...` của tenant cho đến khi chọn org (`router` redirect `/dashboard` → `/tenants` nếu chưa có `current_org_id`).

---

## 3. Cài đặt (`/dashboard/settings`) — cấu trúc submenu

| Đường dẫn | Nhãn | Ghi chú |
|-----------|------|---------|
| `/dashboard/settings/setup-guide` | Hướng dẫn cài đặt | |
| `/dashboard/settings/general` | Thiết lập chung | Gồm tab widget / tổ chức (query `tab`) |
| `/dashboard/settings/prompts` | Mẫu prompt | |
| `/dashboard/settings/canned-responses` | Câu trả lời mẫu | |
| `/dashboard/settings/api-keys` | Khóa API | |
| `/dashboard/settings/order-sync` | Đồng bộ đơn hàng | |
| `/dashboard/settings/channels` | Facebook Fanpage | **Chỉ admin** (`meta.adminOnly`) |
| `/dashboard/settings/staff` | Nhân viên | |
| `/dashboard/settings/appearance` | Giao diện | |
| `/dashboard/settings/profile` | Hồ sơ cá nhân | |
| `/dashboard/settings/global-config` | Cấu hình chung các tổ chức | |
| `/dashboard/settings/schedules` | Lịch làm việc | Chỉ khi staff module |
| `/dashboard/settings/holidays` | Ngày lễ | Chỉ khi staff module |
| `/dashboard/settings/staff-analytics` | Thống kê nhân viên | Chỉ khi staff module |
| `/dashboard/settings/leave-management` | Quản lý nghỉ phép | Admin + staff module |

**Không có mục menu riêng** cho `/dashboard/settings/product-sync` — cấu hình đồng bộ **sản phẩm** nằm trong **`/dashboard/products`** (component đồng bộ nhúng).

---

## 4. Feature flag: Staff module

`VITE_FEATURE_STAFF_MODULE !== 'true'`:

- Router **chặn** mọi route có `meta.staffModule` → redirect `/dashboard`.
- Sidebar **ẩn**: Lịch nhân viên (mục Báo cáo), toàn bộ mục staff-assistant / leave / attendance trong nhóm Trợ lý, submenu Lịch làm việc / Ngày lễ / Thống kê nhân viên / Quản lý nghỉ phép trong Cài đặt.

---

## 5. Route tồn tại nhưng không nằm trong menu (deep-link / legacy)

| Route | Trạng thái |
|-------|------------|
| `/dashboard/customers` | **Ẩn khỏi menu** đồ án; vẫn mount `views/customers/index.vue` nếu gõ URL |
| `/dashboard/sync-dashboard` | Redirect → `/tenants` |
| `/dashboard/tax-calendar` | Redirect → `/dashboard` |
| `/dashboard/multi-org-analytics` | Redirect → `/tenants` |

Các file `docs/views/*.md` mô tả trang **không còn route** (ví dụ `pending.md` nếu không có trong router) — xem như tài liệu lịch sử, không coi là UI đồ án hiện tại.

---

## 6. Liên kết tài liệu

| File | Mục đích |
|------|----------|
| [erd-ui-scope.md](./erd-ui-scope.md) | Quy tắc đưa entity vào ERD đồ án theo UI |
| [bao-cao-242-thiet-ke-bang.md](./bao-cao-242-thiet-ke-bang.md) | Mục 2.4.2 — phạm vi bảng bám menu |
| [views/README.md](./views/README.md) | Bảng trang — cần đọc kèm **tài liệu này** để biết mục nào ẩn |

---

## 7. Checklist nhanh khi viết báo cáo

1. Chỉ mô tả **màn có trên sidebar** trừ khi chủ đích trình bày deep-link.
2. **Bảng gắn với UI đã ẩn** (ví dụ `customers` khi mục Khách hàng đã gỡ): **không** mô tả chi tiết trong chương thiết kế, **không** vẽ thực thể trên ERD đồ án — xem [erd-ui-scope.md](./erd-ui-scope.md). Có thể bỏ qua luôn tên cột FK tới bảng đó trong phần văn nếu không cần cho luận điểm.
3. **`customers`**: không có trong menu → không đưa vào phần thiết kế/UI đồ án.
4. **Đồng bộ sản phẩm**: UI nằm trong **Sản phẩm**, không phải route độc lập top-level.
5. **Staff / lịch / nghỉ phép**: chỉ đề cập nếu bật `VITE_FEATURE_STAFF_MODULE` hoặc ghi rõ «phần mở rộng».
