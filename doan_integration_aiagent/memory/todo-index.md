# TODO Index

## Trang thai tong quan

### Epics da hoan thanh (archived)

| Epic | File | Status | Muc tieu |
| --- | --- | --- | --- |
| 01 | `todos/done/01-product-foundation.md` | done | Chuan hoa model Product va nguon su that cho field mo rong |
| 02 | `todos/done/02-product-sync-scheduler.md` | done | Hoan thien pull sync, lich dong bo, logging, monitoring |
| 03 | `todos/done/03-inbound-product-events.md` | done | Tao kenh inbound event/webhook cho san pham tu self-host |
| 04 | `todos/done/04-order-and-order-agent.md` | done | Xay order sync va tool layer cho order agent |
| 05 | `todos/done/05-staff-agent.md` | done | Tao staff assistant dua tren lich lam, onboarding, SOP, quy tac |
| 06 | `todos/done/06-admin-agents.md` | done | Tao admin ops/legal agents, legal ingestion, tinh toan loi nhuan/luong |

### Epics dang active

| Epic | File | Status | Muc tieu |
| --- | --- | --- | --- |
| 07 | `todos/done/07-multi-org-settings.md` | done | Multi-org settings inheritance, GlobalConfig, merge logic |
| 08 | `todos/done/08-staff-enhancements.md` | done | Leave request, attendance, push notification, conflict detection |
| 09 | `todos/done/09-admin-agent-completion.md` | done | Legal ingestion pipeline, anomaly alerts, export, tax calendar |
| 10 | `todos/done/10-customer-support.md` | done | Conversation handoff, CSAT, multi-language, FAQ gen |
| 11 | `todos/11-test-suite.md` | in_progress | Test suite day du va publish readiness |
| 12 | `todos/done/12-rag-enhancements.md` | done | RAG Sources UI + Conversation-Aware Query Rewriting |

| 13 | `todos/13-docker-i18n-branding.md` | done | Docker image, seed data, Vietnamese i18n, author branding |

## Thu tu uu tien de xuat

1. ~~Epic 12: RAG Enhancements~~ — done (2026-03-18)
2. ~~Epic 13: Docker, i18n, Branding~~ — done (2026-03-18)
3. Epic 11: Test Suite — gate truoc khi publish

## Ad-hoc improvements (2026-03-23)

- **Pydantic `model_` namespace** (2026-05-03): `AdminChatHistoryItem` có `model_used` kế thừa `SchemaWithModelFields` (`protected_namespaces=()`) — hết warning/crash class model ở worker. (`backend/app/api/v1/admin_chat.py`)
- **FAQ suggestions GET 307** (2026-05-03): router chỉ có `GET /` → client gọi không trailing slash bị redirect; thêm `GET ""` + giữ `GET "/"` (`include_in_schema=False`); sửa `BackgroundTasks` inject (bỏ default None). (`backend/app/api/v1/faq.py`)
- **tool_runtime decide_tools_with_llm** (2026-05-03): prompt tool gọn, max_tokens mặc định 2048→retry 4096, parse JSON+fence+raw_decode, system message ép JSON-only — giảm cắt output/giải JSON staff-chat planner. (`backend/app/services/tool_runtime.py`)
- **Staff navigation lockdown** (2026-05-03): sidebar + router chỉ cho staff: `/dashboard/conversations`, `contacts`, `staff-assistant`, `settings/canned-responses`, `settings/profile`; redirect `/dashboard/settings` → canned-responses. (`Sidebar.vue`, `router/index.ts`)
- **Staff assistant UI/tools** (2026-05-03): quick prompt chỉ còn tra cứu quy định + thống kê hội thoại đã gán; backend thêm tool `get_my_conversation_support_stats`. (`client/src/views/staff-assistant/index.vue`, `backend/app/services/staff_tools.py`, `staff_chat.py`)
- **Sidebar staff: bỏ "Hội thoại được giao"** (2026-05-03): trùng với **Hội thoại**; route `/dashboard/staff-live-chat` vẫn tồn tại cho deep link/bookmark. (`client/src/components/Sidebar.vue`)
- **Staff assistant always on (2026-05-03)**: `staff-assistant` không còn phụ thuộc `VITE_FEATURE_STAFF_MODULE` (sidebar + router); lịch/nghỉ/chấm công vẫn theo cờ. (`client/src/router/index.ts`, `client/src/components/Sidebar.vue`)
- **Vue router infinite redirect (2026-05-03)**: `/dashboard` default child redirected mọi user không có `current_org_id` → `/tenants` (admin-only); staff bị guard đẩy về `/dashboard` → lặp vô hạn/treo. Sửa: chỉ admin không org → `/tenants`; non-admin → `/dashboard/conversations`. (`client/src/router/index.ts`)
- **Product RAG Context Fix**: fix field_values attachment, load variants, include images/extra_data, remove include_in_ai filter — done
- **Customer Product Tools**: get_product_details, search_products_by_category, check_product_stock — done
- **Widget Image CSS**: img rules inside .bubble for markdown product images — done
- **System Prompt Update**: instruct LLM to show price/images in markdown format — done
- **KB Context Injection**: inject kb_formatted into customer chatbot prompt — done
- **Staff/Admin Tool Prompts**: add missing leave/attendance tools (staff), CSAT tool (admin) — done
- **Legal Ingestion Narrowing**: thuvienphapluat.vn only, tightened e-commerce keywords — done
- **Dashboard Sidebar Refresh**: fixed desktop `w-64`, slate/light visual, icon badge wrappers, tooltip cho label truncate — done
- **Sidebar Icon Size Unification**: menu va submenu deu dung icon wrapper `32px` — done
- **Dashboard Top Header Move**: chuyen notification/avatar/logout len header, doi org switcher thanh nut "Ve danh sach tenant" trong sidebar — done
- **Tenant Management Console**: tao route `/dashboard/tenants`, KPI cards, search, CRUD, clone, access dashboard, logout icon confirm — done
- **Standalone Tenant Landing**: tach `/tenants` khoi dashboard layout, redirect admin khi chua co `current_org_id`, highlight tenant dang chon, compact lai tenant cards — done
- **Tenant Page User Actions + Data Fix**: them user hien tai + logout confirm tren `/tenants`; goi `loadUser()` truoc khi load organizations de UI hien data dung — done
- **Global 404 Catch-All**: them `NotFoundView` va route `/:pathMatch(.*)*` de bat moi path khong hop le — done
- **Docs UI Redesign**: bo sidebar docs, doi sang card-accordion, mo markdown bang dialog tai cho theo style Slate Horizon + Lucide — done
- **Docker Compose Watch**: `develop.watch` cho backend/frontend + `WATCHFILES_FORCE_POLLING` / `CHOKIDAR_USEPOLLING` cho hot reload trong container — done
- **Login 401 / full reload**: `api.ts` — khong gan Bearer cho `/auth/login` + `/auth/register`; 401 chi logout/redirect khi request co Bearer; `router.replace` thay `window.location.href`; `skipAuthRedirect` tren AxiosRequestConfig — done
- **ProductFieldDefinition field_type**: `SQLEnum(FieldType)` mac dinh luu ten member Python (`TEXT`); Postgres enum `fieldtype` can gia tri (`text`). Them `values_callable=lambda obj: [e.value for e in obj]` — done
- **prompt_templates intent columns**: migration `d0e1f2a3b4c5` them `needs_products`, `needs_knowledge_base` (truoc day chi co endpoint `/migrate-intent-columns`) — done
- **UUID4 vs seed org id**: Pydantic `UUID4` tu choi `00000000-0000-0000-0000-000000000001`; doi response schemas (`canned_response`, `customer`, `business_hours`) sang `uuid.UUID` — done
- **Đếm SP trong chat**: `{count_product}` truoc day = len(RAG), voi product_count/RAG bo qua → 0; map `count_product` → `total_product_count` khi intent product_count; them regex "bao nhiêu sản phẩm", "số lượng sản phẩm"; SSE stream ding DB count + kb_context — done
- **Customer tool calls**: dung Chat API key + LLM chon tool nhu admin; them `get_product_summary` (reuse admin_tools); chay cho product_count + product_query/general; `ChatResponse.tools_called` + metadata; widget hien footer "dữ liệu hệ thống đã tra" — done
- **Conversations UI redesign** (2026-03-28): sidebar lọc kênh (Fanpage/Zalo/Widget) + tab trạng thái icon; snippet truncate + tooltip; pill kênh/status; header CHUYỂN NHÂN VIÊN / HOÀN TẤT + menu trạng thái; composer Gửi tin nhắn + CÂU TRẢ LỜI MẪU — done
- **Embed widget UI** (2026-03-28): header navy + avatar online; toggle AI / Nhân viên (sessionStorage); welcome cards + bot hero; textarea pill input; panel "Đang chờ nhân viên hỗ trợ"; mode Nhân viên: escalate rồi POST message, phản hồi cố định kiên nhẫn — done (`client/widget/`, `npm run build:widget:embed`)
- **Widget history + staff WS** (2026-03-28): `GET /chat/history` thêm `org_id` (khớp `/start`); `useWebSocket` chuẩn hóa base → `/api/v1/staff/ws/...` khi `VITE_WS_BASE_URL` thiếu `/staff` — done
- **Widget staff mode** (2026-03-28): `POST /chat/handling-mode` staff → gán NV hoặc `success:false` + quay AI + message; widget bỏ `/gapnhanvien` và `requestHumanAgent` — done
- **WS tin nhắn dashboard + widget** (2026-03-28): `ws:new_message` dùng `message_id` — dashboard gọi `loadMessages`; notify payload thêm `id`; widget ping 25s + guard `data.message` + reconnect khi socket đóng — done
- **message-stream + WS** (2026-03-28): sau khi lưu tin khách, luôn `broadcast_to_conversation` + `notify_new_message` (trước đây chỉ có khi staff mode); tin AI chỉ notify staff (không broadcast lên conv WS để tránh trùng SSE widget — done
- **Remove pending queue page** (2026-03-28): xóa menu "Chưa xử lý", route `/dashboard/pending`, view + doc `pending`, endpoint `GET /conversations/pending` — done
- **Contact sheet UI** (2026-03-28): `ContactSheet.vue` — bỏ emoji nguồn (🤖✏️📝), badge dùng Lucide + chữ; header/card/empty state chỉnh lại; nút Xác nhận dùng `Button` — done
- **Contact extraction (widget stream)** (2026-03-28): `run_contact_extraction_after_customer_message` + `build_conversation_context_for_extraction` gọi từ `POST /chat/message` và `POST /chat/message-stream`; LLM extract có ngữ cảnh N tin; test `test_message_stream_calls_run_contact_extraction`; script `backend/scripts/run_pytest_venv.bat` (ưu tiên `.venv`) — done
- **Chat API test UI (HTML)** (2026-03-28): `backend/static/chat-api-test-ui.html` + mount `/static`; mirror `client/public/chat-api-test-ui.html`; pytest API tùy chọn `ENABLE_TEST_RUNNER_UI` → `/api/v1/dev/pytest/health` + `POST .../run` — done
- **Contact confirmation flow** (2026-03-28): intent đặt hàng / hỗ trợ điện thoại → xác nhận SĐT (quốc tế) + địa chỉ trong chat; lưu `Contact` `user_confirmed_in_chat`; `conversations.extra_data` state; tích hợp `ChatbotService` + `message-stream`; tắt auto-save `run_contact_extraction_after_customer_message` — done
- **Contacts API pagination** (2026-03-29): `GET /api/v1/contacts/` `page_size` max 100 → 500 — done
- **Contact confirmation UX** (2026-03-29): bắt buộc họ tên + địa chỉ chi tiết (không chỉ tỉnh/TP); `awaiting_confirm` merge tin mới + heuristic tên trước khi xử lý Đúng/Sai; thiếu field → `need_name` / `need_address_detail` / `need_phone` — done
- **Conversations contact sheet removed** (2026-03-29): bỏ `ContactSheet.vue` + nút Liên hệ trên header hội thoại; không gọi `GET /contacts/conversation/:id` khi chọn hội thoại — trùng với extract + trang Danh bạ
- **Conversations deep link** (2026-03-29): query `?conversation=<uuid>` đồng bộ khi chọn hội thoại; trang Liên hệ link `Mở hội thoại` → `/dashboard/conversations?conversation=...`; `clearConversationSelection` xóa query
- **Contacts page refactor** (2026-03-29): lọc kênh widget / facebook (Fanpage) / zalo_oa (Zalo OA); tìm tên+SĐT+địa chỉ; card avatar + badge kênh + Sửa (PATCH) / Xóa / Mở hội thoại; API `channel` trên `ContactResponse`, `GET /contacts/?channel=`, `PATCH /contacts/{id}`
- **Product detail UI** (2026-03-29): `ProductDetailView` đồng bộ style với `products/index` (header Slate, tab Danh sách / Cấu hình / Đồng bộ, `AppCard` hero + cố định + trường động); `products/index` đọc `?tab=`; xóa sản phẩm + modal; gallery bỏ trùng ảnh đầu — done
- **Products table UX** (2026-03-29): header đậm; checkbox `model-value` + indeterminate; chọn tất cả theo `pageProductIds`; cột `table-fixed` + truncate + Tooltip; nút Sửa/Xem/Xóa màu amber/sky/red — done
- **Products UI màu** (2026-03-29): tiêu đề trang + cột table theo màu (indigo/violet/emerald/sky/amber); badge trạng thái + mã; tên SP `text-[#0D47A1]`; RAG bar + bulk count; `ProductDetailView` section titles + AI header — done
- **Products toolbar + mô tả 1 dòng** (2026-03-29): phụ đề 1 dòng (`truncate` + bullet); mô tả bảng/lưới `truncate`; `ProductToolbar` nhóm tìm/lọc/hành động + màu; tab `rounded-2xl` gradient; tooltip mô tả `side=bottom` — done
- **Products search + Select** (2026-03-29): bỏ nút Tìm AI — chỉ Enter; spinner khi đang tìm; `SelectTrigger`/`SelectItem` thấp hơn (`min-h-8`/`7`, `size=sm`); filter gọn trong `ProductToolbar` — done
- **POST /products/search embedding 404** (2026-03-29): bắt `APIStatusError`/chuỗi `Error code: 404` → HTTP 502 + hướng dẫn base_url/model; chuẩn hóa `api.openai.com` thiếu path → `/v1` trong `embedding.py` — done
- **Embedding vs chat model trên cùng key** (2026-03-29): `get_embedding_service` dùng `ApiKeyService.get_primary_embedding_key`; `EmbeddingService` map model chat → model embedding mặc định (OpenAI `text-embedding-3-small`, …); sửa `prompts.py` gọi `EmbeddingService(...)` thay vì sai `get_embedding_service(...)` — done
- **Product search RAG + ILIKE** (2026-03-29): `RAGEngine.search_products` bổ sung khớp từ khóa name/description khi chưa đủ kết quả vector / SP không có embedding — done
- **Embedding dimensions vs pgvector(768)** (2026-03-29): OpenAI `text-embedding-3-*` truyền `dimensions=768`; cắt/pad `_coerce_embedding_vector` cho deepseek/gemini/ada — done
- **Local embedding model id (nomic-embed-text)** (2026-03-31): `EmbeddingService._resolve_embedding_model_id` nhận diện cả model chứa `embed` (không chỉ `embedding`) để tránh fallback sai sang `text-embedding-3-small` khi dùng OpenAI-compatible local endpoint — done
- **Docker compose local embedding runtime** (2026-03-31): thêm `ollama` + `ollama-init` (pull `nomic-embed-text`) trong `docker-compose.yml` và `docker-compose.prod.yml`; `backend.depends_on` chờ Ollama sẵn sàng trước khi start — done
- **Fix ollama-init exit 1** (2026-03-31): set `OLLAMA_HOST=http://ollama:11434` cho service `ollama-init` và đổi healthcheck `ollama` sang `CMD-SHELL` với host cục bộ `127.0.0.1:11434` để tránh pull fail do nhầm localhost giữa containers — done
- **Contact confirmation false trigger ("iphone13")** (2026-03-31): `contact_confirmation_service.classify_contact_trigger` đổi từ substring sang phrase-boundary matching, bỏ keyword đơn `"phone"` để không kích hoạt nhầm luồng hỏi họ tên/SĐT/địa chỉ khi khách chỉ nhập tên sản phẩm — done
- **Contact confirmation inquiry guard** (2026-03-31): thêm heuristic chặn trigger với câu hỏi mang tính tham khảo giá/ship (có `?`, "giá", "ship về", "được không") nếu chưa có tín hiệu cam kết đặt hàng/gọi lại — done
- **AI label for contact-confirm trigger** (2026-03-31): dùng LLM classifier JSON (`place_order`/`phone_support`/`none`) để quyết định bật flow xác nhận liên hệ; giữ regex fallback khi AI lỗi — done
- **Single-pass contact analyzer prompt** (2026-03-31): gộp classify + extract contact trong một lần gọi LLM (JSON gồm `label` và `contact`) để giảm edge-case lệch giữa nhiều prompt riêng — done
- **Message stream anti-block + analyzer gate** (2026-04-01): `contact_confirmation_service.detect_contact_trigger_with_ai` chỉ gọi LLM classifier khi có intent-cue, thêm timeout 6s; `POST /chat/message-stream` luôn emit `done` kể cả nhánh lỗi/thiếu key để widget không treo spinner — done
- **Product search lexical-first ranking** (2026-04-01): `RAGEngine.search_products` ưu tiên kết quả khớp tên/mô tả (`ILIKE` + rank) và chỉ bổ sung semantic vector khi thiếu `top_k`, giảm trường hợp query "iphone 13" trả về laptop/brand khác — done
- **Message-stream uses customer tools pipeline** (2026-04-01): `POST /chat/message-stream` bỏ luồng prompt/RAG thủ công, tái sử dụng `ChatbotService.process_message` để đồng bộ intent + customer product tools với `POST /chat/message`, sau đó phát SSE theo nội dung AI đã lưu — done
- **Customer product-name normalize lookup** (2026-04-01): `customer_tools.get_product_details` và `check_product_stock` thêm matcher normalize (bỏ khoảng trắng/ký tự đặc biệt) để query như `iphone13` vẫn khớp `iPhone 13` — done
- **RAG MissingGreenlet hotfix** (2026-04-01): `rag_engine.search_products` không mutate ORM instance ở nhánh text fallback (tránh `p.field_values = ...` gây lazy-load trong async), dựng `Product` object mới như nhánh vector — done
- **Unified product lookup core** (2026-04-01): thêm `product_lookup_service.search_products_scored` dùng chung cho `customer_tools`, `admin_tools.search_products_by_description`, và `POST /products/search`; chuẩn hóa trả về `score` + sort giảm dần — done
- **Customer single-call product tool** (2026-04-01): `ChatbotService._run_customer_product_tools` với intent product_query/general luôn gọi một tool `search_products_catalog` thay vì dispatch rời rạc nhiều tool — done
- **Products table score column** (2026-04-01): `client/src/views/products/index.vue` thêm cột `Score` cho chế độ kết quả tìm AI (`isRAGSearch`) để quan sát độ liên quan khi debug search — done
- **Products search required fields** (2026-04-02): `POST /products/search` trả thêm `external_id`, `is_active`, `synced_at` trong `ProductSearchResult` để bảng không thiếu dữ liệu bắt buộc — done
- **Products pagination style update** (2026-04-02): `products/index` dùng pager số trang (prev/next + number buttons) cho cả table/grid; RAG search phân trang client-side và luôn sort theo `similarity` giảm dần — done
- **Unified lookup extras** (2026-04-02): thêm `exact_match`, `stock_summary` cho từng product và summary-level trong `product_lookup_service.search_products_scored` để thay thế dần tool stock/detail legacy — done
- **Conversations markdown + image viewer** (2026-04-02): `conversations/index` render tin nhắn AI/Staff bằng `renderMarkdown` (không còn hiện raw `![...]()`), click ảnh markdown mở popup viewer có zoom/pan; thêm CSS `.chat-markdown img` trong `client/src/assets/main.css` — done
- **Customer top-N expensive products** (2026-04-02): customer tools hỗ trợ query "giá cao nhất/đắt nhất" trả danh sách sắp theo `max(variant.price)` giảm dần; chatbot parse số lượng yêu cầu từ câu hỏi (vd 10 sản phẩm) thay vì cố định `top_k=8` — done
- **Top-expensive detect without hardcoded phrases** (2026-04-02): `customer_tools._is_top_expensive_query` chuyển sang normalize bỏ dấu + rule theo tín hiệu (`gia|price` + superlative hoặc `top N`) thay vì match nguyên cụm cứng — done
- **Intent->Tool runtime unification (phase implementation)** (2026-04-02): thêm `tool_runtime` dùng chung cho decision+execute; migrate dispatch của admin/staff và customer flow (bao gồm order tools) sang planner+registry; giảm hardcoded quick intent về fallback-only deterministic checks — done
- **Chat latency tuning** (2026-04-02): `chatbot_service` giam prompt footprint (history 10 -> 6, truncate 500 chars/message) va gioi han `max_tokens=700` cho final generation de giam thoi gian phan hoi — done
- **Rewrite + product-count parallelization** (2026-04-02): `chatbot_service` chay song song query rewrite (LLM) voi query dem san pham, va dem bang `COUNT(*)` thay vi `select(Product)+len(all)` de cat DB latency — done
- **Redis cache for chat hot paths** (2026-04-02): cache `product_count` theo org trong `chatbot_service` va cache `search_products_catalog` trong `customer_tools` (TTL 60s, fail-open khi Redis unavailable) — done
- **Chat performance instrumentation** (2026-04-02): bo sung timing logs theo stage trong `ChatbotService.process_message` + luu `timing_ms` vao metadata message de benchmark P50/P95 va khoanh vung bottleneck — done
- **Intent prompt format bugfix** (2026-04-02): escape JSON braces trong `INTENT_DETECTION_PROMPT` de `.format(message=...)` khong KeyError; sau fix intent LLM chay dung thay vi fallback `general` — done
- **Deterministic tool dispatch + token tuning** (2026-04-02): `_run_customer_product_tools` bo LLM tool-planner (cat `tool_ms`) va giam `max_tokens` cho query rewrite + final generation (cat `llm_ms`) — done
- **Structured contact line + analyzer prompt fix** (2026-04-02): `contact_confirmation_service` — dong ho ten+SDT (>=3 token) khong can tu khoa dat hang van vao flow; fix `.format` cho JSON mau trong analyzer prompt; coerce `phone_support` + enrich draft — done
- **Product sync embedding batch + throttle** (2026-03-29): `defer_embedding` + `_flush_embedding_batch` — OpenAI/DeepSeek `generate_embeddings_batch` theo chunk; Gemini từng cái + `EMBEDDING_SYNC_GEMINI_DELAY_SEC`; retry exponential trên 429; env `EMBEDDING_SYNC_*` — done
- **AppTable sticky header** (2026-03-29): bỏ `overflow-x-auto` wrapper; `thead` `sticky top-0 z-30` + `th` nền `bg-slate-50` — done
- **Product toolbar height** (2026-03-29): input/select/view/sync ~36px (`h-9`); `SelectTrigger` default `h-9`, `sm` `h-8` — done
- **Widget catalog search vs chat fillers** (2026-04-03): `customer_tools` — `_normalize_widget_product_search_query` bỏ từ đệm kiểu "ấy/nhỉ/cái/..." trước `search_products_scored` cho `search_products_catalog`, `get_product_details`, `check_product_stock` để ILIKE/embed khớp như admin (vd "Bed ấy" → "Bed") — done
- **Customer chat response pipeline** (2026-04-03): `prepare_customer_chat` + SSE thật (`llm_router.generate_stream`); gộp fetch `chat_keys` một lần; `query_embedding` tái dùng trong `_build_prompt`; `asyncio.gather` RAG + tools khi cả hai bật; OpenAI stream `stream_options` + `usage` — done
- **Customer tool prompt (rich product JSON)** (2026-04-03): `search_products_catalog` / `get_product_details` — inject JSON có `fields` (review/đánh giá tùy chỉnh), `variants`, `stock_summary`, `images` (tối đa 4/SP), `max_price` (từ field hoặc variants), mô tả truncate; tối đa 8 SP — done
- **StaffOnlineSession set_offline** (2026-04-03): `scalar_one_or_none` lỗi khi nhiều session `offline_at IS NULL` cho cùng user — đóng hết các session mở thay vì expect 1 row — done
- **Facebook Messenger (Fanpage)** (2026-04-04): `POST/GET /api/v1/webhooks/facebook` — verify `X-Hub-Signature-256` (app secret encrypted per tenant), inbound `messaging` → `ExternalUserIdentity` + `Conversation` (`channel=facebook`, `guest_id=fb:{psid}`, `extra_data.facebook_page_id`), `ChatbotService.process_message` + gửi AI qua Graph `me/messages`; staff message + manual assign gửi Messenger; API `PUT/GET /api/v1/channel-connections/{facebook|zalo_oa}` lưu page token + app secret encrypted; Zalo webhook ưu tiên `app_secret_encrypted` rồi `config.webhook_secret` — done
- **Client kênh Facebook/Zalo** (2026-04-04): `/dashboard/settings/channels` (admin), `channelConnections.ts`, menu Cài đặt → Facebook & Zalo OA; tài liệu `public/docs/views/facebook-fanpage-setup.md` + mục Trung tâm tài liệu; deep link `/dashboard/docs/facebook-fanpage-setup` mở dialog đọc — done
- **Facebook avatar + tên khách** (2026-04-04): Graph `GET /{psid}?fields=first_name,last_name,name,profile_pic` + Page token trong `facebook_inbound_service`; `Customer.extra_data.avatar_url`; API `CustomerInfo.avatar_url`; UI `AvatarImage` + initials trong `ConversationList` + header `conversations/index` — done
- **Facebook Messenger ảnh + WS** (2026-04-04): `send_messenger_message_bundle` — text + attachment image (markdown `![]()`, `res.cloudinary.com`, URL `.jpg`/…); inbound sau `commit` broadcast `chat.manager.broadcast_to_conversation` giống widget — done
- **Facebook inbound debounce** (2026-04-04): Redis + token + Lua pop — gộp nhiều tin webhook liên tiếp (cùng PSID) thành 1 message (`\\n`), 1 lần AI; `INBOUND_MESSAGE_DEBOUNCE_SECONDS` (0=tắt); `fb:processed_mid:{mid}` chống redelivery — done
- **Widget + Zalo OA inbound debounce** (2026-04-04): cùng `INBOUND_MESSAGE_DEBOUNCE_SECONDS` — widget `inb:wdg:{org}:{guest}` + `widget_inbound_flush`; SSE `type: debounced` (client `widget/ui/app.js`); Zalo `zal:bin:{org}:{oa}:{user}` + `process_zalo_webhook_payload` / `openapi.zalo.me` gửi AI — done
- **Facebook inbound không chỉ text** (2026-04-04): `facebook_inbound_normalize` — ảnh/video/audio/file/location/template + quick reply + postback; reaction → lưu + WS/notify, metadata `facebook_skip_ai` (không gọi ChatbotService) — done
- **Hội thoại: tin khách chỉ ảnh** (2026-04-04): `conversations/index.vue` — markdown chỉ cho AI/staff (`v-else-if="!isCustomerMessage"`); `stripEmbeddedImageLikeUrls` trong `conversation.ts` + widget (`app.js`, `chatbot-widget.js`) để không còn URL/link dưới ảnh — done
- **Sync status WS JWT** (2026-04-04): `GET .../ws/sync-status` — JWT `sub` là email, không phải UUID; lookup user bằng `user_id` claim hoặc `User.email == sub` — done
- **Product sync list API params** (2026-04-04): `ExternalAPIConnector.fetch_products` không gửi `page`/`limit`/`skip`; phân trang/`limit` gắn trong `api_url` nếu cần; chỉ thêm query `updated_since` khi delta; sync một request (bỏ vòng lặp theo trang) — done
- **Roadmap KB/Org/Analytics** (2026-04-05): Ẩn menu Bảng đồng bộ + Thống kê đa tổ chức, redirect `/tenants`; trang Cài đặt Tổ chức; KB tags preset + `kb_text_for_embedding` + FAQ→KB có embedding; RAG KB `exclude_tags` (staff) + prompt khi KB trống; `STAFF_KB_TAGS` constant; analytics `org_id` fix + CSAT/latency + i18n UI — done
- **KB UI/UX + Embed Missing + Legal/XSS** (2026-04-07): them `POST /documents/embed-missing` + service chi embed tai lieu chua co vector; KB UI them nut "Nhung tai lieu thieu", map tag tieng Viet, bo emoji tab staff; legal ingestion mo rong whitelist nguon (`thuvienphapluat.vn`, `vbpl.vn`, `gdsr.gov.vn`, `chinhphu.vn`) va keyword theo pham vi quan tri doanh nghiep TMĐT; harden XSS cho staff-assistant/useMarkdown/widget + rebuild `public/widget.js` — done
- **Legal ingestion review/approve** (2026-04-07): doi flow legal ingestion sang pending review (`legal_rss_pending`), khong auto them vao KB active; them endpoints approve/reject va UI review tren tab Phap ly truoc khi dua tai lieu vao danh sach da duyet — done
- **Facebook outbound outside-window retry** (2026-04-13): `facebook_channel_service` bat loi Messenger `code=10`, `subcode=2018278` va retry gui voi `messaging_type=MESSAGE_TAG`, `tag=HUMAN_AGENT` cho text/anh thay vi fail truc tiep — done
- **Backlog sprint batch (2026-04-14)**: fix duplicate msg (conv+widget), fix product thumbnail URL extraction, replace all alert() → toast, Zalo OA docs, admin chat history persist, appearance settings DB persist + browser notif/sound, global config UX redesign + reset-to-default, replace raw HTML with shadcn-vue, org+widget merge + theming, FAQ UI + preview-before-approve, product sync wizard UX, contact extraction (phone regex) FB+Zalo, staff fields (phone/address/FB/Zalo/avatar) + table redesign + staff avatar in convs + admin create_staff tool, profile+password screen (admin+staff), inbound batch refactor InboundBatchCore + debounce 2.0s — all done
- **Zalo webhook debug logging** (2026-04-17): `POST /api/v1/webhooks/zalo` them log headers/query/raw body + canh bao missing `oa_id`, OA khong ket noi (`404`), signature sai (`401`) de debug payload tu Zalo OA — done
- **Zalo AI fail-safe on key errors** (2026-04-17): catch `ValueError` khi Chat API key khong dung trong inbound Zalo pipeline, khong throw traceback gay dut flow; rollback + gui fallback text ra OA — done
- **Prompt types: system + assistant only** (2026-04-26): migration `u3v4w5x6y7z8` xóa `prompt_templates` `type='user'`; API `/prompts` (list/generate/create/update, default, usage) chỉ chấp nhận `system`|`assistant` (400 nếu `user`); `seed_prompts` bỏ mẫu user; `settings/prompts/index.vue` bỏ option Câu hỏi mẫu — done
- **Chat intent/rewrite/escalation hotfix** (2026-04-26): `chatbot_service` tắt query rewrite để luôn dùng full query gốc; tắt auto-escalation theo confidence/LLM marker (chỉ còn escalate khi khách yêu cầu rõ intent `escalate`); `intent_service` parse lỗi JSON từ LLM sẽ fallback heuristic (ưu tiên `product_query` cho tín hiệu giá/size/màu/sản phẩm) thay vì rơi mặc định `general` — done
- **Intent fallback + contact-name ask policy** (2026-04-26): `llm_router` fallback `max_completion_tokens` -> `max_tokens` khi backend OpenAI-compatible không hỗ trợ tham số mới, tránh lỗi intent classifier; `contact_confirmation_service` thêm cờ `allow_missing_name` khi khách từ chối cung cấp tên, không hỏi lặp lại `need_name` ở các turn sau — done
- **Contact-confirm anti-spam + shipping tool guard** (2026-04-26): `contact_confirmation_service` không chặn hội thoại khi state `collecting/awaiting_confirm` nhưng user gửi câu hỏi không phải cập nhật liên hệ (trả `None` để flow chat thường xử lý), đồng thời bỏ trigger quá rộng `"số điện thoại"` khỏi `_PHONE_SUPPORT_PATTERNS`; `chatbot_service` chỉ chạy product tools cho `product_query/general` khi câu hỏi có tín hiệu tra cứu sản phẩm; `intent_service` thêm rule ship/COD policy -> `general` (không cần product lookup) với signal cụ thể, tránh bắt nhầm `tracking giao hàng` — done
- **Count-by-group extraction for product_count** (2026-04-26): `chatbot_service` thêm `_extract_product_group_for_count()` để tách nhóm từ câu hỏi đếm (vd `đồ gỗ`) và truyền vào tool `get_product_summary(product_group=...)`; fallback direct call cũng truyền `product_group`, tránh luôn trả số tổng toàn hệ thống khi user hỏi theo nhóm — done
- **Customer query spec + alias translator** (2026-04-26): thêm `build_customer_query_spec()` trong `customer_tools` để parse query tự nhiên thành spec có `product_group`, `is_count_query`, `normalized_query` và map alias nhóm (`đồ gỗ` -> `furniture`, `điện thoại` -> `smartphones`, ...); `chatbot_service._run_customer_product_tools` dùng spec để chọn tool deterministic: `get_product_summary` theo nhóm khi query đếm, `search_products_by_category` khi có nhóm, fallback `search_products_catalog` khi không có nhóm — done
- **LLM filter normalizer for customer product query** (2026-04-26): `customer_tools.search_products_catalog` thêm lớp chuẩn hóa filter bằng LLM (`normalized_query`, `category`, `is_count_query`, `top_k`) có validate + fallback; danh mục known categories load động từ DB (`category` field values); nếu resolve được category thì query theo `search_products_by_category`, ngược lại mới dùng semantic lookup; response kèm `filter_spec` để debug translator output — done
- **Product sync duplicate external_id** (2026-04-26): `ProductSyncService` / `deactivate_product` — lookup theo `(organization_id, external_id)` dùng `order_by(...).limit(1)` thay vì `scalar_one_or_none` trên toàn tập (DB không UQ) để tránh lỗi "Multiple rows were found when one or none was required" — done
- **Product sync image extract custom UI** (2026-04-26): thêm cấu hình `product_images_path`, `image_url_extract_mode` (`auto|array|string`), `image_url_delimiters` ở backend + UI (`ProductSyncSettings`) để user custom cách tách thumbnail URL khi dữ liệu ảnh là mảng hoặc chuỗi chứa nhiều link — done
- **Product sync thumbnail auto-detect UI** (2026-04-26): `ProductSyncSettings` tự quét sample JSON tìm mọi URL `http/https`, gợi ý danh sách path ảnh + preview để user bấm chọn path thumbnail thay vì tự đoán mapping — done
- **Product sync thumbnail image preview + warning** (2026-04-26): `ProductSyncSettings` preview thumbnail bằng ảnh thật (không hiển thị link thuần), lọc URL có khả năng là ảnh theo extension/pattern và cảnh báo khi field chọn không extract được ảnh phù hợp; vẫn cho phép lưu cấu hình — done
- **Product sync URL spaces normalization** (2026-04-26): xử lý URL ảnh thô có khoảng trắng/ký tự Unicode trong path (vd `thumbnailUrl` chuỗi `;`-separated) bằng normalize/encode URL trước khi preview và trước khi lưu sync, tránh cắt sai link ảnh — done
- **Product sync explicit extract inputs** (2026-04-26): bỏ gợi ý auto-path ảnh; cho user tự nhập cấu hình extract rõ ràng gồm `Thumbnail path`, `Delimiters`, `Object URL path`, `Array item URL path`; backend đọc các path này khi bóc tách URL ảnh cho object/array/string và vẫn cho phép lưu dù chưa extract được ảnh phù hợp — done
- **Product sync zero-config image fallback** (2026-04-26): thêm auto-detect ảnh ở backend khi field ảnh cấu hình không trả URL hợp lệ; quét toàn bộ payload, ưu tiên key gợi ý ảnh (`image/thumb/photo/...`), normalize + lọc URL ảnh hợp lệ và dùng fallback để user không cần cấu hình tay — done
- **Canonical 7-group settings UI + deprecation note** (2026-04-26): `ProductSyncSettings.vue` thêm chế độ Canonical/Legacy, form nhập 7 nhóm mapping + nút gợi ý tự động qua `/product-sync/suggest-mapping`; `FieldMappingService` thêm deprecation notice (warning one-time) cho luồng EAV legacy — done
- **Canonical migration applied on DB** (2026-04-26): chạy migration canonical schema trên Postgres; do DB đã có sẵn `product_categories` nên xử lý phần thiếu theo hướng idempotent (bổ sung cột/index/constraint còn thiếu), sau đó `alembic stamp v1w2x3y4z5a6`; `alembic current` xác nhận `v1w2x3y4z5a6 (head)` — done
- **Canonical config API smoke test** (2026-04-26): chạy smoke test authenticated cho `GET /api/v1/product-sync/config` và `PUT /api/v1/product-sync/config` (payload canonical mappings), đều trả `200` và `success=true` — done
- **Restore product-sync test endpoint route** (2026-04-26): fix thiếu decorator cho `test_connection` trong `product_sync_config.py`, khôi phục `POST /api/v1/product-sync/test` để UI nút "Test kết nối" hoạt động lại — done
- **RAGEngine indentation hotfix** (2026-04-29): chuẩn hóa indent block Group 5 trong `rag_engine.py` để hết lỗi import `IndentationError` khi backend reload — done
- **KB seed embedding dimension hotfix** (2026-04-29): `seed_data._auto_generate_embeddings` coerce vector `SentenceTransformer` về 768 chiều trước khi update `kb_documents.embedding`, tránh `asyncpg DataError expected 768 dimensions, not 384` — done
- **Suggest-mapping key lookup hotfix** (2026-04-30): `product_sync_config.suggest_mapping` đổi gọi `ApiKeyService.get_primary_key(...)` (thiếu `provider`) sang `get_primary_chat_key(...)` để tránh lỗi runtime khi bấm AI suggest mapping — done
- **Suggest-mapping chat-flow parity hotfix** (2026-04-30): `product_sync_config.suggest_mapping` chuyển sang `get_chat_keys_by_priority(...)` + `llm_router.generate(...)` (provider/base_url/model đồng bộ luồng chat) và fallback theo priority khi key đầu lỗi — done
- **Suggest-mapping JSON parse + extended context fields** (2026-04-30): `product_sync_config.suggest_mapping` thêm parse JSON chịu lỗi (strip code-fence + raw_decode object), retry khi `finish_reason=length` để giảm fail `Unterminated string`, tăng `max_tokens` lên `2200`, và cập nhật prompt yêu cầu AI trả thêm `extended_context_fields` (`path`, `reason`, `suggested_context_key`) cho các trường mở rộng hữu ích — done
- **Suggest-mapping sample trim by value** (2026-04-30): `product_sync_config.suggest_mapping` bỏ cắt `sample_json[:3000]`; thay bằng sanitize payload theo từng value (trim chuỗi dài, giới hạn list/depth) để giữ đầy đủ key quan trọng của sample element đầu tiên — done
- **Thesis docs — ẩn `customers` khỏi schema báo cáo (2026-05-03)**: `docs/clean_schema.dbml` + DBML nhóm + `erd-ui-scope.md` + `bao-cao-mo-ta-bang-clean-schema.md` + `orm-models-attributes.md` — bỏ bảng `customers`, bỏ FK/cột `customer_id` (và FK liên quan tới `customers` trong phần ORM đồ án); giữ snapshot `customer_*` trên `orders`. Đánh số caption bảng 2.11–2.20 sau khi gỡ mục customers — done
- **Thesis docs — mở rộng phụ lục use case (2026-05-03)**: `usecase_main.md` bổ sung đặc tả chi tiết cho các kịch bản phụ lục (UC-A01..UC-A14, UC-S01..UC-S08, UC-C01..UC-C03) theo đúng template bảng nghiệp vụ — done
- **Thesis docs — bổ sung sơ đồ phụ lục (2026-05-03)**: `usecase_main.md` thêm mục sequence + class diagrams cho các use case phụ lục đại diện theo nhóm Admin/Staff/Customer — done
- **Thesis docs — lọc và gom nhóm phụ lục use case (2026-05-03)**: `usecase_main.md` loại các UC chưa có đủ sơ đồ, chỉ giữ các UC có đủ mô tả + sequence + class; trình bày lại theo nhóm Admin/Staff/Customer — done
- **Thesis docs — chuẩn hóa sequence activation (2026-05-03)**: cập nhật tất cả sequence diagram trong phụ lục usecase với cặp `activate/deactivate` đầy đủ và `hidefootbox` để đồng nhất format báo cáo — done
- **Thesis docs — phụ lục bảng mô tả thiếu (2026-05-03)**: thêm mục phụ lục mô tả cho các UC chưa nằm trong bảng chính, giữ format 3 cột (`Trường|Phân loại|Nội dung`) và tách `Luồng cơ bản`/`Luồng rẽ nhánh` — done

## Current active epic

> **Epic 11 — Test Suite** (Status: in_progress)
> Epic 13 da hoan thanh. Chuyen sang Epic 11 tiep theo.

## Rule cap nhat

- Khi bat dau 1 epic, doi `Status` thanh `in_progress`
- Khi xong toan bo epic, doi `Status` thanh `done` va move file vao `todos/done/`
- Neu bi phu thuoc, ghi ro `blocked` va ly do trong file epic
- Moi file epic phai co:
  - muc tieu
  - hien trang
  - TODO lon
  - TODO nho
  - state/ghi chu
