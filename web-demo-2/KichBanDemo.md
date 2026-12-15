# Kịch bản demo tích hợp Nếp Studio với AI Chatbot

Trình tự trình diễn gồm tạo khách thuê, nhúng widget, đồng bộ danh mục và đơn hàng, rồi tra cứu đơn theo tài khoản đang đăng nhập. Các bước bên dưới dùng cấu hình Docker Desktop trên máy cục bộ.

## 1. Chuẩn bị hai hệ thống

Mở hai cửa sổ PowerShell. Nếu AI Chatbot đã chạy, giữ nguyên và mở trang quản trị.

```powershell
Set-Location D:\integration-ai-agent\doan_integration_aiagent
docker compose up -d
```

Ở cửa sổ thứ hai, dùng Node.js 22.13 trở lên. Nếu Nếp Studio đã chạy ở cổng 3200, dùng tiến trình đang chạy.

```powershell
Set-Location D:\integration-ai-agent\web-demo-2
node server.mjs
```

| Nơi sử dụng | Địa chỉ |
| --- | --- |
| Trình duyệt mở AI Chatbot | `http://localhost:3000` |
| Trình duyệt mở Nếp Studio | `http://localhost:3200` |
| Widget gọi API và WebSocket của AI Chatbot | `http://localhost:8000/api/v1` và `ws://localhost:8000/api/v1` |
| Backend Docker gọi API đồng bộ của Nếp Studio | `http://host.docker.internal:3200` |

Trong một cửa sổ PowerShell khác ở `web-demo-2`, chạy `node sync-token.mjs` và giữ token để nhập vào cấu hình đồng bộ. Đây là token đọc dữ liệu cửa hàng. Giữ token ở phía máy chủ và trong màn cấu hình được bảo vệ.

### Cho phép widget gọi API từ cổng 3200

Kiểm tra CORS trước khi nhúng. Cần thấy mã `200` và `access-control-allow-origin: http://localhost:3200`.

```powershell
curl.exe -i -X OPTIONS 'http://localhost:8000/api/v1/chat/message' `
  -H 'Origin: http://localhost:3200' `
  -H 'Access-Control-Request-Method: POST'
```

Nếu origin chưa được phép, mở `.env` **của AI Chatbot**. Thêm `"http://localhost:3200"` vào mảng JSON `CORS_ORIGINS` và giữ các origin đang dùng. Nếu chưa có biến, lấy danh sách mặc định từ `backend/app/config.py` rồi bổ sung origin của Nếp Studio. Từ thư mục AI Chatbot, chạy `docker compose up -d backend` và thử lại lệnh trên. Dùng `http://localhost:3200` nhất quán trong trình duyệt và khi cấu hình tra cứu vì tên máy và cổng là một phần của origin.

## 2. Tạo khách thuê Nếp Studio

1. Mở [AI Chatbot](http://localhost:3000) và đăng nhập bằng tài khoản quản trị hệ thống.
2. Tại **Quản lý khách thuê**, bấm **Thêm khách thuê**.
3. Nhập **Tên khách thuê** là `Nếp Studio`, **Mã đường dẫn** là `nep-studio-demo` và **Email khách thuê** là một địa chỉ chưa được dùng trong AI Chatbot, ví dụ `quanly@nep.test`. Nếu mã đường dẫn đã dùng cho lần demo trước, chọn mã khác và dùng đúng mã đó trong các bước sau.
4. Bấm **Tạo khách thuê**. Sao chép mật khẩu ban đầu trong hộp thoại vì hệ thống chỉ hiển thị một lần.
5. Mở bảng điều khiển từ thẻ **Nếp Studio**, hoặc đăng nhập bằng tài khoản Khách thuê vừa tạo. Kiểm tra tên khách thuê trong thanh điều hướng trước khi lưu bất kỳ cấu hình nào.
6. Nếu khách thuê chưa có mô hình chat hoạt động, vào **Hệ thống → Cài đặt → Tích hợp → Khóa API**, bấm **Thêm Key**, chọn nhà cung cấp và mô hình chat rồi lưu khóa của nhà cung cấp. Dùng một câu chào để kiểm tra phản hồi sau khi nhúng widget. Khóa này khác token đồng bộ của cửa hàng.

## 3. Nhúng widget trò chuyện

1. Trong bảng điều khiển Nếp Studio, mở **Hệ thống → Cài đặt → Bắt đầu → Hướng dẫn cài đặt**. Ở phần **Bắt đầu nhanh**, sao chép mã nhúng. Giữ giá trị `data-org-id` mà hệ thống sinh cho khách thuê đang chọn.
2. Mở `web-demo-2/public/index.html`. Dán đoạn mã ngay trước `</body>` và thêm hai thuộc tính địa chỉ API và WebSocket. Mã dưới đây minh họa kết quả khi dùng mã đường dẫn `nep-studio-demo`. Có thể giữ UUID do màn hướng dẫn cung cấp.

   ```html
   <script
     src="http://localhost:3000/widget.js"
     data-org-id="nep-studio-demo"
     data-api-base="http://localhost:8000/api/v1"
     data-ws-base="ws://localhost:8000/api/v1"
     data-theme="light"
     data-position="right"
     data-language="vi"
   ></script>
   ```

3. Tải lại [Nếp Studio](http://localhost:3200/). Bấm nút chat và gửi `Xin chào`. Kiểm tra widget hiển thị, chatbot phản hồi và hội thoại xuất hiện trong mục **Hội thoại** của khách thuê Nếp Studio.
4. Muốn chỉnh lời chào hoặc màu, mở **Hệ thống → Cài đặt → Thiết lập chung → Giao diện Widget** ở đúng khách thuê.

## 4. Đồng bộ sản phẩm

1. Vào **Sản phẩm → Đồng bộ API**. Điền các mục trong **Cấu hình API**.

   | Mục | Giá trị |
   | --- | --- |
   | Địa chỉ API | `http://host.docker.internal:3200/integration/products` |
   | Loại xác thực | `Bearer Token` |
   | Tên Header | `Authorization` |
   | Token | Kết quả của `node sync-token.mjs`, chỉ dán giá trị token |
   | Đường dẫn dữ liệu | `products` |

2. Bấm **Test kết nối** và mở phần xem trước để so sánh cấu trúc. Dữ liệu khởi tạo có 6 sản phẩm. Giữ API chi tiết và lịch tự động ở trạng thái tắt khi demo đồng bộ thủ công.
3. Tại phần ánh xạ, điền các đường dẫn tương đối so với từng sản phẩm.

   | Nhóm | Ô trên giao diện | Đường dẫn |
   | --- | --- | --- |
   | Tìm kiếm | Tên sản phẩm | `name` |
   | Tìm kiếm | Mô tả | `description` |
   | Tìm kiếm | Thương hiệu | `brand` |
   | Hình ảnh | Ảnh đại diện | `images[0]` |
   | Hình ảnh | Bộ ảnh | `images` |
   | Danh mục | Tên danh mục, chiến lược **Chuỗi đơn giản** | `category` |
   | Giá cả | Giá gốc dùng khi đồng bộ | `price` |
   | Giá cả | Tồn kho | `stock` |

   Mã sản phẩm dùng trường `id` mặc định. Nếp Studio xuất mỗi biến thể quần áo thành một bản ghi có mã và tồn kho riêng, nên giữ chiến lược biến thể **Từ sản phẩm**.
4. Bấm **Lưu cấu hình**, sau đó bấm **Đồng bộ ngay**. Chờ lịch sử hiện kết quả rồi quay lại danh sách **Sản phẩm**. So sánh tên, ảnh, giá và tồn kho với Nếp Studio. Để minh họa cập nhật, đổi tồn kho của một sản phẩm trong trang **Quản trị** của Nếp Studio rồi đồng bộ một lần nữa.
5. Gửi một câu hỏi về sản phẩm có thật trong danh mục để kiểm tra chatbot sử dụng dữ liệu của Nếp Studio. Có thể lấy tên trực tiếp từ danh sách vừa đồng bộ.

## 5. Đồng bộ đơn hàng

1. Vào **Hệ thống → Cài đặt → Tích hợp → Đồng bộ đơn hàng**. Đặt **Địa chỉ API** là `http://host.docker.internal:3200/integration/orders`, chọn **Bearer Token**, đặt **Tên Header** là `Authorization`, dán cùng token đồng bộ và đặt **Đường dẫn mảng đơn hàng (JSON Path)** là `orders`.
2. Bấm **Test kết nối**. Với dữ liệu khởi tạo, phần xem trước trả về 3 đơn. Có thể để lịch tự động tắt để chủ động chọn thời điểm trình diễn.
3. Nhập các ánh xạ bên dưới. Đường dẫn của từng dòng sản phẩm trong đơn tính từ phần tử của mảng `items`.

   | Nhóm | Ô trên giao diện | Đường dẫn |
   | --- | --- | --- |
   | Định danh đơn | Mã đơn hàng, ngày tạo | `id`, `created_at` |
   | Khách hàng | Họ tên, email, điện thoại, địa chỉ | `customer.name`, `customer.email`, `customer.phone`, `customer.address` |
   | Tài chính | Tổng tiền, loại tiền, TT thanh toán | `total`, `currency`, `payment_status` |
   | Trạng thái | Trạng thái đơn | `status` |
   | Sản phẩm trong đơn | Đường dẫn mảng | `items` |
   | Sản phẩm trong đơn | Mã sản phẩm, tên, số lượng, đơn giá | `product_id`, `name`, `quantity`, `price` |

4. Bấm **Lưu cấu hình** ở phần ánh xạ, sau đó bấm **Đồng bộ ngay** cạnh tiêu đề **Đồng bộ đơn hàng**. Kiểm tra lượt đồng bộ hoàn tất và số lỗi bằng 0. Dữ liệu gốc có `NEP-1001` và `NEP-1002` của An, `NEP-1003` của Linh. Đơn `NEP-1003` có trạng thái `confirmed` nhưng `unpaid`, phù hợp để minh họa khác biệt giữa xác nhận và thanh toán.
5. Để minh họa đơn mới, đăng nhập ở cửa hàng bằng tài khoản khách, thêm một sản phẩm vào giỏ và đặt hàng. Nếu chọn thanh toán online, hoàn thành bước mô phỏng trên trang thanh toán. Ghi lại mã đơn mới rồi chạy đồng bộ lần nữa. Việc tra cứu riêng trong bước sau đọc đơn trực tiếp từ cửa hàng và có thể thấy đơn ngay khi cửa hàng tạo xong.

## 6. Tích hợp tra cứu theo tài khoản

### Bổ sung API phía Nếp Studio

Bản Nếp Studio ban đầu đã có phiên đăng nhập và API đồng bộ, nhưng API `/api/shop/me` trả tài khoản và chưa cung cấp `chat_scope`. Widget cần API phiên riêng và API xử lý câu hỏi về đơn. Thêm hai nhánh sau vào `web-demo-2/server.mjs`, bên trong hàm `handle`, ngay sau dòng xử lý `GET /api/shop/me`. Đoạn mã tận dụng các hàm hiện có và lấy danh sách đơn từ ID của tài khoản trong cookie phía máy chủ.

```js
  if (method === 'GET' && path === '/api/shop/chat/session') {
    const user = currentUser(req);
    if (user?.role !== 'customer') return json(res, null);
    const scope = digest('nep-widget:' + sessionToken(req));
    return json(res, { chat_scope: scope });
  }

  if (method === 'POST' && path === '/api/shop/chat/commerce') {
    const body = await readJson(req);
    const content = field(body, 'content', 1000);
    const code = content.match(/\bNEP-(?:[0-9]{4}|[0-9A-F]{8})\b/i)?.[0].toUpperCase();
    const query = content.toLowerCase().normalize('NFD')
      .replace(/\p{M}/gu, '').replace(/đ/g, 'd');
    if (!code && !/\bdon hang\b|\btheo doi don\b/.test(query)) {
      return json(res, { handled: false });
    }

    const user = currentUser(req);
    if (user?.role !== 'customer') {
      return json(res, { handled: true, text: 'Vui lòng đăng nhập Nếp Studio để tra cứu đơn hàng.' });
    }
    if (body.scope !== digest('nep-widget:' + sessionToken(req))) {
      return json(res, { handled: true, text: 'Phiên tra cứu đã thay đổi. Hãy tải lại trang và thử lại.' });
    }

    expireDemoPayments();
    const orders = orderList(user.id).filter(order => !code || order.id === code);
    if (!orders.length) {
      return json(res, { handled: true, text: 'Không tìm thấy đơn phù hợp trong tài khoản của bạn.' });
    }
    const labels = {
      pending: 'Đang chờ xác nhận', confirmed: 'Đã xác nhận', shipping: 'Đang giao',
      delivered: 'Đã giao', cancelled: 'Đã hủy',
      paid: 'Đã thanh toán', unpaid: 'Chưa thanh toán', awaiting_payment: 'Chờ thanh toán',
    };
    const lines = orders.slice(0, 5).map(order =>
      `${order.id} — ${labels[order.status] ?? order.status} — ${labels[order.payment_status] ?? order.payment_status}`,
    );
    if (orders.length > 5) lines.push('Xem thêm trong mục Tài khoản trên cửa hàng.');
    return json(res, { handled: true, text: lines.join('\n') });
  }
```

Đây là mẫu tra cứu cho buổi demo. Nó nhận câu hỏi có cụm “đơn hàng”, “theo dõi đơn” hoặc một mã `NEP-…`, rồi trả về trạng thái và thanh toán của đơn thuộc phiên đó. Tạo đơn và thanh toán của Nếp Studio vẫn thực hiện qua giỏ hàng và trang thanh toán mô phỏng. Tra cứu trả trực tiếp trên widget từ API cửa hàng.

Trong `web-demo-2/public/app.js`, thêm dòng `void window.refreshLookupWidget?.();` ngay sau `renderHeader();` trong nhánh đăng nhập/đăng ký thành công, và ngay sau `renderHeader();` trong nhánh đăng xuất thành công. Việc này đổi phiên widget ngay khi cửa hàng đổi tài khoản. Khởi động lại `node server.mjs` sau khi lưu `server.mjs`.

### Bật tích hợp trong bảng điều khiển

1. Mở **Hệ thống → Cài đặt → Tích hợp → Tích hợp tra cứu** của khách thuê Nếp Studio.
2. Nhập **Origin website** là `http://localhost:3200`, **Đường dẫn API phiên khách** là `/api/shop/chat/session` và **Đường dẫn API tra cứu và đặt đơn** là `/api/shop/chat/commerce`.
3. Tick **Bật tra cứu riêng qua website**, bấm **Lưu cấu hình**, rồi bấm **Sao chép** trong phần **Mã nhúng widget**.
4. Trong `public/index.html`, dùng đoạn vừa sao chép để **thay** thẻ `<script>` widget ở bước 3. Trong hàm tạo script, thêm hai dòng sau ngay sau dòng `script.dataset.orgId = …`. Đoạn mã sinh mặc định dựa vào API cùng origin, còn bản demo này gọi API AI Chatbot ở cổng 8000.

   ```js
   script.dataset.apiBase = 'http://localhost:8000/api/v1';
   script.dataset.wsBase = 'ws://localhost:8000/api/v1';
   ```

5. Tải lại trang cửa hàng. Mở widget và thực hiện các lượt thử sau, dùng nút **Thoát** để chuyển tài khoản ngay trên cùng một tab. Mật khẩu của hai tài khoản demo nằm trong [README Nếp Studio](README.md).

   | Trạng thái | Câu hỏi gửi widget | Kết quả cần thấy |
   | --- | --- | --- |
   | Chưa đăng nhập | `Tôi có những đơn hàng nào?` | Nhắc đăng nhập Nếp Studio. |
   | Đăng nhập `an@nep.test` | `Tôi có những đơn hàng nào?` | Có `NEP-1001` và `NEP-1002` cùng các đơn mới của An nếu có. |
   | Vẫn là An | `Theo dõi đơn NEP-1003` | Báo không tìm thấy đơn trong tài khoản. |
   | Đổi sang `linh@nep.test` | `Tôi có những đơn hàng nào?` | Có `NEP-1003` cùng các đơn mới của Linh nếu có. Hội thoại của An không hiện trong phiên Linh. |
   | Vẫn là Linh | `Theo dõi đơn NEP-1001` | Báo không tìm thấy đơn trong tài khoản. |
   | Khách vừa tạo đơn ở bước 5 | `Theo dõi đơn <mã đơn mới>` | Hiện trạng thái của đúng đơn vừa tạo. |
   | Linh hoặc khách ẩn danh | `Xin chào` | API cửa hàng trả `handled: false` và widget chuyển câu hỏi cho chatbot. |

## Kiểm tra lỗi khi trình diễn

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Đồng bộ báo `401` | Kiểm tra `Bearer Token`, header `Authorization` và token từ đúng cơ sở dữ liệu Nếp Studio. Ô token chỉ cần giá trị, vì hệ thống tự thêm tiền tố `Bearer`. |
| Test kết nối báo từ chối kết nối hoặc hết thời gian | Kiểm tra Nếp Studio đang chạy. Trong Docker Desktop, dùng `host.docker.internal` ở URL đồng bộ. Nếu Docker không đến được cổng 3200 khi cửa hàng bind loopback, chạy lại cửa hàng với `$env:SHOP_HOST = '0.0.0.0'` rồi `node server.mjs` trên máy demo. |
| Kết nối thành công nhưng không thấy bản ghi | Kiểm tra đường dẫn ở gốc phản hồi là `products` hoặc `orders`. So sánh ánh xạ với JSON xem trước và lưu lại trước khi đồng bộ. |
| Widget không hiện hoặc không gửi được tin | Trong DevTools → Network, kiểm tra `widget.js` trả `200`, API hướng về cổng 8000 và CORS cho phép cổng 3200. Với mã tra cứu, kiểm tra origin trong cấu hình khớp địa chỉ đang mở và `/api/shop/chat/session` trả `200`. |
| Tra cứu yêu cầu tải lại sau khi đổi tài khoản | Kiểm tra lời gọi `refreshLookupWidget` ở cả nhánh đăng nhập và đăng xuất. Khi đã đăng nhập tài khoản khách, API phiên phải trả `chat_scope`, còn API tra cứu phải dùng cookie của chính phiên đó. |
| Widget hiện nhưng câu chào không có phản hồi AI | Kiểm tra mã khách thuê trong thẻ nhúng, khóa và mô hình chat của khách thuê, rồi xem yêu cầu `message-stream` trong Network. |
