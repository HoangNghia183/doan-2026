# Epic 09 - Admin Agent Completion

## Status

- Epic status: `done`
- Priority: `high`

## Muc tieu

Hoan thien admin agent voi cac tinh nang con thieu sau Epic 06:

- Legal ingestion pipeline tu dong (crawl → embed → KB)
- Anomaly detection va alert cho admin
- Export report (PDF/CSV) tu tool results
- Tax calendar nhac deadline nop thue
- Multi-org analytics so sanh hieu suat

## Hien trang

- Da co: admin_tools.py (8 tools), admin_chat.py (7 endpoints), AdminChatView.vue
- Da co: KB co tag system va embedding
- Da co: legal_ingestion.py, anomaly_service.py, report_export.py
- Da co: TaxEvent model + migration + CRUD API + TaxCalendarView.vue
- Da co: MultiOrgAnalyticsView.vue + superadmin analytics endpoint
- Da co: tab Phap ly trong KnowledgeBaseView.vue

## TODO lon

- [x] Xay legal ingestion pipeline (RSS/crawler → embed → KB)
- [x] Xay anomaly detection va notification
- [x] Implement export report (PDF/CSV)
- [x] Tao tax calendar va reminder
- [x] Them multi-org analytics tools cho admin

## TODO nho

### 1. Legal Ingestion Pipeline

- [x] Tao `backend/app/services/legal_ingestion.py`
- [x] Tich hop feedparser va beautifulsoup4 vao requirements
- [x] Ham `fetch_legal_documents(source_url)` — parse RSS, filter keywords
- [x] Ham `ingest_legal_document(doc)` — dedup by URL hash, embed, luu KB
- [x] APScheduler job daily 2:00 AM
- [x] Endpoint `POST /api/v1/admin-chat/legal-ingestion/run`
- [x] Endpoint `GET /api/v1/admin-chat/legal-ingestion/status`
- [x] Frontend: tab "Phap ly" trong KnowledgeBaseView.vue

### 2. Anomaly Detection & Alert

- [x] Tao `backend/app/services/anomaly_service.py`
- [x] 4 rules: revenue drop >20%, cancel rate >15%, out of stock >10, unanswered conv >30%
- [x] Ham `run_anomaly_checks(org_id, db)` -> `list[AnomalyAlert]`
- [x] Luu alerts vao SystemLog voi `log_type=ANOMALY`
- [x] APScheduler job moi 6 gio
- [x] Push alert qua WebSocket (connection_manager.broadcast_to_organization)
- [x] Endpoint `GET /api/v1/admin-chat/anomaly-alerts`
- [x] Frontend: alert panel trong AdminChatView.vue
- [x] Tool `get_anomaly_alerts` trong admin_tools.py

### 3. Export Report

- [x] Tich hop `reportlab` vao requirements.txt
- [x] Tao `backend/app/services/report_export.py`
- [x] Ham `export_sales_report(org_id, period, format)` — CSV + PDF
- [x] Ham `export_payroll_report(org_id, period, format)` — CSV + PDF
- [x] Ham `export_products_report(org_id, format)` — CSV + PDF
- [x] Endpoint `GET /api/v1/admin-chat/reports/export`
- [x] Frontend: quick export buttons trong AdminChatView.vue

### 4. Tax Calendar

- [x] Model `TaxEvent` trong `backend/app/models/tax_event.py`
- [x] Migration `f1a2b3c4d5e6_add_tax_events.py` — seed deadline thue VN
- [x] CRUD endpoints: `GET/POST/PATCH/DELETE /api/v1/admin/tax-calendar`
- [x] APScheduler reminder 7 ngay va 1 ngay truoc deadline
- [x] Frontend: `TaxCalendarView.vue` — grouped list view, chips summary
- [x] Route + sidebar item "Lich Thue"
- [x] Tool `get_upcoming_tax_deadlines` trong admin_tools.py

### 5. Multi-Org Analytics (Super Admin)

- [x] Endpoint `GET /api/v1/superadmin/analytics/orgs`
- [x] Tool `get_org_comparison` trong admin_tools.py (superadmin_only flag)
- [x] Frontend: `MultiOrgAnalyticsView.vue` — KPI cards, bar chart, comparison table
- [x] Route + sidebar item "Multi-Org Analytics" (adminOnly)

## Notes

- Legal ingestion su dung feedparser + beautifulsoup4 (da co trong requirements) + feedparser (them moi)
- RSS sources VN co the thay doi URL — nen move vao GlobalConfig sau (Epic 07)
- Anomaly thresholds hardcoded o constants dau file anomaly_service.py — configurable qua GlobalConfig trong tuong lai
- reportlab la open-source BSD license — zero cost
- Tax calendar seed data VN; them quoc te trong tuong lai
- Multi-org analytics chi cho super admin (is_superadmin=True) — frontend show 403 neu khong co quyen
- StaffSchedule khong co organization_id column — query qua User.organization_id
- ProductVariant chua stock, Product khong chua stock truc tiep
- `feedparser==6.0.11` va `reportlab==4.2.5` da duoc them vao requirements.txt
