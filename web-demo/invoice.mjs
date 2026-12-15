import PDFDocument from 'pdfkit';
import { fileURLToPath } from 'node:url';

const font = fileURLToPath(new URL('../doan_integration_aiagent/client/public/fonts/BeVietnam-Regular.ttf', import.meta.url));
const money = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });
const date = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'long', timeZone: 'Asia/Ho_Chi_Minh' });
const margin = 44;
const columns = [36, 204, 60, 98, 109];
const width = columns.reduce((total, column) => total + column, 0);
const pageBottom = 794;

export function invoicePath(orderId) {
  return '/api/shop/orders/' + encodeURIComponent(orderId) + '/invoice.pdf';
}

export function makeInvoice(order, { address, phone }) {
  return new Promise((resolve, reject) => {
    const doc = new PDFDocument({ size: 'A4', margin, info: { Title: 'Hóa đơn bán hàng ' + order.id } });
    const chunks = [];
    doc.on('data', chunk => chunks.push(chunk));
    doc.on('end', () => resolve(Buffer.concat(chunks)));
    doc.on('error', reject);
    doc.font(font).lineWidth(0.6).strokeColor('#353535').fillColor('#171717');

    function tableRow(values, y, header = false) {
      doc.fontSize(header ? 10 : 11);
      const options = columns.map((column, index) => ({
        width: column - 14, align: index === 1 ? 'left' : index >= 3 ? 'right' : 'center',
      }));
      const height = Math.max(24, ...values.map((value, i) => doc.heightOfString(value, options[i]) + 14));
      if (y + height > 690) y = nextPage();
      if (header) doc.rect(margin, y, width, height).fill('#efefef').fillColor('#171717');
      let x = margin;
      values.forEach((value, index) => {
        doc.rect(x, y, columns[index], height).stroke();
        doc.text(value, x + 7, y + 6, options[index]);
        x += columns[index];
      });
      return y + height;
    }

    function tableHead(y) {
      return tableRow(['STT', 'TÊN HÀNG', 'SỐ LƯỢNG', 'ĐƠN GIÁ', 'THÀNH TIỀN'], y, true);
    }

    function nextPage() {
      doc.addPage();
      doc.fontSize(11).text('HÓA ĐƠN BÁN HÀNG / ' + order.id, margin, margin, { width });
      return tableHead(doc.y + 12);
    }

    doc.fontSize(16).text('MẠCH MOBILE', margin, 48, { width: 212 });
    doc.fontSize(10).text('Địa chỉ: ' + address, margin, 76, { width: 208 });
    if (phone) doc.text('ĐT: ' + phone, { width: 208 });
    const shopBottom = doc.y;
    doc.fontSize(20).text('HÓA ĐƠN BÁN HÀNG', 272, 43, { width: 279, align: 'right' });
    doc.fontSize(11).text('Điện thoại và thiết bị di động', 272, 76, { width: 279, align: 'right' });
    doc.text('Mã đơn: ' + order.id, 272, 96, { width: 279, align: 'right' });
    doc.fontSize(11).text('Tên khách hàng: ' + order.customer_name, margin, Math.max(shopBottom, doc.y) + 22, { width });
    doc.moveDown(0.35).text('Địa chỉ giao hàng: ' + order.address, { width });
    doc.moveDown(0.35).text('Thanh toán trực tuyến: Đã thanh toán', { width });

    let y = tableHead(doc.y + 14);
    for (const [i, item] of order.items.entries()) {
      y = tableRow([String(i + 1), item.name, String(item.quantity), money.format(item.price),
        money.format(item.price * item.quantity)], y);
    }
    for (let i = order.items.length; i < 10 && y + 24 <= 625; i++) y = tableRow([String(i + 1), '', '', '', ''], y);
    if (y + 180 > pageBottom) {
      doc.addPage();
      y = margin;
    }
    const subtotal = order.subtotal ?? order.items.reduce((total, item) => total + item.price * item.quantity, 0);
    const totals = [
      ['Cộng tiền hàng', subtotal], ['Giảm giá' + (order.coupon_code ? ' (' + order.coupon_code + ')' : ''), order.discount_amount ?? 0],
      ['Phí vận chuyển', order.shipping_fee ?? 0], ['Tổng đã thanh toán', order.total],
    ];
    doc.fontSize(11);
    for (const [label, value] of totals) {
      doc.text(label, margin + 245, y + 6, { width: 153 });
      doc.text(money.format(value), margin + 398, y + 6, { width: 102, align: 'right' });
      y += 20;
    }
    doc.moveTo(margin, y + 8).lineTo(margin + width, y + 8).stroke();
    doc.fontSize(10).text(date.format(new Date(order.paid_at)), margin, y + 17, { width, align: 'right' });
    doc.text('KHÁCH HÀNG', margin, y + 46, { width: 220, align: 'center' });
    doc.text('NGƯỜI BÁN HÀNG', margin + 280, y + 46, { width: 220, align: 'center' });
    doc.fillColor('#505050').text('Chứng từ thanh toán demo. Giao dịch không trừ tiền.', margin, y + 82, { width, align: 'center' });
    doc.end();
  });
}
