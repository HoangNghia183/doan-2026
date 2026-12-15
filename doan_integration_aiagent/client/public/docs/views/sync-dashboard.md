# Sync Dashboard

> **Đã gộp vào giao diện:** Trạng thái đồng bộ theo tổ chức xem tại **Quản lý khách thuê** (`/tenants`). Đồng bộ chi tiết từng org: **Sản phẩm** → mở sản phẩm → tab **Đồng bộ**. Đường dẫn cũ `/dashboard/sync-dashboard` chuyển hướng tới `/tenants`.

## Mục đích

Trang tổng quan trạng thái **đồng bộ** (product sync, order sync) theo từng tổ chức: đã cấu hình chưa, lần chạy gần nhất, thành công/lỗi, có bật lịch hay không.

## Đối tượng sử dụng

Chỉ **Admin**.

## Chức năng chính

- Chọn tổ chức (nếu multi-org) hoặc xem theo org hiện tại.
- Bảng/lưới: mỗi dòng một org với thông tin: đã cấu hình sync chưa, last sync at, last sync status (success/failed), số created/updated/errors, consecutive failures, schedule enabled.
- Làm mới (refresh) để cập nhật trạng thái mới nhất.
- Có thể có nút "Chạy đồng bộ thủ công" hoặc link sang Cài đặt đồng bộ sản phẩm/đơn hàng của org đó.

## Hướng dẫn nhanh

1. Mở Sync Dashboard (menu Admin).
2. Xem bảng trạng thái theo từng tổ chức.
3. Nếu org nào lỗi hoặc chưa cấu hình, vào Cài đặt → Sản phẩm / Đồng bộ đơn hàng tương ứng để cấu hình hoặc xem log.

## Liên quan

- [products.md](products.md) — Tab Đồng bộ API trong Quản lý sản phẩm
- [settings-order-sync.md](settings-order-sync.md) — Cấu hình đồng bộ đơn hàng
- [docs/product-sync-config.md](../product-sync-config.md) — Tài liệu kỹ thuật đồng bộ sản phẩm
