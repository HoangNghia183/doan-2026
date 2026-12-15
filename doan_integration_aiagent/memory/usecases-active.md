# Bảng Mô Tả Chi Tiết Use Case

---

### UC-01 — Đăng nhập hệ thống

```plantuml
@startuml UC01_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Đăng nhập hệ thống" {
  (Nhập thông tin xác thực) as UC01a
  (Kiểm tra và xác thực) as UC01b
  (Chuyển hướng Dashboard) as UC01c
}

User --> UC01a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đăng nhập hệ thống"

| Mã Use case | UC-01 | Tên Use case | Đăng nhập hệ thống |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép Admin hoặc Nhân viên nhập thông tin xác thực (email và mật khẩu) để truy cập vào hệ thống quản trị chatbot. |||
| **Sự kiện kích hoạt chức năng** | Người dùng truy cập trang đăng nhập hoặc hết phiên làm việc. |||
| **Tiền điều kiện** | — Người dùng đã có tài khoản trong hệ thống.<br>— Người dùng có kết nối Internet. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang đăng nhập của hệ thống. |
| | 2 | Hệ thống | Hiển thị form đăng nhập với các trường email, mật khẩu. |
| | 3 | Admin / Nhân viên | Nhập email và mật khẩu, nhấn nút "Đăng nhập". |
| | 4 | Hệ thống | Kiểm tra thông tin xác thực trong cơ sở dữ liệu. |
| | 5 | Hệ thống | Xác thực thành công, chuyển hướng đến trang Dashboard. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu email hoặc mật khẩu không đúng định dạng, hiển thị lỗi ngay trên form. |
| | 4a | Hệ thống | Nếu thông tin xác thực sai, hiển thị thông báo "Sai email hoặc mật khẩu". |
| | 4b | Hệ thống | Nếu tài khoản bị khóa, hiển thị thông báo tương ứng và kết thúc use case. |

| Các yêu cầu đặc biệt | — Mật khẩu phải được mã hóa, không truyền dưới dạng văn bản thường.<br>— Hỗ trợ giao diện trên mọi thiết bị (responsive). |
|---|---|
| **Hậu điều kiện** | — Người dùng được xác thực và truy cập được trang quản trị. |
| **Điểm mở rộng** | — Đặt lại mật khẩu (UC-03) khi người dùng quên mật khẩu.<br>— Cập nhật hồ sơ cá nhân (UC-04) sau khi đăng nhập thành công. |

---

### UC-02 — Đăng ký tài khoản

```plantuml
@startuml UC02_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Đăng ký tài khoản" {
  (Nhập thông tin đăng ký) as UC02a
  (Kiểm tra hợp lệ) as UC02b
  (Tạo tài khoản mới) as UC02c
}

AD --> UC02a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đăng ký tài khoản"

| Mã Use case | UC-02 | Tên Use case | Đăng ký tài khoản |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin tạo tài khoản mới trong hệ thống bằng cách cung cấp thông tin cơ bản (email, mật khẩu, họ tên). |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang đăng ký hoặc chọn tạo tài khoản mới. |||
| **Tiền điều kiện** | — Người thực hiện chưa có tài khoản hoặc là Admin đang tạo tài khoản cho nhân viên.<br>— Có kết nối Internet. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang đăng ký, nhập thông tin: email, mật khẩu, họ tên. |
| | 2 | Hệ thống | Kiểm tra định dạng và tính hợp lệ của dữ liệu nhập vào. |
| | 3 | Admin | Xác nhận thông tin và nhấn "Đăng ký". |
| | 4 | Hệ thống | Tạo tài khoản mới trong cơ sở dữ liệu. |
| | 5 | Hệ thống | Thông báo đăng ký thành công, chuyển hướng đến trang đăng nhập. |
| **Luồng rẽ nhánh** | 1a | Hệ thống | Nếu email đã tồn tại, hiển thị lỗi "Email đã được sử dụng". |
| | 2a | Hệ thống | Nếu mật khẩu không đủ độ phức tạp (< 8 ký tự), hiển thị cảnh báo. |

| Các yêu cầu đặc biệt | — Mật khẩu phải có ít nhất 8 ký tự, bao gồm chữ hoa, chữ thường và số.<br>— Email phải là địa chỉ hợp lệ và duy nhất trong hệ thống. |
|---|---|
| **Hậu điều kiện** | — Tài khoản mới được tạo trong cơ sở dữ liệu với trạng thái kích hoạt. |
| **Điểm mở rộng** | — Đăng nhập (UC-01) sau khi đăng ký thành công. |

---

### UC-03 — Đặt lại mật khẩu

```plantuml
@startuml UC03_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Đặt lại mật khẩu" {
  (Yêu cầu đặt lại) as UC03a
  (Gửi email khôi phục) as UC03b
  (Nhập mật khẩu mới) as UC03c

  UC03a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC03a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đặt lại mật khẩu"

| Mã Use case | UC-03 | Tên Use case | Đặt lại mật khẩu |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép người dùng yêu cầu đặt lại mật khẩu khi quên thông tin đăng nhập. Hệ thống gửi liên kết khôi phục đến email đã đăng ký. |||
| **Sự kiện kích hoạt chức năng** | Người dùng nhấn "Quên mật khẩu" trên trang đăng nhập. |||
| **Tiền điều kiện** | — Người dùng đã có tài khoản với email hợp lệ trong hệ thống.<br>— Có kết nối Internet và quyền truy cập email. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Nhấn "Quên mật khẩu" trên trang đăng nhập. |
| | 2 | Hệ thống | Hiển thị form nhập địa chỉ email. |
| | 3 | Admin / Nhân viên | Nhập email và xác nhận. |
| | 4 | Hệ thống | Kiểm tra email trong cơ sở dữ liệu, gửi liên kết đặt lại mật khẩu qua email. |
| | 5 | Admin / Nhân viên | Mở email, nhấn liên kết đặt lại mật khẩu. |
| | 6 | Hệ thống | Hiển thị form nhập mật khẩu mới và xác nhận mật khẩu. |
| | 7 | Admin / Nhân viên | Nhập mật khẩu mới và xác nhận. |
| | 8 | Hệ thống | Cập nhật mật khẩu mới, thông báo thành công, chuyển đến trang đăng nhập. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | Nếu email không tồn tại, hiển thị thông báo "Không tìm thấy tài khoản". |
| | 5a | Hệ thống | Nếu liên kết đã hết hạn (> 1 giờ), yêu cầu gửi lại liên kết mới. |
| | 7a | Hệ thống | Nếu mật khẩu mới không đủ mạnh, hiển thị cảnh báo và yêu cầu nhập lại. |

| Các yêu cầu đặc biệt | — Liên kết đặt lại mật khẩu chỉ có hiệu lực trong 1 giờ.<br>— Mỗi liên kết chỉ sử dụng được một lần. |
|---|---|
| **Hậu điều kiện** | — Mật khẩu được cập nhật thành công.<br>— Tất cả phiên đăng nhập cũ bị vô hiệu hóa. |
| **Điểm mở rộng** | — Đăng nhập (UC-01) sau khi đặt lại mật khẩu. |

---

### UC-04 — Cập nhật hồ sơ cá nhân

```plantuml
@startuml UC04_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Cập nhật hồ sơ cá nhân" {
  (Chỉnh sửa thông tin) as UC04a
  (Thay đổi mật khẩu) as UC04b

  UC04a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC04a
User --> UC04b
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Cập nhật hồ sơ cá nhân"

| Mã Use case | UC-04 | Tên Use case | Cập nhật hồ sơ cá nhân |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép người dùng đã đăng nhập chỉnh sửa thông tin cá nhân (họ tên, ảnh đại diện) hoặc thay đổi mật khẩu tài khoản. |||
| **Sự kiện kích hoạt chức năng** | Người dùng truy cập trang "Hồ sơ cá nhân" từ menu cài đặt. |||
| **Tiền điều kiện** | Người dùng đã đăng nhập thành công vào hệ thống. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Vào menu Cài đặt → Hồ sơ, xem thông tin hiện tại. |
| | 2 | Hệ thống | Hiển thị form với thông tin cá nhân hiện tại (tên, email, ảnh). |
| | 3 | Admin / Nhân viên | Chỉnh sửa thông tin mong muốn và nhấn "Lưu". |
| | 4 | Hệ thống | Cập nhật thông tin vào cơ sở dữ liệu. |
| | 5 | Hệ thống | Hiển thị thông báo "Cập nhật thành công". |
| **Luồng rẽ nhánh** | 3a | Admin / Nhân viên | Chọn thay đổi mật khẩu, nhập mật khẩu cũ và mật khẩu mới. |
| | 3a-1 | Hệ thống | Kiểm tra mật khẩu cũ, nếu sai hiển thị lỗi "Mật khẩu hiện tại không đúng". |

| Các yêu cầu đặc biệt | — Email không được thay đổi (chỉ đọc).<br>— Thay đổi mật khẩu yêu cầu xác nhận mật khẩu cũ. |
|---|---|
| **Hậu điều kiện** | — Thông tin cá nhân được cập nhật và hiển thị ngay lập tức. |
| **Điểm mở rộng** | — Không có. |

---

### UC-05 — Chọn tổ chức để quản lý

```plantuml
@startuml UC05_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Chọn tổ chức để quản lý" {
  (Hiển thị danh sách tổ chức) as UC05a
  (Chọn tổ chức) as UC05b
  (Thiết lập ngữ cảnh) as UC05c

  UC05a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC05a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Chọn tổ chức để quản lý"

| Mã Use case | UC-05 | Tên Use case | Chọn tổ chức để quản lý |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin chọn một tổ chức cụ thể để làm việc. Mọi thao tác quản lý sau đó đều thuộc phạm vi tổ chức đã chọn. |||
| **Sự kiện kích hoạt chức năng** | Admin đăng nhập thành công nhưng chưa chọn tổ chức, hoặc muốn chuyển sang tổ chức khác. |||
| **Tiền điều kiện** | — Admin đã đăng nhập thành công.<br>— Admin có quyền quản lý ít nhất một tổ chức. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Phát hiện chưa chọn tổ chức, chuyển hướng đến trang chọn tổ chức. |
| | 2 | Hệ thống | Hiển thị danh sách các tổ chức mà Admin có quyền quản lý. |
| | 3 | Admin | Chọn một tổ chức từ danh sách. |
| | 4 | Hệ thống | Lưu lựa chọn, cập nhật ngữ cảnh toàn ứng dụng. |
| | 5 | Hệ thống | Chuyển hướng đến Dashboard của tổ chức đã chọn. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu Admin chỉ quản lý một tổ chức, tự động chọn và bỏ qua bước 3. |
| | 2b | Hệ thống | Nếu Admin chưa thuộc tổ chức nào, hiển thị thông báo liên hệ quản trị viên cấp cao. |

| Các yêu cầu đặc biệt | — Admin có thể đổi tổ chức bất kỳ lúc nào từ thanh điều hướng. |
|---|---|
| **Hậu điều kiện** | — Ngữ cảnh tổ chức được thiết lập cho toàn bộ phiên làm việc. |
| **Điểm mở rộng** | — Không có. |

---

### UC-06 — Chat với chatbot AI

```plantuml
@startuml UC06_PhanRa
left to right direction
skinparam packageStyle rectangle

:Khách hàng: as KH

rectangle "Chat với chatbot AI" {
  (Mở widget chat) as UC06a
  (Gửi câu hỏi) as UC06b
  (Nhận câu trả lời AI) as UC06c
  (Yêu cầu hỗ trợ NV) as UC08
  (Đánh giá hội thoại) as UC09

  UC08 .> UC06b : <<extends>>
  UC09 .> UC06b : <<extends>>
}

KH --> UC06a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Chat với chatbot AI"

| Mã Use case | UC-06 | Tên Use case | Chat với chatbot AI |
|---|---|---|---|
| **Đối tượng** | Khách hàng |||
| **Mô tả** | Use case này cho phép khách hàng tương tác trực tiếp với chatbot AI thông qua widget nhúng trên website, đặt câu hỏi và nhận câu trả lời tự động dựa trên cơ sở tri thức. |||
| **Sự kiện kích hoạt chức năng** | Khách hàng nhấn vào biểu tượng chat trên website. |||
| **Tiền điều kiện** | — Widget chatbot đã được nhúng vào website.<br>— Chatbot ở trạng thái hoạt động. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Nhấn vào biểu tượng chat trên website. |
| | 2 | Hệ thống | Mở cửa sổ chat, khởi tạo hội thoại mới. |
| | 3 | Hệ thống | Hiển thị tin nhắn chào mừng. |
| | 4 | Khách hàng | Nhập câu hỏi vào ô chat và nhấn "Gửi". |
| | 5 | Hệ thống (AI) | Truy vấn cơ sở tri thức, kết hợp ngữ cảnh để sinh câu trả lời. |
| | 6 | Hệ thống | Hiển thị câu trả lời theo thời gian thực. |
| | 7 | Khách hàng | Đọc câu trả lời, tiếp tục đặt câu hỏi mới (lặp lại từ bước 4). |
| **Luồng rẽ nhánh** | 5a | Hệ thống | Nếu không tìm thấy thông tin phù hợp, chatbot trả lời chung và gợi ý liên hệ nhân viên. |
| | 5b | Hệ thống | Nếu phát hiện ý định cần hỗ trợ nhân viên, kích hoạt UC-08. |
| | 4a | Hệ thống | Nếu không kết nối được hệ thống, hiển thị thông báo lỗi kết nối. |

| Các yêu cầu đặc biệt | — Câu trả lời phải hiển thị nhanh (< 500ms đến ký tự đầu tiên).<br>— Giao diện responsive trên mọi thiết bị. |
|---|---|
| **Hậu điều kiện** | — Hội thoại được lưu vào cơ sở dữ liệu với đầy đủ lịch sử tin nhắn. |
| **Điểm mở rộng** | — Yêu cầu hỗ trợ nhân viên (UC-08).<br>— Đánh giá hội thoại (UC-09) sau khi kết thúc. |

---

### UC-07 — Nhắn tin qua Facebook Messenger

```plantuml
@startuml UC07_PhanRa
left to right direction
skinparam packageStyle rectangle

:Khách hàng: as KH
:Facebook: as FB

rectangle "Nhắn tin qua Facebook Messenger" {
  (Gửi tin nhắn đến Fanpage) as UC07a
  (Xử lý và trả lời tự động) as UC07b

  UC07a .> (Kết nối Facebook) : <<include>>
}

KH --> UC07a
FB --> UC07a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Nhắn tin qua Facebook Messenger"

| Mã Use case | UC-07 | Tên Use case | Nhắn tin qua Facebook Messenger |
|---|---|---|---|
| **Đối tượng** | Khách hàng |||
| **Mô tả** | Use case này cho phép khách hàng gửi tin nhắn đến Fanpage Facebook của doanh nghiệp và nhận câu trả lời tự động từ chatbot AI qua Messenger. |||
| **Sự kiện kích hoạt chức năng** | Khách hàng gửi tin nhắn đến Fanpage trên Facebook Messenger. |||
| **Tiền điều kiện** | — Admin đã kết nối Fanpage với hệ thống (UC-28).<br>— Kênh Facebook đang hoạt động. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Gửi tin nhắn đến Fanpage trên Facebook Messenger. |
| | 2 | Facebook | Chuyển tiếp tin nhắn đến hệ thống chatbot. |
| | 3 | Hệ thống | Nhận và xác thực tin nhắn. |
| | 4 | Hệ thống | Tìm hoặc tạo mới hồ sơ khách hàng. |
| | 5 | Hệ thống (AI) | Xử lý tin nhắn và sinh câu trả lời dựa trên cơ sở tri thức. |
| | 6 | Hệ thống | Gửi câu trả lời lại cho khách hàng qua Messenger. |
| | 7 | Khách hàng | Nhận câu trả lời và có thể tiếp tục nhắn tin. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu tin nhắn không hợp lệ, từ chối xử lý. |
| | 6a | Hệ thống | Nếu gửi tin nhắn thất bại, ghi nhận lỗi và thử lại. |

| Các yêu cầu đặc biệt | — Xử lý tin nhắn nhanh (< 5 giây).<br>— Hỗ trợ xử lý nhiều tin nhắn đồng thời. |
|---|---|
| **Hậu điều kiện** | — Hội thoại được lưu với kênh nguồn là "Facebook".<br>— Khách hàng được tạo/cập nhật trong danh sách liên hệ. |
| **Điểm mở rộng** | — Yêu cầu hỗ trợ nhân viên (UC-08).<br>— Xác nhận thông tin liên hệ (UC-14). |

---

### UC-08 — Yêu cầu hỗ trợ từ nhân viên

```plantuml
@startuml UC08_PhanRa
left to right direction
skinparam packageStyle rectangle

:Khách hàng: as KH

rectangle "Yêu cầu hỗ trợ từ nhân viên" {
  (Kích hoạt chuyển tiếp) as UC08a
  (Thông báo nhân viên) as UC08b
  (Tiếp nhận hội thoại) as UC08c

  UC08a .> (Chat với chatbot AI) : <<include>>
}

KH --> UC08a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Yêu cầu hỗ trợ từ nhân viên"

| Mã Use case | UC-08 | Tên Use case | Yêu cầu hỗ trợ từ nhân viên |
|---|---|---|---|
| **Đối tượng** | Khách hàng |||
| **Mô tả** | Use case này cho phép chuyển hội thoại từ chatbot sang nhân viên hỗ trợ trực tiếp khi chatbot không giải quyết được vấn đề của khách hàng. |||
| **Sự kiện kích hoạt chức năng** | — Khách hàng nhấn nút "Gặp nhân viên" trong giao diện chat.<br>— Chatbot tự động phát hiện cần chuyển tiếp. |||
| **Tiền điều kiện** | — Khách hàng đang có hội thoại hoạt động với chatbot. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Khách hàng | Nhấn nút "Gặp nhân viên" hoặc chatbot tự kích hoạt chuyển tiếp. |
| | 2 | Hệ thống | Thay đổi trạng thái hội thoại sang "đang chờ". |
| | 3 | Hệ thống | Thông báo cho khách hàng rằng đang kết nối với nhân viên. |
| | 4 | Hệ thống | Thông báo đến Admin/Nhân viên về hội thoại mới cần xử lý. |
| | 5 | Nhân viên | Nhận hội thoại qua UC-11 (phân công hoặc tự tiếp nhận). |
| | 6 | Hệ thống | Cập nhật trạng thái, thông báo cho khách hàng đã có nhân viên phụ trách. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | Nếu không có nhân viên online, thông báo thời gian chờ ước tính. |
| | 2a | Hệ thống | Nếu khách hàng hủy yêu cầu trong khi chờ, trả về trạng thái chat với bot. |

| Các yêu cầu đặc biệt | — Thời gian phản hồi tối đa từ nhân viên nên dưới 5 phút.<br>— Nhân viên phải thấy đầy đủ lịch sử hội thoại trước khi tiếp nhận. |
|---|---|
| **Hậu điều kiện** | — Hội thoại được chuyển sang chế độ hỗ trợ trực tiếp.<br>— Chatbot ngừng tự động trả lời cho hội thoại này. |
| **Điểm mở rộng** | — Đánh giá hội thoại (UC-09) sau khi nhân viên kết thúc hỗ trợ. |

---

### UC-09 — Đánh giá hội thoại (CSAT)

```plantuml
@startuml UC09_PhanRa
left to right direction
skinparam packageStyle rectangle

:Khách hàng: as KH

rectangle "Đánh giá hội thoại CSAT" {
  (Hiển thị form đánh giá) as UC09a
  (Chấm điểm và nhận xét) as UC09b
  (Lưu kết quả đánh giá) as UC09c

  UC09a .> (Chat với chatbot AI) : <<include>>
}

KH --> UC09b
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đánh giá hội thoại (CSAT)"

| Mã Use case | UC-09 | Tên Use case | Đánh giá hội thoại (CSAT) |
|---|---|---|---|
| **Đối tượng** | Khách hàng |||
| **Mô tả** | Use case này cho phép khách hàng đánh giá chất lượng hỗ trợ sau khi hội thoại kết thúc, bao gồm chấm điểm sao và viết nhận xét. Kết quả dùng để đo hiệu quả chatbot và nhân viên. |||
| **Sự kiện kích hoạt chức năng** | Hội thoại được đóng bởi nhân viên hoặc tự động sau thời gian chờ. |||
| **Tiền điều kiện** | — Hội thoại đã kết thúc.<br>— Tính năng đánh giá CSAT được kích hoạt trong cấu hình tổ chức. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Khi hội thoại đóng, hiển thị form đánh giá với thang điểm 1–5 sao. |
| | 2 | Khách hàng | Chọn số sao và nhập nhận xét (tùy chọn). |
| | 3 | Khách hàng | Nhấn "Gửi đánh giá". |
| | 4 | Hệ thống | Lưu kết quả đánh giá vào cơ sở dữ liệu. |
| | 5 | Hệ thống | Hiển thị thông báo "Cảm ơn đánh giá của bạn". |
| **Luồng rẽ nhánh** | 1a | Khách hàng | Bỏ qua form đánh giá (đóng cửa sổ). Hệ thống ghi nhận là "không đánh giá". |

| Các yêu cầu đặc biệt | — Form đánh giá chỉ xuất hiện một lần sau khi hội thoại kết thúc.<br>— Kết quả CSAT được tổng hợp trong báo cáo phân tích (UC-21). |
|---|---|
| **Hậu điều kiện** | — Điểm CSAT được lưu và gắn với hội thoại, nhân viên và kênh tương ứng. |
| **Điểm mở rộng** | — Xem báo cáo CSAT (UC-21). |

---

### UC-10 — Xem và theo dõi hội thoại

```plantuml
@startuml UC10_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xem và theo dõi hội thoại" {
  (Xem danh sách hội thoại) as UC10a
  (Lọc theo trạng thái/kênh) as UC10b
  (Xem chi tiết lịch sử) as UC10c

  UC10a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC10a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xem và theo dõi hội thoại"

| Mã Use case | UC-10 | Tên Use case | Xem và theo dõi hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép Admin và Nhân viên xem danh sách hội thoại, lọc theo trạng thái/kênh/thời gian, và xem chi tiết lịch sử tin nhắn của từng hội thoại. |||
| **Sự kiện kích hoạt chức năng** | Người dùng truy cập trang "Hội thoại" từ menu điều hướng. |||
| **Tiền điều kiện** | — Người dùng đã đăng nhập và chọn tổ chức.<br>— Có ít nhất một hội thoại trong hệ thống. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Hội thoại từ menu điều hướng. |
| | 2 | Hệ thống | Hiển thị danh sách hội thoại với phân trang. |
| | 3 | Admin / Nhân viên | Áp dụng bộ lọc: trạng thái (mở/đang chờ/đã giải quyết), kênh (widget/Facebook), nhân viên phụ trách. |
| | 4 | Admin / Nhân viên | Nhấn vào một hội thoại để xem chi tiết. |
| | 5 | Hệ thống | Hiển thị toàn bộ lịch sử tin nhắn theo thứ tự thời gian. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu không có hội thoại nào, hiển thị trạng thái trống "Chưa có hội thoại". |
| | 3a | Hệ thống | Kết quả bộ lọc trống, hiển thị thông báo tương ứng. |

| Các yêu cầu đặc biệt | — Danh sách cập nhật theo thời gian thực.<br>— Nhân viên chỉ thấy hội thoại được phân công cho mình. |
|---|---|
| **Hậu điều kiện** | — Người dùng nắm được trạng thái các hội thoại cần xử lý. |
| **Điểm mở rộng** | — Xử lý hội thoại (UC-11): phân công, đóng hội thoại từ giao diện xem. |

---

### UC-11 — Xử lý hội thoại

```plantuml
@startuml UC11_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xử lý hội thoại" {
  (Phân công hội thoại) as UC11a
  (Đóng hội thoại) as UC11b
  (Mở lại hội thoại) as UC11c

  UC11a .> (Xem và theo dõi hội thoại) : <<include>>
}

User --> UC11a
User --> UC11b
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xử lý hội thoại"

| Mã Use case | UC-11 | Tên Use case | Xử lý hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép Admin hoặc Nhân viên thực hiện các thao tác quản lý hội thoại: phân công cho nhân viên, đánh dấu đã giải quyết, hoặc mở lại hội thoại đã đóng. |||
| **Sự kiện kích hoạt chức năng** | Người dùng chọn thao tác trên một hội thoại từ danh sách hoặc giao diện chi tiết. |||
| **Tiền điều kiện** | — Người dùng đã đăng nhập và có quyền quản lý hội thoại.<br>— Hội thoại cần xử lý đang tồn tại trong hệ thống. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính (Phân công)** | 1 | Admin | Chọn hội thoại từ danh sách, nhấn "Phân công". |
| | 2 | Hệ thống | Hiển thị danh sách nhân viên có sẵn để phân công. |
| | 3 | Admin | Chọn nhân viên phù hợp. |
| | 4 | Hệ thống | Cập nhật người phụ trách cho hội thoại. |
| | 5 | Hệ thống | Thông báo cho nhân viên được phân công. |
| **Luồng sự kiện chính (Đóng)** | 1 | Admin / Nhân viên | Nhấn "Đánh dấu đã giải quyết" trên hội thoại. |
| | 2 | Hệ thống | Cập nhật trạng thái hội thoại thành "đã giải quyết". |
| | 3 | Hệ thống | Kích hoạt luồng đánh giá CSAT (UC-09) cho khách hàng. |
| **Luồng rẽ nhánh** | 3a | Admin | Hủy phân công hoặc đổi người phụ trách. |
| | 1b | Admin | Mở lại hội thoại đã đóng, thay đổi trạng thái sang "mở". |

| Các yêu cầu đặc biệt | — Lịch sử thay đổi trạng thái phải được ghi lại.<br>— Nhân viên chỉ có thể tự phân công hoặc bị Admin phân công. |
|---|---|
| **Hậu điều kiện** | — Trạng thái hội thoại được cập nhật, phản ánh ngay trên giao diện. |
| **Điểm mở rộng** | — Trả lời khách trong hội thoại được giao (UC-12). |

---

### UC-12 — Trả lời khách trong hội thoại được giao

```plantuml
@startuml UC12_PhanRa
left to right direction
skinparam packageStyle rectangle

:Nhân viên: as NV

rectangle "Trả lời khách trong hội thoại" {
  (Xem hội thoại được giao) as UC12a
  (Gửi tin nhắn cho khách) as UC12b
  (Sử dụng câu trả lời mẫu) as UC12c

  UC12a .> (Xem và theo dõi hội thoại) : <<include>>
  UC12c .> UC12b : <<extends>>
}

NV --> UC12a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Trả lời khách trong hội thoại được giao"

| Mã Use case | UC-12 | Tên Use case | Trả lời khách trong hội thoại được giao |
|---|---|---|---|
| **Đối tượng** | Nhân viên |||
| **Mô tả** | Use case này cho phép Nhân viên xem hội thoại được giao và gửi tin nhắn trực tiếp cho khách hàng. Chatbot tạm ngừng hoạt động trong hội thoại này. |||
| **Sự kiện kích hoạt chức năng** | Nhân viên nhận thông báo hội thoại mới được phân công, hoặc truy cập trang hỗ trợ khách. |||
| **Tiền điều kiện** | — Nhân viên đã đăng nhập.<br>— Có ít nhất một hội thoại được phân công cho Nhân viên. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Nhân viên | Truy cập trang hỗ trợ khách, xem danh sách hội thoại được giao. |
| | 2 | Hệ thống | Hiển thị danh sách hội thoại đang chờ xử lý. |
| | 3 | Nhân viên | Chọn hội thoại, đọc lịch sử tin nhắn để hiểu ngữ cảnh. |
| | 4 | Nhân viên | Nhập tin nhắn phản hồi (hoặc chọn câu trả lời mẫu từ UC-26). |
| | 5 | Hệ thống | Gửi tin nhắn đến khách hàng. |
| | 6 | Khách hàng | Nhận tin nhắn trực tiếp từ nhân viên trong cửa sổ chat. |
| | 7 | Nhân viên | Tiếp tục trao đổi hoặc đóng hội thoại khi giải quyết xong (UC-11). |
| **Luồng rẽ nhánh** | 3a | Nhân viên | Sử dụng tính năng gợi ý câu trả lời từ AI. |
| | 5a | Hệ thống | Nếu khách hàng không còn trực tuyến, tin nhắn được lưu và hiển thị khi khách quay lại. |

| Các yêu cầu đặc biệt | — Giao diện hiển thị đầy đủ lịch sử chat kể cả phần chatbot đã trả lời.<br>— Hỗ trợ gõ nhanh câu trả lời mẫu. |
|---|---|
| **Hậu điều kiện** | — Tin nhắn được lưu vào hội thoại và gửi thành công cho khách hàng. |
| **Điểm mở rộng** | — Sử dụng câu trả lời mẫu (UC-26). |

---

### UC-13 — Quản lý danh sách liên hệ

```plantuml
@startuml UC13_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Quản lý danh sách liên hệ" {
  (Xem danh sách liên hệ) as UC13a
  (Thêm mới liên hệ) as UC13b
  (Chỉnh sửa liên hệ) as UC13c
  (Xóa liên hệ) as UC13d

  UC13a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC13a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Quản lý danh sách liên hệ"

| Mã Use case | UC-13 | Tên Use case | Quản lý danh sách liên hệ |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép xem, tìm kiếm, thêm mới, chỉnh sửa và xóa thông tin liên hệ của khách hàng. Liên hệ có thể được tạo tự động từ hội thoại hoặc nhập thủ công. |||
| **Sự kiện kích hoạt chức năng** | Người dùng truy cập trang "Liên hệ" từ menu điều hướng. |||
| **Tiền điều kiện** | Người dùng đã đăng nhập và chọn tổ chức. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Liên hệ, hệ thống hiển thị danh sách liên hệ. |
| | 2 | Admin / Nhân viên | Tìm kiếm liên hệ theo tên, SĐT hoặc email. |
| | 3 | Admin / Nhân viên | Nhấn "Thêm mới" để tạo liên hệ mới. |
| | 4 | Hệ thống | Hiển thị form nhập thông tin liên hệ. |
| | 5 | Admin / Nhân viên | Nhập thông tin và nhấn "Lưu". |
| | 6 | Hệ thống | Lưu liên hệ vào cơ sở dữ liệu, hiển thị trong danh sách. |
| **Luồng rẽ nhánh** | 5a | Admin / Nhân viên | Chỉnh sửa liên hệ hiện có. |
| | 5b | Admin | Xóa liên hệ, yêu cầu xác nhận trước khi xóa. |
| | 2a | Hệ thống | Nếu không tìm thấy liên hệ, hiển thị gợi ý tạo mới. |

| Các yêu cầu đặc biệt | — SĐT và email phải được kiểm tra định dạng trước khi lưu.<br>— Xóa liên hệ không xóa lịch sử hội thoại liên quan. |
|---|---|
| **Hậu điều kiện** | — Thông tin liên hệ được lưu/cập nhật/xóa trong cơ sở dữ liệu. |
| **Điểm mở rộng** | — Xác nhận thông tin liên hệ từ hội thoại (UC-14). |

---

### UC-14 — Xác nhận thông tin liên hệ từ hội thoại

```plantuml
@startuml UC14_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xác nhận thông tin liên hệ" {
  (Trích xuất SĐT/email từ hội thoại) as UC14a
  (Duyệt và xác nhận thông tin) as UC14b

  UC14a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC14b
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xác nhận thông tin liên hệ từ hội thoại"

| Mã Use case | UC-14 | Tên Use case | Xác nhận thông tin liên hệ từ hội thoại |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép hệ thống tự động nhận diện SĐT và email khách hàng đề cập trong hội thoại. Admin/Nhân viên duyệt và xác nhận để lưu vào hồ sơ liên hệ. |||
| **Sự kiện kích hoạt chức năng** | Hệ thống phát hiện thông tin liên hệ tiềm năng trong tin nhắn của khách hàng. |||
| **Tiền điều kiện** | — Chatbot đã xử lý hội thoại và phát hiện thông tin liên hệ. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Hệ thống | Sau khi xử lý tin nhắn, AI phân tích và trích xuất SĐT/email từ nội dung. |
| | 2 | Hệ thống | Tạo đề xuất xác nhận thông tin liên hệ cho hội thoại đó. |
| | 3 | Admin / Nhân viên | Xem thông báo liên hệ cần xác nhận trong giao diện. |
| | 4 | Admin / Nhân viên | Kiểm tra thông tin và nhấn "Xác nhận". |
| | 5 | Hệ thống | Cập nhật thông tin liên hệ đã xác nhận vào cơ sở dữ liệu. |
| **Luồng rẽ nhánh** | 4a | Admin / Nhân viên | Bỏ qua nếu thông tin không chính xác hoặc trùng lặp. |
| | 4b | Admin / Nhân viên | Chỉnh sửa thông tin trước khi xác nhận. |

| Các yêu cầu đặc biệt | — Hệ thống chỉ đề xuất, không tự động lưu thông tin chưa được duyệt.<br>— Bảo vệ thông tin cá nhân theo quy định. |
|---|---|
| **Hậu điều kiện** | — Thông tin liên hệ được gắn với hồ sơ khách hàng và hội thoại tương ứng. |
| **Điểm mở rộng** | — Quản lý danh sách liên hệ (UC-13). |

---

### UC-15 — Xem danh sách và chi tiết sản phẩm

```plantuml
@startuml UC15_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xem danh sách và chi tiết sản phẩm" {
  (Duyệt danh sách sản phẩm) as UC15a
  (Xem chi tiết sản phẩm) as UC15b
  (Tìm kiếm sản phẩm) as UC15c

  UC15a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC15a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xem danh sách và chi tiết sản phẩm"

| Mã Use case | UC-15 | Tên Use case | Xem danh sách và chi tiết sản phẩm |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép duyệt danh mục sản phẩm của tổ chức, xem thông tin chi tiết từng sản phẩm bao gồm biến thể, giá, tồn kho và thuộc tính tùy chỉnh. |||
| **Sự kiện kích hoạt chức năng** | Người dùng truy cập trang "Sản phẩm" từ menu điều hướng. |||
| **Tiền điều kiện** | — Người dùng đã đăng nhập.<br>— Đã thực hiện đồng bộ sản phẩm ít nhất một lần (UC-16). |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Truy cập trang Sản phẩm. |
| | 2 | Hệ thống | Hiển thị danh sách sản phẩm có phân trang và tìm kiếm. |
| | 3 | Admin / Nhân viên | Nhấn vào sản phẩm cần xem chi tiết. |
| | 4 | Hệ thống | Hiển thị đầy đủ thông tin sản phẩm và các biến thể. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu chưa có sản phẩm, gợi ý thực hiện đồng bộ (UC-16). |
| | 3a | Admin / Nhân viên | Tìm kiếm sản phẩm theo tên hoặc mã SKU. |

| Các yêu cầu đặc biệt | — Hiển thị hình ảnh sản phẩm rõ nét.<br>— Thông tin giá và tồn kho phải được cập nhật sau mỗi lần đồng bộ. |
|---|---|
| **Hậu điều kiện** | — Người dùng có thể xem đầy đủ thông tin sản phẩm phục vụ tư vấn khách hàng. |
| **Điểm mở rộng** | — Đồng bộ sản phẩm (UC-16).<br>— Định nghĩa thuộc tính tùy chỉnh (UC-17). |

---

### UC-16 — Đồng bộ sản phẩm từ hệ thống e-commerce

```plantuml
@startuml UC16_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Đồng bộ sản phẩm" {
  (Kích hoạt đồng bộ) as UC16a
  (Lấy dữ liệu từ e-commerce) as UC16b
  (Lập chỉ mục sản phẩm) as UC16c

  UC16a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC16a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đồng bộ sản phẩm từ hệ thống e-commerce"

| Mã Use case | UC-16 | Tên Use case | Đồng bộ sản phẩm từ hệ thống e-commerce |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin kéo dữ liệu sản phẩm từ hệ thống thương mại điện tử ngoài (Shopify, WooCommerce…) vào hệ thống để chatbot có thể tư vấn sản phẩm. |||
| **Sự kiện kích hoạt chức năng** | Admin nhấn "Đồng bộ ngay" hoặc lịch đồng bộ tự động kích hoạt. |||
| **Tiền điều kiện** | — Admin đã cấu hình thông tin kết nối đến hệ thống e-commerce.<br>— Hệ thống e-commerce đang hoạt động và có thể truy cập. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào trang Đồng bộ sản phẩm, nhấn "Đồng bộ ngay". |
| | 2 | Hệ thống | Bắt đầu quá trình đồng bộ chạy nền. |
| | 3 | Hệ thống | Lấy danh sách sản phẩm và biến thể từ hệ thống e-commerce. |
| | 4 | Hệ thống | So sánh với dữ liệu hiện có, thêm mới hoặc cập nhật sản phẩm. |
| | 5 | Hệ thống | Lập chỉ mục sản phẩm mới để chatbot có thể tìm kiếm. |
| | 6 | Hệ thống | Hiển thị kết quả: số sản phẩm đã thêm/cập nhật. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Nếu hệ thống e-commerce trả lỗi, ghi nhận và thông báo cho Admin. |
| | 4a | Hệ thống | Nếu lỗi một phần, tiếp tục xử lý các sản phẩm còn lại và báo cáo lỗi. |

| Các yêu cầu đặc biệt | — Quá trình đồng bộ chạy nền, không ảnh hưởng đến hiệu năng hệ thống.<br>— Hỗ trợ lịch đồng bộ tự động. |
|---|---|
| **Hậu điều kiện** | — Dữ liệu sản phẩm được cập nhật trong cơ sở dữ liệu.<br>— Chatbot có thể tư vấn sản phẩm với thông tin mới nhất. |
| **Điểm mở rộng** | — Cấu hình đồng bộ đơn hàng (UC-29). |

---

### UC-17 — Định nghĩa thuộc tính sản phẩm tùy chỉnh

```plantuml
@startuml UC17_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Định nghĩa thuộc tính sản phẩm" {
  (Thêm thuộc tính mới) as UC17a
  (Gán giá trị thuộc tính) as UC17b
  (Chỉnh sửa/xóa thuộc tính) as UC17c

  UC17a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC17a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Định nghĩa thuộc tính sản phẩm tùy chỉnh"

| Mã Use case | UC-17 | Tên Use case | Định nghĩa thuộc tính sản phẩm tùy chỉnh |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin thêm các trường thông tin đặc thù cho sản phẩm (màu sắc, chất liệu, xuất xứ…) ngoài các trường mặc định của hệ thống. |||
| **Sự kiện kích hoạt chức năng** | Admin vào trang cấu hình thuộc tính sản phẩm. |||
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào trang Định nghĩa thuộc tính, xem danh sách thuộc tính hiện có. |
| | 2 | Admin | Nhấn "Thêm thuộc tính", nhập tên trường và kiểu dữ liệu (văn bản/số/đúng-sai). |
| | 3 | Hệ thống | Lưu định nghĩa thuộc tính mới vào cơ sở dữ liệu. |
| | 4 | Admin | Gán giá trị cho thuộc tính này trên từng sản phẩm. |
| **Luồng rẽ nhánh** | 2a | Admin | Xóa hoặc chỉnh sửa thuộc tính đã có. |

| Các yêu cầu đặc biệt | — Thuộc tính tùy chỉnh được hiển thị trong kết quả tìm kiếm của chatbot.<br>— Hỗ trợ nhiều loại dữ liệu: văn bản, số, đúng/sai, danh sách. |
|---|---|
| **Hậu điều kiện** | — Thuộc tính mới được áp dụng cho tất cả sản phẩm trong tổ chức. |
| **Điểm mở rộng** | — Xem chi tiết sản phẩm (UC-15). |

---

### UC-18 — Quản lý tài liệu trong cơ sở tri thức

```plantuml
@startuml UC18_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Quản lý tài liệu cơ sở tri thức" {
  (Xem danh sách tài liệu) as UC18a
  (Chỉnh sửa tài liệu) as UC18b
  (Xóa tài liệu) as UC18c
  (Tải tài liệu lên) as UC19
  (Thu thập từ website) as UC20
  (Duyệt gợi ý FAQ) as UC23

  UC19 .> UC18a : <<extends>>
  UC20 .> UC18a : <<extends>>
  UC23 .> UC18a : <<extends>>
  UC18a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC18a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Quản lý tài liệu trong cơ sở tri thức"

| Mã Use case | UC-18 | Tên Use case | Quản lý tài liệu trong cơ sở tri thức |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin quản lý kho tài liệu tri thức của chatbot: xem danh sách, chỉnh sửa nội dung, phân loại và xóa tài liệu không còn phù hợp. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang "Cơ sở tri thức" từ menu điều hướng. |||
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức.<br>— Đã có ít nhất một tài liệu trong hệ thống. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Cơ sở tri thức. |
| | 2 | Hệ thống | Hiển thị danh sách tài liệu với thẻ phân loại, ngày cập nhật, kích thước. |
| | 3 | Admin | Nhấn vào tài liệu để chỉnh sửa nội dung hoặc thẻ phân loại. |
| | 4 | Hệ thống | Mở hộp thoại chỉnh sửa, hiển thị nội dung hiện tại. |
| | 5 | Admin | Thực hiện thay đổi và nhấn "Lưu". |
| | 6 | Hệ thống | Cập nhật tài liệu và lập chỉ mục lại để chatbot sử dụng nội dung mới. |
| **Luồng rẽ nhánh** | 5a | Admin | Xóa tài liệu, yêu cầu xác nhận trước khi xóa. |
| | 5b | Admin | Thêm hoặc sửa thẻ phân loại. |
| | 2a | Hệ thống | Lọc tài liệu theo thẻ phân loại hoặc từ khóa tìm kiếm. |

| Các yêu cầu đặc biệt | — Cập nhật chỉ mục sau mỗi lần chỉnh sửa để chatbot dùng thông tin mới nhất.<br>— Hỗ trợ phân loại tài liệu theo chủ đề. |
|---|---|
| **Hậu điều kiện** | — Tài liệu được cập nhật trong cơ sở dữ liệu.<br>— Chatbot sử dụng nội dung mới trong các hội thoại tiếp theo. |
| **Điểm mở rộng** | — Tải tài liệu lên (UC-19).<br>— Thu thập nội dung từ website (UC-20). |

---

### UC-19 — Tải tài liệu lên cơ sở tri thức

```plantuml
@startuml UC19_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Tải tài liệu lên cơ sở tri thức" {
  (Chọn file tải lên) as UC19a
  (Trích xuất và chia nhỏ nội dung) as UC19b
  (Lập chỉ mục nội dung) as UC19c

  UC19a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC19a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Tải tài liệu lên cơ sở tri thức"

| Mã Use case | UC-19 | Tên Use case | Tải tài liệu lên cơ sở tri thức |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin tải lên các file văn bản (PDF, DOCX, TXT) để hệ thống phân tích, chia nhỏ nội dung và đưa vào cơ sở tri thức, giúp chatbot trả lời dựa trên nội dung tài liệu. |||
| **Sự kiện kích hoạt chức năng** | Admin nhấn "Tải lên tài liệu" trên trang Cơ sở tri thức. |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— File tài liệu sẵn sàng trên máy tính. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Nhấn "Tải lên tài liệu", chọn file từ máy tính. |
| | 2 | Hệ thống | Kiểm tra định dạng và kích thước file. |
| | 3 | Admin | Nhập thông tin bổ sung (tiêu đề, mô tả, thẻ phân loại), xác nhận tải lên. |
| | 4 | Hệ thống | Lưu file và bắt đầu xử lý: trích xuất văn bản, chia thành đoạn nhỏ. |
| | 5 | Hệ thống | Lập chỉ mục nội dung để chatbot có thể tìm kiếm. |
| | 6 | Hệ thống | Hiển thị trạng thái "Đã xử lý thành công", tài liệu xuất hiện trong danh sách. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | File không đúng định dạng, hiển thị lỗi. |
| | 2b | Hệ thống | File quá lớn (> 50MB), yêu cầu chia nhỏ. |
| | 5a | Hệ thống | Lỗi trong quá trình xử lý, ghi nhận và thông báo cho Admin. |

| Các yêu cầu đặc biệt | — Hỗ trợ xử lý nhiều file cùng lúc.<br>— Hiển thị tiến trình xử lý theo thời gian thực.<br>— Hỗ trợ tiếng Việt. |
|---|---|
| **Hậu điều kiện** | — Tài liệu được lập chỉ mục trong cơ sở dữ liệu.<br>— Chatbot có thể truy vấn nội dung tài liệu ngay lập tức. |
| **Điểm mở rộng** | — Quản lý tài liệu (UC-18) để chỉnh sửa sau khi tải lên. |

---

### UC-20 — Thu thập nội dung từ website

```plantuml
@startuml UC20_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Thu thập nội dung từ website" {
  (Nhập URL) as UC20a
  (Thu thập nội dung) as UC20b
  (Lập chỉ mục nội dung) as UC20c

  UC20a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC20a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Thu thập nội dung từ website"

| Mã Use case | UC-20 | Tên Use case | Thu thập nội dung từ website |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin nhập URL của trang web, hệ thống tự động thu thập và trích xuất nội dung văn bản để đưa vào cơ sở tri thức. |||
| **Sự kiện kích hoạt chức năng** | Admin chọn "Thu thập từ website" trên trang Cơ sở tri thức. |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— URL cần thu thập là website công khai, có thể truy cập. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Nhập URL cần thu thập, cấu hình độ sâu và tùy chọn. |
| | 2 | Hệ thống | Bắt đầu quá trình thu thập chạy nền. |
| | 3 | Hệ thống | Truy cập URL, trích xuất nội dung văn bản, lọc bỏ mã nguồn trang. |
| | 4 | Hệ thống | Chia nhỏ nội dung và lập chỉ mục vào cơ sở tri thức. |
| | 5 | Hệ thống | Thông báo hoàn thành, hiển thị số trang/nội dung đã thu thập. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | URL không truy cập được hoặc website chặn thu thập, thông báo lỗi. |
| | 3b | Hệ thống | Nội dung trang là hình ảnh hoặc video, bỏ qua và ghi nhận. |

| Các yêu cầu đặc biệt | — Tuân thủ quy tắc robots.txt của website mục tiêu.<br>— Giới hạn tốc độ thu thập để không ảnh hưởng đến website đích. |
|---|---|
| **Hậu điều kiện** | — Nội dung website được lưu vào cơ sở tri thức và chatbot có thể tham chiếu. |
| **Điểm mở rộng** | — Quản lý tài liệu (UC-18). |

---

### UC-21 — Xem báo cáo và phân tích

```plantuml
@startuml UC21_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Xem báo cáo và phân tích" {
  (Xem tổng quan Dashboard) as UC21a
  (Lọc theo thời gian) as UC21b
  (Xem chi tiết từng tab) as UC21c
  (Xuất báo cáo) as UC21d

  UC21a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC21a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xem báo cáo và phân tích"

| Mã Use case | UC-21 | Tên Use case | Xem báo cáo và phân tích |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin theo dõi các chỉ số hoạt động của hệ thống qua bảng điều khiển phân tích: số hội thoại, hiệu quả chatbot, hiệu suất nhân viên, phân tích kênh và chi phí AI. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang "Phân tích" từ menu điều hướng. |||
| **Tiền điều kiện** | — Admin đã đăng nhập và chọn tổ chức.<br>— Hệ thống đã có đủ dữ liệu hội thoại để phân tích. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Phân tích. |
| | 2 | Hệ thống | Hiển thị tổng quan: tổng hội thoại, tỷ lệ giải quyết, điểm CSAT trung bình. |
| | 3 | Admin | Chọn khoảng thời gian lọc (hôm nay/tuần/tháng/tùy chỉnh). |
| | 4 | Admin | Xem các tab chi tiết: Xu hướng, Kênh, Hiệu suất AI, Nhân viên, Chi phí. |
| | 5 | Hệ thống | Hiển thị biểu đồ và bảng số liệu tương ứng với từng tab. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Nếu chưa có dữ liệu, hiển thị "Chưa có dữ liệu". |

| Các yêu cầu đặc biệt | — Dữ liệu phân tích phải chính xác và cập nhật (độ trễ < 5 phút).<br>— Hỗ trợ xuất báo cáo ra định dạng CSV hoặc Excel. |
|---|---|
| **Hậu điều kiện** | — Admin nắm được hiệu quả hoạt động và có cơ sở ra quyết định cải thiện. |
| **Điểm mở rộng** | — Hỏi trợ lý AI quản trị (UC-22) để phân tích sâu hơn. |

---

### UC-22 — Đặt câu hỏi cho trợ lý AI quản trị

```plantuml
@startuml UC22_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Đặt câu hỏi cho trợ lý AI quản trị" {
  (Nhập câu hỏi) as UC22a
  (Nhận phân tích AI) as UC22b
  (Xuất báo cáo) as UC22c

  UC22a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC22a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Đặt câu hỏi cho trợ lý AI quản trị"

| Mã Use case | UC-22 | Tên Use case | Đặt câu hỏi cho trợ lý AI quản trị |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin tương tác với trợ lý AI tích hợp để hỏi về dữ liệu hệ thống bằng ngôn ngữ tự nhiên, nhận cảnh báo bất thường và xuất báo cáo. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang "Trợ lý AI quản trị" hoặc nhận thông báo cảnh báo bất thường. |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Đã cấu hình kết nối AI (UC-27). |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Trợ lý AI quản trị. |
| | 2 | Admin | Nhập câu hỏi (VD: "Hội thoại nào có CSAT thấp nhất tuần này?"). |
| | 3 | Hệ thống (AI) | Phân tích câu hỏi, truy vấn dữ liệu hệ thống. |
| | 4 | Hệ thống | Trả về câu trả lời với số liệu, biểu đồ hoặc danh sách. |
| | 5 | Admin | Xem kết quả, đặt câu hỏi tiếp theo hoặc yêu cầu xuất báo cáo. |
| **Luồng rẽ nhánh** | 1a | Hệ thống | Hiển thị cảnh báo bất thường tự động khi phát hiện chỉ số bất thường. |
| | 5a | Admin | Yêu cầu xuất báo cáo, tải về file Excel/PDF. |

| Các yêu cầu đặc biệt | — Phản hồi nhanh theo thời gian thực.<br>— AI phải có khả năng diễn giải dữ liệu theo ngữ cảnh tổ chức cụ thể. |
|---|---|
| **Hậu điều kiện** | — Admin nhận được thông tin/phân tích cần thiết để ra quyết định. |
| **Điểm mở rộng** | — Xem báo cáo và phân tích (UC-21). |

---

### UC-23 — Duyệt gợi ý FAQ từ hội thoại thực

```plantuml
@startuml UC23_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Duyệt gợi ý FAQ" {
  (Xem danh sách FAQ đề xuất) as UC23a
  (Phê duyệt FAQ) as UC23b
  (Bỏ qua FAQ) as UC23c

  UC23a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC23a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Duyệt gợi ý FAQ từ hội thoại thực"

| Mã Use case | UC-23 | Tên Use case | Duyệt gợi ý FAQ từ hội thoại thực |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép hệ thống AI phân tích lịch sử hội thoại để đề xuất các câu hỏi thường gặp. Admin duyệt và phê duyệt để bổ sung vào cơ sở tri thức. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang "Gợi ý FAQ" hoặc hệ thống tự động phân tích theo lịch. |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Hệ thống đã có đủ lịch sử hội thoại để phân tích. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Gợi ý FAQ. |
| | 2 | Hệ thống | Hiển thị danh sách FAQ được đề xuất, kèm tần suất xuất hiện và ngữ cảnh. |
| | 3 | Admin | Xem chi tiết một gợi ý FAQ, đánh giá tính phù hợp. |
| | 4 | Admin | Nhấn "Phê duyệt", nội dung được thêm vào cơ sở tri thức. |
| **Luồng rẽ nhánh** | 4a | Admin | Nhấn "Bỏ qua", gợi ý bị ẩn và không xuất hiện lại. |
| | 3a | Admin | Chỉnh sửa nội dung FAQ trước khi phê duyệt. |

| Các yêu cầu đặc biệt | — AI phải tổng hợp các câu hỏi tương tự thành một FAQ chung.<br>— Hiển thị tần suất và ví dụ hội thoại liên quan để Admin đánh giá. |
|---|---|
| **Hậu điều kiện** | — FAQ được duyệt tự động bổ sung vào cơ sở tri thức, cải thiện chatbot. |
| **Điểm mở rộng** | — Quản lý tài liệu (UC-18). |

---

### UC-24 — Thiết lập thông tin tổ chức và widget

```plantuml
@startuml UC24_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Thiết lập tổ chức và widget" {
  (Cập nhật thông tin tổ chức) as UC24a
  (Cấu hình widget) as UC24b
  (Lấy mã nhúng) as UC24c
  (Tùy chỉnh giao diện widget) as UC31

  UC31 .> UC24b : <<extends>>
  UC24a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC24a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Thiết lập thông tin tổ chức và widget"

| Mã Use case | UC-24 | Tên Use case | Thiết lập thông tin tổ chức và widget |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin cấu hình thông tin tổ chức (tên, logo, múi giờ) và thiết lập cơ bản cho widget chatbot nhúng vào website khách hàng. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Thông tin chung. |||
| **Tiền điều kiện** | Admin đã đăng nhập và chọn tổ chức. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Tổ chức, xem thông tin hiện tại. |
| | 2 | Admin | Cập nhật tên tổ chức, logo, múi giờ hoạt động. |
| | 3 | Hệ thống | Lưu thông tin tổ chức vào cơ sở dữ liệu. |
| | 4 | Admin | Cấu hình Widget: đặt tên chatbot, slogan, ngôn ngữ mặc định. |
| | 5 | Hệ thống | Lưu cấu hình widget. |
| | 6 | Hệ thống | Hiển thị mã nhúng Widget để Admin sao chép vào website. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Tên tổ chức để trống, hiển thị lỗi. |

| Các yêu cầu đặc biệt | — Thay đổi thông tin tổ chức phản ánh ngay lập tức trên widget.<br>— Mã nhúng hoạt động trên mọi website bằng một dòng mã. |
|---|---|
| **Hậu điều kiện** | — Thông tin tổ chức được lưu và hiển thị trên widget. |
| **Điểm mở rộng** | — Tùy chỉnh giao diện widget (UC-31). |

---

### UC-25 — Quản lý mẫu prompt cho chatbot

```plantuml
@startuml UC25_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Quản lý mẫu prompt" {
  (Tạo prompt mới) as UC25a
  (AI sinh prompt tự động) as UC25b
  (Kích hoạt prompt) as UC25c

  UC25b .> UC25a : <<extends>>
  UC25a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC25a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Quản lý mẫu prompt cho chatbot"

| Mã Use case | UC-25 | Tên Use case | Quản lý mẫu prompt cho chatbot |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin tạo và chỉnh sửa prompt hệ thống để điều chỉnh phong cách, ngữ điệu và phạm vi trả lời của chatbot. Hệ thống hỗ trợ AI tự động tạo prompt theo mô tả. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Prompt. |||
| **Tiền điều kiện** | Admin đã đăng nhập và có quyền quản lý chatbot. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Prompt, xem danh sách prompt hiện có. |
| | 2 | Admin | Nhấn "Tạo prompt mới", nhập nội dung hoặc mô tả yêu cầu. |
| | 3a | Admin | (Tùy chọn) Nhấn "AI tạo prompt", mô tả bằng ngôn ngữ tự nhiên. |
| | 3b | Hệ thống (AI) | Sinh nội dung prompt tự động dựa trên mô tả. |
| | 4 | Admin | Xem lại, chỉnh sửa nếu cần, nhấn "Lưu". |
| | 5 | Admin | Kích hoạt prompt làm prompt mặc định cho chatbot. |
| **Luồng rẽ nhánh** | 4a | Admin | Chỉnh sửa prompt đã tồn tại. |
| | 4b | Admin | Xóa prompt không dùng. |

| Các yêu cầu đặc biệt | — Prompt hỗ trợ biến động để chèn thông tin tổ chức tự động.<br>— Có thể thử nghiệm prompt ngay trong giao diện trước khi kích hoạt. |
|---|---|
| **Hậu điều kiện** | — Prompt được kích hoạt, chatbot sử dụng prompt mới cho tất cả hội thoại tiếp theo. |
| **Điểm mở rộng** | — Không có. |

---

### UC-26 — Quản lý câu trả lời mẫu

```plantuml
@startuml UC26_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Quản lý câu trả lời mẫu" {
  (Tạo câu trả lời mẫu) as UC26a
  (Sử dụng câu trả lời mẫu) as UC26b

  UC26a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC26a
NV --> UC26b
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Quản lý câu trả lời mẫu"

| Mã Use case | UC-26 | Tên Use case | Quản lý câu trả lời mẫu |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép Admin tạo các câu trả lời soạn sẵn. Nhân viên sử dụng khi hỗ trợ khách hàng để phản hồi nhanh và đồng nhất hơn. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập Cài đặt → Câu trả lời mẫu, hoặc Nhân viên nhập ký tự "/" trong ô chat. |||
| **Tiền điều kiện** | Người dùng đã đăng nhập. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính (Quản lý)** | 1 | Admin | Vào Cài đặt → Câu trả lời mẫu, xem danh sách mẫu. |
| | 2 | Admin | Nhấn "Thêm mới", nhập tiêu đề và nội dung câu trả lời. |
| | 3 | Hệ thống | Lưu câu trả lời mẫu vào cơ sở dữ liệu. |
| **Luồng sự kiện chính (Sử dụng)** | 1 | Nhân viên | Đang chat với khách, nhập "/" trong ô soạn thảo. |
| | 2 | Hệ thống | Hiển thị danh sách câu trả lời mẫu phù hợp. |
| | 3 | Nhân viên | Chọn câu trả lời phù hợp, nội dung tự động điền vào ô chat. |
| | 4 | Nhân viên | Chỉnh sửa nếu cần và gửi. |
| **Luồng rẽ nhánh** | 2a | Admin | Chỉnh sửa hoặc xóa câu trả lời mẫu đã có. |

| Các yêu cầu đặc biệt | — Tìm kiếm câu trả lời mẫu theo từ khóa theo thời gian thực khi nhập "/". |
|---|---|
| **Hậu điều kiện** | — Câu trả lời mẫu được lưu và sẵn sàng sử dụng cho toàn bộ nhân viên. |
| **Điểm mở rộng** | — Trả lời khách trong hội thoại (UC-12). |

---

### UC-27 — Cấu hình API Key cho AI

```plantuml
@startuml UC27_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Cấu hình API Key cho AI" {
  (Nhập API Key) as UC27a
  (Kiểm tra kết nối) as UC27b
  (Lưu cấu hình) as UC27c

  UC27a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC27a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Cấu hình API Key cho AI"

| Mã Use case | UC-27 | Tên Use case | Cấu hình API Key cho AI |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin nhập và quản lý khóa kết nối (API Key) của các nhà cung cấp AI (OpenAI, Google Gemini…). Hệ thống kiểm tra tính hợp lệ trước khi lưu. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → API Key AI. |||
| **Tiền điều kiện** | Admin đã đăng nhập và có API Key từ nhà cung cấp AI. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → API Key AI, xem danh sách nhà cung cấp. |
| | 2 | Admin | Chọn nhà cung cấp, nhập API Key và các thông số (mô hình AI, mức độ sáng tạo). |
| | 3 | Admin | Nhấn "Kiểm tra kết nối". |
| | 4 | Hệ thống | Gọi thử đến nhà cung cấp AI, trả về trạng thái kết nối. |
| | 5 | Admin | Xác nhận lưu cấu hình. |
| | 6 | Hệ thống | Lưu cấu hình, chatbot sử dụng nhà cung cấp mới cho các hội thoại tiếp theo. |
| **Luồng rẽ nhánh** | 4a | Hệ thống | API Key không hợp lệ hoặc hết hạn mức, hiển thị thông báo lỗi cụ thể. |
| | 2a | Admin | Xóa hoặc cập nhật API Key đã lưu. |

| Các yêu cầu đặc biệt | — API Key phải được mã hóa trước khi lưu vào cơ sở dữ liệu.<br>— Không hiển thị API Key dạng văn bản thường trong giao diện. |
|---|---|
| **Hậu điều kiện** | — Chatbot sử dụng API Key mới cho tất cả hội thoại tiếp theo. |
| **Điểm mở rộng** | — Xem báo cáo chi phí AI (UC-21). |

---

### UC-28 — Kết nối và cấu hình Facebook Fanpage

```plantuml
@startuml UC28_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD
:Facebook: as FB

rectangle "Kết nối Facebook Fanpage" {
  (Nhập thông tin Fanpage) as UC28a
  (Cấu hình Webhook) as UC28b
  (Xác minh và kích hoạt) as UC28c
  (Đồng bộ đơn hàng) as UC29

  UC29 .> UC28a : <<extends>>
  UC28a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC28a
FB --> UC28c
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Kết nối và cấu hình Facebook Fanpage"

| Mã Use case | UC-28 | Tên Use case | Kết nối và cấu hình Facebook Fanpage |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin liên kết Facebook Fanpage với hệ thống chatbot để nhận và tự động trả lời tin nhắn qua Messenger. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Kênh → Facebook và nhấn "Kết nối". |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Admin có quyền quản trị Fanpage Facebook muốn kết nối. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Kênh, chọn Facebook Fanpage. |
| | 2 | Admin | Nhập mã truy cập trang (Page Access Token) và mã định danh trang (Page ID). |
| | 3 | Admin | Cấu hình địa chỉ Webhook (hệ thống cung cấp sẵn) vào Facebook. |
| | 4 | Facebook | Gửi yêu cầu xác minh đến hệ thống. |
| | 5 | Hệ thống | Xác minh và trả về mã xác nhận cho Facebook. |
| | 6 | Admin | Lưu cấu hình kết nối. |
| | 7 | Hệ thống | Kiểm tra mã truy cập, kích hoạt kênh Facebook. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Mã truy cập không hợp lệ hoặc hết hạn, hiển thị hướng dẫn tạo mã mới. |
| | 5a | Hệ thống | Mã xác minh không khớp, từ chối xác minh. |

| Các yêu cầu đặc biệt | — Sử dụng mã truy cập dài hạn.<br>— Hướng dẫn từng bước cài đặt trong giao diện cho Admin. |
|---|---|
| **Hậu điều kiện** | — Kênh Facebook được kích hoạt, chatbot bắt đầu nhận và xử lý tin nhắn Messenger. |
| **Điểm mở rộng** | — Nhắn tin qua Facebook Messenger (UC-07). |

---

### UC-29 — Cấu hình và đồng bộ đơn hàng

```plantuml
@startuml UC29_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Cấu hình và đồng bộ đơn hàng" {
  (Nhập thông tin kết nối) as UC29a
  (Đồng bộ đơn hàng) as UC29b
  (Tra cứu đơn hàng) as UC29c

  UC29a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC29a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Cấu hình và đồng bộ đơn hàng"

| Mã Use case | UC-29 | Tên Use case | Cấu hình và đồng bộ đơn hàng |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin kết nối hệ thống đơn hàng từ nền tảng thương mại điện tử, cấu hình lịch đồng bộ tự động và tra cứu lịch sử đơn hàng. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Đồng bộ đơn hàng. |||
| **Tiền điều kiện** | — Admin đã đăng nhập.<br>— Hệ thống e-commerce có hỗ trợ truy vấn đơn hàng. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Đồng bộ đơn hàng, xem cấu hình hiện tại. |
| | 2 | Admin | Nhập địa chỉ kết nối và khóa truy cập, chọn tần suất đồng bộ. |
| | 3 | Admin | Nhấn "Lưu cấu hình". |
| | 4 | Admin | Nhấn "Đồng bộ ngay" để thực hiện đồng bộ thủ công. |
| | 5 | Hệ thống | Kéo dữ liệu đơn hàng từ hệ thống e-commerce, lưu vào cơ sở dữ liệu. |
| | 6 | Admin | Tra cứu đơn hàng cụ thể trong danh sách. |
| **Luồng rẽ nhánh** | 3a | Hệ thống | Không kết nối được hệ thống e-commerce, hiển thị lỗi kết nối. |
| | 5a | Hệ thống | Lỗi một phần, ghi nhận và tiếp tục với đơn hàng tiếp theo. |

| Các yêu cầu đặc biệt | — Hỗ trợ lịch đồng bộ tự động theo tần suất cấu hình.<br>— Chatbot có thể tra cứu đơn hàng theo mã đơn hoặc SĐT khách hàng. |
|---|---|
| **Hậu điều kiện** | — Dữ liệu đơn hàng được cập nhật và chatbot có thể tra cứu khi khách hỏi. |
| **Điểm mở rộng** | — Đồng bộ sản phẩm (UC-16). |

---

### UC-30 — Quản lý tài khoản nhân viên

```plantuml
@startuml UC30_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Quản lý tài khoản nhân viên" {
  (Thêm nhân viên mới) as UC30a
  (Chỉnh sửa thông tin NV) as UC30b
  (Vô hiệu hóa tài khoản) as UC30c

  UC30a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC30a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Quản lý tài khoản nhân viên"

| Mã Use case | UC-30 | Tên Use case | Quản lý tài khoản nhân viên |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin thêm mới, chỉnh sửa thông tin và vô hiệu hóa tài khoản nhân viên trong tổ chức. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Quản lý nhân viên. |||
| **Tiền điều kiện** | Admin đã đăng nhập với vai trò Admin. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Nhân viên, xem danh sách nhân viên. |
| | 2 | Admin | Nhấn "Thêm nhân viên", nhập thông tin: họ tên, email, vai trò. |
| | 3 | Hệ thống | Tạo tài khoản nhân viên, gửi email thông báo với mật khẩu tạm thời. |
| | 4 | Nhân viên mới | Đăng nhập lần đầu, được yêu cầu đổi mật khẩu. |
| **Luồng rẽ nhánh** | 2a | Admin | Chỉnh sửa thông tin nhân viên hiện có. |
| | 2b | Admin | Vô hiệu hóa hoặc xóa tài khoản nhân viên. |
| | 3a | Hệ thống | Email đã tồn tại trong hệ thống, hiển thị lỗi trùng lặp. |

| Các yêu cầu đặc biệt | — Nhân viên bị xóa không thể đăng nhập nhưng lịch sử hoạt động vẫn được lưu.<br>— Có thể phân quyền chi tiết cho từng nhân viên. |
|---|---|
| **Hậu điều kiện** | — Tài khoản nhân viên được tạo/cập nhật/xóa, phản ánh ngay trong hệ thống. |
| **Điểm mở rộng** | — Phân công hội thoại cho nhân viên (UC-11). |

---

### UC-31 — Tùy chỉnh giao diện widget

```plantuml
@startuml UC31_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Tùy chỉnh giao diện widget" {
  (Thay đổi màu sắc/vị trí) as UC31a
  (Tải lên logo tùy chỉnh) as UC31b
  (Xem trước giao diện) as UC31c

  UC31a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC31a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Tùy chỉnh giao diện widget"

| Mã Use case | UC-31 | Tên Use case | Tùy chỉnh giao diện widget |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin thay đổi màu sắc, logo, vị trí và kiểu dáng của cửa sổ chat widget để phù hợp với nhận diện thương hiệu. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Giao diện. |||
| **Tiền điều kiện** | Admin đã đăng nhập. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Giao diện, xem bản xem trước widget hiện tại. |
| | 2 | Admin | Thay đổi: màu chủ đạo, màu nền, phông chữ, vị trí (trái/phải), kích thước. |
| | 3 | Admin | Tải lên logo tùy chỉnh nếu muốn. |
| | 4 | Hệ thống | Cập nhật bản xem trước theo thời gian thực theo từng thay đổi. |
| | 5 | Admin | Nhấn "Lưu". |
| | 6 | Hệ thống | Lưu cấu hình, widget trên website cập nhật ngay lập tức. |
| **Luồng rẽ nhánh** | 2a | Admin | Khôi phục cài đặt mặc định. |

| Các yêu cầu đặc biệt | — Bản xem trước phải phản ánh chính xác giao diện widget trên môi trường thực.<br>— Hỗ trợ chọn màu trực quan hoặc nhập mã màu. |
|---|---|
| **Hậu điều kiện** | — Giao diện widget được cập nhật trên tất cả website đã nhúng mã. |
| **Điểm mở rộng** | — Thiết lập thông tin tổ chức và widget (UC-24). |

---

### UC-32 — Cấu hình toàn hệ thống

```plantuml
@startuml UC32_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Cấu hình toàn hệ thống" {
  (Xem thông số hiện tại) as UC32a
  (Thay đổi thông số) as UC32b
  (Áp dụng cấu hình) as UC32c

  UC32a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC32a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Cấu hình toàn hệ thống"

| Mã Use case | UC-32 | Tên Use case | Cấu hình toàn hệ thống |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cho phép Admin thiết lập các thông số chung áp dụng cho toàn bộ hệ thống: giới hạn tin nhắn, thời gian chờ phiên, các tính năng bật/tắt. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Cấu hình chung. |||
| **Tiền điều kiện** | Admin đã đăng nhập với quyền quản trị cấp cao. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Vào Cài đặt → Cấu hình chung, xem các thông số hiện tại. |
| | 2 | Admin | Thay đổi các thông số: giới hạn tần suất, thời gian chờ, bật/tắt tính năng. |
| | 3 | Admin | Nhấn "Lưu thay đổi". |
| | 4 | Hệ thống | Áp dụng cấu hình mới ngay lập tức cho toàn hệ thống. |
| **Luồng rẽ nhánh** | 2a | Hệ thống | Thông số vượt ngưỡng cho phép, hiển thị cảnh báo trước khi lưu. |

| Các yêu cầu đặc biệt | — Thay đổi cấu hình phải được ghi nhật ký kiểm toán. |
|---|---|
| **Hậu điều kiện** | — Cấu hình hệ thống được cập nhật và áp dụng. |
| **Điểm mở rộng** | — Không có. |

---

### UC-33 — Xem tài liệu hướng dẫn

```plantuml
@startuml UC33_PhanRa
left to right direction
skinparam packageStyle rectangle

:Người dùng hệ thống: as User
:Admin: as AD
:Nhân viên: as NV

User <|-- AD
User <|-- NV

rectangle "Xem tài liệu hướng dẫn" {
  (Duyệt danh sách chủ đề) as UC33a
  (Đọc nội dung hướng dẫn) as UC33b
  (Tìm kiếm từ khóa) as UC33c

  UC33a .> (Đăng nhập hệ thống) : <<include>>
}

User --> UC33a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Xem tài liệu hướng dẫn"

| Mã Use case | UC-33 | Tên Use case | Xem tài liệu hướng dẫn |
|---|---|---|---|
| **Đối tượng** | Admin, Nhân viên |||
| **Mô tả** | Use case này cho phép người dùng đọc tài liệu hướng dẫn sử dụng hệ thống được tích hợp trực tiếp trong ứng dụng, mà không cần rời khỏi giao diện. |||
| **Sự kiện kích hoạt chức năng** | Người dùng nhấn biểu tượng "Trợ giúp" hoặc truy cập trang Tài liệu từ menu. |||
| **Tiền điều kiện** | Người dùng đã đăng nhập. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin / Nhân viên | Nhấn vào biểu tượng trợ giúp hoặc vào menu Tài liệu. |
| | 2 | Hệ thống | Hiển thị danh sách tài liệu hướng dẫn theo chủ đề. |
| | 3 | Admin / Nhân viên | Chọn chủ đề cần đọc (VD: "Cài đặt Facebook", "Quản lý Cơ sở tri thức"). |
| | 4 | Hệ thống | Hiển thị nội dung tài liệu với hình ảnh minh họa. |
| **Luồng rẽ nhánh** | 3a | Admin / Nhân viên | Tìm kiếm từ khóa trong tài liệu. |

| Các yêu cầu đặc biệt | — Tài liệu hỗ trợ hiển thị đầy đủ định dạng (tiêu đề, bảng, danh sách).<br>— Nội dung được cập nhật theo phiên bản hệ thống. |
|---|---|
| **Hậu điều kiện** | — Người dùng có thể tự hỗ trợ và sử dụng hệ thống hiệu quả hơn. |
| **Điểm mở rộng** | — Hướng dẫn cài đặt ban đầu (UC-34). |

---

### UC-34 — Hướng dẫn cài đặt ban đầu

```plantuml
@startuml UC34_PhanRa
left to right direction
skinparam packageStyle rectangle

:Admin: as AD

rectangle "Hướng dẫn cài đặt ban đầu" {
  (Hiển thị các bước cài đặt) as UC34a
  (Thực hiện từng bước) as UC34b
  (Hoàn thành cài đặt) as UC34c

  UC34a .> (Đăng nhập hệ thống) : <<include>>
}

AD --> UC34a
@enduml
```

**Bảng X.X** Mô tả yêu cầu chức năng "Hướng dẫn cài đặt ban đầu"

| Mã Use case | UC-34 | Tên Use case | Hướng dẫn cài đặt ban đầu |
|---|---|---|---|
| **Đối tượng** | Admin |||
| **Mô tả** | Use case này cung cấp trang hướng dẫn cài đặt với danh sách các bước thiết lập cần thiết, giúp Admin nắm được quy trình cấu hình hệ thống: cấu hình AI, thêm tài liệu, kết nối kênh, nhúng widget. |||
| **Sự kiện kích hoạt chức năng** | Admin truy cập trang Cài đặt → Hướng dẫn cài đặt. |||
| **Tiền điều kiện** | Admin đã đăng nhập vào hệ thống. |||

| Luồng | # | Thực hiện bởi | Hành động |
|---|---|---|---|
| **Luồng sự kiện chính** | 1 | Admin | Truy cập trang Cài đặt → Hướng dẫn cài đặt. |
| | 2 | Hệ thống | Hiển thị danh sách bước cần thực hiện với trạng thái hoàn thành/chưa hoàn thành. |
| | 3 | Admin | Làm theo từng bước: Cấu hình AI (UC-27) → Thêm tài liệu (UC-19) → Kết nối kênh (UC-28) → Nhúng widget (UC-24). |
| | 4 | Hệ thống | Đánh dấu từng bước là "Hoàn thành" sau khi Admin thực hiện xong. |
| | 5 | Hệ thống | Khi tất cả bước hoàn thành, hiển thị thông báo chúc mừng và chuyển đến Dashboard. |
| **Luồng rẽ nhánh** | 3a | Admin | Bỏ qua một bước, vẫn có thể tiếp tục với các bước còn lại và quay lại sau. |

| Các yêu cầu đặc biệt | — Mỗi bước phải có liên kết trực tiếp đến trang cài đặt tương ứng.<br>— Tiến trình cài đặt được lưu và không bị mất khi thoát. |
|---|---|
| **Hậu điều kiện** | — Hệ thống chatbot sẵn sàng hoạt động đầy đủ cho tổ chức. |
| **Điểm mở rộng** | — Tất cả use case trong nhóm Cài đặt (UC-24 đến UC-31). |
