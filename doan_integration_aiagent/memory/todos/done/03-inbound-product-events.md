# Epic 03 - Inbound Product Events

## Status

- Epic status: `done`
- Priority: `high`

## Muc tieu

Tao kenh de he thong self-host day su kien san pham sang chatbot service theo huong gan realtime.

## Hien trang

- Da co webhook outbound sang n8n
- Chua co endpoint inbound cho `product.created`, `product.updated`, `product.deleted`

## TODO lon

- [x] Thiet ke event contract inbound
- [x] Tao endpoint nhan event
- [x] Xac thuc va idempotency
- [x] Noi event vao product upsert flow

## TODO nho

### 1. Event contract

- [x] Chot format event chung
- [x] Chot `event_id`
- [x] Chot `event_type`
- [x] Chot `organization_id` hoac `organization_slug`
- [x] Chot payload `data`

### 2. Endpoint

- [x] Tao `POST /api/v1/integrations/product-events`
- [x] Ho tro `product.created`
- [x] Ho tro `product.updated`
- [x] Ho tro `product.deleted`

### 3. Security

- [x] Them `X-Webhook-Secret` hoac HMAC signature
- [x] Kiem tra replay/idempotency (Redis SETNX TTL 24h)
- [x] Log request fail/success (SystemLog PRODUCT_SYNC)

### 4. Upsert pipeline

- [x] Map event payload ve normalized product schema
- [x] Upsert theo `organization + external_id`
- [x] Rebuild embedding khi can
- [x] Sync variants va dynamic field values

### 5. Retry & resilience (tu Epic 02)

- [x] Retry tu dong khi sync that bai (exponential backoff, toi da 3 lan — 30s/90s/270s)
- [x] Cooldown / lock tranh 2 sync chay song song cung 1 org (Redis lock SETNX TTL 10p)
- [x] Sau N lan that bai lien tiep → danh dau org la `sync_failed`, ngung schedule tam thoi
- [x] API endpoint `POST /product-sync/reset-failure` de reset va kich hoat lai schedule

### 6. Partial sync / delta sync (tu Epic 02)

- [x] Them tham so `updated_since=last_sync_at` vao request pull sync neu API ho tro (config `supports_delta=true`)
- [x] Soft delete: san pham khong con trong API → set `is_active=False` thay vi xoa
- [x] Dry-run mode: `?dry_run=true` preview thay doi (created/updated/deactivated count) truoc khi commit

### 7. Observability nang cao (tu Epic 02)

- [x] Alert khi sync lien tiep that bai: POST toi `alert_webhook_url` (n8n hoac bat ky URL nao)
- [x] API `GET /product-sync/stats?days=7` tra ve trend N ngay: tong sync, ty le loi, trung binh so san pham/lan
- [x] Filter history theo status (`?status=error|success`) va phan trang (`?limit=&offset=`)

### 8. UI/UX nang cao (tu Epic 02)

- [x] Real-time notification qua WebSocket khi scheduled sync hoan thanh
- [x] Dashboard tong quan nhieu org (super-admin view)
- [x] Bieu do trend sync trong ProductSyncSettings (bang per-day: ty le loi, so san pham theo thoi gian)
- [x] Filter history theo status trong UI (Tat ca / Chi loi / Thanh cong)
- [x] Panel Webhook & Resilience trong ProductSyncSettings (secret, HMAC, alert URL, delta toggle)
- [x] Banner canh bao khi `sync_failed` voi nut Reset ngay trong UI

## Notes

- Push event khong thay the pull sync.
- Nen dung push + pull song song de vua nhanh vua an toan.
- Retry, partial sync, observability la cac phan con thieu tu Epic 02, gom vao Epic 03 de thuc hien lien mach.
- Soft delete can them migration: them column `deleted_at` hoac chi dung `is_active=False` da co san.

### Session 2026-03-07 — Core webhook channel implemented

Files da tao:
- `backend/app/schemas/product_events.py` — InboundProductEvent, ProductEventResponse
- `backend/app/core/redis.py` — async Redis singleton (redis.asyncio), REDIS_URL env
- `backend/app/services/product_event_service.py` — verify_secret (plain + HMAC-SHA256), check_and_mark_idempotency, handle_event, upsert_product, deactivate_product
- `backend/app/api/v1/integrations.py` — POST /api/v1/integrations/product-events

Files da sua:
- `backend/app/services/product_sync.py` — _sync_single_product doi thanh public sync_single_product, them tham so optional connector/org_config
- `backend/app/main.py` — dang ky integrations.router, close_redis() on shutdown
- `backend/app/config.py` — them REDIS_URL setting

### Session 2026-03-07 (tiep theo) — Section 5-8 implemented

**Section 5 — Retry & Resilience:**
- `sync_scheduler.py`: exponential backoff (30s/90s/270s, toi da 3 lan), Redis lock `sync_lock:{org_id}` TTL 600s, consecutive_failures counter, sync_failed flag, alert webhook fire-and-forget
- `product_sync_config.py`: `POST /product-sync/reset-failure` endpoint

**Section 6 — Delta sync & Soft delete:**
- `product_sync.py`: `sync_organization_products(dry_run, use_delta)`, delta `?updated_since` param, `_deactivate_missing_products()` soft delete, dry-run preview mode
- `product_sync_config.py`: `POST /product-sync/sync?dry_run=true`, tra ve `deactivated` count

**Section 7 — Observability:**
- `product_sync_config.py`: `GET /product-sync/stats?days=N` trend per-day, summary (error_rate, avg_products, sync_failed status)
- History: pagination (`?limit=&offset=`), filter by status (`?status=error|success`)
- `sync_scheduler.py`: `_send_alert_notification()` POST to `alert_webhook_url`

**Section 8 — UI:**
- `types/productSync.ts`: them SyncStats, SyncTrendDay, cap nhat SyncHistoryItem (deactivated, webhook triggered_by), ProductSyncConfig (webhook_secret, use_hmac, alert_webhook_url, supports_delta, consecutive_failures, sync_failed)
- `useProductSyncConfig.ts`: them webhookSecret, useHmac, alertWebhookUrl, supportsDelta, consecutiveFailures, syncFailed, historyStatusFilter, syncStats; loadSyncStats(), resetSyncFailure(), loadSyncHistory(status)
- `ProductSyncSettings.vue`: sync_failed alert banner + reset button, Webhook & Resilience card, Sync Stats trend table, History filter buttons (Tat ca / Chi loi / Thanh cong), deactivated column in history table

### Session 2026-03-07 (cuoi) — WebSocket real-time + Sync Dashboard

**Task 1 — WebSocket sync status:**
- `notification_service.py`: them `SyncNotificationManager` (singleton `sync_notification_manager`) — connect per org_id, broadcast `sync_completed` / `sync_failed`
- `product_sync_config.py`: `GET /product-sync/ws/sync-status?token=` WebSocket endpoint (auth qua JWT query param), heartbeat pong; broadcast khi manual sync hoan thanh
- `sync_scheduler.py`: broadcast `notify_sync_completed` sau khi sync thanh cong; `notify_sync_failed` khi `sync_failed` duoc danh dau

**Task 2 — Frontend WebSocket composable + toast:**
- `client/src/composables/useSyncStatusWS.ts`: connects to `/product-sync/ws/sync-status`, emit CustomEvents `sync:completed` / `sync:failed`, heartbeat 30s, auto-reconnect 5s
- `ProductSyncSettings.vue`: import `useSyncStatusWS`, toast notifications (`syncToasts` ref), `addToast/dismissToast`, listen to `sync:completed`/`sync:failed` → auto reload history/stats/config; CSS `toast-fade` transition

**Task 3 — Backend all-org-stats:**
- `product_sync_config.py`: `GET /product-sync/all-org-stats?days=N` — admin only (`require_admin`), tra ve sync summary (last_sync_at, sync_failed, consecutive_failures, total_syncs, error_count, error_rate_pct) cho tat ca orgs

**Task 4 — Frontend Sync Dashboard:**
- `client/src/views/SyncDashboardView.vue`: admin-only view, hien thi table tat ca orgs voi trang thai sync, nut Reset inline, summary cards (total/healthy/failed/unconfigured)
- `client/src/router/index.ts`: them route `/dashboard/sync-dashboard` voi `meta: { adminOnly: true }`, router guard check admin role
- `client/src/components/Sidebar.vue`: them `RefreshCw` icon, group "Admin" voi link "Sync Dashboard" (chi hien khi `isAdmin`)

**Epic 03 status: Done**
