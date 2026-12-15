import { addresses, removeAddress, saveAddress, setDefaultAddress } from './account.mjs';
import { customerExternalId, exportCustomers, getCustomer, listCustomers, updateCustomer } from '../shop-shared/customers.mjs';
import { addressParts, CheckoutError, divisions, normalizePhone, quoteTotals, saveCoupon, saveSpecs,
  shippingRates, variantAttributes, verifyAddress } from '../shop-shared/checkout.mjs';
import { fieldsByType, imagesByType } from './public/product-types.js';
import { createHash, createHmac, randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { createReadStream, statSync } from 'node:fs';
import { createServer, request } from 'node:http';
import { dirname, extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import qrcode from 'qrcode-generator';
import { hashPassword, openStore, transaction, verifyPassword } from './store.mjs';
import { createCommerceChat } from './commerce-chat.mjs';
import { invoicePath, makeInvoice } from './invoice.mjs';
import { integrationAuthorization, integrationWrite, startShopReconciliation } from '../shop-shared/integration-write.mjs';
import { integrationOrderDrafts } from '../shop-shared/integration-order-drafts.mjs';
import { cancellationDetails, expiredReason, setupOrderNotifications } from '../shop-shared/order-notifications.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.SHOP_PORT || 3100);
const host = process.env.SHOP_HOST || '127.0.0.1';
const publicOrigin = process.env.SHOP_PUBLIC_ORIGIN || 'http://localhost:' + port;
const chatbot = new URL(process.env.CHATBOT_API_ORIGIN || 'http://127.0.0.1:8000');
const dashboard = new URL(process.env.CHATBOT_CLIENT_ORIGIN || 'http://127.0.0.1:3000');
const db = openStore(process.env.SHOP_DB || join(root, 'data', 'shop.sqlite'));
const rates = shippingRates(25000, 45000);
const facebookAccountEmail = 'facebook-orders@mach.invalid';
db.exec(`
  CREATE TABLE IF NOT EXISTS facebook_checkout (
    session_digest TEXT PRIMARY KEY, draft TEXT NOT NULL, expires INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS facebook_order_receipts (
    session_digest TEXT NOT NULL, message_id TEXT NOT NULL, result TEXT NOT NULL,
    PRIMARY KEY (session_digest, message_id)
  );
`);
transaction(db, () => {
  const account = db.prepare('SELECT is_internal FROM users WHERE email=?').get(facebookAccountEmail);
  if (account && !account.is_internal) throw new Error('Reserved Facebook order account already exists');
  if (!account) {
    db.prepare(`INSERT INTO users(name,email,phone,password_hash,role,updated_at,is_internal)
      VALUES (?,?,'',?,'customer',?,1)`).run('Đơn Fanpage Mạch Mobile', facebookAccountEmail,
      hashPassword(randomBytes(32).toString('hex')), new Date().toISOString());
  }
});
const facebookOrderAccount = db.prepare('SELECT id,role FROM users WHERE email=? AND is_internal=1')
  .get(facebookAccountEmail);
const chatAliasesKey = 'chat-category-aliases';
const readChatAliases = db.prepare('SELECT value FROM local_config WHERE key=?');
const categoryAliases = () => JSON.parse(readChatAliases.get(chatAliasesKey)?.value || '{}');
const syncToken = db.prepare("SELECT value FROM local_config WHERE key = 'sync-token'").get().value;
const orderNotifications = setupOrderNotifications(db, 'Mạch Mobile', {
  chatbotReceipts: true, sync: {
    origin: chatbot, slug: 'mach-mobile-demo', token: syncToken,
    customerId: id => customerExternalId('mach', id),
  },
});
const widgetSockets = new Map();
const widgetTenant = 'mach-mobile-demo';
const storefrontPrefix = 'storefront:';
const uuidPattern = /^[a-f\d]{8}(?:-[a-f\d]{4}){3}-[a-f\d]{12}$/i;
let syncingChat = false;

async function syncCommerceChat() {
  if (syncingChat) return;
  syncingChat = true;
  try {
    const events = db.prepare(`
      SELECT s.id,s.event_id,s.guest_id,s.conversation_id,s.order_id,s.event,s.created_at,s.detail,
             o.recipient_name,o.phone,o.address
      FROM commerce_chat_sync s
      LEFT JOIN orders o ON o.id=s.order_id AND o.user_id=s.user_id AND s.event IN ('cod_created','awaiting_payment')
      WHERE s.delivered=0 ORDER BY s.id LIMIT 50
    `).all();
    for (const { id, detail, recipient_name, phone, address, ...event } of events) {
      const orderContact = recipient_name && phone && address ? { recipient_name, phone, address } : null;
      const response = await fetch(new URL('/api/v1/chat/storefront-events/mach-mobile-demo', chatbot), {
        method: 'POST', headers: { Authorization: 'Bearer ' + syncToken, 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...event, ...(detail ? { detail: JSON.parse(detail) } : {}),
          ...(orderContact ? { order_contact: orderContact } : {}) }), signal: AbortSignal.timeout(5000),
      });
      if (response.status === 410) {
        db.prepare('UPDATE commerce_chat_sync SET delivered=-1 WHERE id=?').run(id);
        continue;
      }
      if (!response.ok) throw new Error('Chatbot AI returned ' + response.status);
      db.prepare('UPDATE commerce_chat_sync SET delivered=1 WHERE id=?').run(id);
    }
  } catch (error) {
    console.warn('Đồng bộ hội thoại cửa hàng sẽ thử lại:', error.message);
  } finally {
    syncingChat = false;
  }
}
const sessionAge = 7 * 24 * 60 * 60;
const transitions = {
  pending: ['confirmed', 'cancelled'], confirmed: ['shipping', 'cancelled'],
  shipping: ['delivered'], delivered: [], cancelled: [],
};

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function json(res, data, status = 200, headers = {}) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...headers });
  res.end(JSON.stringify(data));
}

async function readJson(req) {
  if (!req.headers['content-type']?.startsWith('application/json')) {
    throw new HttpError(415, 'Cần gửi dữ liệu JSON.');
  }
  const chunks = [];
  let length = 0;
  for await (const chunk of req) {
    length += chunk.length;
    if (length > 65536) throw new HttpError(413, 'Dữ liệu quá lớn.');
    chunks.push(chunk);
  }
  try {
    const data = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    if (!data || Array.isArray(data) || typeof data !== 'object') throw new Error();
    return data;
  } catch {
    throw new HttpError(400, 'Dữ liệu không hợp lệ.');
  }
}

function sessionToken(req) {
  return /(?:^|;\s*)mach_session=([0-9a-f]{64})(?:;|$)/.exec(req.headers.cookie || '')?.[1];
}

function digest(token) {
  return createHash('sha256').update(token).digest('hex');
}

function currentUser(req) {
  const token = sessionToken(req);
  if (!token) return null;
  return db.prepare(`
    SELECT u.id,u.name,u.email,u.phone,u.role FROM users u
    JOIN sessions s ON s.user_id=u.id WHERE s.digest=? AND s.expires>? AND u.is_internal=0
  `).get(digest(token), Date.now()) || null;
}

function accountGuestId(user) {
  return user?.role === 'customer' ? storefrontPrefix + customerExternalId('mach', user.id) : null;
}

function widgetProof(user) {
  const guest = accountGuestId(user);
  if (!guest) return undefined;
  const expires = String(Math.floor(Date.now() / 1000) + 60);
  const name = Buffer.from(user.name).toString('base64url');
  const input = ['storefront-widget-v1', widgetTenant, guest, expires, name].join('\n');
  return [expires, name, createHmac('sha256', syncToken).update(input).digest('hex')].join('.');
}

function removeSession(token) {
  if (!token) return;
  const key = digest(token);
  db.prepare('DELETE FROM sessions WHERE digest=?').run(key);
  for (const socket of widgetSockets.get(key) || []) socket.destroy();
  widgetSockets.delete(key);
}

function shopChatScope(req, user) {
  return user ? digest('shop-widget:' + sessionToken(req)) : 'anonymous';
}

function requireRole(req, role) {
  const user = currentUser(req);
  if (!user) throw new HttpError(401, 'Vui lòng đăng nhập.');
  if (user.role !== role) throw new HttpError(403, 'Tài khoản không có quyền thực hiện.');
  return user;
}

function createSession(req, res, user) {
  const previous = sessionToken(req);
  removeSession(previous);
  db.prepare('DELETE FROM sessions WHERE expires<=?').run(Date.now());
  const token = randomBytes(32).toString('hex');
  db.prepare('INSERT INTO sessions VALUES (?,?,?)').run(digest(token), user.id, Date.now() + sessionAge * 1000);
  const { password_hash, ...account } = user;
  json(res, { ...account, chat_scope: digest('shop-widget:' + token), chat_guest_id: accountGuestId(user) }, 200, {
    'Set-Cookie': 'mach_session=' + token + '; HttpOnly; SameSite=Strict; Path=/; Max-Age=' + sessionAge,
  });
}

function field(data, key, max = 120) {
  return typeof data[key] === 'string' ? data[key].trim().slice(0, max) : '';
}

function integer(value, min, max) {
  return Number.isInteger(value) && value >= min && value <= max;
}

function catalog(activeOnly = true) {
  return db.prepare('SELECT * FROM products WHERE deleted_at IS NULL' + (activeOnly ? ' AND active = 1' : '') + ' ORDER BY rowid').all()
    .map(product => ({ ...product, specs: JSON.parse(product.specs || '{}') }));
}

function orderList(userId = null) {
  const sql = `SELECT o.*, u.name AS customer_name, u.email AS customer_email${userId ? ', p.id AS payment_id' : ''} FROM orders o
    JOIN users u ON u.id = o.user_id ${userId ? 'LEFT JOIN demo_payments p ON p.order_id=o.id WHERE o.user_id = ?' : ''} ORDER BY o.created_at DESC`;
  const results = userId ? db.prepare(sql).all(userId) : db.prepare(sql).all();
  const items = db.prepare('SELECT product_id,name,price,quantity FROM order_items WHERE order_id=? ORDER BY product_id');
  return results.map(order => ({ ...order, items: items.all(order.id) }));
}

function orderQuote(data, parts) {
  const phone = normalizePhone(data.phone);
  const method = field(data, 'payment_method');
  if (!phone) throw new HttpError(400, 'Số điện thoại Việt Nam chưa hợp lệ.');
  if (!['cod', 'demo'].includes(method)) throw new HttpError(400, 'Chọn phương thức thanh toán hợp lệ.');
  if (!Array.isArray(data.items) || !data.items.length || data.items.length > 30) {
    throw new HttpError(400, 'Giỏ hàng trống hoặc có quá nhiều sản phẩm.');
  }
  const quantities = new Map();
  for (const item of data.items) {
    if (!item || typeof item.id !== 'string' || !integer(item.quantity, 1, 20)) throw new HttpError(400, 'Số lượng không hợp lệ.');
    const quantity = (quantities.get(item.id) || 0) + item.quantity;
    if (quantity > 20) throw new HttpError(400, 'Mỗi sản phẩm giới hạn 20 chiếc.');
    quantities.set(item.id, quantity);
  }
  const items = [];
  let subtotal = 0;
  for (const [productId, quantity] of quantities) {
    const product = db.prepare('SELECT * FROM products WHERE id=? AND active=1 AND deleted_at IS NULL').get(productId);
    if (!product || product.stock < quantity) throw new HttpError(409, 'Một sản phẩm trong giỏ đã hết hoặc không đủ hàng.');
    subtotal += product.price * quantity;
    items.push({ product_id: product.id, name: product.name, price: product.price, quantity });
  }
  return { items, phone, method, ...quoteTotals(db, subtotal, data.coupon_code, parts.province.code, rates) };
}

function writeOrder(user, data, checked, creationSource = null) {
  const { parts, verification } = checked;
  const { items, phone, method, ...totals } = orderQuote(data, parts);
  if (verification.status !== 'verified' && data.confirm_address !== true) {
    throw new HttpError(400, 'Xác nhận địa chỉ giao hàng trước khi đặt.');
  }
  if (data.expected_quote && ['subtotal', 'discount_amount', 'shipping_fee', 'total'].some(
    key => data.expected_quote[key] !== totals[key]
  )) throw new HttpError(409, 'Chi phí đã thay đổi. Vui lòng xem lại báo giá.');
  const id = 'MM-' + randomUUID().slice(0, 8).toUpperCase();
  const now = new Date().toISOString();
  const recipient = field(data, 'recipient_name', 100) || user.name;
  const paymentStatus = method === 'demo' ? 'awaiting_payment' : 'unpaid';
  db.prepare(`INSERT INTO orders
    (id,user_id,address,phone,total,payment_method,payment_status,status,created_at,updated_at,subtotal,discount_amount,shipping_fee,coupon_code,address_status,creation_source,recipient_name,facebook_conversation_id)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
    id, user.id, parts.address, phone, totals.total, method, paymentStatus, 'pending', now, now,
    totals.subtotal, totals.discount_amount, totals.shipping_fee, totals.coupon_code, verification.status, creationSource, recipient,
    creationSource === 'facebook' ? data.facebook_conversation_id : null,
  );
  for (const item of items) {
    db.prepare('INSERT INTO order_items VALUES (?,?,?,?,?)').run(id, item.product_id, item.name, item.price, item.quantity);
    db.prepare('UPDATE products SET stock=stock-? WHERE id=?').run(item.quantity, item.product_id);
  }
  const paymentId = method === 'demo' ? randomBytes(24).toString('hex') : null;
  if (paymentId) db.prepare('INSERT INTO demo_payments VALUES (?,?,?)').run(paymentId, id, Date.now() + 15 * 60 * 1000);
  return { id, ...totals, status: 'pending', payment_status: paymentStatus, payment_id: paymentId, items };
}

async function chooseAdviceStyle(use, products) {
  try {
    const response = await fetch(new URL('/api/v1/chat/storefront-advice-style/mach-mobile-demo', chatbot), {
      method: 'POST', headers: { Authorization: 'Bearer ' + syncToken, 'Content-Type': 'application/json' },
      body: JSON.stringify({ use: use || 'general', products: products.map(p => p.name.slice(0, 120)) }),
      signal: AbortSignal.timeout(1600),
    });
    if (response.ok) {
      const { style } = await response.json();
      if (Number.isInteger(style) && style >= 0 && style <= 2) return style;
    }
  } catch {
    // The shop can still answer from the current catalog.
  }
  return 0;
}

async function searchCatalog(message, reference, timeout = 2200) {
  try {
    const response = await fetch(new URL('/api/v1/chat/storefront-catalog/mach-mobile-demo', chatbot), {
      method: 'POST', headers: { Authorization: 'Bearer ' + syncToken, 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, reference }), signal: AbortSignal.timeout(timeout),
    });
    if (response.ok) return await response.json();
  } catch {
    // Keep local advice available when the catalog endpoint is unreachable.
  }
  return null;
}

const commerce = createCommerceChat({ db, catalog, orderList, orderQuote, listAddresses: userId => addresses(db, userId),
  writeOrder: (user, data, checked, facebook) => writeOrder(user, data, checked, facebook ? 'facebook' : 'chatbot'),
  checkoutTotals: (code, subtotal) => quoteTotals(db, subtotal, code, '1', rates),
  chooseAdviceStyle, searchCatalog, categoryAliases,
});

function restoreStock(orderId) {
  const items = db.prepare('SELECT product_id,quantity FROM order_items WHERE order_id=?').all(orderId);
  for (const item of items) db.prepare('UPDATE products SET stock=stock+? WHERE id=?').run(item.quantity, item.product_id);
}

function expireDemoPayments() {
  const now = Date.now();
  const due = db.prepare(`SELECT o.id FROM orders o JOIN demo_payments p ON p.order_id=o.id
    WHERE o.status='pending' AND o.payment_status='awaiting_payment' AND p.expires<=?`);
  if (!due.get(now)) return;
  transaction(db, () => {
    for (const order of due.all(now)) {
      restoreStock(order.id);
      const timestamp = new Date(now).toISOString();
      db.prepare("UPDATE orders SET status='cancelled',payment_status='expired',updated_at=?,cancellation_reason=?,cancellation_source='system',cancelled_at=? WHERE id=?")
        .run(timestamp, expiredReason, timestamp, order.id);
    }
  });
}

function readPayment(id, user) {
  const payment = db.prepare(`SELECT o.id AS order_id,o.total,o.subtotal,o.discount_amount,o.shipping_fee,o.coupon_code,o.status,o.payment_status,o.creation_source,p.expires FROM demo_payments p
    JOIN orders o ON o.id=p.order_id WHERE p.id=? AND o.user_id=?`).get(id, user.id);
  if (!payment) throw new HttpError(404, 'Không tìm thấy giao dịch trong tài khoản của bạn.');
  return payment;
}

function saveProduct(id, body) {
  if (!/^[A-Z0-9-]{3,40}$/.test(id)) throw new HttpError(400, 'Mã sản phẩm chỉ gồm chữ in hoa, chữ số và dấu gạch.');
  const name = field(body, 'name');
  const brand = field(body, 'brand', 40);
  const variant = field(body, 'variant');
  const description = field(body, 'description', 1000);
  const badge = field(body, 'badge', 30);
  const image = field(body, 'image', 120);
  const previous = db.prepare('SELECT category FROM products WHERE id=?').get(id);
  const category = body.category || previous?.category || 'Điện thoại';
  if (!Object.hasOwn(fieldsByType, category)) throw new HttpError(400, 'Loại sản phẩm chưa được hỗ trợ.');
  const { price, old_price: oldPrice, stock, active } = body;
  if (!name || !brand || !variant || !description) {
    throw new HttpError(400, 'Vui lòng nhập tên, thương hiệu, biến thể và mô tả sản phẩm.');
  }
  if (!Object.hasOwn(imagesByType[category], image)) {
    throw new HttpError(400, 'Chọn tệp ảnh thuộc loại sản phẩm đã chọn.');
  }
  if (!integer(price, 1, 1000000000)) throw new HttpError(400, 'Giá bán phải là số nguyên từ 1 đến 1.000.000.000.');
  if (!integer(oldPrice, 0, 1000000000)) throw new HttpError(400, 'Giá niêm yết trước giảm phải là số nguyên từ 0 đến 1.000.000.000.');
  if (!integer(stock, 0, 100000)) throw new HttpError(400, 'Tồn kho phải là số nguyên từ 0 đến 100.000.');
  if (typeof active !== 'boolean') throw new HttpError(400, 'Trạng thái đang bán không hợp lệ.');
  db.prepare(`INSERT INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description,active)
    VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
    name=excluded.name, brand=excluded.brand, variant=excluded.variant, price=excluded.price,
    old_price=excluded.old_price, stock=excluded.stock, image=excluded.image, badge=excluded.badge,
    description=excluded.description, active=excluded.active`).run(
    id, name, brand, variant, price, oldPrice, stock, image, badge, description, Number(active),
  );
  db.prepare('UPDATE products SET category=? WHERE id=?').run(category, id);
  saveSpecs(db, id, body.specs, fieldsByType[category]);
}

function updateOrder(id, next, expectedVersion, reason, actor) {
  return transaction(db, () => {
    const order = db.prepare('SELECT * FROM orders WHERE id=?').get(id);
    if (!order) throw new HttpError(404, 'Không tìm thấy đơn hàng.');
    if (order.status === next) return order;
    if (expectedVersion && (order.updated_at || order.created_at) !== expectedVersion) {
      throw new HttpError(409, 'Đơn hàng đã thay đổi. Hãy tải lại trước khi thao tác.');
    }
    if (!transitions[order.status]?.includes(next)) throw new HttpError(409, 'Không thể chuyển sang trạng thái này.');
    const [cancellationReason, cancellationSource, cancelledBy] = cancellationDetails(next, reason, actor, HttpError);
    if (order.payment_status === 'awaiting_payment' && next !== 'cancelled') {
      throw new HttpError(409, 'Đơn online chưa thanh toán. Có thể xác nhận đơn sau khi khách thanh toán.');
    }
    let paid = order.payment_status;
    if (next === 'cancelled') {
      restoreStock(id);
      if (paid === 'paid') paid = 'refunded';
      if (paid === 'awaiting_payment') paid = 'unpaid';
    } else if (next === 'delivered' && order.payment_method === 'cod') {
      paid = 'paid';
    }
    const timestamp = new Date().toISOString();
    db.prepare('UPDATE orders SET status=?,payment_status=?,updated_at=?,cancellation_reason=?,cancellation_source=?,cancelled_by=?,cancelled_at=? WHERE id=?')
      .run(next, paid, timestamp, cancellationReason, cancellationSource, cancelledBy, cancellationSource ? timestamp : null, id);
    return db.prepare('SELECT * FROM orders WHERE id=?').get(id);
  });
}

const authorizeIntegrationWrite = integrationAuthorization(root, HttpError);
const writeIntegrationProduct = integrationWrite({ db, transaction, readJson, json, catalog, saveProduct, HttpError, authorize: authorizeIntegrationWrite });
const writeIntegrationDraft = integrationOrderDrafts({
  db, transaction, orderQuote, writeOrder, HttpError, shopPrefix: 'mach',
  authorize: authorizeIntegrationWrite, readJson, json,
});
if (!process.env.SHOP_DB || process.env.SHOP_RECONCILE_ORIGIN) {
  startShopReconciliation({ db, root, slug: widgetTenant, apiOrigin: process.env.SHOP_RECONCILE_ORIGIN || chatbot, customerChanges: true });
}

function integration(req, res, pathname) {
  const supplied = req.headers.authorization || '';
  if (!timingSafeEqual(Buffer.from(digest(supplied), 'hex'), Buffer.from(digest('Bearer ' + syncToken), 'hex'))) {
    throw new HttpError(401, 'Thiếu quyền đọc dữ liệu đồng bộ.');
  }
  if (pathname === '/integration/customers') return json(res, {
    customers: exportCustomers(db, 'mach').map(customer => ({
      ...customer, addresses: addresses(db, Number(customer.id.slice('mach-customer-'.length))),
    })),
  });
  if (pathname === '/integration/products') {
    const products = catalog(false).map(({ image, ...product }) => ({
      ...product, catalog_active: Boolean(product.active),
      variant_attributes: variantAttributes(product), category: product.category, images: [publicOrigin + '/assets/' + image],
      url: publicOrigin + '/#product-' + product.id,
    }));
    return json(res, { products });
  }
  const orders = orderList().map(order => ({
    id: order.id, status: order.status, payment_status: order.payment_status, total: order.total,
    subtotal: order.subtotal, discount_amount: order.discount_amount, shipping_fee: order.shipping_fee,
    coupon_code: order.coupon_code, address_status: order.address_status,
    payment_method: order.payment_method, currency: 'VND', created_at: order.created_at, updated_at: order.updated_at,
    cancellation_reason: order.cancellation_reason, cancellation_source: order.cancellation_source,
    cancelled_by: order.cancelled_by, cancelled_at: order.cancelled_at,
    creation_source: order.creation_source, recipient_name: order.recipient_name || order.customer_name,
    ...(order.creation_source === 'facebook' ? { conversation_id: order.facebook_conversation_id } : {}),
    customer: order.creation_source === 'facebook'
      ? { name: order.recipient_name, phone: order.phone, address: order.address }
      : { id: customerExternalId('mach', order.user_id), name: order.customer_name, email: order.customer_email, phone: order.phone, address: order.address },
    items: order.items,
  }));
  return json(res, { orders });
}

function proxy(req, res, target, upstreamPath, proof, payload) {
  const headers = { ...req.headers, host: target.host };
  delete headers.cookie;
  delete headers.authorization;
  delete headers['x-storefront-proof'];
  if (proof) headers['x-storefront-proof'] = proof;
  if (payload !== undefined) {
    delete headers['transfer-encoding'];
    headers['content-length'] = Buffer.byteLength(payload);
  }
  const upstream = request(target, { path: upstreamPath, method: req.method, headers }, response => {
    res.writeHead(response.statusCode, response.headers);
    response.pipe(res);
  });
  upstream.on('error', () => { if (!res.headersSent) json(res, { error: 'Không kết nối được chatbot.' }, 502); else res.end(); });
  req.on('aborted', () => upstream.destroy());
  res.on('close', () => { if (!res.writableEnded) upstream.destroy(); });
  if (payload === undefined) req.pipe(upstream);
  else upstream.end(payload);
}

const widgetHttp = /^\/api\/v1\/chat\/(?:start|history|message-stream|message|handling-mode|escalate)$/;

async function proxyWidget(req, res, url) {
  const user = currentUser(req);
  const expected = accountGuestId(user);
  const read = req.method === 'GET' && url.pathname.endsWith('/history');
  if (!read && req.method !== 'POST') throw new HttpError(405, 'Phương thức không hợp lệ.');
  const data = read ? Object.fromEntries(url.searchParams) : await readJson(req);
  if (!data || typeof data.guest_id !== 'string') throw new HttpError(400, 'Thiếu mã phiên chat.');
  if (expected ? data.guest_id !== expected : data.guest_id.startsWith(storefrontPrefix)) {
    throw new HttpError(403, 'Phiên chat không thuộc tài khoản đang đăng nhập.');
  }
  data.org_id = widgetTenant;
  if (read) {
    url.search = new URLSearchParams(data).toString();
    return proxy(req, res, chatbot, url.pathname + url.search, widgetProof(user));
  }
  return proxy(req, res, chatbot, url.pathname, widgetProof(user), JSON.stringify(data));
}

const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png' };

function serveFile(res, pathname) {
  if (pathname === '/order-cancel.js') {
    res.writeHead(200, { 'Content-Type': 'application/javascript; charset=utf-8' });
    return createReadStream(join(root, '..', 'shop-shared', 'order-cancel.js')).pipe(res);
  }
  const relative = pathname === '/' ? 'index.html' : pathname.slice(1);
  if (!/^(?:index\.html|style\.css|app\.js|product-types\.js|assets\/[\w.-]+\.(?:webp|png))$/.test(relative)) throw new HttpError(404, 'Không tìm thấy trang.');
  const file = join(root, 'public', relative);
  let info;
  try { info = statSync(file); } catch { throw new HttpError(404, 'Không tìm thấy tệp.'); }
  res.writeHead(200, { 'Content-Type': types[extname(file)], 'Content-Length': info.size });
  createReadStream(file).pipe(res);
}

async function handle(req, res) {
  const url = new URL(req.url, publicOrigin);
  const path = url.pathname;
  const method = req.method;
  if (method !== 'GET' && req.headers.origin && ![publicOrigin, 'http://localhost:' + port, 'http://127.0.0.1:' + port].includes(req.headers.origin)) {
    throw new HttpError(403, 'Nguồn yêu cầu không hợp lệ.');
  }
  if (method === 'GET' && ['/widget.js', '/fonts/BeVietnam-Regular.ttf'].includes(path)) return proxy(req, res, dashboard, path);
  if (method === 'GET' && path === '/api/v1/settings/widget/public/mach-mobile-demo') return proxy(req, res, chatbot, path);
  if (widgetHttp.test(path)) return proxyWidget(req, res, url);
  if (method === 'POST' && path === '/integration/manage/facebook-checkout') {
    authorizeIntegrationWrite(req, HttpError);
    const body = await readJson(req);
    const content = field(body, 'content', 4000);
    const messageId = field(body, 'message_id', 255);
    if (typeof body.conversation_id !== 'string' || !uuidPattern.test(body.conversation_id) || !content || !messageId) {
      throw new HttpError(400, 'Thiếu dữ liệu hội thoại Fanpage.');
    }
    const name = field(body, 'name', 100) || 'Khách Fanpage';
    const result = await commerce.handle({ ...facebookOrderAccount, name }, body.conversation_id,
      content, null, null, { messageId });
    return json(res, { handled: result.handled, text: result.text, order: result.order });
  }
  if (path === '/integration/manage/order-drafts') return writeIntegrationDraft(req, res);
  const managedOrder = /^\/integration\/manage\/orders\/(MM-[A-Z0-9-]+)$/.exec(path);
  if (managedOrder && method === 'PATCH') {
    authorizeIntegrationWrite(req, HttpError);
    const body = await readJson(req);
    if (typeof body.version !== 'string' || !body.version) throw new HttpError(400, 'Thiếu phiên bản đơn.');
    return json(res, updateOrder(managedOrder[1], body.status, body.version, body.reason, field(body, 'actor') || 'integration'));
  }
  const writeProduct = /^\/integration\/manage\/products\/([A-Z0-9-]{3,40})$/.exec(path);
  if (writeProduct) return writeIntegrationProduct(req, res, writeProduct[1]);
  if (method === 'GET' && ['/integration/products', '/integration/orders', '/integration/customers'].includes(path)) return integration(req, res, path);
  if (method === 'GET' && path === '/customer-admin.js') {
    res.writeHead(200, { 'Content-Type': types['.js'] });
    createReadStream(new URL('../shop-shared/customer-admin.js', import.meta.url)).pipe(res);
    return;
  }
  if (method === 'GET' && path === '/api/shop/divisions') {
    return json(res, divisions, 200, { 'Cache-Control': 'public, max-age=3600' });
  }
  if (method === 'POST' && path === '/api/shop/quote') {
    requireRole(req, 'customer');
    expireDemoPayments();
    const body = await readJson(req);
    const parts = addressParts(body);
    const verification = await verifyAddress(parts);
    const quote = orderQuote(body, parts);
    const totals = { subtotal: quote.subtotal, discount_amount: quote.discount_amount,
      shipping_fee: quote.shipping_fee, coupon_code: quote.coupon_code, total: quote.total };
    return json(res, { ...totals, address: parts.address, address_status: verification.status, suggestion: verification.suggestion });
  }
  if (method === 'GET' && path === '/api/shop/products') return json(res, catalog());
  if (method === 'GET' && path === '/api/shop/me') {
    const user = currentUser(req);
    return json(res, user ? { ...user, chat_scope: shopChatScope(req, user), chat_guest_id: accountGuestId(user) } : null);
  }
  if (path === '/api/shop/account' && ['GET', 'PUT'].includes(method)) {
    const user = requireRole(req, 'customer');
    const accountUpdate = method === 'PUT' ? await readJson(req) : undefined;
    const account = method === 'GET' ? getCustomer(db, user.id)
      : transaction(db, () => updateCustomer(db, user.id, { ...accountUpdate, email: getCustomer(db, user.id).email }));
    return json(res, { ...account, addresses: addresses(db, user.id) });
  }
  if (method === 'PUT' && path === '/api/shop/account/password') {
    const user = requireRole(req, 'customer');
    const { current_password: current, password } = await readJson(req);
    if (typeof current !== 'string' || current.length > 128 || typeof password !== 'string' || password.length < 8 || password.length > 128) {
      throw new HttpError(400, 'Nhập mật khẩu hiện tại và mật khẩu mới từ 8 đến 128 ký tự.');
    }
    const stored = db.prepare('SELECT password_hash FROM users WHERE id=?').get(user.id).password_hash;
    if (!verifyPassword(current, stored)) throw new HttpError(400, 'Mật khẩu hiện tại chưa đúng.');
    const sessions = transaction(db, () => {
      const sessions = db.prepare('SELECT digest FROM sessions WHERE user_id=?').all(user.id);
      db.prepare('UPDATE users SET password_hash=? WHERE id=?').run(hashPassword(password), user.id);
      db.prepare('DELETE FROM sessions WHERE user_id=?').run(user.id);
      return sessions;
    });
    for (const { digest: key } of sessions) {
      for (const socket of widgetSockets.get(key) || []) socket.destroy();
      widgetSockets.delete(key);
    }
    return createSession(req, res, user);
  }
  if (path === '/api/shop/account/addresses' && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const user = requireRole(req, 'customer');
    const body = await readJson(req);
    if (method !== 'POST' && !integer(body.id, 1, Number.MAX_SAFE_INTEGER)) throw new HttpError(404, 'Không tìm thấy địa chỉ.');
    transaction(db, () => {
      if (method === 'PATCH') setDefaultAddress(db, user.id, body.id);
      else if (method === 'DELETE') removeAddress(db, user.id, body.id);
      else saveAddress(db, user.id, body, method === 'PUT' ? body.id : undefined);
      db.prepare('UPDATE users SET updated_at=? WHERE id=?').run(new Date().toISOString(), user.id);
    });
    return json(res, { addresses: addresses(db, user.id) });
  }
  if (method === 'GET' && path === '/api/shop/chat/history') {
    const user = requireRole(req, 'customer');
    if (url.searchParams.get('scope') !== shopChatScope(req, user)) {
      throw new HttpError(409, 'Phiên tài khoản đã thay đổi. Vui lòng tải lại trang.');
    }
    return json(res, { messages: commerce.history(user.id, digest(sessionToken(req))) });
  }
  if (method === 'POST' && path === '/api/shop/chat/commerce') {
    const body = await readJson(req);
    const user = currentUser(req);
    if (body.scope !== shopChatScope(req, user)) throw new HttpError(409, 'Phiên tài khoản đã thay đổi. Vui lòng tải lại trang.');
    const content = field(body, 'content', 1000);
    if (!content) throw new HttpError(400, 'Tin nhắn trống.');
    const guest = accountGuestId(user);
    const guestScope = !user && uuidPattern.test(body.guest_id) ? 'public:' + body.guest_id : null;
    let conversationId;
    if (guest || guestScope) {
      const url = new URL('/api/v1/chat/handler-state', chatbot);
      url.searchParams.set('org_id', widgetTenant);
      url.searchParams.set('guest_id', guest || body.guest_id);
      const proof = widgetProof(user);
      let state;
      try {
        const response = await fetch(url, {
          headers: proof ? { 'X-Storefront-Proof': proof } : {},
          signal: AbortSignal.timeout(2000),
        });
        if (!response.ok) throw new Error('Invalid conversation state');
        state = await response.json();
      } catch {
        throw new HttpError(503, 'Chưa kiểm tra được chế độ hội thoại. Vui lòng gửi lại.');
      }
      if (state.handler === 'staff') return json(res, { handled: false, handler: 'staff' });
      if (state.handler !== 'ai') throw new HttpError(503, 'Chưa kiểm tra được chế độ hội thoại. Vui lòng gửi lại.');
      conversationId = state.conversation_id;
    }
    expireDemoPayments();
    const target = guest && uuidPattern.test(conversationId)
      ? { guest_id: guest, conversation_id: conversationId }
      : guestScope ? { guest_id: body.guest_id, conversation_id: uuidPattern.test(conversationId) ? conversationId : null } : undefined;
    const result = await commerce.handle(user, user ? digest(sessionToken(req)) : null, content, target, guestScope);
    if (target && result.handled) void syncCommerceChat();
    return json(res, result);
  }
  const invoiceMatch = /^\/api\/shop\/orders\/(MM-[A-Z0-9-]+)\/invoice\.pdf$/.exec(path);
  if (method === 'GET' && invoiceMatch) {
    const user = requireRole(req, 'customer');
    const order = db.prepare(`SELECT o.*, u.name AS customer_name, t.created_at AS paid_at
      FROM orders o JOIN users u ON u.id=o.user_id
      JOIN commerce_chat_turns t ON t.payment_order_id=o.id AND t.user_id=o.user_id
      WHERE o.id=? AND o.user_id=? AND o.payment_method='demo' AND o.payment_status='paid'`).get(invoiceMatch[1], user.id);
    if (!order) throw new HttpError(404, 'Không tìm thấy hóa đơn thanh toán trong tài khoản của bạn.');
    order.items = db.prepare('SELECT name, price, quantity FROM order_items WHERE order_id=? ORDER BY product_id').all(order.id);
    const pdf = await makeInvoice(order, { address: process.env.SHOP_INVOICE_ADDRESS || 'Hà Nội', phone: process.env.SHOP_INVOICE_PHONE });
    res.writeHead(200, {
      'Content-Type': 'application/pdf', 'Content-Length': pdf.length,
      'Content-Disposition': 'attachment; filename="hoa-don-' + order.id + '.pdf"',
      'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
    });
    return res.end(pdf);
  }
  const paymentMatch = /^\/api\/shop\/payments\/([0-9a-f]{48})(\/qr)?$/.exec(path);
  if (paymentMatch && ['GET', 'POST'].includes(method)) {
    const user = requireRole(req, 'customer');
    expireDemoPayments();
    const id = paymentMatch[1];
    if (paymentMatch[2]) {
      if (method !== 'GET') throw new HttpError(404, 'Không tìm thấy chức năng.');
      const payment = readPayment(id, user);
      if (payment.status !== 'pending' || payment.payment_status !== 'awaiting_payment') {
        throw new HttpError(410, 'Mã QR không còn hiệu lực.');
      }
      const qr = qrcode(0, 'M');
      qr.addData(new URL('/#pay-' + id, publicOrigin).href);
      qr.make();
      res.writeHead(200, { 'Content-Type': 'image/svg+xml; charset=utf-8', 'Cache-Control': 'no-store' });
      return res.end(qr.createSvgTag({ cellSize: 4, margin: 16, scalable: true }));
    }
    if (method === 'GET') {
      const payment = readPayment(id, user);
      return json(res, { ...payment, invoice_url: payment.payment_status === 'paid' ? invoicePath(payment.order_id) : null });
    }
    await readJson(req);
    const payment = transaction(db, () => {
      const before = readPayment(id, user);
      if (before.payment_status === 'paid') return before;
      if (before.status !== 'pending' || before.payment_status !== 'awaiting_payment' || before.expires <= Date.now()) {
        throw new HttpError(409, 'Giao dịch đã hết hạn hoặc đơn hàng đã hủy.');
      }
      const paidAt = new Date().toISOString();
      db.prepare("UPDATE orders SET payment_status='paid', updated_at=? WHERE id=?").run(paidAt, before.order_id);
      commerce.recordPayment(user.id, before.order_id, paidAt);
      return { ...before, payment_status: 'paid' };
    });
    void syncCommerceChat();
    return json(res, payment);
  }

  if (method === 'POST' && (path === '/api/shop/login' || path === '/api/shop/register')) {
    const body = await readJson(req);
    const email = field(body, 'email', 254).toLowerCase();
    const password = typeof body.password === 'string' ? body.password : '';
    if (password.length < 8 || password.length > 128 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      throw new HttpError(400, 'Cần nhập email hợp lệ và mật khẩu từ 8 ký tự.');
    }
    let user = db.prepare('SELECT * FROM users WHERE email=?').get(email);
    if (path.endsWith('/register')) {
      const name = field(body, 'name', 100);
      const phone = normalizePhone(body.phone);
      if (!name || !phone) throw new HttpError(400, 'Cần nhập họ tên và số điện thoại hợp lệ.');
      if (user) throw new HttpError(409, 'Email đã được đăng ký.');
      db.prepare("INSERT INTO users(name,email,phone,password_hash,role,updated_at) VALUES (?,?,?,?,'customer',?)").run(name, email, phone, hashPassword(password), new Date().toISOString());
      user = db.prepare('SELECT * FROM users WHERE email=?').get(email);
    } else if (!user || user.is_internal || !verifyPassword(password, user.password_hash)) {
      throw new HttpError(401, 'Email hoặc mật khẩu chưa đúng.');
    }
    return createSession(req, res, user);
  }
  if (method === 'POST' && path === '/api/shop/logout') {
    const token = sessionToken(req);
    removeSession(token);
    return json(res, {}, 200, { 'Set-Cookie': 'mach_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0' });
  }
  if (path === '/api/shop/chat/order-notifications' && method === 'GET') {
    const user = requireRole(req, 'customer');
    if (url.searchParams.get('scope') !== shopChatScope(req, user)) {
      throw new HttpError(409, 'Phiên tài khoản đã thay đổi.');
    }
    const after = Number(url.searchParams.get('after') || '0');
    if (!Number.isSafeInteger(after) || after < 0) throw new HttpError(400, 'Mốc thông báo không hợp lệ.');
    expireDemoPayments();
    return json(res, orderNotifications(user.id, after));
  }
  if (path === '/api/shop/orders' && ['GET', 'POST'].includes(method)) {
    const user = requireRole(req, 'customer');
    expireDemoPayments();
    if (method === 'GET') return json(res, orderList(user.id));
    const order = await readJson(req);
    const parts = addressParts(order);
    const verification = await verifyAddress(parts);
    return json(res, transaction(db, () => writeOrder(user, order, { parts, verification })), 201);
  }
  if (method === 'GET' && path === '/api/admin/customers') {
    requireRole(req, 'admin');
    const search = (url.searchParams.get('q') || '').slice(0, 255);
    const offset = Math.max(0, Math.min(1000000, Math.trunc(Number(url.searchParams.get('offset'))) || 0));
    return json(res, listCustomers(db, search, 50, offset));
  }
  const customerMatch = /^\/api\/admin\/customers\/(\d+)$/.exec(path);
  if (customerMatch && ['GET', 'PUT'].includes(method)) {
    requireRole(req, 'admin');
    const id = Number(customerMatch[1]);
    if (!Number.isSafeInteger(id)) throw new HttpError(404, 'Không tìm thấy khách hàng.');
    if (method === 'PUT') {
      const body = await readJson(req);
      return json(res, transaction(db, () => updateCustomer(db, id, body)));
    }
    expireDemoPayments();
    return json(res, { ...getCustomer(db, id), addresses: addresses(db, id), orders: orderList(id).map(({ payment_id, ...order }) => order) });
  }
  if (path === '/api/admin/coupons' && method === 'GET') {
    requireRole(req, 'admin');
    return json(res, db.prepare(`SELECT c.*, (SELECT COUNT(*) FROM orders o
      WHERE o.coupon_code=c.code AND o.status!='cancelled') AS used FROM coupons c ORDER BY code`).all());
  }
  const couponMatch = /^\/api\/admin\/coupons\/([A-Z0-9-]+)$/.exec(path);
  if ((path === '/api/admin/coupons' && method === 'POST') || (couponMatch && method === 'PUT')) {
    requireRole(req, 'admin');
    const body = await readJson(req);
    const coupon = transaction(db, () => saveCoupon(db, body, couponMatch?.[1]));
    return json(res, coupon, couponMatch ? 200 : 201);
  }
  if (path === '/api/admin/products' && method === 'GET') {
    requireRole(req, 'admin');
    return json(res, catalog(false));
  }
  if (path === '/api/admin/products' && method === 'POST') {
    requireRole(req, 'admin');
    const body = await readJson(req);
    const id = field(body, 'id', 40);
    transaction(db, () => {
      if (db.prepare('SELECT 1 FROM products WHERE id=?').get(id)) {
        throw new HttpError(409, 'Mã sản phẩm đã tồn tại.');
      }
      saveProduct(id, body);
    });
    return json(res, { id }, 201);
  }
  if (path === '/api/admin/chat-category-aliases' && ['GET', 'PUT'].includes(method)) {
    requireRole(req, 'admin');
    if (method === 'GET') return json(res, categoryAliases());
    const body = await readJson(req);
    const aliases = Object.fromEntries(Object.keys(fieldsByType).map(category => {
      const values = body[category];
      if (!Array.isArray(values) || values.length > 12 ||
          values.some(value => typeof value !== 'string' || !value.trim() || value.trim().length > 50 ||
            !/^[\p{L}\p{M}0-9][\p{L}\p{M}0-9 -]*$/u.test(value.trim()))) {
        throw new HttpError(400, 'Mỗi loại có thể có tối đa 12 cách gọi, mỗi cách gọi từ 1 đến 50 ký tự.');
      }
      return [category, [...new Set(values.map(value => value.trim()))]];
    }));
    db.prepare('INSERT INTO local_config(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value')
      .run(chatAliasesKey, JSON.stringify(aliases));
    return json(res, aliases);
  }
  if (path === '/api/admin/orders' && method === 'GET') {
    requireRole(req, 'admin');
    expireDemoPayments();
    return json(res, orderList());
  }
  const productMatch = /^\/api\/admin\/products\/([A-Z0-9-]+)$/.exec(path);
  if (productMatch && ['PUT', 'DELETE'].includes(method)) {
    requireRole(req, 'admin');
    const id = productMatch[1];
    if (method === 'DELETE') {
      const result = db.prepare('UPDATE products SET active=0, deleted_at=? WHERE id=? AND deleted_at IS NULL')
        .run(new Date().toISOString(), id);
      if (!result.changes) throw new HttpError(404, 'Không tìm thấy sản phẩm.');
      return json(res, { id });
    }
    const body = await readJson(req);
    transaction(db, () => {
      if (!db.prepare('SELECT 1 FROM products WHERE id=? AND deleted_at IS NULL').get(id)) {
        throw new HttpError(404, 'Không tìm thấy sản phẩm.');
      }
      saveProduct(id, body);
    });
    return json(res, { id });
  }
  const orderMatch = /^\/api\/admin\/orders\/(MM-[A-Z0-9]+)$/.exec(path);
  if (orderMatch && method === 'PATCH') {
    const admin = requireRole(req, 'admin');
    expireDemoPayments();
    const body = await readJson(req);
    return json(res, updateOrder(orderMatch[1], field(body, 'status'), body.version, body.reason, 'shop:' + admin.id));
  }
  if (method === 'GET') return serveFile(res, path);
  throw new HttpError(404, 'Không tìm thấy chức năng.');
}

const server = createServer((req, res) => {
  handle(req, res).catch(error => {
    if (!(error instanceof HttpError || error instanceof CheckoutError)) console.error(error);
    if (!res.headersSent) json(res, { error: error.status ? error.message : 'Cửa hàng gặp lỗi. Vui lòng thử lại.' }, error.status || 500);
    else res.end();
  });
});

server.on('upgrade', (req, socket, head) => {
  if (!/^\/api\/v1\/chat\/ws\/[a-f\d-]{36}$/i.test(req.url || '')) return socket.destroy();
  if (req.headers.origin && ![publicOrigin, 'http://localhost:' + port, 'http://127.0.0.1:' + port].includes(req.headers.origin)) {
    return socket.destroy();
  }
  const user = currentUser(req);
  const proof = widgetProof(user);
  if (proof) {
    const key = digest(sessionToken(req));
    const sockets = widgetSockets.get(key) || new Set();
    sockets.add(socket);
    widgetSockets.set(key, sockets);
    socket.once('close', () => {
      sockets.delete(socket);
      if (!sockets.size && widgetSockets.get(key) === sockets) widgetSockets.delete(key);
    });
  }
  const headers = { ...req.headers, host: chatbot.host };
  delete headers.cookie;
  delete headers.authorization;
  delete headers['x-storefront-proof'];
  if (proof) headers['x-storefront-proof'] = proof;
  const connection = request(chatbot, { path: req.url, headers });
  socket.once('close', () => connection.destroy());
  connection.on('upgrade', (response, remote, pending) => {
    if (socket.destroyed) return remote.destroy();
    socket.once('close', () => remote.destroy());
    remote.once('close', () => socket.destroy());
    const lines = [];
    for (let i = 0; i < response.rawHeaders.length; i += 2) lines.push(response.rawHeaders[i] + ': ' + response.rawHeaders[i + 1]);
    socket.write('HTTP/1.1 101 Switching Protocols\r\n' + lines.join('\r\n') + '\r\n\r\n');
    if (pending.length) socket.write(pending);
    if (head.length) remote.write(head);
    socket.on('error', () => remote.destroy());
    remote.on('error', () => socket.destroy());
    remote.pipe(socket).pipe(remote);
  });
  connection.on('response', response => {
    response.resume();
    const status = response.statusCode === 403 ? '403 Forbidden' : '502 Bad Gateway';
    socket.end('HTTP/1.1 ' + status + '\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');
  });
  connection.on('error', () => socket.destroy());
  connection.end();
});

setInterval(() => {
  try { expireDemoPayments(); } catch (error) { console.error('Could not expire demo payments:', error); }
}, 30000).unref();

server.listen(port, host, () => console.log('Mạch Mobile: ' + publicOrigin));
setInterval(() => {
  void syncCommerceChat();
  for (const [key, sockets] of widgetSockets) {
    if (!db.prepare('SELECT 1 FROM sessions WHERE digest=? AND expires>?').get(key, Date.now())) {
      for (const socket of sockets) socket.destroy();
      widgetSockets.delete(key);
    }
  }
}, 10000).unref();
