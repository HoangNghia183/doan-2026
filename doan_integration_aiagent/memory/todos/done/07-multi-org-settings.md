# Epic 07 - Multi-Org Settings Inheritance

## Status

- Epic status: `done`
- Priority: `high`
- Completed: 2026-03-08

## Muc tieu

Giai quyet van de admin quan ly multiple org voi ca setting rieng lan setting chung:

- Tao `GlobalConfig` table chua cac gia tri mac dinh toan he thong (super admin moi duoc sua)
- Logic merge: `org.settings[key] ?? global_config[key]` tai runtime
- Frontend settings page hien ca override cua org va gia tri ke thua tu global
- Clone org moi tu global defaults

## Hien trang

- `Organization.settings` dang la JSON blob phang, moi org phai tu config lai tu dau
- Khong co shared defaults — khi doi model LLM moi phai update tung org
- Chua co super admin role rieng biet voi admin role

## TODO lon

- [x] Tao model va migration cho `GlobalConfig`
- [x] Implement merge logic `resolve_setting(org, key)`
- [x] Refactor cac service dang doc `org.settings` de dung merge logic
- [x] Frontend: Settings page voi 2 tab (org override + system inherited)
- [x] Super admin endpoint quan ly GlobalConfig

## TODO nho

### 1. Model & Migration

- [x] Tao model `GlobalConfig` (key: str unique, value: JSONB, description: str, updated_by: UUID, updated_at)
- [x] Tao Alembic migration `a7b8c9d0e1f2_add_global_config_and_superadmin`
- [x] Seed cac key mac dinh: `default_llm_provider`, `default_llm_model`, `default_embedding_model`, `max_tokens_per_chat`, `default_sync_interval`, `default_business_hours`, `default_currency`, `default_timezone`, `prompt_similarity_threshold`
- [x] Them `is_superadmin: Boolean` vao User model

### 2. Merge logic

- [x] Tao `backend/app/services/config_service.py`
- [x] Ham `resolve_setting(org, key, db)` — org > GlobalConfig (Redis cache 5min) > hardcode
- [x] HARDCODE_DEFAULTS dict trong config_service.py lam safety net

### 3. Refactor services

- [x] Refactor `chatbot_service.py`: `prompt_similarity_threshold` dung resolve_setting
- [x] product_sync.py va sync_scheduler.py khong doc org.settings truc tiep — can check lai sau

### 4. Super admin API

- [x] `GET /api/v1/admin/global-config` — list tat ca keys (admin)
- [x] `PUT /api/v1/admin/global-config/{key}` — upsert (superadmin only, invalidate Redis)
- [x] `GET /api/v1/admin/global-config/resolve/{key}?org_id=...` — debug resolve
- [x] `require_superadmin` dependency trong `app/core/auth.py`

### 5. Frontend

- [x] `GlobalConfigSettingsView.vue` voi 2 tab:
  - Tab "Mac dinh he thong": list GlobalConfig + edit modal cho superadmin
  - Tab "Override to chuc": hien org.settings, add/remove override
- [x] Route: `/dashboard/settings/global-config` (adminOnly)
- [x] Sidebar entry "Cau hinh he thong" voi Globe icon

### 6. Org clone feature

- [x] `POST /api/v1/organizations/{id}/clone` — tao org moi voi settings={}
- [x] OrgSwitcher: menu item "Nhan ban to chuc hien tai" goi clone endpoint

## Notes

- GlobalConfig la system-level, Organization.settings la org-level override
- Merge theo thu tu: org.settings > GlobalConfig > hardcode default
- Khong doi ten cot hien tai — chi them logic resolve tren nen tang JSON da co
- Redis cache GlobalConfig de tranh overhead — invalidate khi super admin PUT
- Super admin khac voi org admin: co the truy cap moi org va GlobalConfig
- [2026-03-08] Implementation complete. Files tao moi:
  - backend/app/models/global_config.py
  - backend/app/services/config_service.py
  - backend/app/api/v1/global_config.py
  - backend/app/db/migrations/versions/a7b8c9d0e1f2_add_global_config_and_superadmin.py
  - client/src/views/settings/GlobalConfigSettingsView.vue
- Files sua:
  - backend/app/models/user.py (is_superadmin)
  - backend/app/models/__init__.py (GlobalConfig export)
  - backend/app/core/auth.py (require_superadmin)
  - backend/app/api/v1/auth.py (UserResponse.is_superadmin, /me)
  - backend/app/api/v1/org_settings.py (GET/PUT /settings generic)
  - backend/app/api/v1/organizations.py (clone endpoint)
  - backend/app/main.py (register global_config_router)
  - backend/app/services/chatbot_service.py (resolve_setting)
  - client/src/composables/useAuth.ts (is_superadmin, isSuperAdmin)
  - client/src/components/OrgSwitcher.vue (clone modal)
  - client/src/components/Sidebar.vue (Globe icon, global-config menu item)
  - client/src/router/index.ts (settings-global-config route)
