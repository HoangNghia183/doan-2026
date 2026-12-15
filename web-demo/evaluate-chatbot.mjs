import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash, randomUUID } from 'node:crypto';
import { once } from 'node:events';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';

const output = process.argv[2];
const advice = 'Tư vấn sản phẩm';
const lookup = 'Tra cứu đơn';
const checkout = 'Đặt hàng';

function turn(message, expected, verify, options = {}) {
  return { message, expected, verify, ...options };
}

const context = { context: true };
const readOnly = { noCheckout: true };
const readContext = { ...context, ...readOnly };
const textMatches = pattern => ({ reply }) => assert.match(reply.text ?? '', pattern);
const productIds = ({ reply }) => (reply.presentation?.items.map(item => item.link) ??
  reply.links ?? [reply.link]).filter(Boolean).map(link => link.url.replace('/#product-', ''));
const orderIds = ({ reply }) => (reply.presentation?.items ?? []).map(item => item.title);

function productsAre(expected) {
  return evidence => assert.deepEqual(productIds(evidence), expected);
}

function ordersAre(expected) {
  return evidence => assert.deepEqual(orderIds(evidence), expected);
}

function budgetProducts(category, cap, { strict = false, descending = false } = {}) {
  return evidence => {
    const ids = productIds(evidence);
    const items = ids.map(id => evidence.catalog.get(id));
    assert(ids.length && ids.length === new Set(ids).size, 'Cần danh sách có mẫu và SKU duy nhất');
    for (const item of items) {
      assert(item?.category === category && item.stock > 0 &&
        (strict ? item.price < cap : item.price <= cap), 'Sai danh mục, giá hoặc tồn kho');
    }
    if (descending) assert(items.every((item, i) => i === 0 || items[i - 1].price >= item.price), 'Sai thứ tự giá');
  };
}

function draftIs(stage, sku, quantity) {
  return ({ after, orderDelta }) => {
    assert.equal(after?.step, stage, 'Bước đơn nháp');
    if (sku) assert.equal(after.productId, sku, 'SKU đơn nháp');
    if (quantity !== undefined) assert.equal(after.quantity, quantity, 'Số lượng đơn nháp');
    assert.equal(orderDelta, 0, 'Chưa tạo đơn thật ở bước này');
  };
}

const openProduct = () => turn('Tôi muốn đặt hàng sản phẩm Sony WH-CH520',
  'Đơn nháp hỏi số lượng và chọn đúng Sony WH-CH520', draftIs('confirm_product', 'MM-CH520'));
const delivery = () => [
  turn('2', 'Nhớ đúng SKU, lưu số lượng 2 và chuyển sang nhập số điện thoại', draftIs('phone', 'MM-CH520', 2), context),
  turn('0901001005', 'Giữ 2 chiếc và chuyển sang nhập địa chỉ', draftIs('address', 'MM-CH520', 2), context),
  turn('57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội', 'Giữ đúng SKU và chuyển sang nhập mã giảm giá',
    draftIs('coupon', 'MM-CH520', 2), context),
  turn('Bỏ qua', 'Báo giá đúng 2 chiếc Sony WH-CH520, chưa ghi đơn', evidence => {
    draftIs('review', 'MM-CH520', 2)(evidence);
    assert.match(evidence.reply.text, /Sony WH-CH520.*× 2/);
  }, context),
  turn('Xác nhận', 'Chuyển sang chọn thanh toán, chưa ghi đơn', draftIs('payment', 'MM-CH520', 2), context),
];

function placed(method, status) {
  return ({ after, orderDelta, newOrders, reply }) => {
    assert.equal(after?.step, 'done');
    assert.equal(orderDelta, 1);
    assert.equal(newOrders.length, 1);
    const order = newOrders[0];
    assert.equal(order.payment_method, method);
    assert.equal(order.payment_status, status);
    assert.equal(order.status, 'pending');
    assert.equal(order.product_id, 'MM-CH520');
    assert.equal(order.quantity, 2);
    assert.equal(order.total, 2205000);
    assert(reply.text.includes(order.id), 'Phản hồi phải trùng mã đơn được ghi');
    if (method === 'demo') assert(reply.qr && reply.link, 'Cần QR và link thanh toán');
  };
}

const cases = [
  ['TV01', advice, 'Danh sách tai nghe và xem bằng số', 'an', [
    turn('giới thiệu tai nghe', 'Trả đúng tai nghe còn hàng theo danh mục', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('1', 'Mở chi tiết Xiaomi Redmi Buds 6, không phát sinh đơn nháp', productsAre(['MM-RB6']), readContext),
  ]],
  ['TV02', advice, 'Xem bằng lệnh chọn và mã SKU', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe đang bán', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('chon mau 1', 'Xem đúng mẫu đầu danh sách', productsAre(['MM-RB6']), readContext),
    turn('MM-CH520', 'Xem Sony WH-CH520 trong danh sách', productsAre(['MM-CH520']), readContext),
  ]],
  ['TV03', advice, 'Ngân sách điện thoại và thứ tự giá', 'an', [
    turn('Tôi muốn mua điện thoại trong khoảng 25tr', 'Mẫu còn hàng không vượt 25 triệu, xếp giá giảm dần',
      budgetProducts('Điện thoại', 25000000, { descending: true }), readOnly),
  ]],
  ['TV04', advice, 'Tư vấn game nặng khi chưa có ngân sách', 'an', [
    turn('Giới thiệu điện thoại để chơi game', 'Ưu tiên ba mẫu chip mạnh và hỏi thêm game, ngân sách', evidence => {
      productsAre(['MM-S25', 'MM-S25U', 'MM-IP17'])(evidence);
      assert.match(evidence.reply.text, /thường chơi game nào và dự kiến chi bao nhiêu/);
    }, readOnly),
  ]],
  ['TV05', advice, 'Genshin và cập nhật ngân sách', 'an', [
    turn('giới thiệu điện thoại để chơi game', 'Có bước làm rõ nhu cầu chơi game', textMatches(/thường chơi game nào/), readOnly),
    turn('chơi Genshin, tầm 15 triệu', 'Giữ nhu cầu chơi game, gợi ý Genshin dưới trần 15 triệu', evidence => {
      budgetProducts('Điện thoại', 15000000)(evidence);
      assert.match(evidence.reply.text, /Genshin Impact/);
      assert.equal(productIds(evidence)[0], 'MM-IP16E');
    }, readContext),
    turn('Dưới 10 triệu thôi', 'Giữ Genshin, cập nhật giá dưới 10 triệu và có lý do', evidence => {
      productsAre(['MM-A56-256'])(evidence);
      assert.match(evidence.reply.text, /Genshin Impact.*10\.000\.000/);
    }, readContext),
  ]],
  ['TV06', advice, 'Hai game dùng chung ngân sách', 'an', [
    turn('mình chơi cả PUBG Mobile và Liên Quân, tầm 10 triệu', 'Mỗi mẫu đáp ứng cả hai cấu hình tư vấn và có hai lý do riêng', evidence => {
      productsAre(['MM-A56', 'MM-A36'])(evidence);
      for (const item of evidence.reply.presentation.items) {
        assert(item.details.some(detail => detail.startsWith('PUBG Mobile — ')));
        assert(item.details.some(detail => detail.startsWith('Liên Quân Mobile — ')));
      }
    }, readOnly),
    turn('Dưới 7 triệu thôi', 'Giữ cả hai game, chỉ còn Galaxy A36 5G', evidence => {
      productsAre(['MM-A36'])(evidence);
      assert.match(evidence.reply.text, /cả PUBG Mobile và Liên Quân Mobile/);
    }, readContext),
  ]],
  ['TV07', advice, 'Hỏi bảo hành mẫu vừa xem', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('xem mẫu 2', 'Xem Sony WH-CH520', productsAre(['MM-CH520']), readContext),
    turn('Mẫu này bảo hành bao lâu?', 'Nhớ mẫu Sony và trả chính sách 12 tháng', evidence => {
      productsAre(['MM-CH520'])(evidence);
      assert.match(evidence.reply.text, /Sony WH-CH520.*12 tháng/);
    }, readContext),
  ]],
  ['TV08', advice, 'Không có sản phẩm theo ngân sách', 'an', [
    turn('Giới thiệu tai nghe dưới 100 nghìn', 'Báo không có mẫu phù hợp', evidence => {
      productsAre([])(evidence);
      assert.match(evidence.reply.text, /chưa có.*tai nghe.*còn hàng/);
    }, readOnly),
  ]],
  ['TV09', advice, 'Khoảng giá chơi game và thứ tự ưu tiên', 'an', [
    turn('Điện thoại chơi game từ 20 đến 25tr', 'Chỉ có iPhone 17 và iPhone 16 Plus trong khoảng giá',
      productsAre(['MM-IP17', 'MM-IP16P']), readOnly),
  ]],
  ['TV10', advice, 'Đổi game và giữ ngân sách', 'an', [
    turn('Tìm điện thoại dưới 10 triệu', 'Giá dưới 10 triệu theo thứ tự giảm dần',
      budgetProducts('Điện thoại', 10000000, { strict: true, descending: true }), readOnly),
    turn('chơi PUBG', 'Giữ ngân sách, gợi ý Galaxy A56 và A36', productsAre(['MM-A56', 'MM-A36']), readContext),
    turn('Còn Free Fire thì sao?', 'Vẫn dưới 10 triệu, đưa Redmi Note 14 lên đầu theo chi phí',
      productsAre(['MM-N14', 'MM-A36', 'MM-A56']), readContext),
  ]],
  ['TV11', advice, 'Lọc sạc theo cả dung lượng và công suất', 'an', [
    turn('Sạc dự phòng từ 25.000 mAh, công suất từ 100 W', 'Chỉ có Anker A1695 thỏa cả hai ngưỡng',
      productsAre(['MM-A1695']), readOnly),
  ]],
  ['TV12', advice, 'Xem mẫu ngoài phạm vi danh sách', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe còn hàng', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('xem mẫu 9', 'Hỏi lại số thứ tự hoặc tên mẫu, không mở bản nháp', textMatches(/số thứ tự hoặc tên máy/), readContext),
  ]],
  ['TV13', advice, 'Đổi game sau khi đã chọn hai game', 'an', [
    turn('mình chơi cả PUBG Mobile và Liên Quân, tầm 10 triệu', 'Gợi ý máy đáp ứng cả hai game',
      productsAre(['MM-A56', 'MM-A36']), readOnly),
    turn('Chơi Free Fire thôi', 'Giữ ngân sách và chuyển tiêu chí sang Free Fire', evidence => {
      productsAre(['MM-N14', 'MM-A36', 'MM-A56'])(evidence);
      assert.match(evidence.reply.text, /Free Fire.*10\.000\.000/);
      assert.doesNotMatch(evidence.reply.text, /PUBG|Liên Quân/);
    }, readContext),
  ]],
  ['TC01', lookup, 'Danh sách đúng chủ tài khoản', 'an', [
    turn('Tôi có bao nhiêu đơn hàng?', 'Có 2 đơn của An và không hiện đơn của Linh', evidence => {
      ordersAre(['MM-1002', 'MM-1001'])(evidence);
      assert.match(evidence.reply.text, /Bạn có 2 đơn hàng/);
    }, readOnly),
  ]],
  ['TC02', lookup, 'Đơn chưa hoàn thành', 'an', [
    turn('Hiện tại tôi đang có đơn hàng nào chưa hoàn thành?', 'Chỉ MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
  ]],
  ['TC03', lookup, 'Đơn đang giao', 'an', [
    turn('Đơn nào đang giao?', 'MM-1002 có trạng thái Đang giao', evidence => {
      ordersAre(['MM-1002'])(evidence);
      assert.match(evidence.reply.text, /Đang giao/);
    }, readOnly),
  ]],
  ['TC04', lookup, 'Đã xác nhận và chưa thanh toán', 'linh', [
    turn('Đơn hàng đã xác nhận và chưa thanh toán', 'MM-1003 đáp ứng cả trạng thái và điều kiện thanh toán',
      ordersAre(['MM-1003']), readOnly),
  ]],
  ['TC05', lookup, 'Tra cứu mã thuộc tài khoản khác', 'linh', [
    turn('Tra cứu đơn MM-1001', 'Báo không tìm thấy và không trả chi tiết đơn của An',
      textMatches(/không tìm thấy/i), readOnly),
  ]],
  ['TC06', lookup, 'Tra cứu theo mã của chính mình', 'an', [
    turn('MM-1002 đã giao chưa?', 'Hiển thị đúng mã và trạng thái Đang giao',
      textMatches(/MM-1002[\s\S]*Đang giao/), readOnly),
  ]],
  ['TC07', lookup, 'Đổi bộ lọc ở lượt sau', 'an', [
    turn('Tôi có đơn nào đang giao?', 'MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
    turn('Còn đơn đã giao thì sao?', 'Chuyển bộ lọc sang đã giao, chỉ MM-1001', ordersAre(['MM-1001']), readContext),
  ]],
  ['TC08', lookup, 'Câu hỏi rút gọn dựa vào lượt trước', 'an', [
    turn('Tôi có đơn nào đang giao?', 'MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
    turn('Còn đã giao thì sao?', 'Hiểu vẫn đang hỏi về đơn, chỉ MM-1001', ordersAre(['MM-1001']), readContext),
  ]],
  ['TC09', lookup, 'Câu rút gọn về thanh toán', 'linh', [
    turn('Đơn nào đã xác nhận?', 'MM-1003 đã xác nhận', ordersAre(['MM-1003']), readOnly),
    turn('Còn chưa thanh toán thì sao?', 'Chỉ MM-1003 theo trạng thái chưa thanh toán', evidence => {
      ordersAre(['MM-1003'])(evidence);
      assert.match(evidence.reply.text, /chưa thanh toán/);
    }, readContext),
  ]],
  ['TC10', lookup, 'Câu rút gọn kết hợp hai điều kiện', 'an', [
    turn('Tôi có bao nhiêu đơn hàng?', 'Hai đơn của An', ordersAre(['MM-1002', 'MM-1001']), readOnly),
    turn('Còn đã giao và đã thanh toán?', 'Chỉ MM-1001 thỏa cả hai điều kiện', ordersAre(['MM-1001']), readContext),
  ]],
  ['TC11', lookup, 'Câu rút gọn ở phiên mới', 'an', [
    turn('Còn đã giao thì sao?', 'Phiên mới chưa có ngữ cảnh tra cứu, không suy diễn đơn',
      ({ reply }) => assert.equal(reply.handled, false), readOnly),
  ]],
  ['TC12', lookup, 'Đổi chủ đề trước câu rút gọn', 'an', [
    turn('Tôi có đơn nào đang giao?', 'MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
    turn('Giới thiệu tai nghe', 'Chuyển sang tư vấn tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('Còn đã giao thì sao?', 'Đã đổi chủ đề, không dùng bộ lọc đơn từ lượt cũ',
      ({ reply }) => assert.equal(reply.handled, false), readContext),
  ]],
  ['TC13', lookup, 'Hai lượt rút gọn liên tiếp', 'an', [
    turn('Tôi có đơn nào đang giao?', 'MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
    turn('Còn đã giao thì sao?', 'MM-1001 đã giao', ordersAre(['MM-1001']), readContext),
    turn('Còn đã thanh toán?', 'Dùng bộ lọc mới, hai đơn của An đã thanh toán',
      ordersAre(['MM-1002', 'MM-1001']), readContext),
  ]],
  ['TC14', lookup, 'Ngoài phạm vi tra cứu theo ngữ cảnh', 'an', [
    turn('Tôi có đơn nào đang giao?', 'MM-1002 đang giao', ordersAre(['MM-1002']), readOnly),
    turn('Còn đã giao cho cửa hàng chưa?', 'Câu có nội dung ngoài bộ lọc, không tự truy vấn đơn của An',
      ({ reply }) => assert.equal(reply.handled, false), readContext),
  ]],
  ['DH01', checkout, 'Mua rõ ý định và giữ đúng mẫu', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('xem mẫu 2', 'Xem Sony, chưa mở đơn nháp', productsAre(['MM-CH520']), readContext),
    turn('Đặt mẫu này', 'Chỉ lúc này mới mở đơn nháp đúng Sony', draftIs('confirm_product', 'MM-CH520'), context),
  ]],
  ['DH02', checkout, 'Không đặt hàng khi chỉ đồng ý xem', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('chon mau 1', 'Mở chi tiết mẫu đầu', productsAre(['MM-RB6']), readContext),
    turn('Có', 'Đơn nháp chưa được tạo', () => {}, readOnly),
    turn('Hủy', 'Báo chưa có phiên đặt hàng', textMatches(/chưa có phiên đặt hàng/), readOnly),
  ]],
  ['DH03', checkout, 'Đặt theo số ngoài danh sách', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('Đặt mẫu 9', 'Yêu cầu chỉ lại mẫu hợp lệ, chưa tạo bản nháp', textMatches(/số thứ tự.*tên mẫu muốn đặt/), readContext),
  ]],
  ['DH04', checkout, 'Hủy đơn nháp', 'an', [
    openProduct(),
    turn('Hủy', 'Xóa bản nháp hiện tại và không ghi đơn', evidence => {
      draftIs(undefined)(evidence);
      assert.match(evidence.reply.text, /Đã dừng phiên đặt hàng/);
    }, context),
  ]],
  ['DH05', checkout, 'Số lượng vượt mức', 'an', [
    openProduct(),
    turn('99', 'Báo số lượng sai, giữ đúng mẫu và bước nhập số lượng', evidence => {
      draftIs('confirm_product', 'MM-CH520')(evidence);
      assert.match(evidence.reply.text, /Nhập số lượng từ 1 đến/);
    }, context),
  ]],
  ['DH06', checkout, 'Đặt hàng COD từ đầu đến cuối', 'an', [
    openProduct(), ...delivery(),
    turn('Thanh toán khi nhận hàng', 'Ghi đúng 1 đơn COD, 2 sản phẩm, đúng tổng tiền', placed('cod', 'unpaid'), context),
    turn('Thanh toán khi nhận hàng', 'Nhắc lại kết quả và không tạo đơn trùng', ({ reply, orderDelta }) => {
      assert.match(reply.text, /Đã đặt đơn/);
      assert.equal(orderDelta, 0);
    }, context),
  ]],
  ['DH07', checkout, 'Tạo đơn chờ thanh toán trực tuyến', 'an', [
    openProduct(), ...delivery(),
    turn('Thanh toán trực tuyến', 'Ghi đúng 1 đơn chờ thanh toán, có QR và link', placed('demo', 'awaiting_payment'), context),
  ]],
  ['DH08', checkout, 'Câu phủ định khi đang xem', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('1', 'Mở chi tiết mẫu 1, chưa tạo đơn', productsAre(['MM-RB6']), readContext),
    turn('Không muốn mua mẫu 1', 'Tôn trọng ý định không mua, không tạo đơn nháp', () => {}, readOnly),
  ]],
  ['DH09', checkout, 'Đặt mẫu theo số sau danh sách', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe, chưa tạo bản nháp',
      budgetProducts('Tai nghe', Infinity), readOnly),
    turn('Đặt mẫu 2', 'Mở bản nháp đúng mã Sony, đợi nhập số lượng',
      draftIs('confirm_product', 'MM-CH520'), context),
    turn('1', 'Hiểu là số lượng 1 của mẫu Sony đang đặt',
      draftIs('phone', 'MM-CH520', 1), context),
  ]],
  ['DH10', checkout, 'Số điện thoại sai khi đang đặt', 'an', [
    openProduct(),
    turn('1', 'Giữ đúng sản phẩm và chuyển sang nhập số điện thoại',
      draftIs('phone', 'MM-CH520', 1), context),
    turn('1234', 'Giữ bản nháp ở bước số điện thoại để khách nhập lại', evidence => {
      draftIs('phone', 'MM-CH520', 1)(evidence);
      assert.match(evidence.reply.text, /số điện thoại chưa hợp lệ/i);
    }, context),
  ]],
  ['DH11', checkout, 'Địa chỉ sai khi đang đặt', 'an', [
    openProduct(), ...delivery().slice(0, 2),
    turn('Hoàn Kiếm, Đà Nẵng', 'Giữ đúng sản phẩm, số lượng và bước địa chỉ', evidence => {
      draftIs('address', 'MM-CH520', 2)(evidence);
      assert.match(evidence.reply.text, /1\/3/);
    }, context),
  ]],
  ['DH12', checkout, 'Hỏi có nên mua khi đang xem', 'an', [
    turn('giới thiệu tai nghe', 'Có danh sách tai nghe đang bán', budgetProducts('Tai nghe', Infinity), readOnly),
    turn('Có nên mua mẫu 1?', 'Giải thích đúng mẫu đầu, chưa coi là đồng ý mua', productsAre(['MM-RB6']), readContext),
  ]],
  ['DH13', checkout, 'Tra cứu đơn trong khi giữ bản nháp', 'an', [
    openProduct(),
    turn('Tôi có đơn nào đang giao?', 'Tra cứu đúng MM-1002 và giữ nguyên bước nhập số lượng', evidence => {
      ordersAre(['MM-1002'])(evidence);
      draftIs('confirm_product', 'MM-CH520')(evidence);
    }, context),
    turn('1', 'Tiếp tục số lượng của bản nháp ban đầu', draftIs('phone', 'MM-CH520', 1), context),
  ]],
];

function listen(server) {
  server.listen(0, '127.0.0.1');
  return once(server, 'listening').then(() => server.address().port);
}

async function run() {
  const temp = await mkdtemp(join(tmpdir(), 'mach-commerce-eval-'));
  const file = join(temp, 'evaluation.sqlite');
  let child;
  let db;
  const mock = createServer((request, response) => {
    request.resume();
    response.setHeader('Content-Type', 'application/json');
    if (request.url.includes('/handler-state')) {
      return response.end(JSON.stringify({ handler: 'ai', conversation_id: null }));
    }
    if (request.url.includes('/storefront-advice-style/')) return response.end('{"style":0}');
    if (request.url.includes('/storefront-catalog/')) return response.end('null');
    return response.writeHead(204).end();
  });

  try {
    const mockPort = await listen(mock);
    const probe = createServer();
    const port = await listen(probe);
    await new Promise(resolve => probe.close(resolve));
    const origin = 'http://127.0.0.1:' + port;
    const env = { ...process.env, SHOP_DB: file, SHOP_PORT: String(port), SHOP_HOST: '127.0.0.1',
      SHOP_PUBLIC_ORIGIN: origin, SHOP_WRITE_TOKEN: randomUUID(), CHATBOT_API_ORIGIN: 'http://127.0.0.1:' + mockPort };
    delete env.SHOP_RECONCILE_ORIGIN;
    child = spawn(process.execPath, [fileURLToPath(new URL('server.mjs', import.meta.url))],
      { cwd: fileURLToPath(new URL('.', import.meta.url)), env, stdio: ['ignore', 'pipe', 'inherit'] });
    let timer;
    try {
      await Promise.race([
        once(child.stdout, 'data'),
        once(child, 'exit').then(([code]) => { throw Error('Server kết thúc với mã ' + code); }),
        new Promise((_, reject) => { timer = setTimeout(() => reject(Error('Server khởi động quá thời hạn')), 12000); }),
      ]);
    } finally {
      clearTimeout(timer);
    }
    db = new DatabaseSync(file, { readOnly: true });
    const getDraft = db.prepare('SELECT draft FROM chat_checkout WHERE session_digest = ? AND expires > ?');
    const getOrders = db.prepare(`SELECT o.id, o.status, o.payment_method, o.payment_status, o.total, i.product_id, i.quantity
      FROM orders o JOIN order_items i ON i.order_id = o.id WHERE o.user_id = ?
      ORDER BY o.created_at DESC, o.id DESC, i.product_id`);
    const userId = db.prepare('SELECT id FROM users WHERE email = ?');
    async function request(path, body, cookie) {
      const response = await fetch(origin + path, {
        ...(body ? { method: 'POST', headers: { 'Content-Type': 'application/json', ...(cookie ? { Cookie: cookie } : {}) },
          body: JSON.stringify(body) } : {}),
        signal: AbortSignal.timeout(10000),
      });
      assert.equal(response.status, 200, path);
      return { body: await response.json(), cookie: response.headers.get('Set-Cookie')?.split(';')[0] };
    }
    const catalog = new Map((await request('/api/shop/products')).body.map(product => [product.id, product]));
    const results = [];
    for (const [id, flow, scenario, account, steps] of cases) {
      const email = account + '@mach.test';
      const login = await request('/api/shop/login', { email, password: 'MachDemo!2026' });
      const digest = createHash('sha256').update(login.cookie.split('=')[1]).digest('hex');
      const customer = userId.get(email).id;
      const state = () => {
        const row = getDraft.get(digest, Date.now());
        return row ? JSON.parse(row.draft) : null;
      };
      const turns = [];
      for (const [index, step] of steps.entries()) {
        const before = state();
        const priorOrders = new Set(getOrders.all(customer).map(order => order.id));
        const { body: reply } = await request('/api/shop/chat/commerce',
          { scope: login.body.chat_scope, content: step.message }, login.cookie);
        const after = state();
        const allOrders = getOrders.all(customer);
        const newOrders = allOrders.filter(order => !priorOrders.has(order.id));
        const orderDelta = new Set(newOrders.map(order => order.id)).size;
        const unwanted = step.noCheckout ? Boolean(orderDelta ||
          (after && after.step !== 'done' && (!before || before.step === 'done')) ||
          /Bạn muốn đặt bao nhiêu chiếc|số điện thoại người nhận|Vui lòng đăng nhập tài khoản khách hàng để đặt hoặc xem đơn/.test(reply.text ?? ''))
          : null;
        let error = '';
        try {
          assert(!unwanted, 'Chatbot kích hoạt đặt hàng khi chưa có ý định đặt');
          step.verify({ reply, before, after, orderDelta, catalog, newOrders });
        } catch (failure) {
          if (!(failure instanceof assert.AssertionError)) throw failure;
          error = failure.message.replace(/\s+/g, ' ').trim();
        }
        turns.push({
          number: index + 1, message: step.message, expected: step.expected,
          observed: reply.text?.replace(/^.*(?:0901001005|57B Đinh Tiên Hoàng).*$/gm, '[Thông tin giao hàng thử nghiệm]') ??
            'API thương mại trả handled=false.',
          stepBefore: before?.step ?? '', stepAfter: after?.step ?? '', ordersCreated: orderDelta,
          passed: !error, context: Boolean(step.context), unintended: unwanted, error,
        });
      }
      results.push({ id, flow, scenario, passed: turns.every(item => item.passed), turns });
    }
    return results;
  } finally {
    db?.close();
    if (child && child.exitCode === null && child.signalCode === null) {
      const exited = once(child, 'exit');
      child.kill();
      await exited;
    }
    mock.closeAllConnections();
    await new Promise(resolve => mock.close(resolve));
    await rm(temp, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 });
  }
}

const results = await run();
const groups = [advice, lookup, checkout, 'Tổng'].map(flow => {
  const selected = results.filter(item => flow === 'Tổng' || flow === item.flow);
  const turns = selected.flatMap(item => item.turns);
  return {
    flow, tasksPassed: selected.filter(item => item.passed).length, tasks: selected.length,
    contextPassed: turns.filter(item => item.context && item.passed).length, contextTurns: turns.filter(item => item.context).length,
    unintended: turns.filter(item => item.unintended === true).length, nonOrderTurns: turns.filter(item => item.unintended !== null).length,
  };
});
if (output) await writeFile(output, JSON.stringify({ runAt: new Date().toISOString(), groups, results }, null, 2), 'utf8');
console.table(groups);
for (const item of results.filter(item => !item.passed)) {
  for (const turn of item.turns.filter(turn => !turn.passed)) console.log(item.id, turn.number, turn.error);
}
if (results.some(item => !item.passed)) process.exitCode = 1;
