# Kiến trúc Widget Embed — Tài liệu kỹ thuật

**Phiên bản:** 1.0  
**Phạm vi:** Chỉ widget embed (script tag), không bao gồm backend, database, AI.

---

## 1. Cách load widget

Widget được nhúng bằng một thẻ script duy nhất:

```html
<script src="https://cdn.example.com/widget.js"></script>
```

- **Entry:** File `widget.js` là điểm vào duy nhất. Khi trình duyệt tải xong, script chạy ngay (IIFE hoặc top-level script).
- **Không** dùng `async`/`defer` mặc định nếu cần chạy ngay và đọc `document.currentScript` để lấy data-attributes từ chính thẻ `<script>`.
- Host chỉ cần thêm một dòng; không cần build, không cần cài package.

---

## 2. Yêu cầu hoạt động

| Yêu cầu | Cách đáp ứng |
|--------|----------------|
| **Độc lập với website host** | Widget chạy trong closure/IIFE riêng; không import hay phụ thuộc vào global của host. Mọi dependency đóng gói trong bundle (hoặc load động trong widget). |
| **Không phụ thuộc framework host** | Không dùng React/Vue/Angular của host. Widget tự mang runtime nhỏ (hoặc dùng Vanilla JS). Nếu dùng Vue/React thì bundle cả framework trong `widget.js` hoặc chunk riêng. |
| **Không xung đột CSS/JS** | **CSS:** Đưa vào Shadow DOM hoặc dùng prefix/BEM cho mọi class. **JS:** Không đụng tên global (trừ một namespace duy nhất, ví dụ `window.ChatWidget`). Event handler đính trên container widget, không bubble lên document. |
| **Không ảnh hưởng performance trang** | Load script async khi có thể; tạo iframe hoặc Shadow DOM để tránh reflow trang; lazy-init (chỉ init khi user tương tác hoặc khi có điều kiện ready); tránh long task, chunk nhỏ nếu dùng framework. |

---

## 3. Widget lifecycle

Lifecycle được mô tả theo thứ tự thời gian:

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────────┐
│  1. SCRIPT LOAD │ ──► │  2. INIT     │ ──► │ 3. CREATE CONTAINER │
└─────────────────┘     └──────────────┘     └─────────────────────┘
                                                         │
        ┌────────────────────────────────────────────────┘
        ▼
┌─────────────────┐     ┌─────────────────────┐
│  4. MOUNT UI    │ ◄── │  (DOM ready check)  │
└────────┬────────┘     └─────────────────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────────┐
│ 5. OPEN/CLOSE   │     │  6. DESTROY (opt)   │
│    (runtime)    │ ──► │  teardown, unmount  │
└─────────────────┘     └─────────────────────┘
```

### 3.1. Script load

- Browser tải `widget.js`, parse và thực thi.
- Script nên wrap trong IIFE để không thêm biến global (trừ API chủ đích).
- Ngay khi chạy: kiểm tra “đã load widget chưa” (guard) → nếu rồi thì return, không chạy tiếp.

### 3.2. Init

- Đọc config: ưu tiên `window.ChatWidgetConfig`, fallback sang data-attributes trên thẻ script (`data-bot-id`, `data-theme`, …).
- Merge với default (botId bắt buộc; theme, position, language có default).
- Lưu config vào biến nội bộ; không mutate `window.ChatWidgetConfig`.
- Chuẩn bị session: đọc `guestId`/`conversationId` từ `localStorage` (hoặc sessionStorage tùy chiến lược persist). Nếu chưa có thì chuẩn bị tạo anonymous session ở bước sau.

### 3.3. Create DOM container

- Tạo **một** root div (ví dụ `#chat-widget-root` hoặc dùng id/class có prefix dài, tránh trùng host).
- Nếu dùng **Shadow DOM:** gắn `attachShadow({ mode: 'closed' })` lên root; mọi UI và style nằm trong shadow root → isolation hoàn toàn.
- Nếu **không** dùng Shadow DOM: thêm một div wrapper duy nhất, mọi markup widget nằm trong đó; CSS dùng prefix/BEM và có thể inject `<style>` vào chính wrapper hoặc vào head với id cố định để tránh inject nhiều lần.
- Append container vào `document.body` (khi `body` tồn tại), hoặc đăng ký `DOMContentLoaded` / kiểm tra `document.readyState` rồi mới append.

### 3.4. Mount UI

- **Nếu dùng Vue:** `createApp(App).mount(container)` với `container` là phần tử trong shadow root hoặc root div đã tạo. Không dùng Vue của host.
- **Nếu Vanilla:** render template (string hoặc createElement) vào container, gắn event delegation lên container.
- Sau mount: gọi logic “anonymous session” (tạo hoặc khôi phục guestId), “reconnect conversation” (nếu có conversationId cũ thì kết nối lại và load history nếu có).
- Hiển thị nút chat (button); panel chat có thể ẩn mặc định (chỉ render khi open hoặc luôn render nhưng `display: none`).

### 3.5. Open / close widget

- **Open:** gắn class/style để hiện panel, ẩn welcome/placeholder nếu cần, focus input, có thể gửi event analytics.
- **Close:** ẩn panel, có thể cập nhật unread (badge) nếu có.
- State “open/closed” nằm trong closure hoặc store nội bộ, không dùng global của host. Public API `window.ChatWidget.open()` / `.close()` chỉ gọi vào hàm nội bộ này.

### 3.6. Destroy (nếu cần)

- Host có thể gọi `window.ChatWidget.destroy()`.
- Hủy WebSocket/connection, clear timer, unmount Vue app (nếu có), remove DOM container và mọi style đã inject, xóa reference tới API (ví dụ `window.ChatWidget = null`).
- Session trong `localStorage` có thể giữ lại để lần sau “reconnect conversation”; hoặc xóa nếu product muốn “reset hoàn toàn”.

---

## 4. Hỗ trợ session và config

### 4.1. Anonymous session

- Mỗi lần vào trang (lần đầu), tạo hoặc lấy `guestId` (UUID hoặc id do backend cấp).
- Lưu vào `localStorage` với key có prefix (ví dụ `chat_widget_guest_id`) để tránh đụng app host.
- Mọi request/WebSocket đều gửi kèm `guestId`; backend coi đây là người dùng ẩn danh.

### 4.2. Persist session khi reload

- `guestId` và `conversationId` (nếu có) lưu trong `localStorage` (hoặc một phần dùng `sessionStorage` nếu muốn “một tab = một session”).
- Khi init sau reload: đọc lại, validate (ví dụ gọi API ping), nếu còn hợp lệ thì dùng luôn → cùng guest, cùng conversation.

### 4.3. Reconnect conversation

- Sau khi có container và mount, nếu đã có `conversationId` trong storage:
  - Mở kết nối (WebSocket/HTTP) với `conversationId` đó.
  - Gọi API “get history” (nếu có) rồi render lại danh sách tin nhắn.
- Nếu backend trả lỗi “conversation expired”: xóa `conversationId` trong storage, tạo conversation mới khi user gửi tin tiếp.

### 4.4. Config từ window object

- Trước khi script chạy, host set:

  `window.ChatWidgetConfig = { botId, token?, theme?, position?, language? }`

- Script khi init đọc `window.ChatWidgetConfig` (nếu tồn tại) và merge với default. Ưu tiên: config từ object > data-attributes trên thẻ script > default.

---

## 5. Chi tiết kỹ thuật

### 5.1. Entry file (bootstrap)

- **Entry** là một file bundle duy nhất (ví dụ `widget.js`), build từ một entry point (ví dụ `widget-bootstrap.js` hoặc `embed.js`).
- Trong bundle: IIFE chạy ngay, bên trong gọi hàm bootstrap. Bootstrap: guard “đã load?”, đọc config, đợi DOM, tạo container, mount, expose API.
- Không có nhiều file script cho host; mọi thứ gom trong một (hoặc một main + chunk async nếu cần tách Vue runtime).

### 5.2. Chống load widget nhiều lần

- **Guard bằng global:** Trước khi làm gì, kiểm tra `window.ChatWidget !== undefined` (hoặc tương đương). Nếu đã có → return ngay, không tạo DOM, không mount lại.
- **Guard bằng DOM:** Hoặc kiểm tra đã tồn tại `#chat-widget-root` (hoặc selector đặc trưng) → coi như đã load, return.
- Khi destroy, clear cả global lẫn DOM để lần sau có thể load lại nếu host load lại script (ít gặp).

### 5.3. Cách tạo container

- Tạo một div gốc, id/class cố định (ví dụ `id="chat-widget-root"`), đặt z-index cao (ví dụ 9999).
- Append vào `document.body`. Nếu dùng Shadow DOM thì gắn `attachShadow` lên div này, mọi nội dung UI nằm trong `shadowRoot`.
- Không dùng body/document làm container trực tiếp để dễ teardown và tránh ảnh hưởng layout host.

### 5.4. Cách mount framework (Vue)

- Vue (và component gốc) được bundle trong `widget.js` hoặc load từ chunk.
- `createApp(WidgetApp).mount(container)` với `container` là phần tử bên trong shadow root (hoặc root div nếu không dùng shadow).
- Không dùng `createApp` từ host. Không mix với Vue của host (khác instance, khác reactivity).
- Props cho WidgetApp: config (botId, theme, position, language), callbacks (onOpen, onClose, …). State session (guestId, conversationId) có thể inject qua provide/inject hoặc store nhẹ bên trong widget.

### 5.5. Cách isolate CSS (Shadow DOM)

- **Shadow DOM (khuyến nghị):** Toàn bộ UI nằm trong shadow root. Inject `<style>` vào shadow root; CSS chỉ ảnh hưởng bên trong widget, host không cần quan tâm.
- **Ưu điểm:** Cách ly hoàn toàn, host không ghi đè được style widget, widget không ghi đè host.  
- **Nhược điểm:** Host style (biến CSS, font) không tự động áp vào widget; nếu cần “giống host” thì phải copy biến/font vào trong shadow hoặc cho host truyền theme qua config.

### 5.6. Cách expose public API (ví dụ window.ChatWidget.open())

- Sau khi mount xong, gán một object lên global (ví dụ `window.ChatWidget`):

  - `open()` — mở panel chat.
  - `close()` — đóng panel.
  - `destroy()` — unmount, xóa DOM và cleanup (tùy sản phẩm).
  - (Tùy chọn) `getConfig()`, `on(...)` cho events.

- Mỗi method là closure tham chiếu tới state/instance nội bộ (Vue instance hoặc Vanilla controller). Không expose toàn bộ instance.
- Host gọi `window.ChatWidget.open()` bất kỳ lúc nào sau khi script đã chạy; bên trong kiểm tra đã mount chưa, nếu chưa có thể lazy-mount rồi mới open.

---

## 6. Cấu hình widget

Host cung cấp config qua object global **trước** khi load script (hoặc script đọc khi init — thường init chạy sau khi DOM ready nên đọc lúc đó là đủ):

```js
window.ChatWidgetConfig = {
  botId: string,       // bắt buộc
  token?: string,      // tùy chọn, dùng cho auth/tenant
  theme?: string,      // tùy chọn, ví dụ "light" | "dark"
  position?: "left" | "right",
  language?: string    // ví dụ "vi" | "en"
};
```

- **botId:** Bắt buộc; widget gửi kèm mọi request/WebSocket để backend biết bot/tenant.
- **token:** Tùy chọn; dùng khi backend yêu cầu token (ví dụ JWT) cho API.
- **theme, position, language:** Chỉ ảnh hưởng UI và i18n bên trong widget; giá trị mặc định nên nằm trong code (ví dụ theme `"light"`, position `"right"`, language `"vi"`).

---

## 7. Kiến trúc folder widget (gợi ý)

Chỉ gợi ý cấu trúc phần frontend widget, không bao gồm backend:

```
widget/
├── embed/                    # Entry & bootstrap cho embed
│   ├── bootstrap.js          # IIFE, guard, đọc config, gọi init
│   ├── container.js          # Tạo root + (nếu dùng) shadow root
│   └── api.js                # Public API: open, close, destroy
├── core/                     # Logic chung
│   ├── config.js             # Merge ChatWidgetConfig + default
│   ├── session.js            # guestId, conversationId, persist, reconnect
│   └── lifecycle.js          # init → createContainer → mount
├── ui/                       # Giao diện
│   ├── App.vue               # Root Vue component (nếu dùng Vue)
│   ├── components/           # Các component con
│   └── styles/               # CSS cho widget (inject vào shadow hoặc bundle)
├── index-embed.js            # Entry point build ra widget.js
└── (build config)            # Vite/Rollup build ra 1 file widget.js
```

- **embed:** Chỉ dùng khi chạy dạng script tag; không dùng khi chạy inside host app.
- **core:** Tách để dễ test và tái dùng logic session/config.
- **ui:** Toàn bộ Vue (hoặc vanilla) và style nằm đây; build vào cùng bundle.

---

## 8. Luồng hoạt động chi tiết

1. Host đặt `window.ChatWidgetConfig` (nếu cần) và thêm `<script src=".../widget.js">`.
2. Trình duyệt tải và chạy `widget.js` (bootstrap trong IIFE).
3. Bootstrap kiểm tra guard → nếu đã load thì dừng.
4. Đọc config từ `window.ChatWidgetConfig` + data-attributes, merge default.
5. Đợi `document.body` (hoặc DOMContentLoaded), tạo div root, (tuỳ chọn) gắn shadow root.
6. Inject CSS vào shadow root hoặc head; tạo DOM skeleton hoặc mount point.
7. Khởi tạo session: từ `localStorage` lấy guestId/conversationId; nếu có conversationId thì reconnect (WebSocket/HTTP + load history).
8. Mount Vue (hoặc Vanilla UI) vào container.
9. Gán `window.ChatWidget = { open, close, destroy, … }`.
10. User click nút chat → open; đóng hoặc gọi `close()` → close. Khi cần, host gọi `destroy()` → cleanup và có thể xóa global.

---

## 9. Ưu / nhược điểm từng quyết định

| Quyết định | Ưu điểm | Nhược điểm |
|------------|---------|------------|
| **Một file `widget.js`** | Host đơn giản, một request, dễ cache. | File có thể lớn nếu bundle cả Vue; có thể giảm bằng chunk + lazy load Vue khi mở lần đầu. |
| **Config từ `window.ChatWidgetConfig`** | Linh hoạt, không cần sửa HTML khi đổi config. | Host phải set trước khi script chạy (hoặc script đọc khi DOM ready). |
| **Shadow DOM** | Cách ly CSS/ markup tốt, không xung đột với host. | Không kế thừa font/ biến CSS của host; cần theme riêng hoặc copy vào trong. |
| **localStorage cho session** | Persist qua reload, hỗ trợ reconnect conversation. | Cùng domain = chia sẻ với host; nên dùng key có prefix. Cross-domain thì dùng iframe + postMessage nếu cần. |
| **Vue bundle trong widget** | UI nhất quán, dễ bảo trì. | Tăng kích thước bundle so với Vanilla. |
| **Guard “chỉ load một lần”** | Tránh duplicate UI, không gây lỗi khi host vô tình nhúng 2 script. | Nếu host thực sự muốn 2 instance (hiếm) thì cần hỗ trợ namespace khác (ví dụ config `instanceId`). |

---

## 10. Best practices cho production

- **Performance:** Script nên async hoặc defer nếu không cần `document.currentScript` ngay; hoặc load ở cuối body. Cân nhắc lazy-init: chỉ mount UI khi user click nút lần đầu.
- **Error handling:** Wrap init/mount trong try/catch; lỗi chỉ log hoặc gửi về logging service, không throw ra ngoài để tránh phá app host.
- **Versioning:** Đặt query `?v=1.2.3` hoặc path có version để cache rõ ràng; khi đổi giao diện/API nên đổi version.
- **CSP:** Nếu host dùng CSP, cần allow origin của `widget.js` và (nếu dùng) inline style trong shadow; tốt nhất là toàn bộ style trong file, tránh inline.
- **Accessibility:** Nút chat và panel có focus trap, đóng bằng Esc, role/aria phù hợp (button, dialog, live region cho tin nhắn mới).
- **Testing:** Có trang demo chỉ gồm HTML + script tag để test “giống khách hàng”; test trên nhiều site (React, Vue, WordPress, static) để đảm bảo không xung đột.
- **API ổn định:** `window.ChatWidget` và `window.ChatWidgetConfig` nên được coi là contract; đổi tên hoặc bỏ field là breaking change, cần version và changelog.

---

*Tài liệu chỉ mô tả kiến trúc widget embed; không bao gồm thiết kế backend, database hay AI.*
