# Epic 06 - Admin Agents

## Status

- Epic status: `done`
- Priority: `medium`

## Muc tieu

Tao nhom agent cho admin de ho tro:

- van hanh
- loi nhuan
- luong
- phap ly
- cap nhat nghi dinh/chinh sach moi

## Hien trang

- Chua co ingestion pipeline cho du lieu phap ly
- Chua co tool tinh loi nhuan/luong
- KB da co nen tang tag va embedding

## TODO lon

- [x] Tach `admin_ops_agent` va `admin_legal_agent`
- [ ] Xay legal ingestion pipeline (phu thuoc nguon du lieu phap ly ben ngoai)
- [x] Tao tool tinh toan van hanh
- [x] Dat governance va disclaimer

## TODO nho

### 1. Agent boundaries

- [x] Chot role cua `admin_ops_agent` — doanh thu, loi nhuan, nhan su, quy luong, san pham
- [x] Chot role cua `admin_legal_agent` — phap ly, thue, lao dong, compliance, regulation
- [x] Xac dinh prompt system rieng (`_OPS_SYSTEM_PROMPT`, `_LEGAL_SYSTEM_PROMPT` trong admin_chat.py)
- [x] Xac dinh KB rieng (ops tags: admin/policy/operations; legal tags: legal/tax/labor-law/compliance)

### 2. Legal ingestion

- [ ] Xac dinh nguon API/RSS/crawler (chua co nguon cu the)
- [ ] Chuan hoa metadata van ban
- [~] Gan tag `legal`, `tax`, `labor-law`, `compliance` — KB da co nen tang tag, chi can upload tai lieu
- [ ] Dat chinh sach cap nhat dinh ky

### 3. Calculation tools

- [x] Tao `calculate_profit` — backend/app/services/admin_tools.py
- [x] Tao `calculate_staff_payroll` — backend/app/services/admin_tools.py
- [x] Tao `get_sales_summary` — tong hop don hang theo ky
- [x] Tao `get_staff_summary` — tong hop nhan su & ca lam
- [x] Tao `get_product_summary` — tong hop danh muc san pham
- [x] Xac dinh input data can thiet (period, cost_ratio, hourly_rate)
- [x] Xac dinh cach audit — ket qua co disclaimer ro rang

### 4. Governance

- [x] Them citation/source cho legal answer (inject ten document tu KB vao context)
- [x] Them disclaimer khong thay the tu van chuyen gia (trong `_LEGAL_SYSTEM_PROMPT` va frontend banner)
- [x] Danh dau muc do tu tin (legal prompt yeu cau LLM phan loai: Chac chan / Can xac nhan / Khong ro)

## Notes

- Day la epic co gia tri lon nhung phu thuoc du lieu va governance nhieu nhat.
- [2026-03-08] Da trien khai:
  - `backend/app/services/admin_tools.py`: 5 tools (get_sales_summary, calculate_profit, get_staff_summary, calculate_staff_payroll, get_product_summary)
  - `backend/app/api/v1/admin_chat.py`: admin chat API voi auto-detect agent, tool dispatch, KB RAG, feedback
  - `backend/app/models/system_log.py`: them `ADMIN_CHAT` vao `LogType` enum
  - `backend/app/main.py`: dang ky `/api/v1/admin-chat` router
  - `client/src/views/AdminChatView.vue`: chat UI voi agent mode switcher (ops/legal/auto), quick prompts, tool result cards, legal disclaimer banner, feedback
  - `client/src/router/index.ts`: route `/dashboard/admin-assistant` (adminOnly)
  - `client/src/components/Sidebar.vue`: them "Tro ly Admin" vao nhom Admin (admin-only)
- Legal ingestion pipeline con phu thuoc nguon du lieu thuc te — can upload tai lieu phap ly vao KB voi tag tuong ung
