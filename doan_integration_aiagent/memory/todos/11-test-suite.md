# Epic 11 - Test Suite & Publish Readiness

## Status

- Epic status: `in_progress`
- Priority: `low` (gate cuoi cung truoc publish)

## Muc tieu

Xay dung bo test day du de dam bao chat luong truoc khi publish san pham:

- Unit tests cho tat ca services va APIs
- Integration tests cho cac luong phuc tap
- LLM evaluation cho cac agent
- E2E tests voi Playwright
- Load test va security test
- CI/CD pipeline

## Hien trang

- Cap nhat thuc thi plan Product Sync List+Detail (2026-04-30):
  - **Da lam**:
    - Backend them mapping readiness gate cho `POST /product-sync/sync` (tra 400 + `missing_requirements` neu chua dat).
    - `POST /product-sync/sync` (manual, non-dry-run) da chuyen sang enqueue Redis queue, tra `queued=true` + `job_id`.
    - Scheduler `_run_sync` da chuyen tu xu ly truc tiep sang enqueue job (`triggered_by=scheduled`), co skip khi `mapping` chua san sang.
    - Lifespan app da start worker `product_sync_worker_loop` va cancel an toan khi shutdown.
    - Mapping validator da ho tro check fallback tu `mappings_detail` (name/price/media).
    - Frontend Product Sync da them form detail API (detail url/path/id path + timeout/rps/concurrency/retry).
    - Frontend da them preflight/checklist readiness: disable nut "Dong bo ngay" khi `mapping_ready=false`.
    - Frontend da cap nhat xu ly response queued va thong diep loi 400 readiness.
    - Da bo sung unit test `backend/tests/test_product_sync_mapping_validation.py` (5 tests pass).
  - **Chua lam / can theo doi tiep**:
    - Chua co bo test integration cho queue resume/crash-restart flow theo full plan.
    - Chua co bo test integration list+detail fallback fail (end-to-end qua queue worker).
    - Chua co dashboard/metric day du cho queue (enqueued/running/retried/failed/dead-letter lag) neu can observability chi tiet.
    - Chua cap nhat CI pipeline de bat buoc chay nhom test moi nay tren moi PR.

- Da co: `backend/tests/test_product_sync_mapping_validation.py` (readiness + mappings_detail, 2026-04-30).
- Chua ro noi dung hien co trong tests/
- Chua co Playwright setup tren frontend
- Chua co LLM evaluation framework
- Chua co CI/CD pipeline (GitHub Actions)

## TODO lon

- [ ] Setup test infrastructure (pytest, fixtures, test DB)
- [ ] Viet unit tests cho tat ca services
- [ ] Viet integration tests cho cac luong chinh
- [ ] Setup LLM evaluation framework
- [ ] Setup Playwright E2E tests
- [ ] Setup load test voi Locust
- [ ] Setup CI/CD GitHub Actions
- [ ] Security audit

## TODO nho

### 1. Test Infrastructure (Backend)

- [ ] Kiem tra va hoan thien `backend/tests/conftest.py`:
  - Fixture: `test_db` — async test session dung PostgreSQL rieng (hoac SQLite in-memory)
  - Fixture: `test_client` — FastAPI TestClient / httpx.AsyncClient
  - Fixture: `test_org` — tao Organization mau
  - Fixture: `test_user_admin`, `test_user_staff`, `test_user_customer`
  - Fixture: `auth_headers_admin`, `auth_headers_staff`
- [ ] `.env.test` — bien moi truong rieng cho test (DB_URL, REDIS_URL test)
- [ ] `pytest.ini` hoac `pyproject.toml` config: asyncio_mode=auto, testpaths=tests/
- [ ] Dependencies: `pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`, `factory-boy`

### 2. Unit Tests — Services (Priority order)

- [ ] `tests/test_services/test_admin_tools.py`:
  - `calculate_profit`: test voi cac period khac nhau, edge cases (0 orders, negative margin)
  - `calculate_staff_payroll`: test voi different hourly rates, overtime
  - `get_sales_summary`: mock DB, verify aggregation logic
- [ ] `tests/test_services/test_staff_tools.py`:
  - `get_my_schedule`: mock DB, verify week filter
  - `get_deadline_status`: test cac case deadline qua/chua/hom nay
  - `suggest_shift_registration`: verify suggestion logic
- [ ] `tests/test_services/test_intent_service.py`:
  - classify_intent: test voi sample messages, verify output format
  - confidence scoring
- [ ] `tests/test_services/test_product_sync.py`:
  - field mapping logic
  - sync flow mock external API
- [ ] `tests/test_services/test_order_sync.py`:
  - order extraction logic
  - status mapping

### 3. Unit Tests — APIs

- [ ] `tests/test_api/test_conversations.py`:
  - POST /conversations — tao moi
  - GET /conversations — pagination
  - POST /conversations/{id}/messages — gui tin, verify AI response (mock LLM)
  - 401/403 cases
- [ ] `tests/test_api/test_admin_chat.py`:
  - POST /admin-chat — ops agent
  - POST /admin-chat — legal agent
  - Tool dispatch verification
  - Feedback endpoint
- [ ] `tests/test_api/test_staff_chat.py`:
  - POST /staff-chat — tool call flow
  - Unauthorized access (customer token → 403)
- [ ] `tests/test_api/test_products.py`:
  - CRUD operations
  - Search endpoint
- [ ] `tests/test_api/test_auth.py`:
  - Login success/fail
  - JWT expiry
  - Refresh token

### 4. Integration Tests

- [ ] `tests/test_integration/test_sync_flow.py`:
  - Mock external product API → trigger sync → verify DB state
  - Test field mapping end-to-end
  - Test error handling khi API external loi
- [ ] `tests/test_integration/test_rag_pipeline.py`:
  - Insert KB doc → verify embedding created
  - Query → verify relevant docs returned
  - Tag filter hoat dong dung
- [~] `tests/test_integration/test_chat_flow.py`:
  - Full conversation flow: customer message → intent → tool/RAG → response
  - Mock LLM (dung httpx mock hoac monkeypatch)
- [ ] `tests/test_integration/test_websocket.py`:
  - Connect WS → receive notification → disconnect

### 5. LLM Evaluation Framework

- [ ] Tao `backend/tests/llm_eval/` folder
- [ ] Tao `eval_cases.json` — test cases cho staff agent:
  ```json
  {"input": "Lich lam cua toi tuan nay?", "expected_tool": "get_my_schedule", "forbidden": ["Toi khong biet"]}
  ```
- [ ] Tao `eval_cases_admin.json` — test cases cho admin agent:
  ```json
  {"input": "Doanh thu thang 2 la bao nhieu?", "expected_tool": "get_sales_summary"}
  ```
- [ ] Tao `backend/tests/llm_eval/evaluator.py`:
  - Chay moi case qua API
  - Dung judge prompt (LLM hoac rule-based) de danh gia
  - Output: pass/fail per case, overall score
- [ ] Target: >80% pass rate cho staff agent, >75% cho admin agent
- [ ] Chay bang `pytest tests/llm_eval/ --llm-eval` (custom marker)
- [ ] Co the dung Ollama local (mistral/llama3.2) lam judge — zero cost

### 6. E2E Tests (Playwright)

- [ ] Setup Playwright trong `client/`:
  - `npm install -D @playwright/test`
  - `playwright.config.ts` — base URL, screenshot on fail
  - `client/tests/e2e/` folder
- [ ] `tests/e2e/admin-chat.spec.ts`:
  - Login as admin → navigate to Admin Assistant → gui quick prompt "Doanh thu tuan nay" → verify response co so lieu → verify tool card hien
- [ ] `tests/e2e/staff-chat.spec.ts`:
  - Login as staff → navigate to Staff Assistant → gui "Lich lam tuan nay" → verify response
  - Verify 403 neu login as customer
- [ ] `tests/e2e/customer-chat.spec.ts`:
  - Mo widget → gui tin ve san pham → verify AI tra loi co thong tin san pham
- [ ] `tests/e2e/sync-flow.spec.ts`:
  - Login admin → Settings > Product Sync → Test Connection → Manual Sync → verify dashboard update
- [ ] `tests/e2e/auth.spec.ts`:
  - Login success → redirect dung → Logout → redirect ve login

### 7. Load Test (Locust)

- [ ] Tao `backend/tests/load/locustfile.py`
- [ ] Scenarios:
  - 50 concurrent customers gui tin nhan → target: P95 < 2s
  - 10 concurrent admin chat requests → target: P95 < 5s (co tool call)
  - 20 concurrent product search → target: P95 < 500ms
- [ ] Chay: `locust -f locustfile.py --headless -u 50 -r 5 --run-time 60s`
- [ ] Document ket qua benchmark trong `docs/load-test-results.md`

### 8. Security Checklist

- [ ] Auth bypass: test moi endpoint khong co token → 401
- [ ] Cross-org: test admin org A khong doc duoc data org B
- [ ] SQL injection: test tren cac param search/filter
- [ ] XSS: test tren cac field text trong frontend
- [ ] JWT expiry: test sau khi token het han → 401
- [ ] Rate limiting: test brute force login (>10 lan → 429)
- [ ] File upload: test upload file khong phai van ban vao KB

### 9. CI/CD GitHub Actions

- [ ] Tao `.github/workflows/test.yml`:
  - Trigger: push to main, PR to main
  - Jobs: lint (ruff, mypy), unit tests, integration tests
  - Service: PostgreSQL + Redis trong Actions
  - Coverage report: upload to Codecov (free)
- [ ] Tao `.github/workflows/e2e.yml`:
  - Trigger: PR to main
  - Build frontend → start backend → chay Playwright
- [ ] Badge coverage trong README
- [ ] Block merge neu unit test fail

### 10. DB Migration Rollback Test

- [ ] Script `backend/tests/test_migrations.py`:
  - Apply all migrations len
  - Downgrade 1 buoc
  - Verify schema dung
  - Upgrade lai
  - Verify data khong mat

## Notes

- Test DB nen la PostgreSQL rieng (khong dung production DB)
- Mock LLM trong unit/integration test de tranh cost va flakiness
- LLM eval chay rieng voi marker `--llm-eval`, khong chay trong CI binh thuong
- Playwright can co backend chay — dung docker-compose cho E2E
- Locust zero cost (open-source, Python)
- Target coverage: 70% cho services/, 60% cho api/
- Security test co the dung OWASP ZAP (free) cho scan tu dong
- Uu tien: Infrastructure > Unit Tests > Integration > E2E > Load > Security > CI/CD
- Ad-hoc fix (2026-04-01): `POST /products/search` xu ly null-safe cho `is_active` de tranh ValidationError `ProductSearchResult.is_active`.
- Ad-hoc UI fix (2026-04-01): luong them/sua product chuyen tu dialog sang form inline o `ProductDetailView`; route query `mode=create|edit`, nut them/sua tu `products/index` dieu huong qua trang chi tiet.
- Ad-hoc UI fix (2026-04-01): `mode=create` khong con roi vao empty-state "Khong tim thay san pham"; form anh doi sang upload tu client qua endpoint Cloudinary `/uploads/image`, co thumbnail preview + remove truoc khi luu.
- Ad-hoc UX fix (2026-04-01): form dynamic fields mac dinh hien field can thiet (required/include_in_ai/da co value) + toggle "Hien them N truong" de giam do dai form.
- Ad-hoc UX fix (2026-04-01): dieu chinh tieu chi compact dynamic fields bo `include_in_ai` khoi default visible set vi thuc te du lieu bat flag qua rong, giup nut "Hien them N truong" hien dung.
- Ad-hoc infra fix (2026-04-02): harden `ollama-init` trong compose (check model ton tai + retry pull 5 lan + cho phep continue startup neu pull loi tam thoi) de tranh `service "ollama-init" ... exit 1` chan toan bo stack.
- Ad-hoc UI fix (2026-04-02): `client/src/views/conversations/index.vue` doi render tin nhan AI/Staff sang `renderMarkdown` (dong nhat voi widget markdown), click anh trong bubble mo `Image Viewer` co zoom/pan; bo sung CSS `.chat-markdown img` trong `client/src/assets/main.css`.
- Ad-hoc product ranking fix (2026-04-02): customer chat `search_products_catalog` ho tro truy van "gia cao nhat/dat nhat" theo top N (sort theo `max(variant.price)` giam dan) va `ChatbotService` parse so luong yeu cau tu cau hoi (vd "10 san pham") thay vi `top_k` co dinh 8.
- Ad-hoc heuristic cleanup (2026-04-02): bo hardcode phrase day du trong detect "gia cao nhat"; doi sang normalize bo dau + token/regex signals (`gia|price` + `cao nhat/dat nhat/highest` hoac `top N`) de ben vung hon voi bien the cau hoi.
- Ad-hoc refactor (2026-04-02): tao `backend/app/services/tool_runtime.py` (LLM tool decision + unified execute), su dung lai cho `api/v1/admin_chat.py`, `api/v1/staff_chat.py`, va customer flow trong `chatbot_service.py`.
- Ad-hoc customer orchestration (2026-04-02): `ChatbotService._run_customer_product_tools` chuyen sang planner+registry cho ca `CUSTOMER_TOOLS` va `ORDER_TOOLS`; bo branch hardcoded goi truc tiep order tools trong `process_message`.
- Ad-hoc intent fallback-only (2026-04-02): `intent_service.quick_intent_check` chi giu intent deterministic (explicit slash escalate, greeting exact, product_count), con lai de prompt-match/LLM.
- Ad-hoc contact policy gate (2026-04-02): `handle_contact_confirmation_message(..., intent_hint=...)` them intent gate de contact-confirm khong kick-in o mot so intent khong phu hop.
- Ad-hoc tests (2026-04-02): cap nhat `backend/tests/test_intent_service.py` theo fallback-only behavior va them unit test `execute_tool_calls`.
- Ad-hoc perf fix (2026-04-02): `chatbot_service` dung chat key (thay vi embedding key) cho LLM intent fallback + query rewrite de tranh timeout/fail voi model embedding (`nomic-embed-text`), dong thoi compact tool-context products truoc khi inject prompt de giam token input.
- Ad-hoc perf tuning (2026-04-02): giam prompt load trong `chatbot_service` (history 10 -> 6, truncate moi history message 500 chars) va them `max_tokens=700` cho chat generation de cat latency trung binh.
- Ad-hoc perf tuning (2026-04-02): toi uu step rewrite/count trong `chatbot_service` bang chay song song (LLM rewrite + DB count) va doi query dem sang `COUNT(*)` thay vi load toan bo Product rows.
- Ad-hoc redis caching (2026-04-02): them cache `product_count` theo `organization_id` trong `chatbot_service` (TTL 60s) va cache ket qua `customer_tools.search_products_catalog` theo hash(query, top_k, org) (TTL 60s), fallback an toan neu Redis loi.
- Ad-hoc perf observability (2026-04-02): them timing instrumentation trong `ChatbotService.process_message` (`intent_ms`, `rewrite_count_ms`, `rag_ms`, `tool_ms`, `prompt_ms`, `llm_ms`, `postprocess_and_persist_ms`, `total_ms`), in log `[Perf]` va luu vao `message.metadata.timing_ms`.
- Ad-hoc bugfix (2026-04-02): `intent_service.INTENT_DETECTION_PROMPT` escape `{{`/`}}` cho JSON mau trong template — truoc day `.format(message=...)` gay `KeyError` (log `LLM intent error ... '\n  "intent"'`), intent LLM khong chay duoc.
- Ad-hoc perf tokens (2026-04-02): giam `max_tokens` cho query rewrite (`query_rewrite_service`) va cho final chat generation (`chatbot_service`) de cat `llm_ms`.
- Ad-hoc perf tool-planner removal (2026-04-02): `_run_customer_product_tools` chuyen sang deterministic dispatch theo `intent` (bo LLM tool planner) de cat `tool_ms`.
- Ad-hoc contact flow (2026-04-02): `contact_confirmation_service` — heuristic dong lien he (ho ten + SDT + >=3 token) de luon chay analyzer; escape `{{`/`}}` trong `CONTACT_CONFIRM_ANALYZER_PROMPT`; coerce `phone_support` khi analyzer tra none nhung tin la dong lien he; enrich draft bang `_extract_draft_fields` khi draft chua du.
- Ad-hoc chat prompt (2026-04-02): khi `search_products_catalog` tra ve 0 SP, inject system note: danh muc khach chi SP **dang ban** (`is_active`); khong khang dinh tuyet doi \"khong co\" trong DB (co the ngung ban hoac query mo ho).
- Ad-hoc bugfix (2026-04-02): `RAGEngine.search_products` nhanh ILIKE/text fallback dung `Product(...)` thieu `is_active`/`synced_at` → `product_lookup` dung `getattr(..., True)` lam search tra `is_active` sai so voi GET `/products/{id}/with-fields` — them copy `is_active` + `synced_at` tu ORM `p`.
- Ad-hoc KB/UI+legal (2026-04-07): `POST /api/v1/documents/embed-missing` + `KnowledgeBaseService.embed_missing_embeddings` chi nhung tai lieu `embedding IS NULL`; KB UI them nut "Nhung tai lieu thieu", map tag tieng Viet, bo emoji tab staff.
- Ad-hoc legal ingestion scope (2026-04-07): `legal_ingestion.py` mo rong nguon whitelist (`thuvienphapluat.vn`, `vbpl.vn`, `gdsr.gov.vn`, `chinhphu.vn`), bo tu khoa theo pham vi quan ly doanh nghiep TMĐT (thue, hoa don dien tu, BHXH/BHYT, quyen loi lao dong), cap dedup + cap so luong moi nguon.
- Ad-hoc XSS hardening (2026-04-07): `staff-assistant` bo render user `v-html` truc tiep; `useMarkdown` them sanitize policy; widget source sanitize markdown HTML va rebuild `client/public/widget.js`.
- Ad-hoc legal review flow (2026-04-07): legal ingestion khong auto active nua; tai lieu moi vao queue `legal_rss_pending` (`is_active=false`) voi `review_status=pending`; them API approve/reject va UI tab Phap ly co bang "cho duyet" + nut Duyet/Tu choi.
- Ad-hoc Facebook outbound policy fix (2026-04-13): `facebook_channel_service` detect Messenger error `code=10` + `error_subcode=2018278` (outside 24h window) va tu dong retry gui text/anh voi `messaging_type=MESSAGE_TAG`, `tag=HUMAN_AGENT` thay vi fail ngay.
- Ad-hoc Zalo webhook debug logging (2026-04-17): `POST /api/v1/webhooks/zalo` log incoming headers/query/raw body, log missing `oa_id`, log OA-not-connected (`404`) va invalid signature (`401`) de debug payload verify tu Zalo OA.
- Ad-hoc Zalo AI fail-safe (2026-04-17): `zalo_inbound_service.finalize_zalo_customer_message` catch rieng `ValueError` (Chat API key loi), khong throw traceback lam dut webhook flow; rollback an toan va gui fallback message ra Zalo user.
- Ad-hoc import hotfix (2026-04-29): `rag_engine.py` chuan hoa indentation block Group 5 (`weight`/`dimensions`) de sua `IndentationError: unindent does not match any outer indentation level` khi Uvicorn reload.
- Ad-hoc KB embedding dimension fix (2026-04-29): `seed_data._auto_generate_embeddings` dung `SentenceTransformer(all-MiniLM-L6-v2)` tra vector 384, da bo sung `_coerce_embedding_vector(...)` truoc khi ghi `kb_documents.embedding` de khop `vector(768)`.
- Ad-hoc chatbot script refactor (2026-04-30): `backend/scripts/test_chatbot.py` doi tu danh sach prompt roi rac sang scenario-based user journeys (order tracking, product discovery/payment, return/refund escalation, off-topic robustness) de mo phong hoi thoai thuc te theo nhieu turn.
- Ad-hoc chatbot expected-output validation (2026-04-30): mo rong scenario test voi expectation per turn (`must_include_any`, `must_not_include_any`, `min_bot_len`, `min_rag_products`, `expected_tools_any`), them test summary pass/fail va `STRICT_MODE` de fail fast khi co case truot.
- Ad-hoc widget-flow stream test hardening (2026-04-30): `backend/scripts/test_chatbot.py` chuyen tu `POST /chat/message` sang `POST /chat/message-stream` (SSE) de giong luong widget that, parser `data:` events (`content`/`error`/`done`) va them anti-echo check de fail neu bot chi lap lai cau hoi nguoi dung.
- Ad-hoc HTML test report export (2026-04-30): `backend/scripts/test_chatbot.py` them report tong hop dang HTML (full bot response tung turn, expected output, pass/fail, ly do fail, stream metrics) de review ket qua test de dang hon.
- Ad-hoc debounce-aware stream test fix (2026-04-30): xu ly nhanh `type=debounced` trong SSE `/chat/message-stream` bang cach poll `GET /chat/history` de lay AI response cuoi (widget nhan qua WS), dong thoi fix path report HTML thanh absolute + auto mkdir de tranh `FileNotFoundError` khi chay tu cwd khac nhau.
- Ad-hoc suggest-mapping key lookup fix (2026-04-30): `product_sync_config.suggest_mapping` doi tu `ApiKeyService.get_primary_key(...)` (thieu `provider`) sang `get_primary_chat_key(...)` de tranh loi runtime `missing 1 required positional argument: 'provider'` khi bam AI suggest mapping.
- Ad-hoc suggest-mapping chat-flow parity (2026-04-30): `product_sync_config.suggest_mapping` doi sang luong key/chat giong chat runtime: lay `get_chat_keys_by_priority(...)`, goi `llm_router.generate(...)` voi `provider` + `base_url` + `model_name`, va fallback qua key tiep theo neu key truoc loi.
- Ad-hoc suggest-mapping JSON robustness + extended context fields (2026-04-30): `product_sync_config.suggest_mapping` them parse JSON chiu loi (strip code-fence + raw_decode object), retry khi `finish_reason=length` de giam fail "Unterminated string", tang `max_tokens` len 2200, va cap nhat prompt yeu cau tra ve `extended_context_fields` (path/reason/suggested_context_key) de giu cac truong mo rong huu ich cho context.
- Ad-hoc suggest-mapping sample payload trim-by-value (2026-04-30): bo cat chuoi JSON tong the (`[:3000]`); thay bang sanitize de giu full key structure cua element dau tien, trim string value dai (`... [truncated]`), gioi han list items va depth truoc khi dua vao prompt.
- Ad-hoc docs (2026-05-03): chot ERD pham vi UI-active (loai cac model bi an khoi sidebar/feature scope) va luu tai `docs/erd-ui-scope.md`.
- Ad-hoc docs (2026-05-03): cap nhat `docs/erd-ui-scope.md` — bo `business_hours`/`auto_replies` khoi ERD UI (khong con view dashboard; `SettingsView.vue` khong gan router), them `system_logs` (tab log tren trang API Keys), giu `channel_connections` (Facebook settings), them bang phu luc loai tru theo `VITE_FEATURE_STAFF_MODULE`.
- Ad-hoc docs (2026-05-03): them `docs/orm-models-attributes.md` — bang day du thuoc tinh (Column) theo tat ca model trong `backend/app/models/`, lien ket tu `erd-ui-scope.md`.
- Ad-hoc docs (2026-05-03): `docs/erd-ui-scope.md` — dien day du Column vao khoi Mermaid erDiagram (map 1-1 model), sua phu luc SystemLog trung lap.
- Ad-hoc docs (2026-05-03): `docs/erd-ui-scope.md` — tach ERD thanh flowchart tong quan + 5 cum (stub FK); giam cam giac tech tach roi.
- Ad-hoc docs (2026-05-03): them `docs/erd-ui-scope.drawio` — ERD layout draw.io chinh sua duoc + huong dan ungroup khi import Mermaid vao diagrams.net.
- Ad-hoc docs (2026-05-03): mo rong `usecase_main.md` phan phu luc bang dac ta chi tiet cho nhom UC-A01..UC-A14, UC-S01..UC-S08, UC-C01..UC-C03 theo cung template use case.
- Ad-hoc docs (2026-05-03): bo sung phan ky thuat phu luc trong `usecase_main.md` gom sequence diagrams va class diagrams cho cac UC dai dien thuoc nhom admin/staff/customer.
- Ad-hoc docs (2026-05-03): tai cau truc phu luc `usecase_main.md` theo nhom Admin/Staff/Customer; chi giu cac use case co du 3 phan (mo ta + sequence + class), loai bo cac UC chua co so do.
- Ad-hoc docs (2026-05-03): chuan hoa tat ca sequence diagram trong phu luc usecase theo mau co `activate/deactivate` day du cho moi mui ten va `hidefootbox`.
- Ad-hoc docs (2026-05-03): them section phu luc bang mo ta bo sung cho cac UC chua nam trong bang chinh (khong kem sequence/class), gom nhom Admin/Staff/Customer.
- Ad-hoc test + doc (2026-05-03): `list_conversations` doi query param thanh `conversation_status` + `alias="status"` + `_parse_conversation_status_query` (hoa thuong) de het HTTP 500 khi filter status; `test_integration_live.py` TC23 assert dung `{organizations,total}`; `test_results_full.md` viet lai kieu phan kiem thuat do an (muc tieu, phuong phap, moi truong, tong hop, khuyen nghi).
