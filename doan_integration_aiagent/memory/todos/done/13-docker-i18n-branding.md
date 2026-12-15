# Epic 13 — Docker Image, Seed Data, Vietnamese i18n, Author Branding

## Status

- Epic status: `done`
- Completed: 2026-03-18

## Muc tieu

1. Build production-ready Docker image (backend + frontend)
2. Tao du lieu DEMO org day du (products, customers, orders, KB)
3. Dong bo ngon ngu toan bo sang tieng Viet
4. Gan author "Do Trong Hoang" khap noi, chong replace-all

## TODO lon

- [x] Fix docker-compose.yml (path bug ./frontend -> ./client, auto-seed)
- [x] Tao docker-compose.prod.yml (gunicorn, nginx production)
- [x] Tao .dockerignore cho backend va client
- [x] Tao .env.example voi huong dan day du
- [x] Them 17 san pham mau voi day du thong tin
- [x] Them 6 khach hang mau + 12 don hang mau
- [x] Mo rong KB tu 8 len 23 tai lieu (customer, staff, legal)
- [x] Auto-generate embeddings sau khi seed KB
- [x] Dich CustomersView.vue sang tieng Viet
- [x] Dich Sidebar labels con tieng Anh sang tieng Viet
- [x] Dich tat ca API response messages sang tieng Viet (~15 files)
- [x] Dich report export CSV headers sang tieng Viet
- [x] Dich Login/Register views sang tieng Viet
- [x] Tao author config (author.ts + config.py) voi anti-replace-all
- [x] Them author branding: Sidebar, Login, Register, Widget, index.html
- [x] Them author vao FastAPI metadata, API root, HTTP headers
- [x] Tao LICENSE file, cap nhat README, package.json

## Notes

- Author name duoc luu duoi nhieu dang: Unicode escaped, assembled from parts, initials
- Khong dung vue-i18n vi chi can 1 ngon ngu (Vietnamese)
- gunicorn da duoc them vao requirements.txt
- docker-compose.prod.yml dung gunicorn + 4 workers
- Seed data tu dong chay khi docker compose up lan dau (AUTO_SEED=true)
- Embedding tu dong tao bang sentence-transformers sau khi seed
- 2026-03-18: Them author vao moi AI response (ChatResponse, AdminChatResponse, StaffChatResponse, ConversationHistoryResponse, streaming done event, widget AI message bubbles)
- 2026-03-18: Sua widget demo script URL tu hardcode `http://localhost:5173/widget.js` sang `/widget.js` de chay dung khi Docker map host port 3000
- 2026-03-27: Refresh dashboard sidebar desktop sang fixed `w-64`, dung Manrope, menu state slate/light, icon wrapper mau nhat, tooltip cho label truncate
- 2026-03-27: Dong nhat tat ca icon menu/submenu ve cung wrapper `32px`, khong phan cap kich thuoc
- 2026-03-27: Chuyen khu user action len top header cua dashboard; sidebar doi tu org switcher sang nut "Ve danh sach tenant"
- 2026-03-27: Them trang quan ly tenant `/dashboard/tenants` voi search, KPI, create/edit/delete/clone, nut truy cap dashboard; logout tren header doi thanh icon co tooltip va dialog confirm
- 2026-03-27: Tach tenant management thanh route doc lap `/tenants`, dashboard chi mo khi co `current_org_id`; tenant card duoc compact va tenant dang chon duoc highlight
- 2026-03-27: Bo sung thong tin user + nut logout (icon + tooltip + confirm dialog) tren trang `/tenants`; sua load data bang cach load user truoc khi goi organizations API
- 2026-03-27: Them trang 404 chung `NotFoundView` va route catch-all `/:pathMatch(.*)*` cho frontend router
- 2026-03-27: Refactor trang docs thanh giao dien card + accordion, bo docs sidebar; nhan sub-item mo Dialog de doc markdown ngay tai cho, khong dieu huong route
