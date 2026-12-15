import { addressParts, CheckoutError, normalizePhone } from '../shop-shared/checkout.mjs';
import { randomBytes } from 'node:crypto';
import { transaction } from './store.mjs';
import { invoicePath } from './invoice.mjs';
import { demoWarranty } from './catalog-specs.mjs';
import { browseProducts, browseRequest } from './catalog-browse.mjs';
import { photoSceneFrom } from './camera-advice.mjs';
import { adviceReply, advise, budgetFrom, couponListText, couponPrompt, couponQuestion, gamesFrom, money, publicCoupons, useFrom } from './chat-advice.mjs';

const labels = { pending: 'Chờ xác nhận', confirmed: 'Đã xác nhận', shipping: 'Đang giao', delivered: 'Đã giao', cancelled: 'Đã hủy' };
const payments = { awaiting_payment: 'Chờ thanh toán', paid: 'Đã thanh toán', unpaid: 'Thanh toán khi nhận hàng', refunded: 'Đã hoàn tiền', expired: 'Hết hạn thanh toán' };
const yes = /^(?:dung|dong y|ok|co|xac nhan|vang|yes|chot|dat|dat hang|xac nhan don|xac nhan don hang|xac nhan dat hang|dong y dat hang)(?: roi| a| nhe)?$/;
const no = /^(?:khong|sai|chua|doi|chon lai)(?: a| roi| nhe)?$/;
const purchase = /\b(?:dat (?:don|hang|mua|dien thoai|galaxy|iphone|samsung|pixel|redmi|cho)|muon dat|can mua|muon mua|tao don|mua ngay|checkout)\b/;
const greeting = /^(?:(?:xin )?chao(?: (?:shop|cua hang|ban|mach mobile|a))?|hi|hello)(?: a| nhe)?$/;
const pickOffer = /^(?:cho (?:toi|minh|em) )?(lay|dat|mua|chon)(?: (?:cho )?(?:toi|minh|em))? (?:(?:may|mau|loai|san pham) )?(?:thu |so )?(\d{1,2}|nhat|hai|ba|mot|tu|bon|nam|sau)(?: a| nhe)?$/;
const viewOffer = /^(?:xem )?(?:(?:mau|may|cai|san pham|chon loai) )?(?:thu |so )?(\d{1,2}|nhat|mot|hai|ba|tu|bon|nam|sau)(?: a| nhe)?$/;
const buyCurrentOffer = /^(?:(?:toi|minh|em) )?(?:muon )?(?:dat(?: mua)?|mua|lay|chot) (?:(?:mau|may|cai|san pham) (?:nay|do)|(?:hang|mua) (?:mau|may|san pham) (?:nay|do))(?: a| nhe)?$/;
const purchaseInquiry = /\b(?:(?:khong|chua) (?:muon |can )?(?:dat|mua|lay|chot)|da dat hang|co nen (?:dat|mua)|truoc khi (?:dat|mua)|neu (?:dat|mua))\b/;
const offerReference = /\b(?:dien thoai|san pham|mau|may|cai)(?: dien thoai)? (?:(?:thu|so) )?(\d{1,2}|nhat|hai|ba|mot|tu|bon)\b/;
const currentOfferReference = /\b(?:dien thoai|san pham|mau|may|cai) (?:nay|do|(?:ban )?vua gioi thieu)\b/;
const warrantyQuestion = /\bbao hanh\b/;
const shopWarrantyQuestion = /^(?:(?:cho (?:toi|minh|em) biet|cua hang|shop|mach mobile|co|chinh sach|thoi han) )*bao hanh(?: (?:the nao|sao|gi|khong|bao lau|may nam|may thang|cua shop|cua cua hang|cua mach mobile|a))*$/;
const orderQuery = /\b(?:tra cuu don|kiem tra don|xem don|theo doi don|lich su (?:don|mua)|don hang|don nao|don gi|don cua|don da dat|trang thai don|ma don|thanh toan don|(?:bao nhieu|may) don)\b/;
const orderSubject = /\b(?:don|hang cua (?:toi|minh|em))\b/;
const fulfillmentFilters = [
  { label: 'chưa hoàn thành', pattern: /\b(?:chua (?:duoc )?(?:hoan thanh|hoan tat|giao(?: xong| thanh cong)?|nhan (?:duoc )?hang)|dang xu ly|dang tien hanh|con mo)\b/g,
    matches: order => ['pending', 'confirmed', 'shipping'].includes(order.status) },
  { label: 'chờ xác nhận', pattern: /\b(?:(?:cho|chua(?: duoc)?|doi) (?:(?:shop|cua hang) )?(?:xac nhan|duyet)|chua xu ly)\b/g,
    matches: order => order.status === 'pending' && order.payment_status !== 'awaiting_payment' },
  { label: 'đã xác nhận', pattern: /\b(?:(?:da (?:duoc )?|duoc )(?:(?:shop|cua hang) )?(?:xac nhan|duyet)|xac nhan roi)\b/g,
    matches: order => order.status === 'confirmed' },
  { label: 'đang giao', pattern: /\b(?:dang (?:duoc )?(?:giao(?: hang)?|van chuyen)|tren duong giao(?: hang)?|dang ship)\b/g,
    matches: order => order.status === 'shipping' },
  { label: 'đã giao', pattern: /\b(?:da (?:duoc )?(?:giao(?: hang| thanh cong)?|hoan thanh|hoan tat)|giao thanh cong|giao roi|hoan (?:tat|thanh) roi|nhan (?:duoc hang|hang roi))\b/g,
    matches: order => order.status === 'delivered' },
  { label: 'đã hủy', pattern: /\b(?:(?:da (?:bi |duoc )?|bi )huy|huy roi)\b/g,
    matches: order => order.status === 'cancelled' },
];

const paymentFilters = [
  { label: 'chờ thanh toán', pattern: /\b(?:cho|doi) thanh toan\b/g,
    matches: order => order.payment_status === 'awaiting_payment' },
  { label: 'chưa thanh toán', pattern: /\bchua (?:duoc )?(?:thanh toan|tra tien)\b/g,
    matches: order => order.status !== 'cancelled' && ['awaiting_payment', 'unpaid'].includes(order.payment_status) },
  { label: 'đã thanh toán', pattern: /\b(?:da (?:duoc )?(?:thanh toan|tra tien)|thanh toan roi|tra tien roi)\b/g,
    matches: order => order.payment_status === 'paid' },
  { label: 'đã hoàn tiền', pattern: /\b(?:da (?:duoc )?hoan tien|duoc hoan tien|hoan tien roi)\b/g,
    matches: order => order.payment_status === 'refunded' },
  { label: 'hết hạn thanh toán', pattern: /\b(?:het han|qua han) thanh toan\b/g,
    matches: order => order.payment_status === 'expired' },
];
const paymentMethodFilters = [
  { label: 'thanh toán khi nhận hàng', pattern: /\b(?:(?:thanh toan|tra tien) khi nhan hang|cod)\b/g,
    matches: order => order.payment_method === 'cod' },
];

function matchOrderFilters(text, rules) {
  const filters = [];
  for (const rule of rules) {
    // Consume the complete phrase before checking shorter or overlapping phrases.
    const rest = text.replace(rule.pattern, ' ');
    if (rest !== text) filters.push(rule);
    text = rest;
  }
  return filters;
}

function parseOrderFilters(text) {
  return text.split(/\b(?:hoac|hay)\b/)
    .map(clause => [fulfillmentFilters, paymentFilters, paymentMethodFilters]
      .map(rules => matchOrderFilters(clause, rules)).filter(group => group.length))
    .filter(groups => groups.length);
}

function followupOrderFilters(text) {
  const query = text.replace(/^(?:(?:vay|the) )?con /, '')
    .replace(/ (?:(?:thi )?(?:sao|the nao)|co bao nhieu|bao nhieu|khong)(?: a| vay| nhe)?$/, '');
  // Accept a status-only follow-up. Extra words can signal a different subject.
  const remaining = [...fulfillmentFilters, ...paymentFilters, ...paymentMethodFilters]
    .reduce((rest, filter) => rest.replace(filter.pattern, ' '), query);
  return remaining.replace(/\b(?:va|hoac|hay|voi)\b/g, '').trim() ? [] : parseOrderFilters(query);
}

const draftAge = 20 * 60 * 1000;
const phoneFormat = /^\+?[0-9 .-]{8,18}$/;
const quantityChoice = /^(?:lay |dat )?(\d{1,2})(?: chiec| cai| may)?$/;
const deliverySteps = new Set(['confirm_address', 'coupon', 'review', 'payment', 'address_choice', 'address', 'phone']);
const confirmAddress = /^(?:xac nhan dia chi|(?:dung )?dia chi mac dinh)$/;
const cancelCheckout = /^(?:huy|huy don|huy don hang|huy dat hang|dung dat hang|bat dau lai)$/;
const changeDelivery = /^(?:(?:doi|chon|xem) dia chi(?: khac| da luu)?|dia chi khac)$/;
const newDelivery = /^(?:(?:nhap|dung|chon) )?dia chi moi$/;
const savedAddressChoice = /^(?:(?:chon )?(?:dia chi )?(?:so )?)?(\d{1,2})$/;
const paymentPromptText = 'Bạn muốn thanh toán bằng cách nào?\n1. Thanh toán khi nhận hàng.\n2. Thanh toán trực tuyến.';
const oneLine = value => value.replace(/\s+/g, ' ').trim();

const checkoutAddress = address => addressParts({ address }, { allowLocalityOnly: true });
const button = (label, message = label) => ({ label, message });

function requestedQuantity(text) {
  return yes.test(text) ? 1 : Number(quantityChoice.exec(text)?.[1]);
}

function selectedAddress(saved, draft, text) {
  if (deliverySteps.has(draft.step) && confirmAddress.test(text)) return saved.find(address => address.is_default);
  if (draft.step !== 'address_choice') return undefined;
  const number = Number(savedAddressChoice.exec(text)?.[1]);
  return saved.find(address => address.id === draft.addressChoices?.[number - 1]);
}

function draftFrom(row) {
  if (!row) return null;
  const draft = JSON.parse(row.draft);
  // Drafts started before payment moved to the final step can still continue.
  return draft.step === 'method' ? { ...draft, step: 'coupon', method: undefined } : draft;
}

function normal(text) {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd')
    .replace(/[^a-z0-9]+/g, ' ').trim();
}

function part(text) {
  return normal(text).replace(/\b1 (?:chiec|cai|may)\b/g, ' ')
    .replace(/\b(?:toi|minh|em|giup|can|muon|dat|mua|lay|chot|don|hang|dien|thoai|chiec|cai|may|cho|mot|san|pham|a|nhe|ngay)\b/g, ' ').replace(/\s+/g, ' ').trim();
}

function reply(text, links = {}) {
  return { handled: true, text, ...links };
}

function dashboardDetail(content, response, step, stage) {
  const text = response.text.replaceAll('\\n', '\n');
  const phone = /(?<!\d)(?:\+?84|0)(?:[ .-]*\d){9}(?!\d)/g;
  const redactPhone = value => value.replace(phone, '[Đã ẩn số điện thoại]');
  const paymentPrompt = text.startsWith('Bạn muốn thanh toán bằng cách nào?');
  const isCoupon = /^[A-Z0-9][A-Z0-9-]{2,23}$/i.test(content.trim()) &&
    (step === 'coupon' || stage === 'review');
  const customer = step === 'phone' || stage === 'phone_received' ? '[Đã ẩn số điện thoại]'
    : step === 'address' || (!step && paymentPrompt) ? '[Đã ẩn địa chỉ giao hàng]'
      : isCoupon ? '[Khách nhập mã giảm giá]' : redactPhone(content);
  const assistant = redactPhone(text)
    .replace(/^Nhập địa chỉ (?:theo mẫu:|nhận hàng\.).*$/gm, 'Nhập địa chỉ nhận hàng, gồm tỉnh/thành và xã/phường.')
    .replace(/(Chọn đúng tỉnh\/thành và xã\/phường\..*?) Ví dụ:.*$/gm, '$1')
    .replace(/^(?:Giao đến|Địa chỉ mặc định|Địa chỉ đã chọn|Địa chỉ đã lưu \d+|Người nhận):.*$/gm, '[Đã ẩn thông tin giao hàng]')
    .replace(/^Địa chỉ chưa khớp đầy đủ\..*$/gm, 'Địa chỉ cần khách xác nhận.');
  return JSON.stringify({ customer, assistant });
}

function productMatches(products, text, { preferExactName = true } = {}) {
  const query = part(text);
  if (!query) return [];
  const exactSku = products.find(product => normal(product.id) === query);
  if (exactSku) return [exactSku];
  const terms = query.replace(/(\d+)\s*(gb|tb)\b/g, '$1 $2').split(/\s+/);
  const matches = products.filter(product => {
    const name = normal(product.name + ' ' + product.variant).replace(/(\d+)\s*(gb|tb)\b/g, '$1 $2').split(' ');
    const brand = normal(product.brand);
    return terms.every(term => name.includes(term) || brand === term);
  });
  const exactName = matches.filter(product => normal(product.name) === query);
  return preferExactName && exactName.length ? exactName : matches;
}

function warrantyText(item) {
  const name = item.name + ' (' + item.variant + ')';
  const warranty = item.specs['Bảo hành']?.trim();
  if (!warranty || normal(warranty).startsWith('chua cong bo')) {
    return 'Mạch Mobile chưa công bố chính sách bảo hành cho ' + name + '. Bạn có thể hỏi nhân viên để xác nhận trước khi đặt.';
  }
  return 'Thông tin bảo hành của ' + name + ': ' + warranty.replace(/\.$/, '') + '.';
}

function warrantyProducts(products, text) {
  const query = ' ' + text + ' ';
  const contains = value => query.includes(' ' + normal(value) + ' ');
  const sku = products.find(item => contains(item.id));
  if (sku) return [sku];
  const named = products.filter(item => contains(item.name));
  const longest = Math.max(0, ...named.map(item => normal(item.name).length));
  const matches = longest ? named.filter(item => normal(item.name).length === longest)
    : productMatches(products, text.replace(/\b(?:chinh sach|bao hanh|bao lau|the nao|may thang|may nam|cho|biet|con|cua|la|vay)\b/g, ' '));
  const byVariant = matches.map(item => ({ item, score: item.variant.split('·').filter(contains).length }));
  const best = Math.max(0, ...byVariant.map(row => row.score));
  return byVariant.filter(row => row.score === best).map(row => row.item);
}

function productLink(product, label = product.name) {
  return { url: '/#product-' + product.id, label: 'Xem ' + label };
}

function listReply(intro, items, { footer = '', numbered = false, link, text } = {}) {
  const lines = items.map(({ title, details, plainText }, index) =>
    (numbered ? (index + 1) + '. ' : '') + (plainText ?? [title, ...details].join(' · ')));
  const links = items.flatMap(item => item.link ? [item.link] : []);
  return reply(text ?? [intro, ...lines, footer].filter(Boolean).join('\n'), {
    ...(link ? { link } : {}),
    ...(links.length ? { links } : {}),
    presentation: {
      intro, footer, numbered,
      items: items.map(({ title, details, link: itemLink }) => ({
        title, details, ...(itemLink ? { link: itemLink } : {}),
      })),
    },
  });
}

// Use inline links for catalog search only when each bullet names a known SKU.
function catalogList(content, products) {
  const lines = content.split('\n');
  const intro = lines[0]?.startsWith('• ') ? '' : lines.shift();
  const linksBySku = new Map(products.map(product => [product.id, productLink(product)]));
  const items = lines.map(line => {
    const row = /^• (.+?) \(([A-Z0-9-]+)\)(?: (?:—|·) (.+))?$/.exec(line);
    if (!row || !linksBySku.has(row[2])) return null;
    return { title: row[1], details: [row[2], row[3]].filter(Boolean), link: linksBySku.get(row[2]) };
  });
  if (!items.length || items.some(item => !item) || new Set(items.map(item => item.link.url)).size !== products.length) return null;
  return listReply(intro, items, { text: content });
}

function orderLink() {
  return { link: { url: '/#orders', label: 'Xem đơn hàng của tôi' } };
}

function paymentLink(id) {
  return { link: { url: '/#pay-' + id, label: 'Mở trang thanh toán trực tuyến' }, qr: '/api/shop/payments/' + id + '/qr' };
}

function summarizeOrders(orders, code, filters) {
  const description = !code && filters.map(groups => groups
    .map(group => group.map(rule => rule.label).join(' hoặc ')).join(' và ')).join(' hoặc ');
  const list = code ? orders.filter(order => order.id === code)
    : filters.length ? orders.filter(order => filters.some(groups => groups.every(group => group.some(rule => rule.matches(order)))))
    : orders;
  if (!list.length) {
    const message = code ? 'Không tìm thấy mã đơn đó trong tài khoản của bạn.'
      : description ? 'Bạn không có đơn hàng ' + description + '.' : 'Tài khoản của bạn chưa có đơn hàng.';
    return reply(message, orderLink());
  }
  const items = list.slice(0, 5).map(order => {
    const status = labels[order.status] || order.status;
    const names = order.items.map(item => item.name + ' × ' + item.quantity).join(', ');
    const total = money.format(order.total);
    const payment = payments[order.payment_status];
    const charges = code && order.subtotal != null ? [
      'Tạm tính: ' + money.format(order.subtotal),
      'Giảm giá: ' + money.format(order.discount_amount),
      'Phí vận chuyển: ' + money.format(order.shipping_fee),
    ] : [];
    return {
      title: order.id,
      details: [status, names, 'Tổng tiền: ' + total, payment, ...charges].filter(Boolean),
      plainText: [order.id, status, names, total, payment].filter(Boolean).join(' · ')
        + (charges.length ? '\n' + charges.join('\n') : ''),
    };
  });
  const heading = 'Bạn có ' + list.length + ' đơn hàng' + (description ? ' ' + description : '');
  return listReply(heading + ':', items, {
    ...orderLink(), footer: list.length > 5 ? 'Mở trang đơn hàng để xem thêm.' : '',
  });
}

export function createCommerceChat({ db, catalog, orderList, orderQuote, writeOrder, checkoutTotals, chooseAdviceStyle, listAddresses, searchCatalog, categoryAliases }) {
  const offersBySession = new Map();
  const saveOffer = (scope, offer) => {
    if (!scope) return;
    offersBySession.delete(scope);
    if (offersBySession.size >= 1000) offersBySession.delete(offersBySession.keys().next().value);
    offersBySession.set(scope, { ...offer, expires: Date.now() + draftAge });
  };
  const insertTurn = db.prepare(`INSERT INTO commerce_chat_turns (user_id, content, reply, created_at)
    VALUES (?, ?, ?, ?)`);
  const insertPayment = db.prepare(`INSERT INTO commerce_chat_turns (user_id, reply, created_at, payment_order_id)
    VALUES (?, ?, ?, ?) ON CONFLICT(payment_order_id) DO NOTHING`);
  const recentTurns = db.prepare(`SELECT t.content, t.reply, t.created_at, o.id AS invoiced_order
    FROM commerce_chat_turns t LEFT JOIN orders o ON o.id=t.payment_order_id AND o.user_id=t.user_id
      AND o.payment_method='demo' AND o.payment_status='paid'
    WHERE t.user_id=? ORDER BY t.id DESC LIMIT 100`);
  const enqueue = db.prepare(`INSERT INTO commerce_chat_sync
    (event_id,user_id,guest_id,conversation_id,order_id,event,created_at,detail) VALUES (?,?,?,?,?,?,?,?)`);

  // Older turns do not carry a conversation ID. Restore only exact, unique matches.
  transaction(db, () => {
    const matches = db.prepare(`SELECT s.id,s.event,t.content,t.reply
      FROM commerce_chat_sync s JOIN commerce_chat_turns t ON t.user_id=s.user_id AND t.created_at=s.created_at
      WHERE s.detail IS NULL AND s.delivered>=0 AND s.event!='paid' AND t.content IS NOT NULL
      AND (SELECT COUNT(*) FROM commerce_chat_turns m WHERE m.user_id=s.user_id AND m.created_at=s.created_at)=1`).all();
    const update = db.prepare('UPDATE commerce_chat_sync SET detail=?, delivered=0 WHERE id=?');
    for (const row of matches) {
      update.run(dashboardDetail(row.content, JSON.parse(row.reply), null, row.event), row.id);
    }
  });

  function publish(userId, target, content, result, createdAt, step = null, stage = 'turn', orderId = null) {
    if (!target) return;
    enqueue.run(randomBytes(16).toString('hex'), userId, target.guest_id, target.conversation_id,
      orderId, stage, createdAt, dashboardDetail(content, result, step, stage));
  }

  function recordPayment(userId, orderId, paidAt) {
    const result = reply('Đơn ' + orderId + ' đã thanh toán.', orderLink());
    if (!insertPayment.run(userId, JSON.stringify(result), paidAt, orderId).changes) return;
    db.prepare(`INSERT INTO commerce_chat_sync (event_id,user_id,guest_id,conversation_id,order_id,event,created_at)
      SELECT ?,user_id,guest_id,conversation_id,order_id,'paid',? FROM commerce_chat_sync
      WHERE user_id=? AND order_id=? AND event='awaiting_payment' ORDER BY id LIMIT 1`)
      .run(randomBytes(16).toString('hex'), paidAt, userId, orderId);
  }

  // Older checkout turns were kept in memory. Restore only the payment facts saved with the order.
  const previousPayments = db.prepare(`SELECT o.user_id, o.id, o.updated_at FROM demo_payments p
    JOIN orders o ON o.id=p.order_id LEFT JOIN commerce_chat_turns t ON t.payment_order_id=o.id
    WHERE o.payment_status='paid' AND t.id IS NULL ORDER BY o.updated_at`).all();
  for (const order of previousPayments) recordPayment(order.user_id, order.id, order.updated_at);

  function deliveryActions(userId, draft) {
    const saved = listAddresses(userId);
    const actions = [];
    if (saved.some(address => address.is_default)) {
      actions.push(button('Xác nhận địa chỉ'));
    }
    if (draft.step === 'address_choice') {
      draft.addressChoices?.forEach((id, index) => {
        if (saved.some(address => address.id === id)) {
          const label = 'Chọn địa chỉ ' + (index + 1);
          actions.push({ label, message: label });
        }
      });
    } else if (saved.length) {
      actions.push(button('Đổi địa chỉ'));
    }
    actions.push(button('Nhập địa chỉ mới', 'Địa chỉ mới'));
    return actions;
  }

  function checkoutActions(userId, draft) {
    const cancel = button('Hủy');
    switch (draft?.step) {
      case 'confirm_address':
      case 'address_choice':
        return deliveryActions(userId, draft);
      case 'payment':
        return [button('Thanh toán khi nhận hàng', 'COD'), button('Thanh toán trực tuyến', 'Trực tuyến')];
      case 'coupon':
        return [
          ...(draft.couponChoices || []).map((code, index) => button('Áp dụng ' + code, 'Chọn mã ' + (index + 1))),
          ...(!draft.couponChoices?.length ? [button('Xem mã giảm giá')] : []),
          button('Bỏ qua mã giảm giá', 'Bỏ qua'), cancel,
        ];
      case 'review':
        return [button('Xác nhận'), cancel];
      default:
        return [];
    }
  }

  function activeCheckout(session, table = 'chat_checkout') {
    const row = session && db.prepare(`SELECT draft FROM ${table} WHERE session_digest=? AND expires>?`).get(session, Date.now());
    return draftFrom(row);
  }

  function history(userId, session) {
    const messages = recentTurns.all(userId).reverse().flatMap(turn => {
      const { text, link, links, qr, presentation } = JSON.parse(turn.reply);
      const messages = [];
      if (turn.content !== null) messages.push({ sender: 'customer', content: turn.content, created_at: turn.created_at });
      const restored = /^(?:Bạn muốn thanh toán bằng cách nào\?|Vui lòng kiểm tra đơn:|Chi phí đã thay đổi\. Vui lòng kiểm tra đơn:|Bạn có \d+ đơn hàng:)/.test(text)
        ? text.replaceAll('\\n', '\n') : text;
      const invoice = turn.invoiced_order && { url: invoicePath(turn.invoiced_order), label: 'Tải hóa đơn PDF' };
      messages.push({ sender: 'ai', content: invoice ? 'Đơn ' + turn.invoiced_order + ' đã thanh toán.' : restored, link,
        links: invoice ? [invoice, ...(link ? [link] : [])] : links,
        presentation: invoice ? undefined : presentation, qr, created_at: turn.created_at });
      return messages;
    });
    const latest = messages.at(-1);
    if (latest?.sender === 'ai') latest.actions = checkoutActions(userId, activeCheckout(session));
    return messages;
  }

  async function handle(user, session, content, target, guestScope, facebook) {
    const table = facebook ? 'facebook_checkout' : 'chat_checkout';
    if (facebook) {
      const receipt = db.prepare('SELECT result FROM facebook_order_receipts WHERE session_digest=? AND message_id=?')
        .get(session, facebook.messageId);
      if (receipt) return JSON.parse(receipt.result);
    }
    const text = normal(content);
    const foldedContent = content.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
    const code = /\bMM-[A-Z0-9]+\b/i.exec(content)?.[0].toUpperCase();
    const scope = session || guestScope;
    const previous = offersBySession.get(scope);
    const offer = previous?.expires > Date.now() ? previous : null;
    const budget = budgetFrom(foldedContent) || budgetFrom(text);
    const gameProfiles = gamesFrom(text);
    const photoScene = photoSceneFrom(text);
    const previousFocusedAdvice = offer?.use === 'game' || offer?.use === 'camera';
    const use = useFrom(text, gameProfiles) || (photoScene && offer?.use === 'camera' ? 'camera' : null);
    const priceFollowup = !use && previousFocusedAdvice && content.length <= 300 && !orderQuery.test(text)
      ? browseRequest('Điện thoại ' + content) : undefined;
    const followsPhoneAdvice = !use && previousFocusedAdvice && Boolean(budget || priceFollowup?.prices?.length);
    const asksAdvice = Boolean(use || budget || followsPhoneAdvice || /\b(?:tu van|goi y|dien thoai nao|may nao phu hop|nen mua|(?:muon|can) mua (?:dien thoai|may)(?:$| a$))\b/.test(text));
    const activeDraft = activeCheckout(session, table);
    const step = activeDraft?.step;
    const inCheckout = step && step !== 'done';
    const categorySelection = !inCheckout && offer?.ids.length && !warrantyQuestion.test(text);
    const pickCommand = inCheckout && offer?.browse ? null : pickOffer.exec(text);
    const pick = pickCommand?.[2] ?? (categorySelection ? viewOffer.exec(text)?.[1] : undefined);
    const indexOf = value => ({ nhat: 1, mot: 1, hai: 2, ba: 3, tu: 4, bon: 4, nam: 5, sau: 6 })[value] || Number(value);
    const pickIndex = indexOf(pick);
    const available = categorySelection ? catalog().filter(item => offer.ids.includes(item.id)) : [];
    const pickedByName = categorySelection && !pick && !/\b(?:nao|bao nhieu|bao lau|khong|thong so)\b/.test(text)
      ? productMatches(available, text.replace(/^(?:xem|chon|lay|mua|dat) /, '')) : [];
    const privateInput = /\b(?:dia chi|giao hang|so dien thoai|nguoi nhan|duong|phuong|xa|tinh|quan|huyen|ngo|hem|toa nha|0\d{8,10})\b|@/;
    const privacyText = gameProfiles.some(game => game.name === 'Liên Quân Mobile')
      ? foldedContent.replace(/\blien quan\b/g, '') : foldedContent;
    const hasPrivateInput = privateInput.test(privacyText.replace(/\bchup xa\b/g, ''));
    const browse = (!inCheckout || step === 'product') && !pick && !warrantyQuestion.test(text) && content.length <= 300
      && !hasPrivateInput ? browseRequest(content, categoryAliases?.()) : null;
    const remainder = browse?.category && text.replace(new RegExp('\\b' + browse.phrase + '\\b'), '').trim();
    const matchingNames = remainder ? productMatches(catalog().filter(item => item.category === browse.category), remainder) : [];
    const reference = offerReference.exec(text)?.[1];
    const refersToCurrent = currentOfferReference.test(text) || /\bvua gioi thieu\b/.test(text);
    const listedId = pick ? offer?.ids[pickIndex - 1]
      : reference ? offer?.ids[indexOf(reference) - 1]
      : pickedByName.length === 1 ? pickedByName[0].id : undefined;
    const namedPurchase = /^(?:(?:toi|minh|em) )?(?:(?:muon|can) )?(?:mua|dat|lay|chot) /.test(text)
      && productMatches(catalog(), content).length > 0;
    const buying = !warrantyQuestion.test(text) && !purchaseInquiry.test(text) && (
      (!asksAdvice && (purchase.test(text) || namedPurchase)) ||
      Boolean(pickCommand && pickCommand[1] !== 'chon') || buyCurrentOffer.test(text));
    const namedCategoryPurchase = buying && matchingNames.length === 1 && !browse.prices.length && !browse.specs.length;
    const pickedId = buying || (inCheckout && pickCommand)
      ? listedId ?? (refersToCurrent ? offer?.selectedId : undefined) ??
        (namedCategoryPurchase ? matchingNames[0].id : undefined)
      : undefined;
    const asksCoupons = couponQuestion.test(text) || /^(?:xem ma(?: dung duoc)?|ma giam gia|voucher|coupon|khuyen mai|uu dai)$/.test(text);
    const orderFilters = orderSubject.test(text) ? parseOrderFilters(text)
      : offer?.orderLookup && !inCheckout ? followupOrderFilters(text) : [];
    const lookup = !buying && !asksCoupons && !asksAdvice && !cancelCheckout.test(text) && !(['review', 'payment', 'done'].includes(step) && yes.test(text)) &&
      (orderQuery.test(text) || orderFilters.length > 0 || (Boolean(code) && !listedId && !catalog().some(item => item.id === code)));
    const focusedAdvice = (use === 'game' || use === 'camera' || followsPhoneAdvice) && !inCheckout && !buying && !lookup && !asksCoupons && !reference &&
      !refersToCurrent && !warrantyQuestion.test(text) && !browse?.ambiguous && !hasPrivateInput &&
      (!browse?.category || browse.category === 'Điện thoại') &&
      !catalog().some(item => code === item.id || (' ' + text + ' ').includes(' ' + normal(item.name) + ' '));
    if (facebook && lookup) return reply('Bạn có thể nhắn nhân viên Fanpage để được hỗ trợ kiểm tra đơn.');
    if (offer?.orderLookup && !lookup) {
      // Keep product selections, but require a new order lookup after a topic change.
      offersBySession.set(scope, { ...offer, orderLookup: false });
    }
    if (facebook && !buying && !inCheckout && !(step === 'done' && yes.test(text))) return { handled: false };
    const record = result => {
      if (facebook) return result;
      if (user?.role === 'customer' || target) transaction(db, () => {
        const now = new Date().toISOString();
        if (user?.role === 'customer') insertTurn.run(user.id, content, JSON.stringify(result), now);
        publish(user?.role === 'customer' ? user.id : null, target, content, result, now);
      });
      return user?.role === 'customer' ? { ...result, actions: checkoutActions(user.id, activeDraft) } : result;
    };
    const resume = inCheckout ? '\nĐơn nháp vẫn được giữ. ' + ({
      product: 'Bạn đang chọn sản phẩm.', confirm_product: 'Bạn đang xác nhận máy và số lượng.',
      phone: 'Bạn có thể nhập tiếp số điện thoại.', address: 'Bạn có thể nhập tiếp địa chỉ giao hàng.',
      address_choice: 'Bạn đang chọn địa chỉ giao hàng.',
      confirm_address: 'Bạn đang xác nhận địa chỉ mặc định.', payment: 'Bạn đang chọn cách thanh toán.',
      coupon: couponPrompt, review: 'Nhắn “Xác nhận” khi đã kiểm tra đơn.',
    }[step] || '') : '';
    if (!inCheckout && buying && (pick || reference || refersToCurrent) && !pickedId) {
      return record(reply('Bạn cho mình số thứ tự trong danh sách hoặc tên mẫu muốn đặt nhé.'));
    }
    if (browse?.ambiguous && !lookup && !asksCoupons && !pickedId) {
      return record(reply('Bạn muốn xem điện thoại, tai nghe hay sạc dự phòng? Bạn cho mình tên loại sản phẩm nhé.'));
    }
    if (browse?.category && remainder && !matchingNames.length && !browse.prices.length && !browse.specs.length && purchase.test(text)) {
      const other = productMatches(catalog(), remainder);
      if (other.length === 1 && other[0].category !== browse.category) {
        const item = other[0];
        saveOffer(scope, { ids: [item.id], selectedId: item.id });
        return record(reply(item.name + ' thuộc loại ' + item.category + '. Bạn muốn xem mẫu này hay tìm ' + browse.category.toLowerCase() + '?'));
      }
    }
    if (!focusedAdvice && !inCheckout && browse?.category && !lookup && !asksCoupons && !pickedId && !listedId &&
        !(browse.category === 'Điện thoại' && use && !browse.prices.length && !browse.specs.length)) {
      if (browse.unclearPrice || browse.specs.some(spec => !spec.field)) {
        return record(reply('Bạn cho mình rõ mức giá hoặc thông số muốn lọc, kèm đơn vị nhé.'));
      }
      let results = browseProducts(matchingNames.length ? matchingNames : catalog(), browse);
      if (!browse.priceDescending && browse.advice && results.length > 1 && searchCatalog) {
        const found = await searchCatalog('Gợi ý ' + browse.canonical, undefined, 650);
        const byId = new Map(results.map(item => [item.id, item]));
        const ranked = [...new Set(found?.product_ids || [])].map(id => byId.get(id)).filter(Boolean);
        if (ranked.length) results = ranked;
      }
      results = results.slice(0, 6);
      const phoneBudget = browse.category === 'Điện thoại' && browse.prices.length
        ? { budget, phoneFilters: { ...browse, specs: [] } } : {};
      saveOffer(scope, { browse: true, ...phoneBudget, ids: results.map(item => item.id) });
      if (!results.length) {
        return record(reply('Hiện Mạch Mobile chưa có ' + browse.category.toLowerCase() +
          ' còn hàng phù hợp với yêu cầu này. Bạn có muốn đổi điều kiện tìm không?'));
      }
      const items = results.map(item => ({
        title: item.name,
        details: [money.format(item.price), item.id],
        link: productLink(item),
        plainText: item.name + ' (' + item.id + ') — ' + money.format(item.price),
      }));
      return record(listReply('Mạch Mobile gợi ý các mẫu ' + browse.category.toLowerCase() + ' đang có hàng:', items, {
        numbered: true, footer: 'Nhắn “xem mẫu 1”, tên hoặc mã sản phẩm để xem chi tiết.',
      }));
    }
    const productQuestion = /\b(?:bao nhieu|bao lau|thong so|thong tin|goi y|tu van|nen mua|phu hop|tai nghe|sac du phong|it nhat|toi da|ram|bo nho trong|dung luong)\b/;
    if (!focusedAdvice && searchCatalog && !budget?.ceiling && !listedId && !reference && !refersToCurrent && !inCheckout && !buying && !lookup && !asksCoupons && content.length <= 300 &&
        !hasPrivateInput &&
        (asksAdvice || productQuestion.test(text))) {
      const found = await searchCatalog(content, offer?.selectedId);
      if (typeof found?.content === 'string' && found.content && Array.isArray(found.product_ids)) {
        const live = catalog();
        const items = found.product_ids.map(id => live.find(item => item.id === id)).filter(Boolean);
        if (items.length === found.product_ids.length) {
          saveOffer(scope, { budget, use, ids: items.map(item => item.id),
            selectedId: items.length === 1 ? items[0].id : undefined });
          return record(catalogList(found.content, items) ?? reply(found.content, {
            links: items.map(item => productLink(item)),
          }));
        }
      }
    }
    const currentWarranty = (offer?.selectedId && !/\b(?:shop|cua hang|mach mobile)\b/.test(text) &&
        shopWarrantyQuestion.test(text.replace(/^con /, '')));
    if (!buying && !lookup && !asksCoupons && (
        (!inCheckout && (pick || listedId)) || reference || refersToCurrent || currentWarranty)) {
      const referencedId = pick || reference ? listedId : (listedId ?? offer?.selectedId);
      if (!referencedId) {
        const prompt = offer?.ids.length
          ? 'Bạn cho mình số thứ tự hoặc tên máy trong danh sách vừa gợi ý nhé.'
          : 'Mình chưa xác định được mẫu bạn đang nói tới. Bạn cho mình tên máy hoặc nhờ mình gợi ý lại nhé.';
        return record(reply(prompt + resume));
      }
      const item = catalog().find(product => product.id === referencedId);
      if (!item) return record(reply('Mẫu bạn chọn hiện không còn trong danh mục. Mình có thể gợi ý mẫu tương tự cho bạn.' + resume));
      saveOffer(scope, { ...offer, selectedId: item.id });
      const name = item.name + ' (' + item.variant + ')';
      const detail = warrantyQuestion.test(text)
        ? warrantyText(item)
        : name + ' — ' + money.format(item.price) + '.\n' +
          Object.entries(item.specs).filter(([label, value]) => label !== 'Bảo hành' && value).slice(0, 5)
            .map(([label, value]) => label + ': ' + value).join('\n') +
          (inCheckout ? '' : '\nKhi muốn mua, bạn có thể nhắn “Đặt mẫu này”.');
      return record(reply(detail + resume, { link: { url: '/#product-' + item.id, label: 'Xem ' + item.name } }));
    }
    if (!buying && !lookup && !asksCoupons && warrantyQuestion.test(text)) {
      const matches = warrantyProducts(catalog(), text);
      if (matches.length === 1) {
        const item = matches[0];
        saveOffer(scope, { budget: offer?.budget, use: offer?.use, ids: offer?.ids ?? [], selectedId: item.id });
        return record(reply(warrantyText(item) + resume, { link: { url: '/#product-' + item.id, label: 'Xem ' + item.name } }));
      }
      if (matches.length > 1) {
        const samePolicy = matches[0].specs['Bảo hành'];
        if (samePolicy && !normal(samePolicy).startsWith('chua cong bo') &&
          matches.every(item => item.name === matches[0].name && item.specs['Bảo hành'] === samePolicy)) {
          return record(listReply('Các phiên bản ' + matches[0].name + ' tại Mạch Mobile có cùng chính sách: ' + samePolicy,
            matches.map(item => ({ title: item.variant, details: [item.id], link: productLink(item, item.variant) })),
            { footer: resume.trim() }));
        }
        return record(reply('Bạn muốn kiểm tra bảo hành cho phiên bản nào?\n' +
          matches.slice(0, 6).map(item => '• ' + item.name + ' (' + item.variant + ')').join('\n') + resume));
      }
      if (!asksAdvice) {
        const answer = shopWarrantyQuestion.test(text)
          ? 'Chính sách mặc định của Mạch Mobile: ' + demoWarranty + ' Bạn cho mình tên máy để kiểm tra thông tin của phiên bản cụ thể nhé.'
          : 'Bạn cho mình tên hoặc mã sản phẩm để mình kiểm tra chính sách bảo hành của đúng mẫu nhé.';
        return record(reply(answer + resume));
      }
    }
    if (!lookup && !buying && asksCoupons && !['coupon', 'review'].includes(step)) {
      return record(reply(couponListText(publicCoupons(db, null, checkoutTotals), false) + resume));
    }
    if (!lookup && !buying && (asksAdvice || greeting.test(text))) {
      if (!asksAdvice) return record(reply('Mạch Mobile xin chào bạn! Bạn đang tìm máy chơi game, chụp ảnh hay muốn mình gợi ý theo tầm giá ạ?' + resume));
      const phoneRequest = focusedAdvice ? browse ?? priceFollowup ?? browseRequest('Điện thoại ' + content) : undefined;
      if (phoneRequest?.unclearPrice || phoneRequest?.specs?.some(spec => !spec.field)) {
        return record(reply('Bạn cho mình rõ mức giá hoặc thông số muốn lọc, kèm đơn vị nhé.'));
      }
      const priorPhoneAdvice = focusedAdvice && (previousFocusedAdvice || offer?.phoneAdvice || offer?.phoneFilters) ? offer : undefined;
      const phoneFilters = phoneRequest?.prices?.length || phoneRequest?.specs?.length ? phoneRequest
        : focusedAdvice && !budget ? priorPhoneAdvice?.phoneFilters : undefined;
      let adviceBudget = focusedAdvice ? budget || priorPhoneAdvice?.budget : budget || offer?.budget;
      if (phoneFilters?.prices.length && !(phoneFilters.prices.length === 1 && phoneFilters.priceDescending &&
          phoneFilters.prices[0][1] === adviceBudget?.amount)) adviceBudget = undefined;
      const adviceUse = use || offer?.use;
      const preference = {
        budget: adviceBudget,
        use: adviceUse,
        gameProfiles: focusedAdvice && adviceUse === 'game'
          ? (gameProfiles.length ? gameProfiles : priorPhoneAdvice?.gameProfiles) : undefined,
        photoScene: focusedAdvice && adviceUse === 'camera' ? photoScene ?? priorPhoneAdvice?.photoScene : undefined,
        priceLimited: Boolean(phoneFilters?.priceDescending),
        economy: focusedAdvice && /\b(?:gia re|binh dan|tiet kiem|gia thap|re nhat|vua tien)\b/.test(text),
      };
      const candidates = phoneFilters ? browseProducts(catalog(), phoneFilters) : catalog();
      const products = advise(candidates, preference);
      const style = products.length ? await chooseAdviceStyle(preference.use, products) : 0;
      saveOffer(scope, { ...preference, phoneAdvice: true, phoneFilters, ids: products.map(product => product.id) });
      const advice = adviceReply(products, preference, style);
      if (!advice.items.length) return record(reply(advice.intro + resume));
      return record(listReply(advice.intro, advice.items.map((item, index) => ({
        ...item, link: productLink(products[index]),
      })), { numbered: true, footer: advice.footer + resume }));
    }
    if (!inCheckout && !buying && !lookup && content.includes(',')) {
      try {
        checkoutAddress(content);
        return reply('Bạn chưa có đơn nháp. Hãy chọn sản phẩm để bắt đầu đặt hàng rồi nhập địa chỉ ở bước giao hàng.');
      } catch (error) {
        if (!(error instanceof CheckoutError)) throw error;
      }
    }
    if (user?.role !== 'customer') {
      return buying || lookup
        ? record(reply('Vui lòng đăng nhập tài khoản khách hàng để đặt hoặc xem đơn.', { link: { url: '/#login', label: 'Đăng nhập' } }))
        : { handled: false };
    }

    let orderEvent;
    return transaction(db, () => {
      if (facebook) {
        const receipt = db.prepare('SELECT result FROM facebook_order_receipts WHERE session_digest=? AND message_id=?')
          .get(session, facebook.messageId);
        if (receipt) return JSON.parse(receipt.result);
        const result = handleCustomer();
        if (orderEvent) {
          db.prepare('INSERT INTO facebook_order_receipts VALUES (?,?,?)').run(session, facebook.messageId, JSON.stringify(result));
        }
        return result;
      }
      const prior = db.prepare('SELECT draft FROM chat_checkout WHERE session_digest=? AND expires>?').get(session, Date.now());
      const previousStep = draftFrom(prior)?.step;
      const result = handleCustomer();
      if (result.handled) {
        const createdAt = new Date().toISOString();
        insertTurn.run(user.id, content, JSON.stringify(result), createdAt);
        const next = db.prepare('SELECT draft FROM chat_checkout WHERE session_digest=?').get(session);
        const nextDraft = draftFrom(next);
        const nextStep = nextDraft?.step;
        const event = db.prepare('SELECT user_id FROM commerce_chat_sync WHERE guest_id=? LIMIT 1').get(target?.guest_id ?? '');
        if (target && (!event || event.user_id === user.id)) {
          const stage = orderEvent?.stage || (lookup ? 'lookup' : {
            confirm_product: 'product_selected', confirm_address: 'product_confirmed', phone: 'product_confirmed',
            address: 'phone_received', coupon: 'address_received', review: 'review',
          }[nextStep]);
          const transition = nextStep !== 'done' && (previousStep !== nextStep || buying);
          const syncStage = !lookup && !orderEvent && buying && !stage ? 'start' :
            !lookup && previousStep && !nextStep ? 'cancelled' : stage;
          publish(user.id, target, content, result, createdAt, lookup ? null : previousStep,
            syncStage && (lookup || orderEvent || transition) ? syncStage : 'turn', orderEvent?.id ?? null);
        }
        return { ...result, actions: checkoutActions(user.id, nextDraft) };
      }
      return result;
    });

    function handleCustomer() {
      if (lookup) {
        const result = summarizeOrders(orderList(user.id), code, orderFilters);
        if (!facebook) saveOffer(scope, { ...offer, ids: offer?.ids ?? [], orderLookup: true });
        return result;
      }
      const now = Date.now();
      db.prepare(`DELETE FROM ${table} WHERE expires<=?`).run(now);
      const row = db.prepare(`SELECT draft FROM ${table} WHERE session_digest=?`).get(session);
      if (!buying && !row && !cancelCheckout.test(text)) {
        return phoneFormat.test(content.trim())
          ? reply('Bạn có thể nhập số điện thoại sau khi bắt đầu đặt hàng.')
          : { handled: false };
      }
      let draft = draftFrom(row) || { step: 'product' };
      function save(next, result) {
        db.prepare(`INSERT INTO ${table} VALUES (?,?,?) ON CONFLICT(session_digest)
          DO UPDATE SET draft=excluded.draft,expires=excluded.expires`).run(session, JSON.stringify({ ...next, invalidAttempts: next.step === draft.step ? (next.invalidAttempts ?? 0) : 0 }), now + draftAge);
        return result;
      }
      function clear() {
        db.prepare(`DELETE FROM ${table} WHERE session_digest=?`).run(session);
      }
      function invalid(hint) {
        const invalidAttempts = (draft.invalidAttempts || 0) + 1;
        if (invalidAttempts >= 3) {
          clear();
          return reply('Lệnh không đúng (3/3). Đã hủy đơn nháp. Nhắn “Tôi muốn đặt hàng” để bắt đầu lại.');
        }
        return save({ ...draft, invalidAttempts }, reply('Lệnh không đúng (' + invalidAttempts + '/3). ' + hint));
      }

      if (cancelCheckout.test(text)) {
        if (!row || draft.step === 'done') return reply('Bạn chưa có phiên đặt hàng nào đang mở.', orderLink());
        clear();
        return reply('Đã dừng phiên đặt hàng. Bạn có thể nhắn “Tôi muốn đặt đơn hàng” để bắt đầu lại.');
      }
      if (draft.step === 'done') {
        if (yes.test(text) || (/^(?:1|2|cod|online|truc tuyen|thanh toan (?:khi nhan hang|truc tuyen))$/.test(text))) return draft.result;
        if (!buying) return { handled: false };
        draft = { step: 'product' };
      }
      const products = catalog();
      const choosingFromDraft = (draft.step === 'product' && draft.choices?.length) || draft.step === 'address_choice' ||
        (draft.step === 'confirm_product' && Number.isInteger(requestedQuantity(text)));
      if (!choosingFromDraft && pick && offer && !pickedId) return invalid('Bạn hãy chọn một mẫu theo số trong danh sách vừa gợi ý nhé.');
      const newProduct = !choosingFromDraft && pickedId ? products.find(item => item.id === pickedId) : null;
      if (!choosingFromDraft && pickedId && !newProduct) return invalid('Mẫu này đã ngừng bán. Bạn hãy chọn sản phẩm khác.');
      if (newProduct && draft.step !== 'product') {
        if (!yes.test(text)) return save({ ...draft, replacementId: newProduct.id },
          reply('Bạn muốn đổi máy trong đơn nháp sang ' + newProduct.name + '? Nhắn “Đúng” để đổi hoặc “Không” để giữ đơn.'));
      }
      const product = products.find(item => item.id === draft.productId);
      if (draft.productId && !product) {
        return save({ step: 'product' }, reply('Sản phẩm này đã ngừng bán. Bạn muốn chọn sản phẩm nào khác?'));
      }
      function choose(item) {
        saveOffer(scope, { ...offer, ids: [], selectedId: item.id });
        if (item.stock < 1) return save({ step: 'product' }, reply(item.name + ' đang hết hàng. Bạn muốn chọn sản phẩm nào khác?'));
        return save({ step: 'confirm_product', productId: item.id }, reply(
          'Bạn muốn đặt ' + item.name + ' (' + item.variant + '), giá ' + money.format(item.price) +
          '. Bạn muốn đặt bao nhiêu chiếc? Nhập số lượng từ 1 đến ' + Math.min(20, item.stock) + '.'
        ));
      }
      if (draft.replacementId && (yes.test(text) || no.test(text))) {
        const { replacementId, ...unchanged } = draft;
        const replacement = products.find(item => item.id === replacementId && item.stock > 0);
        if (no.test(text) || !replacement) return save(unchanged, reply('Mình giữ máy ban đầu.' + resume));
        if (unchanged.quantity && replacement.stock >= unchanged.quantity) {
          const next = { ...unchanged, productId: replacementId, coupon: null, quote: null };
          if (next.address && next.phone && ['coupon', 'review', 'payment'].includes(next.step)) {
            return save({ ...next, step: 'coupon', couponChoices: undefined }, reply('Đã đổi sang ' + replacement.name + '. ' + couponPrompt));
          }
          return save(next, reply('Đã đổi sang ' + replacement.name + '.' + resume));
        }
        return choose(replacement);
      }
      function orderData(next, method = 'cod') {
        return {
          address: next.address, phone: next.phone, recipient_name: next.recipient, payment_method: method,
          coupon_code: next.coupon, confirm_address: true,
          facebook_conversation_id: facebook ? session : null,
          items: [{ id: product.id, quantity: next.quantity }],
        };
      }
      function review(next, totals, prefix = '') {
        return save({ ...next, step: 'review', quote: totals }, reply(
          prefix + 'Vui lòng kiểm tra đơn:\n' + product.name + ' × ' + next.quantity +
          '\nTạm tính: ' + money.format(totals.subtotal) +
          '\nGiảm giá: ' + money.format(totals.discount_amount) +
          '\nPhí vận chuyển: ' + money.format(totals.shipping_fee) +
          '\nTổng thanh toán: ' + money.format(totals.total) +
          '\nNgười nhận: ' + oneLine(next.recipient || user.name) + ' · ' + next.phone +
          '\nGiao đến: ' + next.address +
          (facebook
            ? '\nThanh toán khi nhận hàng. Nhắn “Xác nhận” để đặt đơn hoặc “Hủy” để dừng.'
            : '\nNhắn “Xác nhận” để chọn phương thức thanh toán hoặc “Hủy” để dừng.')
        ));
      }
      function quoteOrRetry(next, confirm = false, couponInput = false) {
        let parts;
        try {
          parts = checkoutAddress(next.address);
        } catch (error) {
          if (!(error instanceof CheckoutError)) throw error;
          return save({ ...next, step: 'address' }, reply(error.message));
        }
        if (product.stock < next.quantity) {
          return save({ step: 'product' }, reply('Số lượng tồn kho đã thay đổi. Bạn hãy chọn lại sản phẩm.'));
        }
        try {
          const totals = orderQuote(orderData(next), parts);
          if (confirm && next.quote && ['subtotal', 'discount_amount', 'shipping_fee', 'total']
            .every(key => totals[key] === next.quote[key])) return totals;
          return review(next, totals, confirm ? 'Chi phí đã thay đổi. ' : '');
        } catch (error) {
          if (!error.status) throw error;
          if (couponInput) return invalid(error.message + ' ' + couponPrompt);
          return save({ ...next, step: 'coupon', couponChoices: undefined }, reply(error.message + ' ' + couponPrompt));
        }
      }
      function manualAddress(next) {
        if (facebook) return save({ ...next, step: 'recipient', quote: null }, reply('Bạn cho mình họ tên người nhận hàng nhé.'));
        return save({ ...next, step: 'phone', recipient: user.name, quote: null },
          reply('Xin cho biết số điện thoại người nhận cho địa chỉ mới.'));
      }

      function listDeliveryChoices(next) {
        const saved = facebook ? [] : listAddresses(user.id);
        if (!saved.length) return manualAddress(next);
        const lines = saved.map((address, index) => 'Địa chỉ đã lưu ' + (index + 1) + ': ' +
          oneLine(address.name) + ' · ' + address.address + (address.is_default ? ' (Mặc định)' : ''));
        return save({ ...next, step: 'address_choice', addressChoices: saved.map(address => address.id), quote: null },
          reply('Chọn số của địa chỉ giao hàng, hoặc nhắn “Địa chỉ mới”.\n' + lines.join('\n')));
      }

      function applyDelivery(next, delivery, prefix = '') {
        const updated = {
          ...next, ...delivery, quote: null, addressChoices: undefined, pendingDefault: undefined,
        };
        return save({ ...updated, step: 'coupon', couponChoices: undefined }, reply(prefix + couponPrompt));
      }

      function askDefaultAddress(next, address, prefix = '') {
        return save({ ...next, step: 'confirm_address', pendingDefault: address }, reply(
          prefix + 'Địa chỉ mặc định: ' + oneLine(address.name) + ' · ' + address.phone + ' · ' + address.address +
          '\nBạn có muốn dùng địa chỉ này? Nhắn “Xác nhận địa chỉ”, “Đổi địa chỉ” hoặc “Nhập địa chỉ mới”.'
        ));
      }

      function applySavedDelivery(next, fallback, confirmed = false) {
        const selected = selectedAddress(facebook ? [] : listAddresses(user.id), next, confirmed ? 'xac nhan dia chi' : text);
        if (!selected) return fallback();
        if (next.step === 'confirm_address' && JSON.stringify(next.pendingDefault) !== JSON.stringify(selected)) {
          return askDefaultAddress(next, selected, 'Địa chỉ mặc định đã thay đổi.\n');
        }
        return applyDelivery(next, { address: selected.address, phone: selected.phone, recipient: selected.name },
          (selected.is_default ? 'Địa chỉ mặc định: ' : 'Địa chỉ đã chọn: ') +
          oneLine(selected.name) + ' · ' + selected.address + '\n');
      }

      if (deliverySteps.has(draft.step)) {
        if (confirmAddress.test(text) || (draft.step === 'confirm_address' && yes.test(text))) {
          return applySavedDelivery(draft, () => listDeliveryChoices(draft), draft.step === 'confirm_address' && yes.test(text));
        }
        if (draft.step === 'confirm_address' && no.test(text)) return listDeliveryChoices(draft);
        if (changeDelivery.test(text)) return listDeliveryChoices(draft);
        if (newDelivery.test(text)) return manualAddress(draft);
      }
      if (asksCoupons && ['coupon', 'review'].includes(draft.step)) {
        if (product.stock < draft.quantity) {
          return save({ step: 'product' }, reply('Số lượng tồn kho đã thay đổi. Bạn hãy chọn lại sản phẩm.'));
        }
        const parts = checkoutAddress(draft.address);
        const totals = orderQuote(orderData({ ...draft, coupon: null }), parts);
        const coupons = publicCoupons(db, totals.subtotal, checkoutTotals).slice(0, 10);
        const result = reply(!coupons.length && draft.step === 'review'
          ? 'Hiện chưa có mã công khai dùng được cho đơn này. Nhắn “Đổi mã” để nhập mã riêng hoặc “Xác nhận” để giữ báo giá.'
          : couponListText(coupons, true));
        return coupons.length ? save({ ...draft, step: 'coupon', couponChoices: coupons.map(c => c.code) }, result) : result;
      }
      function finishOrder(method) {
        const parts = checkoutAddress(draft.address);
        const online = method === 'demo';
        const order = writeOrder(user, orderData(draft, method), {
          parts,
          verification: { status: facebook ? 'unverified' : 'verified' },
        }, facebook);
        orderEvent = { id: order.id, stage: online ? 'awaiting_payment' : 'cod_created' };
        const result = online
          ? reply('Đơn ' + order.id + ' · Chờ thanh toán · ' + money.format(order.total) +
            '\nDùng liên kết hoặc quét QR để mở trang thanh toán trực tuyến. Link hết hạn sau 15 phút.', paymentLink(order.payment_id))
          : reply('Đã đặt đơn ' + order.id + ' · Chờ xác nhận · ' + money.format(order.total) + '\nThanh toán khi nhận hàng.', facebook ? {} : orderLink());
        if (facebook) result.order = { id: order.id, name: draft.recipient, phone: draft.phone, address: parts.address };
        return save({ step: 'done', result }, result);
      }

      switch (draft.step) {
        case 'product': {
          const selection = /^(?:(?:chon|lay) )?(?:(?:mau|may|loai) )?(?:(?:thu|so) )?(\d+)(?: a| nhe)?$/.exec(text);
          const choice = selection && draft.choices?.[Number(selection[1]) - 1];
          const matches = newProduct ? [newProduct] : choice ? products.filter(item => item.id === choice)
            : productMatches(browse?.category ? products.filter(item => item.category === browse.category) : products,
              remainder || content, { preferExactName: Boolean(draft.choices?.length) || /\bdat hang\b/.test(text) });
          if (matches.length === 1) return choose(matches[0]);
          if (!matches.length) {
            const prompt = !part(content) ? 'Bạn muốn đặt sản phẩm nào?' : 'Mình chưa tìm thấy sản phẩm phù hợp. Bạn cho mình tên mẫu hoặc mã sản phẩm nhé.';
            if (row && !buying) return invalid(prompt);
            return save({ step: 'product' }, reply(prompt, { link: { url: '/#catalog', label: 'Xem danh mục' } }));
          }
          return save({ step: 'product', choices: matches.map(item => item.id) }, reply(
            'Có vài sản phẩm phù hợp. Nhập số hoặc tên model:\n' + matches.map((item, i) => (i + 1) + '. ' + item.name + ' (' + item.variant + ')').join('\n')
          ));
        }
        case 'confirm_product': {
          if (no.test(text)) return save({ step: 'product' }, reply('Bạn muốn chọn sản phẩm nào khác?'));
          const quantity = requestedQuantity(text);
          if (!Number.isInteger(quantity) || quantity < 1 || quantity > Math.min(20, product.stock)) {
            return invalid('Nhập số lượng từ 1 đến ' + Math.min(20, product.stock) + '.');
          }
          const next = { ...draft, quantity };
          const address = facebook ? null : listAddresses(user.id).find(item => item.is_default);
          if (!address) return manualAddress(next);
          return askDefaultAddress(next, address);
        }
        case 'confirm_address':
          return invalid('Chọn “Xác nhận địa chỉ”, “Đổi địa chỉ” hoặc “Nhập địa chỉ mới”.');
        case 'address_choice':
          return applySavedDelivery(draft, () => invalid('Chọn số địa chỉ trong danh sách hoặc nhập “Địa chỉ mới”.'));
        case 'recipient': {
          const recipient = content.trim();
          if (recipient.length < 2 || recipient.length > 100 || !/^[\p{L}\p{M} .'-]+$/u.test(recipient)) {
            return invalid('Nhập họ tên người nhận hàng.');
          }
          return save({ ...draft, recipient, step: 'phone' }, reply('Bạn cho mình số điện thoại người nhận nhé.'));
        }
        case 'phone': {
          const phone = normalizePhone(content);
          if (!phone) return invalid('Số điện thoại chưa hợp lệ. Vui lòng nhập lại.');
          return save({ ...draft, step: 'address', phone }, reply(
            'Nhập địa chỉ nhận hàng. VD: 57 Vũ Trọng Phụng, Ba Đình, Hà Nội. Hãy nhập địa chỉ chính xác để chúng tôi có thể giao hàng tận tay đến bạn.'
          ));
        }
        case 'address': {
          try {
            return applyDelivery(draft, { address: checkoutAddress(content).address });
          } catch (error) {
            if (!(error instanceof CheckoutError)) throw error;
            return invalid(error.message);
          }
        }
        case 'payment': {
          const method = /^(?:1|cod|thanh toan khi nhan hang|khi nhan hang)$/.test(text) ? 'cod' :
            /^(?:2|online|thanh toan online|thanh toan truc tuyen|truc tuyen)$/.test(text) ? 'demo' : null;
          if (!method) {
            if (yes.test(text)) return reply(paymentPromptText);
            return invalid('Chọn thanh toán khi nhận hàng hoặc thanh toán trực tuyến.');
          }
          const totals = quoteOrRetry(draft, true);
          if (totals.handled) return totals;
          return finishOrder(method);
        }
        case 'coupon': {
          const selection = /^(?:chon (?:ma )?(?:so )?)?(\d{1,2})$/.exec(text);
          const selected = selection && draft.couponChoices?.[Number(selection[1]) - 1];
          if (selection && draft.couponChoices && !selected && !/^[A-Z0-9-]{3,24}$/i.test(content.trim())) {
            return invalid('Số này không có trong danh sách mã. ' + couponPrompt);
          }
          const coupon = /^(?:bo qua(?: ma(?: giam gia)?)?|khong|khong co)$/.test(text) ? null : selected || content.trim();
          return quoteOrRetry({ ...draft, coupon, couponChoices: undefined }, false, true);
        }
        case 'review': {
          if (text === 'doi ma') return save({ ...draft, step: 'coupon', couponChoices: undefined }, reply(couponPrompt));
          if (!yes.test(text)) return invalid('Nhắn “Xác nhận” để tiếp tục hoặc “Hủy” để dừng.');
          const totals = quoteOrRetry(draft, true);
          if (totals.handled) return totals;
          if (facebook) return finishOrder('cod');
          return save({ ...draft, step: 'payment' }, reply(paymentPromptText));
        }
      }
    }
  }
  return { handle, history, recordPayment };
}
