import { CheckoutError, normalizePhone } from './checkout.mjs';

export function customerExternalId(shop, id) {
  return shop + '-customer-' + id;
}

export function migrateCustomers(db) {
  if (!db.prepare('PRAGMA table_info(users)').all().some(column => column.name === 'is_internal')) {
    db.exec('ALTER TABLE users ADD COLUMN is_internal INTEGER NOT NULL DEFAULT 0');
  }
  if (!db.prepare('PRAGMA table_info(users)').all().some(column => column.name === 'updated_at')) {
    db.exec('ALTER TABLE users ADD COLUMN updated_at TEXT');
    db.prepare('UPDATE users SET updated_at=?').run(new Date().toISOString());
  }
}

export function listCustomers(db, search = '', limit = 100, offset = 0) {
  const keyword = search.trim().toLowerCase();
  const phone = keyword.replace(/\D/g, '').replace(/^84(?=\d{8,10}$)/, '0');
  return db.prepare("SELECT u.id,u.name,u.email,u.phone,u.updated_at,(SELECT COUNT(*) FROM orders o WHERE o.user_id=u.id) AS order_count FROM users u WHERE u.role='customer' AND u.is_internal=0 ORDER BY u.id").all()
    .filter(row => [row.name, row.email, row.phone].some(value => value.toLowerCase().includes(keyword)) ||
      (phone && /^[+\d\s().-]+$/.test(keyword) && row.phone.replace(/^\+84/, '0').replace(/\D/g, '').includes(phone)))
    .slice(offset, offset + limit);
}

export function getCustomer(db, id) {
  const customer = db.prepare("SELECT id,name,email,phone,updated_at FROM users WHERE id=? AND role='customer' AND is_internal=0").get(id);
  if (!customer) throw new CheckoutError(404, 'Không tìm thấy khách hàng.');
  return customer;
}

export function updateCustomer(db, id, body) {
  getCustomer(db, id);
  const name = typeof body.name === 'string' ? body.name.trim() : '';
  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  const phone = normalizePhone(body.phone);
  if (!name || name.length > 100 || email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !phone) {
    throw new CheckoutError(400, 'Kiểm tra họ tên, email và số điện thoại Việt Nam.');
  }
  if (db.prepare('SELECT 1 FROM users WHERE email=? AND id!=?').get(email, id)) {
    throw new CheckoutError(409, 'Email đã được đăng ký.');
  }
  db.prepare('UPDATE users SET name=?,email=?,phone=?,updated_at=? WHERE id=?')
    .run(name, email, phone, new Date().toISOString(), id);
  return getCustomer(db, id);
}

export function exportCustomers(db, shop) {
  return db.prepare("SELECT id,name,email,phone,updated_at FROM users WHERE role='customer' AND is_internal=0 ORDER BY id").all()
    .map(customer => ({ ...customer, id: customerExternalId(shop, customer.id) }));
}
