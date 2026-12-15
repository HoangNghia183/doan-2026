# Epic 10 - Customer Support Enhancements

## Status

- Epic status: `done`
- Priority: `medium`
- Completed: 2026-03-08

## Muc tieu

Nang cao chat luong trai nghiem ho tro khach hang:

- Handoff tu AI sang nhan vien human khi AI khong tu tin tra loi
- CSAT survey sau khi dong cuoc hoi thoai
- Multi-language support (detect ngon ngu → tra loi cung ngon ngu)
- FAQ auto-generation tu conversation history
- Proactive chat trigger tren widget

## Hien trang

- Da co: Conversation model, chatbot_service, ConversationsView, customer widget endpoint
- Da co: intent_service.py voi confidence scoring
- Da co: staff scheduling system (co the assign cuoc hoi thoai cho staff)
- Chua co: handoff flow, CSAT, multi-lang, FAQ gen, proactive trigger

## TODO lon

- [x] Implement conversation handoff flow (AI → human)
- [x] Implement CSAT survey
- [x] Implement multi-language detection va response
- [x] Implement FAQ auto-generation
- [x] Implement proactive chat trigger

## TODO nho

### 1. Conversation Handoff

- [x] Them field vao `Conversation` model (7 fields moi qua migration a1b2c3d4e5f6)
- [x] Tao Alembic migration `add_customer_support_fields`
- [x] Logic trigger handoff trong `chatbot_service.py` ([HANDOFF] pattern, consecutive fallback)
- [x] Endpoint `POST /api/v1/conversations/{id}/handoff`
- [x] Endpoint `GET /api/v1/conversations/staff/assigned`
- [x] Endpoint `POST/GET /api/v1/conversations/{id}/csat`
- [x] Frontend ConversationsView: badge "Can ho tro", tab filter "Handoff", needs_human_review filter
- [x] Frontend StaffLiveChatView: danh sach conversation duoc assign, thread view, reply

### 2. CSAT Survey

- [x] Them field vao `Conversation` (trong migration a1b2c3d4e5f6)
- [x] Trigger CSAT khi customer gui closure phrases (chatbot_service.py)
- [x] Endpoint POST/GET /conversations/{id}/csat
- [x] CSATWidget.vue — star rating 1-5, comment, WebSocket trigger
- [x] get_csat_summary tool trong admin_tools.py

### 3. Multi-Language Support

- [x] Tao `backend/app/services/language_service.py` (langdetect, offline)
- [x] detect_language() → vi/en/zh, fallback vi
- [x] Inject vao system prompt trong chatbot_service._build_prompt()
- [x] Them field `detected_language` vao Conversation model + migration

### 4. FAQ Auto-Generation

- [x] Tao `backend/app/services/faq_generator.py` (cosine similarity clustering + LLM answer)
- [x] Endpoint GET/POST /api/v1/admin/faq-suggestions (list/approve/dismiss)
- [x] APScheduler weekly job (Monday 03:00 AM)
- [x] FAQSuggestionsView.vue — tab pending/approved/dismissed, approve/dismiss buttons

### 5. Proactive Chat Trigger

- [x] Them config vao Organization.settings.proactive_chat (enabled, delay_seconds, greeting_message)
- [x] WidgetSettingsView.vue: toggle + delay + greeting_message fields, save to /settings/org

## Notes

- Handoff flow la tinh nang quan trong nhat — lien quan truc tiep den SLA ho tro
- Multi-language dung `langdetect` (zero cost, offline) — khong dung Google Translate API
- FAQ generation chay weekly la du, khong can real-time
- Proactive chat nen co nut off de admin tat khi can
- CSAT nen optional cho customer — khong force, chi goi y
- Conversation handoff can ket noi voi WebSocket notification (phu thuoc Epic 08)
- Uu tien: Handoff > CSAT > Multi-language > FAQ > Proactive
- [DONE 2026-03-08] Migration a1b2c3d4e5f6 them 7 fields vao conversations table
- [DONE 2026-03-08] FAQ suggestions dung in-memory store (chua co DB table rieng) — du cho MVP
- [DONE 2026-03-08] StaffLiveChatView su dung GET /conversations/staff/assigned
- [DONE 2026-03-08] CSATWidget.vue emit 'submitted' event sau khi POST thanh cong
- [DONE 2026-03-08] Proactive config luu vao Organization.settings.proactive_chat via PATCH /settings/org
- [DONE 2026-03-31] Contact confirmation trigger khong con match substring "phone" trong ten san pham (vd `iphone13`); doi sang phrase-boundary matching de tranh hoi sai full name/phone/address
- [DONE 2026-03-31] Them guard `inquiry-only` cho cau hoi thong tin (vd "gia iphone 13 va ship ve Ha Noi duoc khong?") de khong bat flow contact-confirm neu chua co y dinh dat hang/goi lai ro rang
- [DONE 2026-03-31] Chuyen trigger sang AI label (`place_order`/`phone_support`/`none`) trong `contact_confirmation_service`, fallback ve regex khi LLM/API key loi; giam phu thuoc keyword co dinh
- [DONE 2026-03-31] Gop trigger + contact extraction vao 1 prompt analyzer JSON (`label` + `contact`) de tranh tach 2 LLM call va giam lech context; fallback regex/regex-extract khi analyzer loi
