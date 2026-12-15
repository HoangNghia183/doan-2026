# Phân tích Use Case — Hệ thống Chatbot Tích Hợp Thương Mại Điện Tử

> Tài liệu này mô tả đầy đủ sơ đồ use case và bảng nội dung mô tả use case cho toàn bộ hệ thống.

---

## 1. Tác nhân (Actors)

| Ký hiệu | Tên tác nhân | Mô tả |
|---|---|---|
| **KH** | Khách hàng | Người dùng cuối tương tác qua Widget nhúng hoặc Facebook Messenger |
| **AD** | Admin (Quản trị viên) | Quản trị toàn bộ hệ thống, tổ chức, chatbot, cấu hình |
| **NV** | Nhân viên | Staff hỗ trợ khách, tiếp nhận và xử lý hội thoại được giao |

---

## 2. Sơ đồ Use Case Tổng Quát

```mermaid
flowchart LR
    %% ── Actors ──────────────────────────────
    KH[Khách hàng]
    USER[Người dùng hệ thống]
    AD[Admin]
    NV[Nhân viên]

    USER -->|kế thừa| NV
    USER -->|kế thừa| AD

    %% ── Use cases: Khách hàng ────────────────
    UC06(Chat với chatbot AI)
    UC07(Nhắn tin qua Messenger)
    UC08(Yêu cầu hỗ trợ nhân viên)
    UC09(Đánh giá hội thoại CSAT)

    %% ── Use cases: Chung Admin & Nhân viên ──
    UC01(Đăng nhập hệ thống)
    UC03(Đặt lại mật khẩu)
    UC04(Cập nhật hồ sơ cá nhân)
    UC10(Xem và theo dõi hội thoại)
    UC11(Xử lý hội thoại)
    UC13(Quản lý liên hệ)
    UC14(Xác nhận thông tin liên hệ)
    UC26(Quản lý câu trả lời mẫu)
    UC33(Xem tài liệu hướng dẫn)

    %% ── Use cases: Nhân viên riêng ───────────
    UC12(Trả lời khách hàng)

    %% ── Use cases: Admin riêng ───────────────
    UC02(Đăng ký tài khoản)
    UC05(Chọn tổ chức)
    UC15(Xem danh sách sản phẩm)
    UC16(Đồng bộ sản phẩm)
    UC17(Định nghĩa thuộc tính SP)
    UC18(Quản lý tài liệu KB)
    UC19(Tải tài liệu lên KB)
    UC20(Thu thập nội dung website)
    UC21(Xem báo cáo và phân tích)
    UC22(Hỏi trợ lý AI quản trị)
    UC23(Duyệt gợi ý FAQ)
    UC24(Thiết lập tổ chức và widget)
    UC25(Quản lý mẫu prompt)
    UC27(Cấu hình API Key AI)
    UC28(Kết nối Facebook Fanpage)
    UC29(Cấu hình đồng bộ đơn hàng)
    UC30(Quản lý tài khoản NV)
    UC31(Tùy chỉnh giao diện widget)
    UC32(Cấu hình toàn hệ thống)
    UC34(Hướng dẫn cài đặt ban đầu)

    %% ── Liên kết Khách hàng ─────────────────
    KH --> UC06
    KH --> UC07
    KH --> UC08
    KH --> UC09

    %% ── Liên kết Nhân viên (riêng) ──────────
    NV --> UC12

    %% ── Liên kết chung (kế thừa qua USER) ───
    USER --> UC01
    USER --> UC03
    USER --> UC04
    USER --> UC10
    USER --> UC11
    USER --> UC13
    USER --> UC14
    USER --> UC26
    USER --> UC33

    %% ── Liên kết Admin riêng ─────────────────
    AD --> UC02
    AD --> UC05
    AD --> UC15
    AD --> UC16
    AD --> UC17
    AD --> UC18
    AD --> UC19
    AD --> UC20
    AD --> UC21
    AD --> UC22
    AD --> UC23
    AD --> UC24
    AD --> UC25
    AD --> UC27
    AD --> UC28
    AD --> UC29
    AD --> UC30
    AD --> UC31
    AD --> UC32
    AD --> UC34
```

---

## 3. Sơ đồ Use Case Theo Nhóm Chức Năng

### 3.1 Nhóm Xác thực & Tài khoản

```plantuml
@startuml UC_XacThuc
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xác thực & Quản lý Tài khoản" {
  (Đăng nhập hệ thống)     as UC01
  (Đăng ký tài khoản)      as UC02
  (Đặt lại mật khẩu)       as UC03
  (Cập nhật hồ sơ cá nhân) as UC04
  (Chọn tổ chức)           as UC05

  UC04 .> UC01 : <<include>>
  UC05 .> UC01 : <<include>>
}

User --> UC01
User --> UC03
User --> UC04
AD   --> UC02
AD   --> UC05
@enduml
```

### 3.2 Nhóm Tương tác Chatbot

```plantuml
@startuml UC_ChatBot
left to right direction
skinparam packageStyle rectangle

:Khách hàng: as KH
:Facebook: as FB

rectangle "Tương tác Chatbot" {
  (Chat qua Widget)            as UC06
  (Nhắn tin qua Messenger)     as UC07
  (Yêu cầu hỗ trợ nhân viên)  as UC08
  (Đánh giá hội thoại CSAT)   as UC09

  (UC08) .> (UC06) : extends
  (UC09) .> (UC06) : extends
}

KH --> UC06
KH --> UC07
KH --> UC08
KH --> UC09
FB  --> UC07
@enduml
```

### 3.3 Nhóm Quản lý Hội thoại

```plantuml
@startuml UC_HoiThoai
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Quản lý Hội thoại" {
  (Xem và theo dõi hội thoại)  as UC10
  (Phân công hội thoại)        as UC11A
  (Đóng và mở lại hội thoại)  as UC11B
  (Trả lời khách Staff Chat)   as UC12

  (UC11A) .> (UC10) : extends
  (UC11B) .> (UC10) : extends
  (UC12)  .> (UC10) : <<include>>
}

User --> UC10
User --> UC11A
User --> UC11B
NV   --> UC12
@enduml
```

### 3.4 Nhóm Cơ sở Tri thức

```plantuml
@startuml UC_KnowledgeBase
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Cơ sở Tri thức (Knowledge Base)" {
  (Quản lý tài liệu KB)   as UC18
  (Tải file PDF/Text lên) as UC19
  (Thu thập từ website)   as UC20
  (Duyệt gợi ý FAQ)       as UC23

  (UC19) .> (UC18) : extends
  (UC20) .> (UC18) : extends
  (UC23) .> (UC18) : extends
}

AD --> UC18
AD --> UC19
AD --> UC20
AD --> UC23
@enduml
```

### 3.5 Nhóm Cài đặt & Cấu hình

```plantuml
@startuml UC_CaiDat
left to right direction
skinparam packageStyle rectangle

:Admin: as AD
:Nhân viên: as NV

rectangle "Cài đặt & Cấu hình Hệ thống" {
  (Thiết lập tổ chức và widget) as UC24
  (Quản lý mẫu prompt)          as UC25
  (Quản lý câu trả lời mẫu)    as UC26
  (Cấu hình API Key AI)         as UC27
  (Kết nối Facebook Fanpage)    as UC28
  (Đồng bộ đơn hàng)           as UC29
  (Quản lý tài khoản NV)       as UC30
  (Tùy chỉnh giao diện widget)  as UC31
  (Cấu hình toàn hệ thống)     as UC32

  (UC31) .> (UC24) : extends
  (UC29) .> (UC28) : extends
}

AD --> UC24
AD --> UC25
AD --> UC26
AD --> UC27
AD --> UC28
AD --> UC29
AD --> UC30
AD --> UC31
AD --> UC32
NV --> UC26
@enduml
```

---

## 4. Sơ đồ Tuần tự (Sequence Diagram)

> Mỗi sơ đồ tuần tự gồm 4 tầng: **Actor** (người dùng), **UI** (giao diện Vue), **Controller** (API Backend), **Entity** (CSDL / Model).

---

### SD-01 — Đăng nhập hệ thống

```plantuml
@startuml SD_DangNhap
skinparam sequenceArrowThickness 2

actor       "Admin / Nhân viên" as User
boundary    "LoginPage (Vue)"   as UI
control     "AuthController"    as Ctrl
entity      "User (DB)"         as DB

User  -> UI   : Nhập email + mật khẩu, nhấn Đăng nhập
activate UI

UI    -> Ctrl : POST /auth/login { email, password }
activate Ctrl

Ctrl  -> DB   : SELECT user WHERE email = ?
activate DB
DB   --> Ctrl : Trả về user record
deactivate DB

Ctrl  -> Ctrl : Kiểm tra bcrypt hash mật khẩu

alt Thông tin hợp lệ
  Ctrl --> UI : 200 OK { access_token, refresh_token }
  UI    -> UI : Lưu token vào localStorage
  UI   --> User : Chuyển hướng đến Dashboard
else Sai thông tin
  Ctrl --> UI : 401 Unauthorized
  UI   --> User : Hiển thị lỗi "Sai email hoặc mật khẩu"
end

deactivate Ctrl
deactivate UI
@enduml
```

---

### SD-06 — Chat với chatbot AI (qua Widget)

```plantuml
@startuml SD_ChatBot
skinparam sequenceArrowThickness 2

actor       "Khách hàng"           as User
boundary    "Widget (JS)"          as UI
control     "ChatController"       as Ctrl
entity      "Conversation / DB"    as DB

User  -> UI   : Nhấn icon chat, mở cửa sổ widget
activate UI

UI    -> Ctrl : POST /chat/start { org_id, session_id }
activate Ctrl
Ctrl  -> DB   : Tạo Conversation mới
activate DB
DB   --> Ctrl : conversation_id
deactivate DB
Ctrl --> UI   : 200 OK { conversation_id, greeting }
deactivate Ctrl

UI   --> User : Hiển thị tin nhắn chào mừng

User  -> UI   : Nhập câu hỏi, nhấn Gửi
UI    -> Ctrl : POST /chat/message-stream { conversation_id, message }
activate Ctrl

Ctrl  -> DB   : Lưu tin nhắn của khách
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl  -> Ctrl : RAG Engine truy vấn Knowledge Base\n+ gọi LLM sinh câu trả lời

loop Streaming response
  Ctrl --> UI : chunk text (SSE / streaming)
  UI   --> User : Hiển thị từng phần câu trả lời
end

Ctrl  -> DB   : Lưu tin nhắn của bot
activate DB
DB   --> Ctrl : OK
deactivate DB

deactivate Ctrl
deactivate UI
@enduml
```

---

### SD-07 — Nhắn tin qua Facebook Messenger

```plantuml
@startuml SD_Facebook
skinparam sequenceArrowThickness 2

actor       "Khách hàng"              as User
boundary    "Facebook Messenger"      as FB
control     "WebhookController"       as Ctrl
entity      "Conversation / DB"       as DB

User  -> FB   : Gửi tin nhắn đến Fanpage
FB    -> Ctrl : POST /webhooks/facebook { entry[] }
activate Ctrl

Ctrl  -> Ctrl : Xác minh X-Hub-Signature

Ctrl  -> DB   : Tìm / tạo Conversation theo page_id + sender_id
activate DB
DB   --> Ctrl : conversation
deactivate DB

Ctrl  -> DB   : Lưu tin nhắn khách
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl  -> Ctrl : RAG Engine xử lý, sinh câu trả lời

Ctrl  -> FB   : POST graph.facebook.com/messages { reply_text }
activate FB
FB   --> Ctrl : 200 OK
deactivate FB

Ctrl  -> DB   : Lưu tin nhắn bot
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl --> FB   : HTTP 200 (webhook ack)
deactivate Ctrl

FB   --> User : Hiển thị câu trả lời trong Messenger
@enduml
```

---

### SD-08 — Yêu cầu hỗ trợ từ nhân viên (Handoff)

```plantuml
@startuml SD_Handoff
skinparam sequenceArrowThickness 2

actor       "Khách hàng"         as User
boundary    "Widget (JS)"        as UI
control     "ChatController"     as Ctrl
entity      "Conversation / DB"  as DB

User  -> UI   : Nhấn "Gặp nhân viên"
activate UI

UI    -> Ctrl : POST /chat/escalate { conversation_id }
activate Ctrl

Ctrl  -> DB   : UPDATE conversation SET status = 'pending'
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl  -> DB   : Tạo notification cho Admin / Nhân viên
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl --> UI   : 200 OK { status: pending }
UI   --> User : "Đang kết nối với nhân viên, vui lòng chờ..."
deactivate Ctrl

note over DB : Nhân viên nhận hội thoại qua UC-11

Ctrl  -> DB   : UPDATE conversation SET status = 'assigned', assignee_id = ?
activate Ctrl
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl --> UI   : Push notification: nhân viên đã tiếp nhận
deactivate Ctrl
UI   --> User : "Nhân viên [Tên] đã tham gia hội thoại"
deactivate UI
@enduml
```

---

### SD-11 — Xử lý hội thoại (Phân công)

```plantuml
@startuml SD_PhanCong
skinparam sequenceArrowThickness 2

actor       "Admin"                   as AD
boundary    "ConversationPage (Vue)"  as UI
control     "ConversationController"  as Ctrl
entity      "Conversation / DB"       as DB

AD    -> UI   : Chọn hội thoại, nhấn "Phân công"
activate UI

UI    -> Ctrl : GET /staff/ (lấy danh sách nhân viên)
activate Ctrl
Ctrl  -> DB   : SELECT staff WHERE org_id = ?
activate DB
DB   --> Ctrl : staff[]
deactivate DB
Ctrl --> UI   : 200 OK { staff[] }
deactivate Ctrl

UI   --> AD   : Hiển thị dropdown chọn nhân viên

AD    -> UI   : Chọn nhân viên, xác nhận
UI    -> Ctrl : POST /conversations/{id}/assign { assignee_id }
activate Ctrl

Ctrl  -> DB   : UPDATE conversation SET assignee_id = ?, status = 'assigned'
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl  -> DB   : INSERT notification { user_id: assignee_id, type: 'new_assignment' }
activate DB
DB   --> Ctrl : OK
deactivate DB

Ctrl --> UI   : 200 OK { conversation }
deactivate Ctrl

UI   --> AD   : Cập nhật trạng thái hội thoại trên giao diện
deactivate UI
@enduml
```

---

### SD-16 — Đồng bộ sản phẩm từ hệ thống e-commerce

```plantuml
@startuml SD_SyncProduct
skinparam sequenceArrowThickness 2

actor       "Admin"               as AD
boundary    "OrderSyncPage (Vue)" as UI
control     "ProductController"   as Ctrl
entity      "Product / DB"        as DB

AD    -> UI   : Nhấn "Đồng bộ sản phẩm ngay"
activate UI

UI    -> Ctrl : POST /products/sync
activate Ctrl

Ctrl --> UI   : 202 Accepted { job_id }
UI   --> AD   : "Đang đồng bộ... (chạy nền)"
deactivate UI

Ctrl  -> Ctrl : Gọi API e-commerce ngoài\n(Shopify / WooCommerce)

loop Từng trang sản phẩm
  Ctrl  -> DB   : UPSERT product (thêm mới / cập nhật)
  activate DB
  DB   --> Ctrl : OK
  deactivate DB
end

Ctrl  -> Ctrl : Index sản phẩm mới vào Vector DB

Ctrl  -> DB   : UPDATE sync_log { status: done, synced_at: now() }
activate DB
DB   --> Ctrl : OK
deactivate DB

deactivate Ctrl

AD    -> UI   : Refresh trang xem kết quả
activate UI
UI    -> Ctrl : GET /products/sync/status
activate Ctrl
Ctrl --> UI   : { total: N, added: X, updated: Y }
deactivate Ctrl
UI   --> AD   : Hiển thị kết quả đồng bộ
deactivate UI
@enduml
```

---

### SD-19 — Tải tài liệu lên cơ sở tri thức

```plantuml
@startuml SD_UploadDoc
skinparam sequenceArrowThickness 2

actor       "Admin"                    as AD
boundary    "KnowledgeBasePage (Vue)"  as UI
control     "DocumentController"       as Ctrl
entity      "Document / DB"            as DB

AD    -> UI   : Chọn file PDF/DOCX/TXT, nhập metadata
activate UI

UI    -> Ctrl : POST /documents/upload { file, title, tags }
activate Ctrl

Ctrl  -> DB   : INSERT document { title, tags, status: processing }
activate DB
DB   --> Ctrl : document_id
deactivate DB

Ctrl --> UI   : 202 Accepted { document_id }
UI   --> AD   : Hiển thị tiến trình xử lý (progress bar)

Ctrl  -> Ctrl : document_parser: trích xuất văn bản
Ctrl  -> Ctrl : chunking_service: chia thành đoạn nhỏ

loop Từng chunk
  Ctrl  -> Ctrl : Tạo embedding vector (gọi AI API)
  Ctrl  -> DB   : INSERT chunk { document_id, content, vector }
  activate DB
  DB   --> Ctrl : OK
  deactivate DB
end

Ctrl  -> DB   : UPDATE document SET status = 'ready'
activate DB
DB   --> Ctrl : OK
deactivate DB

deactivate Ctrl

UI    -> Ctrl : GET /documents (polling / websocket)
activate Ctrl
Ctrl --> UI   : { status: ready }
deactivate Ctrl
UI   --> AD   : "Tài liệu đã xử lý thành công"
deactivate UI
@enduml
```

---

### SD-22 — Hỏi trợ lý AI quản trị

```plantuml
@startuml SD_AdminChat
skinparam sequenceArrowThickness 2

actor       "Admin"                    as AD
boundary    "AdminAssistantPage (Vue)" as UI
control     "AdminChatController"      as Ctrl
entity      "Analytics / DB"           as DB

AD    -> UI   : Nhập câu hỏi, nhấn Gửi
activate UI

UI    -> Ctrl : POST /admin-chat/stream { message, org_id }
activate Ctrl

Ctrl  -> DB   : Truy vấn dữ liệu phân tích liên quan
activate DB
DB   --> Ctrl : { conversations, csat, staff_perf... }
deactivate DB

Ctrl  -> Ctrl : Tổng hợp context + gọi LLM

loop Streaming response
  Ctrl --> UI : chunk text (SSE)
  UI   --> AD : Hiển thị từng phần câu trả lời
end

deactivate Ctrl
deactivate UI

opt Admin yêu cầu xuất báo cáo
  AD    -> UI   : Nhấn "Xuất báo cáo"
  UI    -> Ctrl : GET /admin-chat/reports/export
  activate Ctrl
  Ctrl  -> DB   : Tổng hợp dữ liệu báo cáo
  activate DB
  DB   --> Ctrl : report data
  deactivate DB
  Ctrl --> UI   : File Excel / PDF (download)
  deactivate Ctrl
  UI   --> AD   : Tải file về máy
end
@enduml
```

---

### SD-28 — Kết nối Facebook Fanpage

```plantuml
@startuml SD_FacebookSetup
skinparam sequenceArrowThickness 2

actor       "Admin"                as AD
boundary    "ChannelSettingsPage"  as UI
control     "WebhookController"    as Ctrl
entity      "ChannelConnection/DB" as DB

AD    -> UI   : Nhập Page Access Token + Page ID
activate UI

UI    -> Ctrl : PUT /channel-connections/facebook { token, page_id }
activate Ctrl

Ctrl  -> Ctrl : Gọi Graph API kiểm tra token hợp lệ

alt Token hợp lệ
  Ctrl  -> DB   : UPSERT channel_connection { channel: facebook, token, page_id }
  activate DB
  DB   --> Ctrl : OK
  deactivate DB
  Ctrl --> UI   : 200 OK { status: active }
  UI   --> AD   : "Kết nối thành công! Webhook đang hoạt động."
else Token không hợp lệ
  Ctrl --> UI   : 400 Bad Request { error: invalid_token }
  UI   --> AD   : Hiển thị lỗi và hướng dẫn tạo token mới
end

deactivate Ctrl

note over Ctrl, DB
  Facebook sẽ gửi GET /webhooks/facebook
  để xác minh Verify Token riêng biệt
end note

deactivate UI
@enduml
```

---

## 5. Bảng Mô Tả Chi Tiết Use Case

---

### UC-01 — Đăng nhập hệ thống

**Hình X.X** Biểu đồ phân rã chức năng "Đăng nhập hệ thống"

**Bảng X.X** Mô tả use case "Đăng nhập hệ thống"

| Mã Use case | UC-01 | Tên Use case | Đăng nhập hệ thống |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Admin hoặc Nhân viên nhập thông tin xác thực (email và mật khẩu) để truy cập vào hệ thống quản trị chatbot. Hệ thống kiểm tra thông tin và cấp JWT token nếu hợp lệ. | | |
| **Sự kiện kích hoạt** | Người dùng truy cập trang đăng nhập hoặc hết phiên làm việc (session expired). | | |
| **Tiền điều kiện** | — Người dùng đã có tài khoản trong hệ thống.<br>— Người dùng có kết nối Internet. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang đăng nhập của hệ thống. |
| | 2 | Hệ thống | Hiển thị form đăng nhập với các trường email, mật khẩu. |
| | 3 | Admin / Nhân viên | Nhập email và mật khẩu, nhấn nút "Đăng nhập". |
| | 4 | Hệ thống | Gửi yêu cầu `POST /auth/login` đến backend, kiểm tra thông tin xác thực. |
| | 5 | Hệ thống | Tạo JWT access token và refresh token, trả về cho client. |
| | 6 | Hệ thống | Lưu token vào localStorage, chuyển hướng đến trang Dashboard. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu email hoặc mật khẩu không đúng định dạng, hiển thị lỗi validation trước khi gửi yêu cầu. |
| | 4a | Hệ thống | Nếu thông tin xác thực sai, trả về lỗi 401, hiển thị thông báo "Sai email hoặc mật khẩu". |
| | 4b | Hệ thống | Nếu tài khoản bị khóa, hiển thị thông báo tương ứng và kết thúc use case. |

| Các yêu cầu đặc biệt | — Token JWT phải có thời hạn hợp lệ (access token: 30 phút, refresh token: 7 ngày).<br>— Mật khẩu phải được mã hóa bcrypt, không truyền plain text.<br>— Hỗ trợ giao diện trên mọi thiết bị (responsive). |
|---|---|
| **Hậu điều kiện** | — Người dùng được xác thực và truy cập được trang quản trị.<br>— JWT token được lưu và sử dụng cho các request tiếp theo. |
| **Điểm mở rộng** | — Đặt lại mật khẩu (UC-03) khi người dùng quên mật khẩu.<br>— Cập nhật hồ sơ cá nhân (UC-04) sau khi đăng nhập thành công. |

---

### UC-02 — Đăng ký tài khoản

**Bảng X.X** Mô tả use case "Đăng ký tài khoản"

| Mã Use case | UC-02 | Tên Use case | Đăng ký tài khoản |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin tạo tài khoản mới trong hệ thống bằng cách cung cấp thông tin cơ bản. Tài khoản mới có thể là Admin hoặc Nhân viên. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang đăng ký hoặc chọn tạo tài khoản mới. | | |
| **Tiền điều kiện** | — Người thực hiện chưa có tài khoản (tự đăng ký) hoặc là Admin đang tạo tài khoản cho nhân viên.<br>— Có kết nối Internet. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang đăng ký, nhập thông tin: email, mật khẩu, họ tên. |
| | 2 | Hệ thống | Kiểm tra định dạng và tính hợp lệ của dữ liệu nhập vào. |
| | 3 | Admin | Xác nhận thông tin và nhấn "Đăng ký". |
| | 4 | Hệ thống | Gửi yêu cầu `POST /auth/register`, tạo tài khoản mới trong CSDL. |
| | 5 | Hệ thống | Trả về thông báo đăng ký thành công, chuyển hướng đến trang đăng nhập. |
| **Luồng rẽ nhánh** | 1a | Hệ thống | Nếu email đã tồn tại trong hệ thống, hiển thị lỗi "Email đã được sử dụng". |
| | 2a | Hệ thống | Nếu mật khẩu không đủ độ phức tạp (< 8 ký tự), hiển thị cảnh báo ngay khi nhập. |

| Các yêu cầu đặc biệt | — Mật khẩu phải có ít nhất 8 ký tự, bao gồm chữ hoa, chữ thường và số.<br>— Email phải là địa chỉ hợp lệ và duy nhất trong hệ thống. |
|---|---|
| **Hậu điều kiện** | — Tài khoản mới được tạo trong CSDL với trạng thái kích hoạt.<br>— Người dùng có thể đăng nhập với thông tin vừa đăng ký. |
| **Điểm mở rộng** | — Đăng nhập (UC-01) sau khi đăng ký thành công. |

---

### UC-03 — Đặt lại mật khẩu

**Bảng X.X** Mô tả use case "Đặt lại mật khẩu"

| Mã Use case | UC-03 | Tên Use case | Đặt lại mật khẩu |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Người dùng yêu cầu đặt lại mật khẩu khi quên thông tin đăng nhập. Hệ thống gửi link khôi phục đến email đã đăng ký. | | |
| **Sự kiện kích hoạt** | Người dùng nhấn "Quên mật khẩu" trên trang đăng nhập. | | |
| **Tiền điều kiện** | — Người dùng đã có tài khoản với email hợp lệ trong hệ thống.<br>— Có kết nối Internet và quyền truy cập email. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Nhấn "Quên mật khẩu" trên trang đăng nhập. |
| | 2 | Hệ thống | Hiển thị form nhập địa chỉ email. |
| | 3 | Admin / Nhân viên | Nhập email và xác nhận. |
| | 4 | Hệ thống | Kiểm tra email trong CSDL, gửi link đặt lại mật khẩu qua email. |
| | 5 | Admin / Nhân viên | Mở email, nhấn link đặt lại mật khẩu. |
| | 6 | Hệ thống | Hiển thị form nhập mật khẩu mới và xác nhận mật khẩu. |
| | 7 | Admin / Nhân viên | Nhập mật khẩu mới và xác nhận. |
| | 8 | Hệ thống | Cập nhật mật khẩu mới, thông báo thành công, chuyển đến trang đăng nhập. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | Nếu email không tồn tại, hiển thị thông báo "Không tìm thấy tài khoản". |
| | 5a | Hệ thống | Nếu link đã hết hạn (> 1 giờ), yêu cầu gửi lại link mới. |
| | 7a | Hệ thống | Nếu mật khẩu mới không đủ mạnh, hiển thị cảnh báo và yêu cầu nhập lại. |

| Các yêu cầu đặc biệt | — Link đặt lại mật khẩu chỉ có hiệu lực trong 1 giờ.<br>— Mỗi link chỉ sử dụng được một lần. |
|---|---|
| **Hậu điều kiện** | — Mật khẩu được cập nhật thành công.<br>— Tất cả phiên đăng nhập cũ bị vô hiệu hóa. |
| **Điểm mở rộng** | — Đăng nhập (UC-01) sau khi đặt lại mật khẩu. |

---

### UC-04 — Cập nhật hồ sơ cá nhân

**Bảng X.X** Mô tả use case "Cập nhật hồ sơ cá nhân"

| Mã Use case | UC-04 | Tên Use case | Cập nhật hồ sơ cá nhân |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Người dùng đã đăng nhập có thể chỉnh sửa thông tin cá nhân (họ tên, ảnh đại diện) hoặc thay đổi mật khẩu của tài khoản. | | |
| **Sự kiện kích hoạt** | Người dùng truy cập trang "Hồ sơ cá nhân" từ menu cài đặt. | | |
| **Tiền điều kiện** | Người dùng đã đăng nhập thành công vào hệ thống. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Vào menu Settings → Profile, xem thông tin hiện tại. |
| | 2 | Hệ thống | Hiển thị form với thông tin cá nhân hiện tại (tên, email, ảnh). |
| | 3 | Admin / Nhân viên | Chỉnh sửa thông tin mong muốn và nhấn "Lưu". |
| | 4 | Hệ thống | Gửi yêu cầu `PUT /auth/me`, cập nhật thông tin vào CSDL. |
| | 5 | Hệ thống | Hiển thị thông báo "Cập nhật thành công", refresh thông tin hiển thị. |
| **Luồng rẽ nhánh** | 3a | Admin / Nhân viên | Chọn thay đổi mật khẩu, nhập mật khẩu cũ và mật khẩu mới. |
| | 3a-4 | Hệ thống | Gửi yêu cầu `POST /auth/change-password`, kiểm tra mật khẩu cũ. |
| | 3a-4a | Hệ thống | Nếu mật khẩu cũ sai, hiển thị lỗi "Mật khẩu hiện tại không đúng". |

| Các yêu cầu đặc biệt | — Email không được thay đổi (chỉ đọc).<br>— Thay đổi mật khẩu yêu cầu xác nhận mật khẩu cũ. |
|---|---|
| **Hậu điều kiện** | — Thông tin cá nhân được cập nhật trong CSDL và hiển thị ngay lập tức. |
| **Điểm mở rộng** | — Không có. |

---

### UC-05 — Chọn tổ chức để quản lý

**Bảng X.X** Mô tả use case "Chọn tổ chức"

| Mã Use case | UC-05 | Tên Use case | Chọn tổ chức để quản lý |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin chọn một tổ chức (tenant) cụ thể để làm việc. Mọi thao tác quản lý sau đó đều thuộc phạm vi tổ chức đã chọn (multi-tenant architecture). | | |
| **Sự kiện kích hoạt** | Admin đăng nhập thành công nhưng chưa chọn tổ chức, hoặc muốn chuyển sang tổ chức khác. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập thành công.<br>— Admin có quyền quản lý ít nhất một tổ chức. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Phát hiện chưa có `current_org_id`, chuyển hướng đến trang chọn tổ chức. |
| | 2 | Hệ thống | Hiển thị danh sách các tổ chức mà Admin có quyền quản lý. |
| | 3 | Admin | Chọn một tổ chức từ danh sách. |
| | 4 | Hệ thống | Lưu `org_id` vào session/store, cập nhật context toàn ứng dụng. |
| | 5 | Hệ thống | Chuyển hướng đến Dashboard của tổ chức đã chọn. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu Admin chỉ quản lý một tổ chức, tự động chọn và bỏ qua bước 3. |
| | 2b | Hệ thống | Nếu Admin chưa thuộc tổ chức nào, hiển thị thông báo liên hệ Super Admin. |

| Các yêu cầu đặc biệt | — Route guard kiểm tra `current_org_id` trước mọi trang quản trị.<br>— Admin có thể đổi tổ chức bất kỳ lúc nào từ header. |
|---|---|
| **Hậu điều kiện** | — Context tổ chức được thiết lập cho toàn bộ phiên làm việc.<br>— Mọi API call tiếp theo tự động đính kèm `org_id`. |
| **Điểm mở rộng** | — Không có. |

---

### UC-06 — Chat với chatbot AI (qua Widget)

**Bảng X.X** Mô tả use case "Chat với chatbot AI"

| Mã Use case | UC-06 | Tên Use case | Chat với chatbot AI |
|---|---|---|---|
| **Đối tượng** | Khách hàng | | |
| **Mô tả** | Khách hàng tương tác trực tiếp với chatbot AI tích hợp vào website thông qua Widget nhúng. Chatbot sử dụng RAG Engine để truy vấn cơ sở tri thức và trả lời câu hỏi tự động. | | |
| **Sự kiện kích hoạt** | Khách hàng nhấn vào icon widget chat trên website hoặc được trigger tự động. | | |
| **Tiền điều kiện** | — Widget chatbot đã được nhúng vào website.<br>— Tổ chức đã cấu hình API Key AI.<br>— Chatbot ở trạng thái hoạt động. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Nhấn vào icon chat widget trên website. |
| | 2 | Hệ thống | Hiển thị cửa sổ chat, gửi yêu cầu `POST /chat/start` để khởi tạo hội thoại. |
| | 3 | Hệ thống | Tạo session hội thoại mới, hiển thị tin nhắn chào mừng. |
| | 4 | Khách hàng | Nhập câu hỏi vào ô chat và gửi. |
| | 5 | Hệ thống | Gửi yêu cầu `POST /chat/message-stream` đến backend. |
| | 6 | Hệ thống (AI) | RAG Engine truy vấn Knowledge Base, kết hợp context để sinh câu trả lời. |
| | 7 | Hệ thống | Trả về câu trả lời theo luồng (streaming), hiển thị từng từ theo thời gian thực. |
| | 8 | Khách hàng | Đọc câu trả lời, tiếp tục đặt câu hỏi mới (lặp lại từ bước 4). |
| **Luồng rẽ nhánh** | 5a | Hệ thống | Nếu không kết nối được backend, hiển thị thông báo lỗi kết nối. |
| | 6a | Hệ thống | Nếu câu hỏi không tìm thấy trong Knowledge Base, chatbot trả lời dựa trên LLM chung và gợi ý liên hệ nhân viên. |
| | 6b | Hệ thống | Nếu phát hiện ý định cần hỗ trợ nhân viên (pattern `[HANDOFF]`), kích hoạt UC-08. |

| Các yêu cầu đặc biệt | — Phản hồi phải hiển thị theo streaming (< 500ms đến ký tự đầu tiên).<br>— Hỗ trợ Markdown trong tin nhắn chatbot.<br>— Giao diện responsive trên mọi thiết bị.<br>— Đảm bảo bảo mật thông tin người dùng. |
|---|---|
| **Hậu điều kiện** | — Hội thoại được lưu vào CSDL với đầy đủ lịch sử tin nhắn.<br>— Thông tin liên hệ (nếu được nhắc đến) được xử lý qua UC-14. |
| **Điểm mở rộng** | — Yêu cầu hỗ trợ nhân viên (UC-08) khi chatbot không giải quyết được.<br>— Đánh giá hội thoại (UC-09) sau khi kết thúc.<br>— Gợi ý FAQ (UC-23) từ nội dung hội thoại. |

---

### UC-07 — Nhắn tin qua Facebook Messenger

**Bảng X.X** Mô tả use case "Nhắn tin qua Facebook Messenger"

| Mã Use case | UC-07 | Tên Use case | Nhắn tin qua Facebook Messenger |
|---|---|---|---|
| **Đối tượng** | Khách hàng | | |
| **Mô tả** | Khách hàng gửi tin nhắn đến Facebook Fanpage của doanh nghiệp và nhận câu trả lời tự động từ chatbot AI tích hợp qua Messenger API. | | |
| **Sự kiện kích hoạt** | Khách hàng gửi tin nhắn đến Fanpage trên Facebook Messenger. | | |
| **Tiền điều kiện** | — Admin đã kết nối Fanpage với hệ thống (UC-28).<br>— Webhook Facebook đã được xác minh và kích hoạt.<br>— Page Access Token hợp lệ. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Gửi tin nhắn đến Fanpage trên Facebook Messenger. |
| | 2 | Facebook | Gửi sự kiện webhook `POST /webhooks/facebook` đến hệ thống. |
| | 3 | Hệ thống | Nhận và xác thực webhook signature, parse dữ liệu tin nhắn. |
| | 4 | Hệ thống | Tìm hoặc tạo mới hồ sơ Khách hàng từ Facebook User ID. |
| | 5 | Hệ thống | Chuyển tin nhắn vào RAG Engine để xử lý và sinh câu trả lời. |
| | 6 | Hệ thống | Gửi câu trả lời lại cho Khách hàng qua Facebook Messenger API. |
| | 7 | Khách hàng | Nhận câu trả lời và có thể tiếp tục nhắn tin. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu webhook signature không hợp lệ, từ chối yêu cầu (HTTP 403). |
| | 6a | Hệ thống | Nếu gửi tin nhắn qua Messenger API thất bại, ghi log lỗi và thử lại. |
| | 4a | Hệ thống | Nếu là tin nhắn Sticker/hình ảnh, xử lý theo loại attachment tương ứng. |

| Các yêu cầu đặc biệt | — Xử lý webhook trong < 5 giây để tránh Facebook retry.<br>— Hỗ trợ xử lý batch nhiều tin nhắn đồng thời.<br>— Tuân thủ chính sách Messaging của Facebook (24-hour window). |
|---|---|
| **Hậu điều kiện** | — Hội thoại được lưu trong CSDL với kênh nguồn là "facebook".<br>— Khách hàng Facebook được tạo/cập nhật trong danh sách liên hệ. |
| **Điểm mở rộng** | — Yêu cầu hỗ trợ nhân viên (UC-08).<br>— Xác nhận thông tin liên hệ (UC-14). |

---

### UC-08 — Yêu cầu hỗ trợ từ nhân viên

**Bảng X.X** Mô tả use case "Yêu cầu hỗ trợ từ nhân viên"

| Mã Use case | UC-08 | Tên Use case | Yêu cầu hỗ trợ từ nhân viên |
|---|---|---|---|
| **Đối tượng** | Khách hàng | | |
| **Mô tả** | Khi chatbot không thể giải quyết vấn đề của Khách hàng, hệ thống tự động hoặc Khách hàng chủ động yêu cầu chuyển hội thoại sang Nhân viên hỗ trợ trực tiếp (human handoff). | | |
| **Sự kiện kích hoạt** | — Khách hàng nhấn nút "Gặp nhân viên" trong giao diện chat.<br>— Chatbot tự động phát hiện pattern `[HANDOFF]` trong quá trình xử lý. | | |
| **Tiền điều kiện** | — Khách hàng đang có hội thoại hoạt động với chatbot.<br>— Có ít nhất một Nhân viên đang online (hoặc hệ thống chấp nhận queue). | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Nhấn nút "Gặp nhân viên" hoặc chatbot tự kích hoạt handoff. |
| | 2 | Hệ thống | Gửi yêu cầu `POST /chat/escalate`, thay đổi trạng thái hội thoại sang "pending". |
| | 3 | Hệ thống | Thông báo cho Khách hàng rằng đang kết nối với nhân viên. |
| | 4 | Hệ thống | Thông báo đến Admin/Nhân viên về hội thoại mới cần xử lý. |
| | 5 | Nhân viên | Nhận hội thoại qua UC-11 (phân công hoặc tự tiếp nhận). |
| | 6 | Hệ thống | Cập nhật trạng thái hội thoại sang "assigned", thông báo Khách hàng đã có nhân viên phụ trách. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | Nếu không có Nhân viên nào online, thông báo thời gian chờ ước tính và ghi queue. |
| | 2a | Hệ thống | Nếu Khách hàng hủy yêu cầu trong khi chờ, trả về trạng thái chat với bot. |

| Các yêu cầu đặc biệt | — Thời gian phản hồi tối đa từ Nhân viên nên dưới 5 phút.<br>— Nhân viên phải thấy đầy đủ lịch sử hội thoại trước khi tiếp nhận. |
|---|---|
| **Hậu điều kiện** | — Hội thoại được chuyển sang chế độ "human support".<br>— Chatbot ngừng tự động trả lời cho hội thoại này. |
| **Điểm mở rộng** | — Đánh giá hội thoại (UC-09) sau khi Nhân viên kết thúc hỗ trợ. |

---

### UC-09 — Đánh giá hội thoại (CSAT)

**Bảng X.X** Mô tả use case "Đánh giá hội thoại (CSAT)"

| Mã Use case | UC-09 | Tên Use case | Đánh giá hội thoại (CSAT) |
|---|---|---|---|
| **Đối tượng** | Khách hàng | | |
| **Mô tả** | Sau khi hội thoại kết thúc, hệ thống mời Khách hàng đánh giá chất lượng hỗ trợ (Customer Satisfaction Score). Kết quả được dùng để đo hiệu quả chatbot và nhân viên. | | |
| **Sự kiện kích hoạt** | Hội thoại được đóng (trạng thái "resolved") bởi Nhân viên hoặc tự động sau timeout. | | |
| **Tiền điều kiện** | — Hội thoại đã kết thúc.<br>— Tính năng CSAT được kích hoạt trong cấu hình tổ chức. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Khi hội thoại đóng, hiển thị form đánh giá với thang điểm 1-5 sao. |
| | 2 | Khách hàng | Chọn số sao và nhập nhận xét (tùy chọn). |
| | 3 | Khách hàng | Nhấn "Gửi đánh giá". |
| | 4 | Hệ thống | Gửi yêu cầu `POST /conversations/{id}/csat`, lưu kết quả vào CSDL. |
| | 5 | Hệ thống | Hiển thị thông báo "Cảm ơn đánh giá của bạn". |
| **Luồng rẽ nhánh** | 1a | Khách hàng | Bỏ qua form đánh giá (đóng cửa sổ). Hệ thống ghi nhận là "no rating". |

| Các yêu cầu đặc biệt | — Form đánh giá chỉ xuất hiện một lần sau khi hội thoại kết thúc.<br>— Kết quả CSAT được tổng hợp trong báo cáo phân tích (UC-21). |
|---|---|
| **Hậu điều kiện** | — Điểm CSAT được lưu và gắn với hội thoại, Nhân viên, và kênh tương ứng. |
| **Điểm mở rộng** | — Xem báo cáo CSAT (UC-21). |

---

### UC-10 — Xem và theo dõi hội thoại

**Bảng X.X** Mô tả use case "Xem và theo dõi hội thoại"

| Mã Use case | UC-10 | Tên Use case | Xem và theo dõi hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Admin và Nhân viên xem danh sách hội thoại, bộ lọc theo trạng thái/kênh/thời gian, và xem chi tiết lịch sử tin nhắn của từng hội thoại. | | |
| **Sự kiện kích hoạt** | Người dùng truy cập trang "Hội thoại" từ menu điều hướng. | | |
| **Tiền điều kiện** | — Người dùng đã đăng nhập và chọn tổ chức.<br>— Có ít nhất một hội thoại trong hệ thống. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Conversations từ sidebar. |
| | 2 | Hệ thống | Gọi `GET /conversations/`, hiển thị danh sách hội thoại với phân trang. |
| | 3 | Admin / Nhân viên | Áp dụng bộ lọc: trạng thái (open/pending/resolved), kênh (widget/facebook), nhân viên phụ trách. |
| | 4 | Admin / Nhân viên | Nhấn vào một hội thoại để xem chi tiết. |
| | 5 | Hệ thống | Gọi `GET /conversations/{id}`, hiển thị toàn bộ lịch sử tin nhắn theo thứ tự thời gian. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu không có hội thoại nào, hiển thị trạng thái trống "Chưa có hội thoại". |
| | 3a | Hệ thống | Kết quả bộ lọc trống, hiển thị thông báo tương ứng. |

| Các yêu cầu đặc biệt | — Danh sách cập nhật real-time hoặc tự động refresh.<br>— Nhân viên chỉ thấy hội thoại được phân công cho mình (phân quyền). |
|---|---|
| **Hậu điều kiện** | — Người dùng nắm được trạng thái các hội thoại cần xử lý. |
| **Điểm mở rộng** | — Xử lý hội thoại (UC-11): phân công, đóng hội thoại từ giao diện xem. |

---

### UC-11 — Xử lý hội thoại (phân công, đóng, mở lại)

**Bảng X.X** Mô tả use case "Xử lý hội thoại"

| Mã Use case | UC-11 | Tên Use case | Xử lý hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Admin hoặc Nhân viên thực hiện các thao tác quản lý hội thoại: phân công cho nhân viên cụ thể, đánh dấu đã giải quyết (resolved), hoặc mở lại hội thoại đã đóng. | | |
| **Sự kiện kích hoạt** | Người dùng chọn thao tác trên một hội thoại từ danh sách hoặc giao diện chi tiết. | | |
| **Tiền điều kiện** | — Người dùng đã đăng nhập và có quyền quản lý hội thoại.<br>— Hội thoại cần xử lý đang tồn tại trong hệ thống. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính (Phân công)** | 1 | Admin | Chọn hội thoại từ danh sách, nhấn "Phân công". |
| | 2 | Hệ thống | Hiển thị danh sách Nhân viên có sẵn để phân công. |
| | 3 | Admin | Chọn Nhân viên phù hợp. |
| | 4 | Hệ thống | Gửi `POST /conversations/{id}/assign`, cập nhật `assignee_id`. |
| | 5 | Hệ thống | Thông báo cho Nhân viên được phân công qua giao diện. |
| **Luồng sự kiện chính (Đóng hội thoại)** | 1 | Admin / Nhân viên | Nhấn "Đánh dấu đã giải quyết" trên hội thoại. |
| | 2 | Hệ thống | Gửi `PATCH /conversations/{id}` với `status: resolved`. |
| | 3 | Hệ thống | Kích hoạt flow đánh giá CSAT (UC-09) cho Khách hàng. |
| **Luồng rẽ nhánh** | 3a | Admin | Hủy phân công hoặc đổi người phụ trách. |
| | 1b | Admin | Mở lại hội thoại đã đóng, thay đổi trạng thái sang "open". |

| Các yêu cầu đặc biệt | — Lịch sử thay đổi trạng thái phải được ghi lại (audit log).<br>— Nhân viên chỉ có thể tự phân công hoặc bị Admin phân công. |
|---|---|
| **Hậu điều kiện** | — Trạng thái hội thoại được cập nhật, phản ánh ngay trên giao diện.<br>— Nhân viên được phân công nhận thông báo. |
| **Điểm mở rộng** | — Trả lời khách trong hội thoại được giao (UC-12). |

---

### UC-12 — Trả lời khách trong hội thoại được giao

**Bảng X.X** Mô tả use case "Trả lời khách hàng"

| Mã Use case | UC-12 | Tên Use case | Trả lời khách trong hội thoại được giao |
|---|---|---|---|
| **Đối tượng** | Nhân viên | | |
| **Mô tả** | Nhân viên xem danh sách hội thoại được giao và gửi tin nhắn trực tiếp cho Khách hàng. Chatbot tạm ngừng hoạt động trong hội thoại này. | | |
| **Sự kiện kích hoạt** | Nhân viên nhận thông báo hội thoại mới được phân công, hoặc truy cập trang Staff Chat. | | |
| **Tiền điều kiện** | — Nhân viên đã đăng nhập.<br>— Có ít nhất một hội thoại được phân công cho Nhân viên này. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Nhân viên | Truy cập trang Staff Chat, hệ thống gọi `GET /conversations/staff/assigned`. |
| | 2 | Hệ thống | Hiển thị danh sách hội thoại đang chờ xử lý của Nhân viên. |
| | 3 | Nhân viên | Chọn hội thoại, đọc lịch sử tin nhắn để hiểu ngữ cảnh. |
| | 4 | Nhân viên | Nhập tin nhắn phản hồi (hoặc chọn câu trả lời mẫu từ UC-26). |
| | 5 | Hệ thống | Gửi `POST /chat/{id}/staff-message`, gửi tin nhắn đến Khách hàng. |
| | 6 | Khách hàng | Nhận tin nhắn trực tiếp từ Nhân viên trong cửa sổ chat. |
| | 7 | Nhân viên | Tiếp tục trao đổi hoặc đóng hội thoại khi giải quyết xong (UC-11). |
| **Luồng rẽ nhánh** | 3a | Nhân viên | Sử dụng tính năng gợi ý câu trả lời từ AI (Staff Assistant). |
| | 5a | Hệ thống | Nếu Khách hàng không còn online, tin nhắn được lưu và hiển thị khi Khách quay lại. |

| Các yêu cầu đặc biệt | — Giao diện hiển thị đầy đủ lịch sử chat kể cả phần chatbot đã trả lời.<br>— Hỗ trợ gõ nhanh câu trả lời mẫu (canned responses). |
|---|---|
| **Hậu điều kiện** | — Tin nhắn của Nhân viên được lưu vào hội thoại và gửi thành công cho Khách hàng. |
| **Điểm mở rộng** | — Sử dụng câu trả lời mẫu (UC-26). |

---

### UC-13 — Quản lý danh sách liên hệ

**Bảng X.X** Mô tả use case "Quản lý danh sách liên hệ"

| Mã Use case | UC-13 | Tên Use case | Quản lý danh sách liên hệ |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Xem, tìm kiếm, thêm mới, chỉnh sửa và xóa thông tin liên hệ của Khách hàng. Liên hệ có thể được tạo tự động từ hội thoại hoặc nhập thủ công. | | |
| **Sự kiện kích hoạt** | Người dùng truy cập trang "Contacts" từ menu điều hướng. | | |
| **Tiền điều kiện** | Người dùng đã đăng nhập và chọn tổ chức. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Contacts, hệ thống hiển thị danh sách liên hệ (`GET /contacts/`). |
| | 2 | Admin / Nhân viên | Tìm kiếm liên hệ theo tên, SĐT hoặc email. |
| | 3 | Admin / Nhân viên | Nhấn "Thêm mới" để tạo liên hệ mới. |
| | 4 | Hệ thống | Hiển thị form nhập thông tin liên hệ. |
| | 5 | Admin / Nhân viên | Nhập thông tin và lưu (`POST /contacts/`). |
| | 6 | Hệ thống | Lưu liên hệ vào CSDL, hiển thị trong danh sách. |
| **Luồng rẽ nhánh** | 5a | Admin / Nhân viên | Chỉnh sửa liên hệ hiện có (`PATCH /contacts/{id}`). |
| | 5b | Admin | Xóa liên hệ (`DELETE /contacts/{id}`), yêu cầu xác nhận trước khi xóa. |
| | 2a | Hệ thống | Nếu không tìm thấy liên hệ, hiển thị gợi ý tạo mới. |

| Các yêu cầu đặc biệt | — SĐT và email phải được validate định dạng trước khi lưu.<br>— Xóa liên hệ không xóa lịch sử hội thoại liên quan. |
|---|---|
| **Hậu điều kiện** | — Thông tin liên hệ được lưu/cập nhật/xóa trong CSDL. |
| **Điểm mở rộng** | — Xác nhận thông tin liên hệ từ hội thoại (UC-14). |

---

### UC-14 — Xác nhận thông tin liên hệ từ hội thoại

**Bảng X.X** Mô tả use case "Xác nhận thông tin liên hệ từ hội thoại"

| Mã Use case | UC-14 | Tên Use case | Xác nhận thông tin liên hệ từ hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Chatbot tự động nhận diện số điện thoại và email Khách hàng đề cập trong hội thoại. Admin/Nhân viên duyệt và xác nhận để lưu vào hồ sơ liên hệ. | | |
| **Sự kiện kích hoạt** | Hệ thống phát hiện thông tin liên hệ tiềm năng trong tin nhắn của Khách hàng. | | |
| **Tiền điều kiện** | — Chatbot đã xử lý hội thoại và phát hiện thông tin liên hệ.<br>— Service `contact_extraction_service` đang hoạt động. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Sau khi xử lý tin nhắn, AI phân tích và trích xuất SĐT/email từ nội dung. |
| | 2 | Hệ thống | Tạo đề xuất xác nhận thông tin liên hệ cho hội thoại đó. |
| | 3 | Admin / Nhân viên | Xem thông báo liên hệ cần xác nhận trong giao diện. |
| | 4 | Admin / Nhân viên | Kiểm tra thông tin và nhấn "Xác nhận" (`PUT /contacts/{id}/verify`). |
| | 5 | Hệ thống | Cập nhật thông tin liên hệ đã xác nhận vào CSDL. |
| **Luồng rẽ nhánh** | 4a | Admin / Nhân viên | Bỏ qua nếu thông tin không chính xác hoặc trùng lặp. |
| | 4b | Admin / Nhân viên | Chỉnh sửa thông tin trước khi xác nhận. |

| Các yêu cầu đặc biệt | — Hệ thống chỉ đề xuất, không tự động lưu thông tin liên hệ chưa được duyệt.<br>— Bảo vệ thông tin cá nhân theo quy định. |
|---|---|
| **Hậu điều kiện** | — Thông tin liên hệ được gắn với hồ sơ Khách hàng và hội thoại tương ứng. |
| **Điểm mở rộng** | — Quản lý danh sách liên hệ (UC-13). |

---

### UC-15 — Xem danh sách và chi tiết sản phẩm

**Bảng X.X** Mô tả use case "Xem danh sách và chi tiết sản phẩm"

| Mã Use case | UC-15 | Tên Use case | Xem danh sách và chi tiết sản phẩm |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Duyệt catalog sản phẩm của tổ chức, xem thông tin chi tiết từng sản phẩm bao gồm biến thể, giá, tồn kho và thuộc tính tùy chỉnh. | | |
| **Sự kiện kích hoạt** | Người dùng truy cập trang "Sản phẩm" từ menu điều hướng. | | |
| **Tiền điều kiện** | — Người dùng đã đăng nhập.<br>— Đã thực hiện đồng bộ sản phẩm ít nhất một lần (UC-16). | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Products. |
| | 2 | Hệ thống | Gọi `GET /products/`, hiển thị danh sách sản phẩm có phân trang và tìm kiếm. |
| | 3 | Admin / Nhân viên | Nhấn vào sản phẩm cần xem chi tiết. |
| | 4 | Hệ thống | Gọi `GET /products/{id}/with-fields`, hiển thị đầy đủ thông tin và các biến thể. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu chưa có sản phẩm, gợi ý thực hiện đồng bộ (UC-16). |
| | 3a | Admin / Nhân viên | Tìm kiếm sản phẩm theo tên hoặc mã SKU. |

| Các yêu cầu đặc biệt | — Hiển thị hình ảnh sản phẩm rõ nét, tối ưu tốc độ tải.<br>— Thông tin giá và tồn kho phải được cập nhật sau mỗi lần đồng bộ. |
|---|---|
| **Hậu điều kiện** | — Người dùng có thể xem đầy đủ thông tin sản phẩm phục vụ tư vấn khách hàng. |
| **Điểm mở rộng** | — Đồng bộ sản phẩm (UC-16).<br>— Định nghĩa thuộc tính tùy chỉnh (UC-17). |

---

### UC-16 — Đồng bộ sản phẩm từ hệ thống e-commerce

**Bảng X.X** Mô tả use case "Đồng bộ sản phẩm"

| Mã Use case | UC-16 | Tên Use case | Đồng bộ sản phẩm từ hệ thống e-commerce |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin kéo dữ liệu sản phẩm từ API hệ thống thương mại điện tử ngoài (Shopify, WooCommerce…) vào hệ thống để chatbot có thể tư vấn và trả lời câu hỏi về sản phẩm. | | |
| **Sự kiện kích hoạt** | Admin nhấn "Đồng bộ ngay" hoặc lịch đồng bộ tự động kích hoạt. | | |
| **Tiền điều kiện** | — Admin đã cấu hình URL API và API Key của hệ thống e-commerce.<br>— API ngoài đang hoạt động và có thể truy cập. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Đồng bộ đơn hàng, nhấn "Đồng bộ sản phẩm ngay". |
| | 2 | Hệ thống | Gửi `POST /products/sync`, bắt đầu quá trình đồng bộ bất đồng bộ (async). |
| | 3 | Hệ thống | `ProductSyncService` gọi API ngoài, lấy danh sách sản phẩm và biến thể. |
| | 4 | Hệ thống | So sánh với dữ liệu hiện có, thêm mới/cập nhật/đánh dấu không còn hoạt động. |
| | 5 | Hệ thống | Lập chỉ mục sản phẩm mới vào Vector DB để chatbot tìm kiếm. |
| | 6 | Hệ thống | Cập nhật trạng thái đồng bộ, hiển thị số sản phẩm đã thêm/cập nhật. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu API ngoài trả lỗi, ghi log và thông báo cho Admin. |
| | 4a | Hệ thống | Nếu lỗi partial, tiếp tục xử lý các sản phẩm còn lại và báo cáo lỗi. |

| Các yêu cầu đặc biệt | — Quá trình đồng bộ chạy nền, không ảnh hưởng đến hiệu năng hệ thống.<br>— Hỗ trợ lịch đồng bộ tự động (cron job). |
|---|---|
| **Hậu điều kiện** | — Dữ liệu sản phẩm được cập nhật trong CSDL và Vector DB.<br>— Chatbot có thể tư vấn sản phẩm với thông tin mới nhất. |
| **Điểm mở rộng** | — Cấu hình đồng bộ đơn hàng (UC-29). |

---

### UC-17 — Định nghĩa thuộc tính sản phẩm tùy chỉnh

**Bảng X.X** Mô tả use case "Định nghĩa thuộc tính sản phẩm tùy chỉnh"

| Mã Use case | UC-17 | Tên Use case | Định nghĩa thuộc tính sản phẩm tùy chỉnh |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin thêm các trường thông tin đặc thù cho sản phẩm của tổ chức (màu sắc, chất liệu, xuất xứ…) ngoài các trường mặc định hệ thống. | | |
| **Sự kiện kích hoạt** | Admin vào trang cấu hình thuộc tính sản phẩm. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Field Definitions, xem danh sách thuộc tính hiện có. |
| | 2 | Admin | Nhấn "Thêm thuộc tính", nhập tên trường, kiểu dữ liệu (text/number/boolean). |
| | 3 | Hệ thống | Lưu định nghĩa thuộc tính mới. |
| | 4 | Admin | Gán giá trị cho thuộc tính này trên từng sản phẩm (`PUT /products/{id}/fields`). |
| **Luồng rẽ nhánh** | 2a | Admin | Xóa hoặc chỉnh sửa thuộc tính đã có (ảnh hưởng đến tất cả sản phẩm dùng thuộc tính này). |

| Các yêu cầu đặc biệt | — Thuộc tính tùy chỉnh được hiển thị trong kết quả tìm kiếm của chatbot.<br>— Hỗ trợ nhiều loại kiểu dữ liệu: văn bản, số, boolean, danh sách. |
|---|---|
| **Hậu điều kiện** | — Thuộc tính mới được áp dụng cho tất cả sản phẩm trong tổ chức. |
| **Điểm mở rộng** | — Xem chi tiết sản phẩm (UC-15). |

---

### UC-18 — Quản lý tài liệu trong cơ sở tri thức

**Bảng X.X** Mô tả use case "Quản lý tài liệu trong cơ sở tri thức"

| Mã Use case | UC-18 | Tên Use case | Quản lý tài liệu trong cơ sở tri thức |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin quản lý kho tài liệu (Knowledge Base) của chatbot: xem danh sách, chỉnh sửa nội dung/thẻ phân loại, và xóa tài liệu không còn phù hợp. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang "Cơ sở tri thức" từ menu điều hướng. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức.<br>— Đã có ít nhất một tài liệu trong hệ thống. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Knowledge Base (`GET /documents`). |
| | 2 | Hệ thống | Hiển thị danh sách tài liệu với thẻ phân loại, ngày cập nhật, kích thước. |
| | 3 | Admin | Nhấn vào tài liệu để chỉnh sửa nội dung hoặc thẻ phân loại. |
| | 4 | Hệ thống | Mở dialog chỉnh sửa, hiển thị nội dung hiện tại. |
| | 5 | Admin | Thực hiện thay đổi và lưu (`PUT /documents/{id}`). |
| | 6 | Hệ thống | Cập nhật tài liệu và re-index trong Vector DB. |
| **Luồng rẽ nhánh** | 5a | Admin | Xóa tài liệu (`DELETE /documents/{id}`), yêu cầu xác nhận. |
| | 5b | Admin | Thêm/sửa thẻ phân loại (tags) để chatbot biết khi nào sử dụng tài liệu này. |
| | 2a | Hệ thống | Lọc tài liệu theo thẻ phân loại hoặc từ khóa tìm kiếm. |

| Các yêu cầu đặc biệt | — Re-index sau mỗi lần chỉnh sửa để đảm bảo chatbot dùng thông tin mới nhất.<br>— Hỗ trợ phân loại tài liệu theo chủ đề (tags). |
|---|---|
| **Hậu điều kiện** | — Tài liệu được cập nhật trong CSDL và Vector DB.<br>— Chatbot sẽ sử dụng nội dung mới trong các hội thoại tiếp theo. |
| **Điểm mở rộng** | — Tải tài liệu lên KB (UC-19).<br>— Thu thập nội dung từ website (UC-20). |

---

### UC-19 — Tải tài liệu lên cơ sở tri thức

**Bảng X.X** Mô tả use case "Tải tài liệu lên cơ sở tri thức"

| Mã Use case | UC-19 | Tên Use case | Tải tài liệu lên cơ sở tri thức |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin tải lên các file văn bản (PDF, DOCX, TXT) để hệ thống phân tích, chunking và embedding vào Vector Database, giúp chatbot học và trả lời từ nội dung tài liệu đó. | | |
| **Sự kiện kích hoạt** | Admin nhấn "Tải lên tài liệu" trên trang Knowledge Base. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— File tài liệu sẵn sàng trên máy tính. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Nhấn "Upload tài liệu", chọn file từ máy tính. |
| | 2 | Hệ thống | Kiểm tra định dạng và kích thước file. |
| | 3 | Admin | Nhập metadata (tiêu đề, mô tả, thẻ phân loại), xác nhận upload. |
| | 4 | Hệ thống | Gửi file lên `POST /documents/upload`, lưu file gốc. |
| | 5 | Hệ thống | `document_parser` trích xuất văn bản, `chunking_service` chia thành đoạn nhỏ. |
| | 6 | Hệ thống | Tạo embedding vector cho từng chunk, lưu vào Vector DB. |
| | 7 | Hệ thống | Hiển thị trạng thái "Đã xử lý thành công", tài liệu xuất hiện trong danh sách. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | File không đúng định dạng (không phải PDF/DOCX/TXT), hiển thị lỗi. |
| | 2b | Hệ thống | File quá lớn (> 50MB), yêu cầu chia nhỏ hoặc dùng tính năng crawl. |
| | 6a | Hệ thống | Lỗi trong quá trình embedding, ghi log và thông báo cho Admin. |

| Các yêu cầu đặc biệt | — Hỗ trợ xử lý song song nhiều file.<br>— Hiển thị tiến trình xử lý real-time (progress bar).<br>— Hỗ trợ tiếng Việt trong quá trình chunking. |
|---|---|
| **Hậu điều kiện** | — Tài liệu được embedding và lập chỉ mục trong Vector DB.<br>— Chatbot có thể truy vấn nội dung tài liệu ngay lập tức. |
| **Điểm mở rộng** | — Quản lý tài liệu KB (UC-18) để chỉnh sửa sau khi upload. |

---

### UC-20 — Thu thập nội dung từ website

**Bảng X.X** Mô tả use case "Thu thập nội dung từ website"

| Mã Use case | UC-20 | Tên Use case | Thu thập nội dung từ website |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin nhập URL của trang web, hệ thống tự động crawl và trích xuất nội dung văn bản để đưa vào cơ sở tri thức. | | |
| **Sự kiện kích hoạt** | Admin chọn "Thu thập từ website" trên trang Knowledge Base. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— URL cần thu thập là website công khai, có thể truy cập. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Nhập URL cần thu thập, cấu hình độ sâu crawl và tùy chọn. |
| | 2 | Hệ thống | Gửi `POST /documents/crawl`, bắt đầu quá trình crawl bất đồng bộ. |
| | 3 | Hệ thống | `website_scraper` truy cập URL, trích xuất nội dung văn bản, lọc bỏ HTML/script. |
| | 4 | Hệ thống | Chunking và embedding nội dung vào Vector DB. |
| | 5 | Hệ thống | Thông báo hoàn thành, hiển thị số trang/nội dung đã thu thập. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | URL không truy cập được hoặc website chặn crawler, thông báo lỗi. |
| | 3b | Hệ thống | Nội dung trang là hình ảnh hoặc video, bỏ qua và ghi log. |

| Các yêu cầu đặc biệt | — Tuân thủ robots.txt của website mục tiêu.<br>— Giới hạn tốc độ crawl để không ảnh hưởng đến server đích. |
|---|---|
| **Hậu điều kiện** | — Nội dung website được lưu vào KB và có thể được chatbot tham chiếu. |
| **Điểm mở rộng** | — Quản lý tài liệu KB (UC-18). |

---

### UC-21 — Xem báo cáo và phân tích

**Bảng X.X** Mô tả use case "Xem báo cáo và phân tích"

| Mã Use case | UC-21 | Tên Use case | Xem báo cáo và phân tích |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin theo dõi các chỉ số hoạt động của hệ thống qua dashboard phân tích: số hội thoại, hiệu quả chatbot, hiệu suất nhân viên, phân tích kênh và chi phí API AI. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang "Phân tích" từ menu điều hướng. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức.<br>— Hệ thống đã có đủ dữ liệu hội thoại để phân tích. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Analytics. |
| | 2 | Hệ thống | Gọi `GET /analytics/dashboard`, hiển thị tổng quan: tổng hội thoại, tỷ lệ giải quyết, điểm CSAT. |
| | 3 | Admin | Chọn khoảng thời gian lọc (hôm nay/tuần/tháng/tùy chỉnh). |
| | 4 | Admin | Xem các tab chi tiết: Xu hướng (`/analytics/trends`), Kênh (`/analytics/channels`), AI (`/analytics/ai-performance`), Nhân viên (`/analytics/staff-performance`), Chi phí (`/analytics/cost`). |
| | 5 | Hệ thống | Hiển thị biểu đồ và bảng số liệu tương ứng với từng tab. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu chưa có dữ liệu trong khoảng thời gian chọn, hiển thị "Chưa có dữ liệu". |

| Các yêu cầu đặc biệt | — Dữ liệu phân tích phải chính xác và cập nhật (delay < 5 phút).<br>— Hỗ trợ xuất báo cáo ra định dạng CSV hoặc Excel. |
|---|---|
| **Hậu điều kiện** | — Admin nắm được hiệu quả hoạt động và có cơ sở ra quyết định cải thiện. |
| **Điểm mở rộng** | — Hỏi trợ lý AI quản trị (UC-22) để phân tích sâu hơn. |

---

### UC-22 — Đặt câu hỏi cho trợ lý AI quản trị

**Bảng X.X** Mô tả use case "Đặt câu hỏi cho trợ lý AI quản trị"

| Mã Use case | UC-22 | Tên Use case | Đặt câu hỏi cho trợ lý AI quản trị |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin tương tác với trợ lý AI tích hợp để hỏi về dữ liệu hệ thống bằng ngôn ngữ tự nhiên, nhận cảnh báo bất thường tự động, và xuất báo cáo. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang "Admin Assistant" hoặc nhận thông báo cảnh báo bất thường. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— API Key AI đã được cấu hình. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Admin Assistant. |
| | 2 | Admin | Nhập câu hỏi (VD: "Hội thoại nào có CSAT thấp nhất tuần này?"). |
| | 3 | Hệ thống | Gửi `POST /admin-chat/stream`, AI phân tích câu hỏi và truy vấn dữ liệu hệ thống. |
| | 4 | Hệ thống | Trả về câu trả lời theo streaming với số liệu, biểu đồ hoặc danh sách. |
| | 5 | Admin | Xem kết quả, đặt câu hỏi tiếp theo hoặc yêu cầu xuất báo cáo. |
| **Luồng rẽ nhánh** | 1a | Hệ thống | Hiển thị cảnh báo bất thường tự động (`GET /admin-chat/anomaly-alerts`) khi phát hiện chỉ số bất thường. |
| | 5a | Admin | Yêu cầu xuất báo cáo (`GET /admin-chat/reports/export`), tải về file Excel/PDF. |

| Các yêu cầu đặc biệt | — Phản hồi theo streaming để giảm độ trễ cảm nhận.<br>— AI phải có khả năng diễn giải dữ liệu theo ngữ cảnh tổ chức cụ thể. |
|---|---|
| **Hậu điều kiện** | — Admin nhận được thông tin/phân tích cần thiết để ra quyết định. |
| **Điểm mở rộng** | — Xem báo cáo và phân tích (UC-21). |

---

### UC-23 — Duyệt gợi ý FAQ từ hội thoại thực

**Bảng X.X** Mô tả use case "Duyệt gợi ý FAQ"

| Mã Use case | UC-23 | Tên Use case | Duyệt gợi ý FAQ từ hội thoại thực |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Hệ thống AI phân tích lịch sử hội thoại để đề xuất các câu hỏi thường gặp. Admin duyệt và phê duyệt để bổ sung vào Knowledge Base hoặc bỏ qua. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang "Gợi ý FAQ" hoặc hệ thống tự động phân tích theo lịch. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Hệ thống đã có đủ lịch sử hội thoại để phân tích. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang FAQ Suggestions (`GET /faq/`). |
| | 2 | Hệ thống | Hiển thị danh sách FAQ được đề xuất, kèm tần suất xuất hiện và ngữ cảnh. |
| | 3 | Admin | Xem chi tiết một gợi ý FAQ, đánh giá tính phù hợp. |
| | 4 | Admin | Nhấn "Phê duyệt" (`POST /faq/{id}/approve`), nội dung được thêm vào KB. |
| **Luồng rẽ nhánh** | 4a | Admin | Nhấn "Bỏ qua" (`POST /faq/{id}/dismiss`), gợi ý bị ẩn và không xuất hiện lại. |
| | 3a | Admin | Chỉnh sửa nội dung FAQ trước khi phê duyệt. |

| Các yêu cầu đặc biệt | — AI phải tổng hợp các câu hỏi tương tự thành một FAQ chung.<br>— Hiển thị tần suất và ví dụ hội thoại liên quan để Admin đánh giá. |
|---|---|
| **Hậu điều kiện** | — FAQ được duyệt tự động bổ sung vào Knowledge Base, cải thiện chatbot. |
| **Điểm mở rộng** | — Quản lý tài liệu KB (UC-18). |

---

### UC-24 — Thiết lập thông tin tổ chức và widget

**Bảng X.X** Mô tả use case "Thiết lập thông tin tổ chức và widget"

| Mã Use case | UC-24 | Tên Use case | Thiết lập thông tin tổ chức và widget |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin cấu hình thông tin tổ chức (tên, logo, múi giờ) và thiết lập cơ bản cho widget chatbot nhúng vào website khách hàng. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang Settings → General. | | |
| **Tiền điều kiện** | Admin đã đăng nhập và chọn tổ chức. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Tổ chức, xem thông tin hiện tại. |
| | 2 | Admin | Cập nhật tên tổ chức, logo, múi giờ hoạt động. |
| | 3 | Hệ thống | Lưu thông tin (`PUT /settings/organization`). |
| | 4 | Admin | Cấu hình Widget: đặt tên chatbot, slogan, ngôn ngữ mặc định. |
| | 5 | Hệ thống | Lưu cấu hình widget (`PUT /settings/widget`). |
| | 6 | Hệ thống | Hiển thị mã nhúng Widget (embed code) để Admin copy vào website. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Tên tổ chức để trống, hiển thị lỗi validation. |

| Các yêu cầu đặc biệt | — Thay đổi thông tin tổ chức phản ánh ngay lập tức trên widget.<br>— Mã nhúng phải hoạt động trên mọi website bằng cách thêm một dòng script. |
|---|---|
| **Hậu điều kiện** | — Thông tin tổ chức được lưu và hiển thị trên widget. |
| **Điểm mở rộng** | — Tùy chỉnh giao diện widget (UC-31). |

---

### UC-25 — Quản lý mẫu prompt cho chatbot

**Bảng X.X** Mô tả use case "Quản lý mẫu prompt cho chatbot"

| Mã Use case | UC-25 | Tên Use case | Quản lý mẫu prompt cho chatbot |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin tạo và chỉnh sửa system prompt để điều chỉnh phong cách, ngữ điệu và phạm vi trả lời của chatbot. Hệ thống hỗ trợ AI tự động tạo prompt theo yêu cầu mô tả. | | |
| **Sự kiện kích hoạt** | Admin truy cập trang Settings → Prompts. | | |
| **Tiền điều kiện** | Admin đã đăng nhập và có quyền quản lý chatbot. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Prompts, xem danh sách prompt hiện có. |
| | 2 | Admin | Nhấn "Tạo prompt mới", nhập nội dung hoặc mô tả yêu cầu. |
| | 3a | Admin | (Tùy chọn) Nhấn "AI tạo prompt", mô tả bằng ngôn ngữ tự nhiên. |
| | 3b | Hệ thống | Gọi `POST /prompts/generate`, AI sinh nội dung prompt tự động. |
| | 4 | Admin | Xem lại, chỉnh sửa nếu cần, lưu prompt (`POST /prompts/`). |
| | 5 | Admin | Kích hoạt prompt làm prompt mặc định cho chatbot. |
| **Luồng rẽ nhánh** | 4a | Admin | Chỉnh sửa prompt đã tồn tại (`PUT /prompts/{id}`). |
| | 4b | Admin | Xóa prompt không dùng (`DELETE /prompts/{id}`). |

| Các yêu cầu đặc biệt | — Prompt hỗ trợ biến động (dynamic variables) để chèn thông tin tổ chức tự động.<br>— Có thể test prompt ngay trong giao diện trước khi kích hoạt. |
|---|---|
| **Hậu điều kiện** | — Prompt được kích hoạt, chatbot sử dụng prompt mới cho tất cả hội thoại tiếp theo. |
| **Điểm mở rộng** | — Không có. |

---

### UC-26 — Quản lý câu trả lời mẫu

**Bảng X.X** Mô tả use case "Quản lý câu trả lời mẫu"

| Mã Use case | UC-26 | Tên Use case | Quản lý câu trả lời mẫu |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Admin tạo các câu trả lời soạn sẵn (canned responses). Nhân viên sử dụng khi hỗ trợ khách hàng để trả lời nhanh hơn và đồng nhất hơn. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Câu trả lời mẫu, hoặc Nhân viên nhập ký tự "/" trong ô chat. | | |
| **Tiền điều kiện** | Người dùng đã đăng nhập. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính (Quản lý)** | 1 | Admin | Vào Settings → Canned Responses, xem danh sách mẫu. |
| | 2 | Admin | Nhấn "Thêm mới", nhập tiêu đề và nội dung câu trả lời. |
| | 3 | Hệ thống | Lưu câu trả lời mẫu (`POST /canned-responses`). |
| **Luồng sự kiện chính (Sử dụng)** | 1 | Nhân viên | Đang chat với khách, nhập "/" trong ô soạn thảo. |
| | 2 | Hệ thống | Hiển thị danh sách câu trả lời mẫu phù hợp (`GET /canned-responses/search`). |
| | 3 | Nhân viên | Chọn câu trả lời phù hợp, nội dung tự động điền vào ô chat. |
| | 4 | Nhân viên | Chỉnh sửa nếu cần và gửi. |
| **Luồng rẽ nhánh** | 2a | Admin | Chỉnh sửa hoặc xóa câu trả lời mẫu đã có. |

| Các yêu cầu đặc biệt | — Tìm kiếm câu trả lời mẫu theo từ khóa real-time khi nhập "/". |
|---|---|
| **Hậu điều kiện** | — Câu trả lời mẫu được lưu và sẵn sàng sử dụng cho toàn bộ Nhân viên. |
| **Điểm mở rộng** | — Trả lời khách trong hội thoại (UC-12). |

---

### UC-27 — Cấu hình API Key cho AI

**Bảng X.X** Mô tả use case "Cấu hình API Key cho AI"

| Mã Use case | UC-27 | Tên Use case | Cấu hình API Key cho AI |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin nhập và quản lý API Key của các nhà cung cấp AI (OpenAI, Google Gemini…). Hệ thống kiểm tra tính hợp lệ của key trước khi lưu. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → API Keys. | | |
| **Tiền điều kiện** | Admin đã đăng nhập và có API Key từ nhà cung cấp AI. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → API Keys, xem danh sách nhà cung cấp AI. |
| | 2 | Admin | Chọn nhà cung cấp, nhập API Key và các thông số (model, temperature). |
| | 3 | Admin | Nhấn "Kiểm tra kết nối" (`POST /ai-config/test`). |
| | 4 | Hệ thống | Gọi thử đến API nhà cung cấp, trả về trạng thái kết nối. |
| | 5 | Admin | Xác nhận lưu cấu hình (`PUT /ai-config/provider`). |
| | 6 | Hệ thống | Lưu cấu hình, chatbot sử dụng nhà cung cấp mới cho các hội thoại tiếp theo. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | API Key không hợp lệ hoặc hết quota, hiển thị thông báo lỗi cụ thể. |
| | 2a | Admin | Xóa hoặc cập nhật API Key đã lưu. |

| Các yêu cầu đặc biệt | — API Key phải được mã hóa trước khi lưu vào CSDL.<br>— Không hiển thị API Key dạng plain text trong giao diện (mask với ***). |
|---|---|
| **Hậu điều kiện** | — Chatbot sử dụng API Key mới cho tất cả hội thoại tiếp theo. |
| **Điểm mở rộng** | — Xem báo cáo chi phí API (UC-21 tab Cost). |

---

### UC-28 — Kết nối và cấu hình Facebook Fanpage

**Bảng X.X** Mô tả use case "Kết nối và cấu hình Facebook Fanpage"

| Mã Use case | UC-28 | Tên Use case | Kết nối và cấu hình Facebook Fanpage |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin liên kết Facebook Fanpage với hệ thống chatbot để nhận và tự động trả lời tin nhắn qua Messenger. Bao gồm cấu hình webhook và xác minh với Facebook. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Kênh → Facebook và nhấn "Kết nối". | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Admin có quyền quản trị Fanpage Facebook muốn kết nối. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Channels, chọn Facebook Fanpage. |
| | 2 | Admin | Nhập Page Access Token và Page ID của Fanpage. |
| | 3 | Admin | Cấu hình Webhook URL (hệ thống cung cấp) vào Facebook Developer Console. |
| | 4 | Facebook | Gửi yêu cầu xác minh GET đến `GET /webhooks/facebook` với verify_token. |
| | 5 | Hệ thống | Xác minh token và trả về challenge code cho Facebook. |
| | 6 | Admin | Lưu cấu hình (`PUT /channel-connections/facebook`). |
| | 7 | Hệ thống | Kiểm tra Page Access Token, kích hoạt kênh Facebook. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Page Access Token không hợp lệ hoặc hết hạn, hiển thị hướng dẫn tạo token mới. |
| | 5a | Hệ thống | Verify token không khớp, từ chối xác minh webhook. |

| Các yêu cầu đặc biệt | — Page Access Token dài hạn (Long-lived Token) phải được sử dụng.<br>— Hướng dẫn từng bước cài đặt trong giao diện cho Admin. |
|---|---|
| **Hậu điều kiện** | — Kênh Facebook được kích hoạt, chatbot bắt đầu nhận và xử lý tin nhắn Messenger. |
| **Điểm mở rộng** | — Nhắn tin qua Facebook Messenger (UC-07). |

---

### UC-29 — Cấu hình và đồng bộ đơn hàng

**Bảng X.X** Mô tả use case "Cấu hình và đồng bộ đơn hàng"

| Mã Use case | UC-29 | Tên Use case | Cấu hình và đồng bộ đơn hàng |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin kết nối API đơn hàng từ hệ thống e-commerce, cấu hình lịch đồng bộ tự động, và tra cứu lịch sử đơn hàng. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Đồng bộ đơn hàng. | | |
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Hệ thống e-commerce có API cho phép truy vấn đơn hàng. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Order Sync, xem cấu hình hiện tại. |
| | 2 | Admin | Nhập URL API đơn hàng và API Key, chọn tần suất đồng bộ. |
| | 3 | Admin | Lưu cấu hình (`PUT /order-sync/config`). |
| | 4 | Admin | Nhấn "Đồng bộ ngay" để thực hiện đồng bộ thủ công (`POST /order-sync/sync`). |
| | 5 | Hệ thống | Kéo dữ liệu đơn hàng từ API ngoài, lưu vào CSDL. |
| | 6 | Admin | Tra cứu đơn hàng cụ thể (`GET /order-sync/orders`). |
| **Luồng rẽ nhánh** | 3a | Hệ thống | URL API không truy cập được, hiển thị lỗi kết nối. |
| | 5a | Hệ thống | Lỗi một phần (partial failure), ghi log và tiếp tục với đơn hàng tiếp theo. |

| Các yêu cầu đặc biệt | — Lịch đồng bộ tự động hỗ trợ cron expression.<br>— Chatbot có thể truy vấn đơn hàng theo mã đơn hàng hoặc SĐT khách hàng. |
|---|---|
| **Hậu điều kiện** | — Dữ liệu đơn hàng được cập nhật và chatbot có thể tra cứu khi khách hỏi. |
| **Điểm mở rộng** | — Đồng bộ sản phẩm (UC-16). |

---

### UC-30 — Quản lý tài khoản nhân viên

**Bảng X.X** Mô tả use case "Quản lý tài khoản nhân viên"

| Mã Use case | UC-30 | Tên Use case | Quản lý tài khoản nhân viên |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin thêm mới, chỉnh sửa thông tin và xóa tài khoản Nhân viên trong tổ chức. Nhân viên được tạo sẽ có quyền truy cập hệ thống với vai trò "staff". | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Quản lý nhân viên. | | |
| **Tiền điều kiện** | Admin đã đăng nhập với vai trò Admin. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Staff, xem danh sách nhân viên (`GET /staff/`). |
| | 2 | Admin | Nhấn "Thêm nhân viên", nhập thông tin: họ tên, email, vai trò. |
| | 3 | Hệ thống | Tạo tài khoản nhân viên (`POST /staff/`), gửi email thông báo với mật khẩu tạm thời. |
| | 4 | Nhân viên mới | Đăng nhập lần đầu, được yêu cầu đổi mật khẩu. |
| **Luồng rẽ nhánh** | 2a | Admin | Chỉnh sửa thông tin nhân viên hiện có (`PUT /staff/{id}`). |
| | 2b | Admin | Vô hiệu hóa hoặc xóa tài khoản nhân viên (`DELETE /staff/{id}`). |
| | 3a | Hệ thống | Email đã tồn tại trong hệ thống, hiển thị lỗi trùng lặp. |

| Các yêu cầu đặc biệt | — Nhân viên bị xóa không thể đăng nhập nhưng lịch sử hoạt động vẫn được lưu.<br>— Có thể phân quyền chi tiết (view-only, reply, manage) cho từng nhân viên. |
|---|---|
| **Hậu điều kiện** | — Tài khoản nhân viên được tạo/cập nhật/xóa, phản ánh ngay trong hệ thống. |
| **Điểm mở rộng** | — Phân công hội thoại cho nhân viên (UC-11). |

---

### UC-31 — Tùy chỉnh giao diện widget

**Bảng X.X** Mô tả use case "Tùy chỉnh giao diện widget"

| Mã Use case | UC-31 | Tên Use case | Tùy chỉnh giao diện widget |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin thay đổi màu sắc, logo, vị trí và kiểu dáng của cửa sổ chat widget nhúng trên website để phù hợp với nhận diện thương hiệu. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Appearance. | | |
| **Tiền điều kiện** | Admin đã đăng nhập. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Appearance, xem bản xem trước (preview) widget hiện tại. |
| | 2 | Admin | Thay đổi: màu chủ đạo, màu nền, font chữ, vị trí (trái/phải), kích thước. |
| | 3 | Admin | Tải lên logo tùy chỉnh nếu muốn. |
| | 4 | Hệ thống | Cập nhật preview real-time theo từng thay đổi. |
| | 5 | Admin | Nhấn "Lưu" (`PUT /settings/widget`). |
| | 6 | Hệ thống | Lưu cấu hình, widget trên website cập nhật ngay lập tức. |
| **Luồng rẽ nhánh** | 2a | Admin | Khôi phục cài đặt mặc định. |

| Các yêu cầu đặc biệt | — Preview phải phản ánh chính xác giao diện widget trên môi trường thực.<br>— Hỗ trợ chọn màu bằng color picker hoặc nhập mã hex. |
|---|---|
| **Hậu điều kiện** | — Giao diện widget được cập nhật trên tất cả website đã nhúng mã. |
| **Điểm mở rộng** | — Thiết lập thông tin tổ chức và widget (UC-24). |

---

### UC-32 — Cấu hình toàn hệ thống

**Bảng X.X** Mô tả use case "Cấu hình toàn hệ thống"

| Mã Use case | UC-32 | Tên Use case | Cấu hình toàn hệ thống |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Admin thiết lập các thông số kỹ thuật và chính sách áp dụng cho toàn bộ hệ thống: giới hạn tin nhắn, timeout phiên, các tính năng bật/tắt. | | |
| **Sự kiện kích hoạt** | Admin truy cập Settings → Global Config. | | |
| **Tiền điều kiện** | Admin đã đăng nhập với quyền Super Admin. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Settings → Global Config, xem các thông số hiện tại (`GET /global-config`). |
| | 2 | Admin | Thay đổi các thông số: giới hạn rate, timeout, toggle tính năng. |
| | 3 | Admin | Lưu thay đổi (`PUT /global-config`). |
| | 4 | Hệ thống | Áp dụng cấu hình mới ngay lập tức cho toàn hệ thống. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Thông số vượt ngưỡng cho phép, hiển thị cảnh báo trước khi lưu. |

| Các yêu cầu đặc biệt | — Thay đổi cấu hình Global phải được ghi audit log.<br>— Một số thông số yêu cầu restart service để có hiệu lực. |
|---|---|
| **Hậu điều kiện** | — Cấu hình hệ thống được cập nhật và áp dụng. |
| **Điểm mở rộng** | — Không có. |

---

### UC-33 — Xem tài liệu hướng dẫn

**Bảng X.X** Mô tả use case "Xem tài liệu hướng dẫn"

| Mã Use case | UC-33 | Tên Use case | Xem tài liệu hướng dẫn |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên | | |
| **Mô tả** | Admin và Nhân viên đọc tài liệu hướng dẫn sử dụng hệ thống được tích hợp trực tiếp trong ứng dụng, mà không cần rời khỏi giao diện. | | |
| **Sự kiện kích hoạt** | Người dùng nhấn biểu tượng "Trợ giúp" hoặc truy cập trang Docs từ menu. | | |
| **Tiền điều kiện** | Người dùng đã đăng nhập. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Nhấn vào biểu tượng trợ giúp hoặc vào menu Docs. |
| | 2 | Hệ thống | Hiển thị danh sách tài liệu hướng dẫn theo chủ đề. |
| | 3 | Admin / Nhân viên | Chọn chủ đề cần đọc (VD: "Cài đặt Facebook", "Quản lý Knowledge Base"). |
| | 4 | Hệ thống | Hiển thị nội dung tài liệu với định dạng Markdown, hình ảnh minh họa. |
| **Luồng rẽ nhánh** | 3a | Admin / Nhân viên | Tìm kiếm từ khóa trong tài liệu. |

| Các yêu cầu đặc biệt | — Tài liệu hỗ trợ hiển thị Markdown đầy đủ (heading, bảng, code block).<br>— Nội dung tài liệu được cập nhật theo phiên bản hệ thống. |
|---|---|
| **Hậu điều kiện** | — Người dùng có thể tự hỗ trợ và sử dụng hệ thống hiệu quả hơn. |
| **Điểm mở rộng** | — Hướng dẫn cài đặt ban đầu (UC-34). |

---

### UC-34 — Hướng dẫn cài đặt ban đầu

**Bảng X.X** Mô tả use case "Hướng dẫn cài đặt ban đầu"

| Mã Use case | UC-34 | Tên Use case | Hướng dẫn cài đặt ban đầu |
|---|---|---|---|
| **Đối tượng** | Admin | | |
| **Mô tả** | Khi Admin lần đầu sử dụng hệ thống, Setup Guide dẫn dắt từng bước thiết lập cần thiết: cấu hình API Key AI, thêm tài liệu KB, kết nối kênh, nhúng widget. | | |
| **Sự kiện kích hoạt** | Admin đăng nhập lần đầu hoặc truy cập trang Settings → Setup Guide. | | |
| **Tiền điều kiện** | Admin đã đăng nhập lần đầu, chưa hoàn thành các bước cài đặt cơ bản. | | |

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Phát hiện tài khoản mới chưa cài đặt, hiển thị trang Setup Guide. |
| | 2 | Hệ thống | Hiển thị danh sách bước cần thực hiện với trạng thái hoàn thành/chưa hoàn thành. |
| | 3 | Admin | Làm theo từng bước: Cấu hình AI (UC-27) → Thêm KB (UC-19) → Kết nối kênh (UC-28) → Nhúng widget (UC-24). |
| | 4 | Hệ thống | Đánh dấu từng bước là "Hoàn thành" sau khi Admin thực hiện xong. |
| | 5 | Hệ thống | Khi tất cả bước hoàn thành, hiển thị thông báo chúc mừng và chuyển đến Dashboard. |
| **Luồng rẽ nhánh** | 3a | Admin | Bỏ qua một bước, vẫn có thể tiếp tục với các bước còn lại và quay lại sau. |

| Các yêu cầu đặc biệt | — Mỗi bước phải có liên kết trực tiếp đến trang cài đặt tương ứng.<br>— Tiến trình cài đặt được lưu và không bị mất khi thoát. |
|---|---|
| **Hậu điều kiện** | — Hệ thống chatbot sẵn sàng hoạt động đầy đủ cho tổ chức. |
| **Điểm mở rộng** | — Tất cả use case trong nhóm Cài đặt (UC-24 đến UC-31). |

---

## 6. Tóm tắt phân bổ Use Case theo Tác nhân

| Nhóm chức năng | Use Case | Khách hàng | Admin | Nhân viên |
|---|---|:---:|:---:|:---:|
| Xác thực & Tài khoản | UC-01 Đăng nhập | | ✓ | ✓ |
| | UC-02 Đăng ký | | ✓ | |
| | UC-03 Đặt lại mật khẩu | | ✓ | ✓ |
| | UC-04 Cập nhật hồ sơ | | ✓ | ✓ |
| | UC-05 Chọn tổ chức | | ✓ | |
| Tương tác Chatbot | UC-06 Chat qua Widget | ✓ | | |
| | UC-07 Nhắn tin Messenger | ✓ | | |
| | UC-08 Yêu cầu hỗ trợ NV | ✓ | | |
| | UC-09 Đánh giá CSAT | ✓ | | |
| Quản lý Hội thoại | UC-10 Xem hội thoại | | ✓ | ✓ |
| | UC-11 Xử lý hội thoại | | ✓ | ✓ |
| | UC-12 Trả lời khách | | | ✓ |
| Liên hệ & Sản phẩm | UC-13 Quản lý liên hệ | | ✓ | ✓ |
| | UC-14 Xác nhận liên hệ | | ✓ | ✓ |
| | UC-15 Xem sản phẩm | | ✓ | ✓ |
| | UC-16 Đồng bộ sản phẩm | | ✓ | |
| | UC-17 Thuộc tính sản phẩm | | ✓ | |
| Cơ sở Tri thức & AI | UC-18 Quản lý tài liệu KB | | ✓ | |
| | UC-19 Tải tài liệu lên | | ✓ | |
| | UC-20 Thu thập từ website | | ✓ | |
| | UC-21 Báo cáo & Phân tích | | ✓ | |
| | UC-22 Trợ lý AI quản trị | | ✓ | |
| | UC-23 Duyệt FAQ | | ✓ | |
| Cài đặt & Cấu hình | UC-24 Cài đặt tổ chức | | ✓ | |
| | UC-25 Quản lý Prompt | | ✓ | |
| | UC-26 Câu trả lời mẫu | | ✓ | ✓ |
| | UC-27 Cấu hình API Key AI | | ✓ | |
| | UC-28 Kết nối Facebook | | ✓ | |
| | UC-29 Đồng bộ đơn hàng | | ✓ | |
| | UC-30 Quản lý tài khoản NV | | ✓ | |
| | UC-31 Tùy chỉnh giao diện | | ✓ | |
| | UC-32 Cấu hình hệ thống | | ✓ | |
| | UC-33 Tài liệu hướng dẫn | | ✓ | ✓ |
| | UC-34 Setup Guide | | ✓ | |
