import { customerExternalId, exportCustomers, getCustomer, listCustomers, updateCustomer } from '../shop-shared/customers.mjs';
import { addressParts, CheckoutError, divisions, normalizePhone, quoteTotals, saveCoupon, saveSpecs,
  shippingRates, variantAttributes, verifyAddress } from '../shop-shared/checkout.mjs';
import { specFields } from './catalog-specs.mjs';
import { createHash, randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { createReadStream, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { hashPassword, openStore, transaction, verifyPassword } from './store.mjs';
import { integrationAuthorization, integrationWrite, startShopReconciliation } from '../shop-shared/integration-write.mjs';
import { integrationOrderDrafts } from '../shop-shared/integration-order-drafts.mjs';
import { cancellationDetails, expiredReason, setupOrderNotifications } from '../shop-shared/order-notifications.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.SHOP_PORT || 3200);
const host = process.env.SHOP_HOST || '127.0.0.1';
const publicOrigin = process.env.SHOP_PUBLIC_ORIGIN || 'http://localhost:' + port;
const db = openStore(process.env.SHOP_DB || join(root, 'data', 'shop.sqlite'));
const rates = shippingRates(20000, 35000);
const syncToken = db.prepare("SELECT value FROM local_config WHERE key = 'sync-token'").get().value;
const orderNotifications = setupOrderNotifications(db, 'Nếp Studio', {
  sync: {
    origin: process.env.CHATBOT_API_ORIGIN || 'http://127.0.0.1:8000', slug: 'nep-studio-demo',
    token: syncToken, customerId: id => customerExternalId('nep', id),
  },
});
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
  return /(?:^|;\s*)nep_session=([0-9a-f]{64})(?:;|$)/.exec(req.headers.cookie || '')?.[1];
}

function digest(token) {
  return createHash('sha256').update(token).digest('hex');
}

function currentUser(req) {
  const token = sessionToken(req);
  if (!token) return null;
  return db.prepare(`
    SELECT u.id,u.name,u.email,u.phone,u.role FROM users u
    JOIN sessions s ON s.user_id=u.id WHERE s.digest=? AND s.expires>?
  `).get(digest(token), Date.now()) || null;
}

function requireRole(req, role) {
  const user = currentUser(req);
  if (!user) throw new HttpError(401, 'Vui lòng đăng nhập.');
  if (user.role !== role) throw new HttpError(403, 'Tài khoản không có quyền thực hiện.');
  return user;
}

function createSession(req, res, user) {
  const previous = sessionToken(req);
  if (previous) db.prepare('DELETE FROM sessions WHERE digest=?').run(digest(previous));
  db.prepare('DELETE FROM sessions WHERE expires<=?').run(Date.now());
  const token = randomBytes(32).toString('hex');
  db.prepare('INSERT INTO sessions VALUES (?,?,?)').run(digest(token), user.id, Date.now() + sessionAge * 1000);
  const { password_hash, ...account } = user;
  json(res, { ...account, chat_scope: digest('shop-widget:' + token) }, 200, {
    'Set-Cookie': 'nep_session=' + token + '; HttpOnly; SameSite=Strict; Path=/; Max-Age=' + sessionAge,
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

function writeOrder(user, data, checked) {
  const { parts, verification } = checked;
  const { items, phone, method, ...totals } = orderQuote(data, parts);
  if (verification.status !== 'verified' && data.confirm_address !== true) {
    throw new HttpError(400, 'Xác nhận địa chỉ giao hàng trước khi đặt.');
  }
  if (data.expected_quote && ['subtotal', 'discount_amount', 'shipping_fee', 'total'].some(
    key => data.expected_quote[key] !== totals[key]
  )) throw new HttpError(409, 'Chi phí đã thay đổi. Vui lòng xem lại báo giá.');
  const id = 'NEP-' + randomUUID().slice(0, 8).toUpperCase();
  const now = new Date().toISOString();
  const paymentStatus = method === 'demo' ? 'awaiting_payment' : 'unpaid';
  db.prepare(`INSERT INTO orders
    (id,user_id,address,phone,total,payment_method,payment_status,status,created_at,updated_at,subtotal,discount_amount,shipping_fee,coupon_code,address_status)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
    id, user.id, parts.address, phone, totals.total, method, paymentStatus, 'pending', now, now,
    totals.subtotal, totals.discount_amount, totals.shipping_fee, totals.coupon_code, verification.status,
  );
  for (const item of items) {
    db.prepare('INSERT INTO order_items VALUES (?,?,?,?,?)').run(id, item.product_id, item.name, item.price, item.quantity);
    db.prepare('UPDATE products SET stock=stock-? WHERE id=?').run(item.quantity, item.product_id);
  }
  const paymentId = method === 'demo' ? randomBytes(24).toString('hex') : null;
  if (paymentId) db.prepare('INSERT INTO demo_payments VALUES (?,?,?)').run(paymentId, id, Date.now() + 15 * 60 * 1000);
  return { id, ...totals, status: 'pending', payment_status: paymentStatus, payment_id: paymentId, items };
}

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
  const payment = db.prepare(`SELECT o.id AS order_id,o.total,o.subtotal,o.discount_amount,o.shipping_fee,o.coupon_code,o.status,o.payment_status,p.expires FROM demo_payments p
    JOIN orders o ON o.id=p.order_id WHERE p.id=? AND o.user_id=?`).get(id, user.id);
  if (!payment) throw new HttpError(404, 'Không tìm thấy giao dịch trong tài khoản của bạn.');
  return payment;
}

function saveProduct(id, body) {
  if (!/^[A-Z0-9-]{3,40}$/.test(id)) throw new HttpError(400, 'Mã sản phẩm chỉ gồm chữ in hoa, chữ số và dấu gạch.');
  const name = field(body, 'name');
  const brand = field(body, 'brand', 40);
  const variant = field(body, 'variant');
  const category = field(body, 'category');
  const description = field(body, 'description', 1000);
  const badge = field(body, 'badge', 30);
  const image = field(body, 'image', 50);
  const { price, old_price: oldPrice, stock, active } = body;
  if (!name || !brand || !variant || !description || !['Áo', 'Quần', 'Áo khoác'].includes(category) || !["tee.png", "polo.png", "linen.png", "jeans.png", "trousers.png", "jacket.png"].includes(image) ||
    !integer(price, 1, 1000000000) || !integer(oldPrice, 0, 1000000000) || !integer(stock, 0, 100000) || typeof active !== 'boolean') {
    throw new HttpError(400, 'Vui lòng kiểm tra thông tin, giá và tồn kho.');
  }
  db.prepare(`INSERT INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description,category,active)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
    name=excluded.name, brand=excluded.brand, variant=excluded.variant, price=excluded.price,
    old_price=excluded.old_price, stock=excluded.stock, image=excluded.image, badge=excluded.badge,
    description=excluded.description, category=excluded.category, active=excluded.active`).run(
    id, name, brand, variant, price, oldPrice, stock, image, badge, description, category, Number(active),
  );
  saveSpecs(db, id, body.specs, specFields);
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
  db, transaction, orderQuote, writeOrder, HttpError, shopPrefix: 'nep',
  authorize: authorizeIntegrationWrite, readJson, json,
});
startShopReconciliation({ db, root, slug: 'nep-studio-demo', apiOrigin: process.env.SHOP_RECONCILE_ORIGIN });

function integration(req, res, pathname) {
  const supplied = req.headers.authorization || '';
  if (!timingSafeEqual(Buffer.from(digest(supplied), 'hex'), Buffer.from(digest('Bearer ' + syncToken), 'hex'))) {
    throw new HttpError(401, 'Thiếu quyền đọc dữ liệu đồng bộ.');
  }
  if (pathname === '/integration/customers') return json(res, { customers: exportCustomers(db, 'nep') });
  if (pathname === '/integration/products') {
    const products = catalog().map(({ image, ...product }) => ({
      ...product, variant_attributes: variantAttributes(product), images: [publicOrigin + '/assets/' + image],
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
    customer: { id: customerExternalId('nep', order.user_id), name: order.customer_name, email: order.customer_email, phone: order.phone, address: order.address },
    items: order.items,
  }));
  return json(res, { orders });
}

const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png' };

function serveFile(res, pathname) {
  if (pathname === '/order-cancel.js') {
    res.writeHead(200, { 'Content-Type': 'application/javascript; charset=utf-8' });
    return createReadStream(join(root, '..', 'shop-shared', 'order-cancel.js')).pipe(res);
  }
  const relative = pathname === '/' ? 'index.html' : pathname.slice(1);
  if (!/^(?:index\.html|style\.css|app\.js|assets\/[\w.-]+\.(?:webp|png))$/.test(relative)) throw new HttpError(404, 'Không tìm thấy trang.');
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
  if (path === '/integration/manage/order-drafts') return writeIntegrationDraft(req, res);
  const managedOrder = /^\/integration\/manage\/orders\/(NEP-[A-Z0-9-]+)$/.exec(path);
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
    return json(res, user ? { ...user, chat_scope: digest('shop-widget:' + sessionToken(req)) } : null);
  }
  const paymentMatch = /^\/api\/shop\/payments\/([0-9a-f]{48})$/.exec(path);
  if (paymentMatch && ['GET', 'POST'].includes(method)) {
    const user = requireRole(req, 'customer');
    expireDemoPayments();
    const id = paymentMatch[1];
    if (method === 'GET') return json(res, readPayment(id, user));
    await readJson(req);
    const payment = transaction(db, () => {
      const before = readPayment(id, user);
      if (before.payment_status === 'paid') return before;
      if (before.status !== 'pending' || before.payment_status !== 'awaiting_payment' || before.expires <= Date.now()) {
        throw new HttpError(409, 'Giao dịch đã hết hạn hoặc đơn hàng đã hủy.');
      }
      const paidAt = new Date().toISOString();
      db.prepare("UPDATE orders SET payment_status='paid', updated_at=? WHERE id=?").run(paidAt, before.order_id);
      return { ...before, payment_status: 'paid' };
    });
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
    } else if (!user || !verifyPassword(password, user.password_hash)) {
      throw new HttpError(401, 'Email hoặc mật khẩu chưa đúng.');
    }
    return createSession(req, res, user);
  }
  if (method === 'POST' && path === '/api/shop/logout') {
    const token = sessionToken(req);
    if (token) db.prepare('DELETE FROM sessions WHERE digest=?').run(digest(token));
    return json(res, {}, 200, { 'Set-Cookie': 'nep_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0' });
  }
  if (path === '/api/shop/chat/order-notifications' && method === 'GET') {
    const user = requireRole(req, 'customer');
    if (url.searchParams.get('scope') !== digest('shop-widget:' + sessionToken(req))) {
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
    return json(res, { ...getCustomer(db, id), orders: orderList(id).map(({ payment_id, ...order }) => order) });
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
  const orderMatch = /^\/api\/admin\/orders\/(NEP-[A-Z0-9]+)$/.exec(path);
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

setInterval(() => {
  try { expireDemoPayments(); } catch (error) { console.error('Could not expire demo payments:', error); }
}, 30000).unref();

server.listen(port, host, () => console.log('Nếp Studio: ' + publicOrigin));
