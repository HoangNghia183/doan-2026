# Epic 05 - Staff Agent

## Status

- Epic status: `done`
- Priority: `medium`

## Muc tieu

Tao `staff_assistant` de ho tro:

- lich lam
- dang ky ca
- deadline
- doi ca
- onboarding
- huong dan su dung
- quy tac / SOP noi bo

## Hien trang

- Da co subsystem lich va ca lam kha day du
- Da co `KBDocument.tags`
- Da co prompt template va semantic retrieval nen tang

## TODO lon

- [x] Chot pham vi `staff_assistant`
- [~] Chuan bi KB rieng cho staff (tag filter da co, content chua co)
- [x] Tao tool layer cho scheduling
- [x] Noi agent vao kenh chat noi bo

## TODO nho

### 1. Scope agent

- [x] Liet ke nhom cau hoi staff thuong gap
- [x] Tach use-case scheduling va use-case onboarding
- [x] Chot boundary giua tra loi va thao tac

### 2. KB cho staff

- [x] Tags `staff`, `onboarding`, `policy`, `operations` da duoc dung trong RAG filter
- [~] Can them tai lieu KB that su voi cac tag nay (noi dung con trong)
- [x] RAGEngine.search_knowledge_base nay co tags_filter (PostgreSQL ARRAY overlap)

### 3. Tool layer (`backend/app/services/staff_tools.py`)

- [x] Tao `get_my_schedule` (current/next week)
- [x] Tao `get_deadline_status`
- [x] Tao `list_my_swap_requests`
- [x] Tao `suggest_shift_registration`
- [x] `STAFF_TOOLS` registry cho agent dispatch

### 4. Internal chat flow

- [x] Endpoint `POST /api/v1/staff-chat` (require_auth, JWT)
- [x] LLM tool decision → tool dispatch → KB RAG → final answer
- [x] Frontend: `StaffChatView.vue` voi quick prompts, tool call disclosure
- [x] Route `/dashboard/staff-assistant` + sidebar entry
- [x] Ghi log va feedback loop cho cau tra loi

## Notes

- Staff agent la nhom de build som vi du lieu noi bo da kha day.
- Session 2026-03-08: Da implement day du tool layer, RAG tag filter, internal chat API, frontend UI.
- `StaffScheduleService.get_registrations_by_user` khong nhan `week_start_date` → filter manually trong tool.
- KB tags filter dung PostgreSQL ARRAY overlap: `tags && ARRAY[...]::varchar[]`.
- Tool decision dung LLM voi temperature=0 de minimize hallucination.
- KB con trong, can admin them tai lieu voi tags `staff`/`policy`/`onboarding`/`operations`.
- Session 2026-03-08 (tiep): Da implement logging + feedback loop:
  - `LogType.STAFF_CHAT` them vao enum trong `system_log.py`.
  - `_write_log()` helper trong `staff_chat.py` → flush sau moi turn.
  - Log SUCCESS sau moi turn thanh cong, log ERROR khi LLM call that bai.
  - Extra_data luu: user_id, email, message_preview, reply_preview, tools_called, kb_docs_used, model_used, tokens, feedback.
  - Endpoint `POST /api/v1/staff-chat/feedback`: nhan `log_id` + `rating` (up/down) + `comment` → update extra_data.
  - Frontend: nut 👍/👎 duoi moi bubble assistant co `log_id`.
  - 👎 → mo comment box (Textarea), "Gui phan hoi" → call /feedback, "Bo qua" → huy.
  - 👍 → call /feedback ngay, hien "Da danh gia tot".
