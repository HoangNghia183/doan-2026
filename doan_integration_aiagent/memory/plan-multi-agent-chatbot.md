# Kế hoạch: Multi-Agent Chatbot (Internal + Order + Mở rộng)

## Tổng quan

Hiện tại chat chỉ phục vụ **khách hàng** (customer support) với một luồng RAG + prompt duy nhất. Bạn muốn:

1. **Admin/Staff** có thể chat nội bộ – hỏi đáp liên quan công việc (lịch ca, quy trình, tài liệu nội bộ).
2. **Nhiều agent** – mỗi agent một nhiệm vụ, **KB riêng**, **system prompt riêng**.
3. **Chatbot chốt đơn & tra đơn** – kiểm tra trạng thái đơn, xác nhận/chốt đơn (cho khách hoặc cho nội bộ).
4. **Mở rộng sau** – thêm agent mới (ví dụ: báo cáo, tồn kho, …) mà không đụng chung logic.

Tài liệu này mô tả kiến trúc và các bước implement cụ thể (backend + frontend), không chỉnh sửa plan file gốc.

---

## 1. Kiến trúc Multi-Agent đề xuất

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                     Chat API Layer                        │
                    │  /chat/start, /chat/message (guest)  → agent: customer_support
                    │  /chat/internal/start, /chat/internal/message (auth) → agent: internal
                    │  (order: tools gắn vào customer_support + internal)       │
                    └───────────────────────────┬───────────────────────────────┘
                                               │
                    ┌──────────────────────────▼──────────────────────────────┐
                    │              ChatbotService.process_message(             │
                    │    ..., agent_type="customer_support" | "internal"      │
                    │  )                                                       │
                    │  - Chọn prompt system/assistant theo agent_type          │
                    │  - Chọn RAG: products + KB (customer) hoặc KB nội bộ    │
                    │  - Chọn tools: [] hoặc [get_order_status, confirm_order] │
                    └───────────────────────────┬──────────────────────────────┘
                                               │
        ┌──────────────────────────────────────┼──────────────────────────────────────┐
        │                                      │                                       │
        ▼                                      ▼                                       ▼
┌───────────────────┐              ┌─────────────────────┐              ┌─────────────────────┐
│ Agent:            │              │ Agent:              │              │ Tools (dùng chung)   │
│ customer_support  │              │ internal             │              │ - get_order_status   │
│ - Prompt: system  │              │ - Prompt: system     │              │ - confirm_order      │
│   + assistant     │              │   (category=internal)│             │   (gọi CustomerSvc)  │
│ - RAG: products   │              │ - RAG: KB tags       │              │                     │
│   + KB (all)      │              │   ["internal"]       │              │                     │
│ - Tools: order    │              │ - Tools: order       │              │                     │
└───────────────────┘              └─────────────────────┘              └─────────────────────┘
```

- **customer_support**: giữ nguyên luồng hiện tại, thêm **tools** (tra đơn, chốt đơn).
- **internal**: admin/staff chat, **prompt riêng** (system + assistant theo category/internal), **KB riêng** (filter theo tags, ví dụ `internal`), có thể gọi **tools** order nếu cần.
- **Order** không tách thành agent riêng mà là **bộ tools** do LLM gọi khi cần (customer hoặc internal đều dùng được).

---

## 2. Thay đổi Backend

### 2.1. Khái niệm Agent (cấu hình trong code hoặc DB)

**Phương án nhẹ (chỉ code):**

- Định nghĩa enum/constant: `AgentType = "customer_support" | "internal"`.
- Mỗi agent map tới:
  - **System prompt**: lấy theo `type="system"` và (nếu có) `category` hoặc field mới `agent_type` (xem 2.2).
  - **KB**: 
    - `customer_support`: RAG như hiện tại (products + toàn bộ KB).
    - `internal`: chỉ KB có `tags` chứa `"internal"` (hoặc `extra_data.agent_type == "internal"`).
  - **Tools**: danh sách function names, ví dụ `["get_order_status", "confirm_order"]` cho cả hai agent (internal có thể bật thêm sau).

**Phương án mở rộng (DB):**

- Bảng `chat_agents`: `id`, `organization_id`, `type` (customer_support | internal | order | custom), `name`, `system_prompt_template_id` (FK), `kb_tags` (JSON array), `tools` (JSON array), `is_active`.
- ChatbotService đọc cấu hình theo `agent_type` từ bảng này. Có thể làm phase 2.

**Đề xuất:** Phase 1 dùng **cấu hình trong code** (dict/by agent_type); phase 2 thêm bảng `chat_agents` nếu cần UI chỉnh agent.

### 2.2. Prompt & KB theo agent

**Prompt:**

- Hiện tại: `PromptTemplate` có `type` (system, user, assistant) và `category` (greeting, product_query, …).
- **Cách 1:** Thêm cột `agent_type` (nullable, default `customer_support`). Với `agent_type = internal` lấy system/assistant cho internal.
- **Cách 2:** Dùng sẵn `category`: đặt category = `"internal"` cho prompt nội bộ; `get_default_template(..., category="internal")` khi agent_type = internal. Không cần migration.
- **Đề xuất:** Dùng **category** cho phase 1: prompt "Hệ thống nội bộ" với `type=system`, `category=internal`, `is_default=True` (hoặc chọn default theo category khi agent=internal).

**KB:**

- `KBDocument` đã có `tags` (array) và `extra_data` (JSON).
- Trong RAGEngine (hoặc nơi gọi retrieve): thêm tham số `tags_filter: Optional[List[str]] = None`. Khi `agent_type=internal` truyền `tags_filter=["internal"]` để chỉ lấy document có tag `"internal"`. Customer_support không truyền filter (giữ hành vi cũ).

### 2.3. ChatbotService refactor

- **Signature:** `process_message(..., agent_type: str = "customer_support")`.
- **Logic:**
  - Nếu `agent_type == "internal"`:
    - Lấy system prompt: `get_default_template(..., type="system", category="internal")` hoặc fallback template nội bộ cố định.
    - RAG: chỉ KB, `tags_filter=["internal"]`, không products (hoặc tùy config).
    - Intent: có thể tắt hoặc đơn giản hóa (bỏ product_count, escalate có thể giữ).
  - Nếu `agent_type == "customer_support"`:
    - Giữ nguyên như hiện tại (system/assistant, RAG products+KB, intent).
  - **Tools:** Khi bật tools (cả customer_support và internal), sau bước build prompt thêm **function definitions** cho LLM (OpenAI/Google format): `get_order_status(order_identifier: str)`, `confirm_order(order_identifier: str)`. LLM trả về tool_calls; backend gọi hàm tương ứng (lấy conversation → customer → order), trả kết quả lại LLM rồi generate reply cuối.
- **Order tools implementation:** Gọi service layer (xem 2.4), không đặt logic nghiệp vụ trong ChatbotService.

### 2.4. Order tools (chốt đơn, tra trạng thái)

- **CustomerService** (hoặc OrderService mới) cần:
  - `get_order_status(organization_id, customer_id, order_identifier) -> { order_id, external_order_id, status, ... }`  
    - `order_identifier`: mã đơn (external_order_id) hoặc id. Tìm trong orders của customer.
  - `update_order_status(organization_id, order_id, new_status)` (ví dụ `"confirmed"`, `"closed"`) – dùng cho chốt đơn.
- **ChatbotService** (hoặc module tools):
  - Khi LLM gọi tool `get_order_status`: lấy `conversation_id` từ context → lấy `customer_id` từ conversation → gọi `get_order_status(org_id, customer_id, order_identifier)` → format text trả cho LLM.
  - Khi LLM gọi tool `confirm_order`: gọi `update_order_status(..., "confirmed")` rồi trả message kiểu "Đã xác nhận đơn #X".
- **Quyền:** Trong internal chat (staff), có thể cho phép tra/chốt đơn bất kỳ (truyền thêm customer_id hoặc order_id từ context). Trong customer chat chỉ cho phép đơn của chính khách (customer_id từ conversation).

### 2.5. Internal Chat API

- **Conversation:** Tái sử dụng bảng `conversations` với `channel="internal"`. Cần phân biệt:
  - `guest_id`: có thể lưu `str(user_id)` cho internal (để một user có một “session” nội bộ) hoặc thêm cột `internal_user_id` (FK users). Cách đơn giản: `guest_id = f"internal_{user_id}"`, không cần migration.
- **Endpoints:**
  - `POST /api/v1/chat/internal/start` (auth): tạo hoặc lấy conversation internal cho `current_user`; trả `conversation_id`.
  - `POST /api/v1/chat/internal/message` (auth): body `{ content, conversation_id? }`. Nếu chưa có conversation_id thì tạo mới (internal). Gọi `ChatbotService.process_message(..., agent_type="internal")`, lưu message, trả response.
  - `GET /api/v1/chat/internal/history?conversation_id=...` (auth): trả lịch sử tin nhắn internal.
- **Phân quyền:** Chỉ user đã đăng nhập (admin hoặc staff); `organization_id` từ `current_user.organization_id`.

### 2.6. Customer chat bật Order tools

- Trong `chat.py` endpoint `POST /chat/message`: giữ nguyên, chỉ cần đảm bảo `ChatbotService.process_message(..., agent_type="customer_support")` và bật tools (get_order_status, confirm_order) trong config agent customer_support.
- Conversation đã có `customer_id` (hoặc link qua guest_id → customer): dùng để giới hạn order theo đúng khách.

---

## 3. Frontend

### 3.1. Internal chat (Admin/Staff)

- **Vị trí:** Trang mới "Hỏi nội bộ" / "Assistant nội bộ" trong dashboard (menu sidebar), hoặc panel/modal bên cạnh.
- **Luồng:** Load hoặc tạo internal conversation → gửi message qua `POST /chat/internal/message` → hiển thị lịch sử và reply (streaming nếu backend hỗ trợ).
- **UI:** Tương tự chat khách nhưng không có escalation, không hiển thị sản phẩm RAG; có thể hiển thị “Đang trả lời…” và kết quả tools (ví dụ “Đã tra đơn #123: Đang giao”).

### 3.2. Customer chat (Widget / Dashboard)

- Không bắt buộc đổi UI; chỉ cần backend hỗ trợ tools. Có thể thêm gợi ý nhanh: “Tra đơn”, “Xác nhận đơn” để user gửi câu hỏi tương ứng.

---

## 4. Thứ tự implement gợi ý

1. **Order service layer:** Thêm `get_order_status`, `update_order_status` (CustomerService hoặc OrderService), có kiểm tra org + customer.
2. **ChatbotService – agent_type:** Refactor `process_message(..., agent_type)`, nhánh `internal`: prompt theo category internal, RAG KB với `tags_filter=["internal"]`.
3. **ChatbotService – tools:** Thêm function-calling (get_order_status, confirm_order), tích hợp với LLM router (OpenAI/Google tool format), gọi Order service.
4. **Internal chat API:** `POST /chat/internal/start`, `POST /chat/internal/message`, `GET /chat/internal/history`; dùng `channel=internal`, `guest_id=internal_{user_id}`.
5. **Prompt & KB:** Tạo prompt system (và optional assistant) category=internal; thêm tag "internal" cho KB nội bộ.
6. **Frontend internal chat:** Trang/component chat nội bộ gọi API internal.
7. **Mở rộng:** Sau này thêm agent (ví dụ order-only, báo cáo) bằng cách thêm agent_type và cấu hình tương ứng (prompt, KB, tools).

---

## 5. Rủi ro & lưu ý

- **LLM tool-calling:** Cần kiểm tra provider (OpenAI, Gemini, DeepSeek) hỗ trợ tools; fallback nếu không có (ẩn tools hoặc trả lời bằng text hướng dẫn).
- **Phân quyền order:** Customer chỉ được tra/chốt đơn của chính mình; staff/internal có thể mở rộng tra theo customer_id (từ context hoặc tham số).
- **Internal KB:** Cần quy ước tag (ví dụ `internal`) và hướng dẫn admin gắn tag khi upload tài liệu nội bộ.

Khi bạn muốn bắt tay implement, có thể làm lần lượt theo các mục 4; nếu cần, tôi có thể viết chi tiết từng bước (code) cho từng mục.
