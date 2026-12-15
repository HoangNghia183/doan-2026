# Epic 02 - Product Sync Scheduler

## Status

- Epic status: `done`
- Priority: `high`

## Muc tieu

Bien product sync thanh subsystem van hanh day du:

- co config
- co pull sync
- co scheduler
- co monitoring/logging
- co lich su dong bo

## Hien trang

- Da co `Organization.product_sync_config`
- Da co API config/test/manual sync
- Da co `SyncScheduler`
- Da wire vao startup/runtime

## TODO lon

- [x] Hoan thien contract `product_sync_config`
- [x] Wire scheduler vao app lifecycle
- [x] Bo sung sync history va observability
- [x] Hoan thien UI/UX quan tri sync

## TODO nho

### 1. Contract config

- [x] Them `schedule.enabled`
- [x] Them `schedule.type`
- [x] Them `schedule.params`
- [x] Them `sync_mode` (via triggered_by trong log)
- [x] Validate config truoc khi save (Pydantic schema ScheduleConfig)

### 2. App lifecycle

- [x] Goi `sync_scheduler.start()` luc startup
- [x] Goi `setup_scheduled_syncs()` luc startup
- [x] Dam bao reload job khi config thay doi (reload_job_for_org sau PUT /config)

### 3. Observability

- [x] Luu `last_sync_at`
- [x] Luu `last_sync_status`
- [x] Luu `last_sync_result`
- [x] Them log theo organization (SystemLog, log_type=PRODUCT_SYNC)
- [x] Them retry/failure handling ro rang (_persist_sync_result viet ca khi loi)

### 4. Admin experience

- [x] Hien thi lan sync gan nhat (Sync Status bar)
- [x] Hien thi ket qua tao moi/cap nhat/loi (badges created/updated/errors)
- [x] Co nut trigger sync ngay
- [x] Sync History table (50 hang gan nhat tu GET /product-sync/history)
- [x] Schedule config section trong ProductSyncSettings.vue

## Notes

- Pull sync van nen giu de dam bao eventual consistency.
- Day la nen tang truoc khi them push event.
- `_persist_sync_result` la ham dung chung cho ca manual va scheduled sync.
- SystemLog da co san (migration 6d82963bd7f8), khong can migration moi.
- `last_sync_at`, `last_sync_status`, `last_sync_result` duoc luu inline trong `product_sync_config` JSON — khong can them column moi vao DB.
- `reload_job_for_org` hot-reload APScheduler job ngay khi save config, khong can restart server.
- Frontend: Schedule section dung toggle (interval/cron), Sync Status bar hien thi last sync, History table load tu GET /product-sync/history.
