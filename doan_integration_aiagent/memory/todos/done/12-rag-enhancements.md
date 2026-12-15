# Epic 12 - RAG Enhancements: Sources UI & Query Rewriting

## Status

- Epic status: `done`
- Priority: `high` — lam noi bat RAG trong thesis, theo feedback giang vien

## Muc tieu

Tang chat luong va tinh minh bach cua RAG pipeline qua 2 cai tien chinh:

1. **RAG Sources UI** — hien thi tai lieu/san pham da truy xuat ngay trong chat UI, giup nguoi dung (va giang vien) thay duoc RAG dang hoat dong
2. **Conversation-Aware Query Rewriting** — LLM rewrite cau hoi dua tren lich su hoi thoai truoc khi vector search, cai thien do chinh xac retrieval

## Hien trang

### RAG Sources
- `chatbot_service.py` da luu metadata vao message nhung chi luu **so luong** KB docs (`"kb_documents": len(...)`) — khong luu title, similarity, tags
- Product RAG results da luu `id`, `name`, `similarity` nhung frontend **khong hien thi**
- Staff chat va admin chat cung co RAG nhung khong show sources
- Frontend `ConversationsView.vue` khong co panel hien thi nguon tham khao

### Query Rewriting
- Hien tai: raw user message duoc gui thang vao `RAGEngine.retrieve_context()` lam query vector search
- Khong co buoc reformulate dua tren conversation history
- Vi du van de: user hoi "Ao nay gia bao nhieu?" sau khi da hoi ve "ao thun Uniqlo" → vector search voi "Ao nay gia bao nhieu?" → ket qua khong chinh xac vi thieu context

## TODO lon

- [x] Implement query rewriting service (backend)
- [x] Cap nhat chatbot_service.py de dung rewritten query cho RAG
- [x] Cap nhat message metadata de luu day du RAG sources (KB docs + products)
- [x] Xay Sources UI component tren frontend (customer chat)
- [x] Ap dung tuong tu cho staff-chat va admin-chat (optional)

## TODO nho

### 1. Query Rewriting Service (Backend)

- [x] Tao `backend/app/services/query_rewrite_service.py`:
  - Function `rewrite_query(message: str, history: List[dict], llm_router, api_key, ...) -> str`
  - Dung LLM voi prompt ngan gon: "Given conversation history, rewrite the latest user query to be self-contained"
  - Temperature = 0 de dam bao deterministic
  - Tra ve rewritten query, hoac fallback ve query goc neu LLM fail/timeout
- [x] Prompt template cho rewriting:
  - Input: 3-5 messages gan nhat + cau hoi hien tai
  - Output: cau hoi da reformulate, tu chua du ngu canh
  - Vi du: history = ["Cho toi xem ao thun Uniqlo"] + query = "Cai nay gia bao nhieu?" → "Ao thun Uniqlo gia bao nhieu?"
- [x] Skip rewrite khi:
  - History rong (tin nhan dau tien)
  - Query da du ngu canh (LLM tu nhan dinh, hoac dung heuristic: query > 20 tu)
  - Intent la `greeting` hoac `escalate` (khong can RAG)
- [x] Fallback an toan: neu rewrite fail → dung query goc, log warning

### 2. Tich hop Query Rewriting vao Chatbot Pipeline

- [x] `chatbot_service.py` — chen buoc rewrite **sau** Step 2.2 (intent detection) va **truoc** Step 2.5 (RAG search):
  - Chi rewrite khi `should_rewrite()` = True (skip greeting, escalate, contact; skip neu history rong)
  - Dung cung `embedding_key` da co de goi LLM
  - Luu `rewritten_query` vao bien de dung cho RAG search
- [x] Truyen `rag_query` (rewritten hoac original) vao `RAGEngine.retrieve_context()`
- [x] Luu `rewritten_query` vao message metadata (de hien thi tren UI)
- [x] Print log: `🔄 Query Rewriting: "{original}" → "{rewritten}"`

### 3. Cap nhat Message Metadata — RAG Sources day du

- [x] `chatbot_service.py` — thay doi metadata message AI:
  - `rag_products`: giu nguyen (da co `id`, `name`, `similarity` — da round 4 digit)
  - `kb_documents`: doi tu `len(...)` thanh list day du voi id, title, similarity, tags, source_url
  - Them `rewritten_query`: str | None — cau hoi da rewrite (neu co)
  - Them `intent`: str — intent da detect
- [x] `staff_chat.py` va `admin_chat.py` — them `kb_sources` vao response schema (KBDocSource model)

### 4. API Response — Pass sources ve frontend

- [x] `conversations.py` API: `MessageResponse.extra_data` da co type `Optional[dict]` — ok, khong can doi schema
- [x] Frontend GET messages → `extra_data` chua metadata day du (da luu o buoc 3)
- [x] Customer widget API: metadata tu dong duoc tra ve qua extra_data JSON

### 5. Frontend — RAG Sources UI Component

- [x] Tao `client/src/components/RAGSourcesPanel.vue`:
  - Props: `products`, `kbDocuments`, `rewrittenQuery`
  - Collapsible panel (dung shadcn-vue Collapsible da co)
  - Header: "Nguon tham khao (X)" — click de mo/dong voi ChevronDown animation
  - Danh sach KB docs: FileText icon, title, similarity badge (%), tags chips (max 3)
  - Danh sach products: Package icon, ten san pham, similarity badge (%)
  - Neu co `rewrittenQuery`: hien thi "Cau hoi da duoc lam ro: ..." voi RefreshCw icon
  - Style: nho gon, mau nhat (muted), khong chiem nhieu khong gian
- [x] Tich hop `RAGSourcesPanel` vao `ConversationsView.vue`:
  - Hien thi ngay duoi moi AI message bubble co extra_data.kb_documents hoac extra_data.rag_products
  - Mac dinh dong (collapsed), click de xem
  - Canh phai (justify-end) cung hang voi AI message, co padding-right cho avatar
- [x] Responsive: tren mobile panel full-width, tren desktop gioi han width

### 6. Testing & Validation

- [ ] Test query rewriting voi cac case:
  - Tin nhan dau tien (khong rewrite)
  - Cau hoi tiep noi (co rewrite)
  - Greeting (skip rewrite)
  - Rewrite fail / timeout (fallback ve query goc)
- [ ] Test sources UI: verify hien thi dung khi co/khong co KB docs, co/khong co products
- [ ] Test metadata: verify message metadata luu day du sau khi thay doi

> Testing can tiep tuc o Epic 11

## Notes

- Implemented 2026-03-18
- KHONG can them migration — chi thay doi metadata (JSON) trong message, khong doi schema
- Query rewriting them ~1-2s latency (1 LLM call them) — chap nhan duoc vi tang chat luong dang ke
- Dung cung API key da co cho embedding/chat — khong can key rieng
- Sources UI nen mac dinh collapsed de khong lam roi UX
- Gia tri hoc thuat:
  - Query Rewriting = **Query Reformulation** — co trong literature RAG 2023-2024
  - Sources UI = **RAG Transparency / Explainability** — tang trust va interpretability
- Cac file chinh can sua:
  - `backend/app/services/query_rewrite_service.py` (moi)
  - `backend/app/services/chatbot_service.py` (sua)
  - `client/src/components/RAGSourcesPanel.vue` (moi)
  - `client/src/views/ConversationsView.vue` (sua)
