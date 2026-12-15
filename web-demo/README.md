# Mạch Mobile Demo

Cửa hàng điện thoại cục bộ gồm danh mục, tài khoản khách, giỏ hàng, thanh toán mô phỏng, theo dõi đơn và bảng quản trị. Dữ liệu nằm trong `data/shop.sqlite` và được khởi tạo tự động ở lần chạy đầu tiên.

Định hướng giao diện và checklist nghiệm thu xem tại [UIDesign.md](UIDesign.md).

## Mở cửa hàng

Cài thư viện dùng chung bằng `npm install` (hoặc `pnpm install --frozen-lockfile`) trong `../shop-shared`. Sau đó chạy từ thư mục `web demo` với Node.js từ 22.13.

```powershell
npm ci
npm start
```

Mở [http://localhost:3100](http://localhost:3100). Cửa hàng dùng Node.js và SQLite tích hợp. Widget cần backend chatbot ở cổng 8000 và dashboard ở cổng 3000.

| Tài khoản mẫu | Email | Mật khẩu | Đơn hàng ban đầu |
| --- | --- | --- | --- |
| Quản trị | `admin@mach.test` | `MachAdmin!2026` | Xem và quản lý toàn bộ |
| Nguyễn Minh An | `an@mach.test` | `MachDemo!2026` | `MM-1001`, `MM-1002` |
| Trần Gia Linh | `linh@mach.test` | `MachDemo!2026` | `MM-1003` |

Đăng ký qua cửa hàng tạo tài khoản khách. Admin cập nhật tồn kho và hiển thị sản phẩm, xác nhận đơn, chuyển sang giao hàng, xác nhận đã giao hoặc hủy đơn. Khi đặt hàng, backend tự tính giá từ danh mục và giữ tồn kho. Đơn hủy trả tồn kho. Thanh toán online và hoàn tiền là mô phỏng. COD chuyển sang đã thanh toán khi admin xác nhận đã giao.

## Đặt và tra cứu đơn trong widget

Đăng nhập tài khoản khách, mở widget rồi nhắn “Tôi có những đơn nào?” hoặc “Tôi muốn đặt đơn hàng”. Với đặt hàng, chọn model, số lượng, số điện thoại, địa chỉ và phương thức rồi nhắn “Xác nhận”.

- COD tạo đơn chờ xác nhận. Online tạo đơn chờ thanh toán và trả liên kết cùng QR mở trang thanh toán mô phỏng của cửa hàng. Bấm **Xác nhận thanh toán mô phỏng** trên trang đó để cập nhật đơn. Đơn chưa thanh toán sau 15 phút hết hạn và trả hàng về kho.
- Đơn và trạng thái thanh toán hiện ngay trong **Đơn hàng của tôi**. Widget dùng phiên đăng nhập Mạch Mobile để đọc trực tiếp SQLite. Đồng bộ lại để dashboard chatbot nhận các thay đổi.
- Nội dung đặt hàng riêng chỉ hiển thị trong phiên widget đang mở và được xóa khỏi giao diện khi đổi tài khoản. Bản nháp trong cùng phiên đăng nhập tồn tại tối đa 20 phút kể từ lần cập nhật.
- QR mặc định chứa địa chỉ localhost. Khi chạy demo ở một địa chỉ có thể truy cập từ thiết bị quét, đặt `SHOP_PUBLIC_ORIGIN` thành địa chỉ đó.

Chạy `npm test` để kiểm tra tra cứu theo tài khoản, COD, QR mô phỏng, quyền sở hữu, xác nhận lặp và hoàn tồn kho khi hết hạn.

## Tenant và đồng bộ

Chọn **Mạch Mobile Demo** trong danh sách tenant của dashboard chatbot. Slug của tenant là `mach-mobile-demo`. Widget ở cửa hàng dùng tenant này và gọi API cùng nguồn qua cổng 3100.

Chạy lệnh dưới đây sau khi thay đổi sản phẩm hoặc đơn hàng để đồng bộ lại. Lệnh dùng quyền quản trị đã cấu hình trong container backend và kiểm tra các đơn đã nhập gắn đúng mã tài khoản khách.

```powershell
npm run integrate
```

Khi dựng lại trên một máy mới, khởi động Docker Compose chatbot và chạy cửa hàng. Trong dashboard chatbot, tạo tenant **Mạch Mobile Demo** với slug `mach-mobile-demo` và email Khách thuê, rồi thiết lập đồng bộ từ thư mục `web demo`.

```powershell
docker compose -f ../doan_integration_aiagent/docker-compose.yml exec -T ollama ollama pull qwen2.5:0.5b
npm run integrate -- --setup --local-ai
```

Với tenant đã được thiết lập, `npm run integrate -- --checkout` bật giới hạn tra cứu đơn riêng qua cửa hàng. Build lại widget trong container `frontend` bằng `npm run build:widget:embed` khi thay đổi mã nguồn widget.

- Chat dùng `qwen2.5:0.5b` và embedding dùng `nomic-embed-text:latest` trên Ollama. Cấu hình cục bộ không cần khóa Gemini.
- API nguồn có hai endpoint chỉ đọc là `/integration/products` và `/integration/orders`. Bearer token được sinh và giữ trên máy cục bộ. Lệnh tích hợp gửi token qua stdin vào container backend.
- Docker Desktop gọi cửa hàng qua `http://host.docker.internal:3100`. Trên môi trường khác có thể đặt `SHOP_SYNC_ORIGIN` thành địa chỉ mà container backend truy cập được.
- Cửa hàng quản lý trạng thái đơn. Luồng đồng bộ đọc dữ liệu từ cửa hàng vào chatbot.

## Danh mục sản phẩm

- Danh mục mẫu có 12 SKU. Các SKU mới gồm iPhone 17, iPhone 16 Plus, Galaxy S25, Google Pixel 9a và Galaxy A36 5G. Giá và số lượng tồn dùng cho demo. Ảnh cửa hàng là ảnh minh họa dùng lại theo dòng sản phẩm.
- Đối chiếu thông số với [Apple iPhone 17](https://www.apple.com/iphone-17/specs/), [Apple iPhone 16 và 16 Plus](https://images.apple.com/ca/iphone-16/specs/), [Apple iPhone 16e](https://support.apple.com/en-us/122208), [Samsung Galaxy S25](https://www.samsung.com/vn/smartphones/galaxy-s25/specs/), [Samsung Galaxy A56 và A36](https://news.samsung.com/vn/samsung-danh-dau-buoc-tien-moi-voi-ai-danh-cho-moi-nguoi-tren-galaxy-a56-5g-galaxy-a36-5g-va-galaxy-a26-5g), [Google Pixel 9](https://store.google.com/product/pixel_9_specs), [Google Pixel 9a](https://store.google.com/product/pixel_9a_specs?hl=en-US) và [Xiaomi Redmi Note 14](https://www.mi.com/vn/product/redmi-note-14/specs/). RAM iPhone 16 và 16 Plus đối chiếu với [xác nhận của Apple được 9to5Mac dẫn lại](https://9to5mac.com/2024/09/13/iphone-16-ram-apple-intelligence/). RAM iPhone 16e và iPhone 17 đối chiếu với [thông số và benchmark của PhoneArena](https://www.phonearena.com/reviews/iphone-17-vs-iphone-16e_id7219). Mạch Mobile dùng chính sách bảo hành cửa hàng 12 tháng cho danh mục demo. Quản trị viên có thể sửa trường Bảo hành trên từng SKU. Chatbot đọc trường này trực tiếp từ danh mục.
- Nâng cấp danh mục chỉ bổ sung ô thông số còn trống và tạo SKU mẫu chưa tồn tại. Sau khi khởi động lại shop, chạy `node integrate.mjs` để cập nhật danh mục tenant Mạch Mobile.

## Ảnh minh họa

Ảnh được tạo bằng ImageGen tích hợp và lưu tại `public/assets/`. Đây là ảnh minh họa cho catalog demo.

- `hero.png` dùng prompt sau.

  > Use case: product-mockup. One premium landscape hero photograph for MẠCH Mobile, a modern Vietnamese smartphone shop. Close studio product photography, two attractive unbranded flagship smartphones in pale ice blue titanium and charcoal, one showing back triple camera and one showing an abstract light-blue glass lock screen. Devices floating diagonally in the middle-right with dimensional angles and ample framing around edges. Rich periwinkle blue studio backdrop softly graded into electric blue at lower right, subtle lighting, editorial product launch look, realistic premium metal and glass. Landscape 3:2 composition. No text, no logos, no watermarks, no people. The website will place its own copy on a separate panel.

- `iphone.png`, `galaxy.png`, `pixel.png` và `midrange.png` được tách từ ảnh dùng prompt sau.

  > Use case product-mockup. A square photographic catalog contact sheet divided precisely into four equal square quadrants without borders. Each quadrant is an independent clean commercial product photo on an equally sized subtly colored studio background, with generous margin and no objects touching the middle lines. Top left two ultramarine front and back modern flagship phones with two diagonal cameras, background cool light lavender. Top right two titanium dark gray front and back Android flagship phones with vertical individual cameras, cool gray background. Bottom left two mint green sleek Android smartphones front and back with rounded camera module, light mint background. Bottom right two lilac or pink modern smartphones front and back with tasteful lens detail, pale blush background. Phones fully visible on all panels, sharply rendered, distinct fabrics of light, screen showing abstract color gradients, realistic metallic and glass finish. No text, no logos, no labels, no people. A catalog image designed to be cropped into four square parts.


## Checkout nâng cấp

- Địa chỉ mẫu để thử trên web hoặc trong chat là **57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội**. Trong chat, sau khi chọn COD hoặc online, nhập mã giảm giá hoặc nhắn **Bỏ qua**.
- Phí mặc định từ Hà Nội là 25.000 ₫ trong Hà Nội và 45.000 ₫ ở các tỉnh/thành còn lại. Có thể đặt biến môi trường `SHOP_HANOI_FEE` và `SHOP_NATIONWIDE_FEE` (số nguyên VND). Đây là biểu phí mô phỏng.
- Sau khi thanh toán trực tuyến thành công, khách có thể tải hóa đơn PDF ở trang thanh toán hoặc trong tin nhắn của widget. Tệp lấy giá và số lượng đã lưu trên đơn. Có thể cấu hình địa chỉ và điện thoại cửa hàng bằng `SHOP_INVOICE_ADDRESS` và `SHOP_INVOICE_PHONE`. Mặc định hiển thị Hà Nội và bỏ dòng điện thoại khi chưa cấu hình.
- Mở **Quản trị → Mã giảm giá** để tạo mã giảm tiền hàng. Khi đơn bị hủy hoặc hết hạn thanh toán, lượt dùng được trả lại. Ví dụ trên máy demo này có mã `HANOI50` giảm 50.000 ₫.
- Hai shop dùng [danh mục tỉnh/xã v2](https://provinces.open-api.vn/api/v2/redoc) lưu cục bộ. Hai địa chỉ mốc tại Hà Nội cho phép kiểm thử ngoại tuyến. Để tra cứu địa chỉ chi tiết khác, đặt `SHOP_ADDRESS_SEARCH_URL` thành URL đường dẫn `/search` của dịch vụ tương thích Nominatim được phép xử lý địa chỉ giao hàng. Nếu tra cứu thiếu dữ liệu hoặc gián đoạn, checkout yêu cầu khách xác nhận địa chỉ và lưu trạng thái chưa xác minh.
- Sau khi nâng cấp tenant đã tồn tại, chạy `node integrate.mjs --refresh-mappings` để bổ sung ánh xạ và đồng bộ ngay. Các lần tải lại dữ liệu sau đó chỉ cần `node integrate.mjs`. Lệnh kiểm tra mã khách và các khoản tiền đã nhập. Widget đọc trạng thái đơn trực tiếp từ shop, còn dashboard nhận danh mục và đơn qua đợt đồng bộ.


## Quản lý và đồng bộ khách hàng

- Mở **Quản trị → Khách hàng** để tìm, sửa liên hệ và xem đơn theo hồ sơ. API `/integration/customers` dùng cùng Bearer token như nguồn sản phẩm và đơn. Mã `mach-customer-<id>` dùng chung cho cả ba luồng: khách hàng nguồn, liên kết đơn và nhận diện hội thoại.
- Chạy `node integrate.mjs --customers` để cấu hình nguồn và kiểm tra đồng bộ lặp trên tenant `mach-mobile-demo`. Backend Docker đọc nguồn qua `http://host.docker.internal:3100/integration/customers`. Các lần tiếp theo có thể bấm **Đồng bộ ngay** trong **Khách hàng → Đồng bộ API**.
- Widget dùng phiên khách của shop. Máy chủ Mạch Mobile ký danh tính và gửi trực tiếp cho backend chatbot. Hội thoại đã liên kết có thể tiếp tục qua các phiên đăng nhập. Đăng xuất hoặc đổi tài khoản tách lịch sử, còn khách ẩn danh vẫn dùng phiên ẩn danh. Hội thoại cũ chưa có danh tính xác thực không tự gắn vào tài khoản.
