import { addressParts, CheckoutError, normalizePhone } from '../shop-shared/checkout.mjs';

export function migrateAddressBook(db) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS customer_addresses (
      id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      name TEXT NOT NULL, phone TEXT NOT NULL, province_code TEXT NOT NULL, ward_code TEXT NOT NULL,
      address_detail TEXT NOT NULL, address TEXT NOT NULL, is_default INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS customer_addresses_user ON customer_addresses(user_id);
    CREATE UNIQUE INDEX IF NOT EXISTS customer_addresses_default ON customer_addresses(user_id) WHERE is_default=1;
  `);
  if (!db.prepare('PRAGMA table_info(orders)').all().some(column => column.name === 'recipient_name')) {
    db.exec('ALTER TABLE orders ADD COLUMN recipient_name TEXT');
  }
}

export function addresses(db, userId) {
  return db.prepare(`SELECT id,name,phone,province_code,ward_code,address_detail,address,is_default
    FROM customer_addresses WHERE user_id=? ORDER BY is_default DESC,id`).all(userId)
    .map(row => ({ ...row, is_default: Boolean(row.is_default) }));
}

function ownedAddress(db, userId, id) {
  const address = db.prepare('SELECT id,is_default FROM customer_addresses WHERE user_id=? AND id=?').get(userId, id);
  if (!address) throw new CheckoutError(404, 'Không tìm thấy địa chỉ.');
  return address;
}

export function setDefaultAddress(db, userId, id) {
  if (ownedAddress(db, userId, id).is_default) return;
  db.prepare('UPDATE customer_addresses SET is_default=0 WHERE user_id=? AND is_default=1').run(userId);
  db.prepare('UPDATE customer_addresses SET is_default=1 WHERE user_id=? AND id=?').run(userId, id);
}

export function saveAddress(db, userId, body, id) {
  const name = typeof body.name === 'string' ? body.name.trim() : '';
  const phone = normalizePhone(body.phone);
  if (!name || name.length > 100 || !phone) throw new CheckoutError(400, 'Nhập tên người nhận và số điện thoại Việt Nam hợp lệ.');
  const { province, ward, detail, address } = addressParts(body);
  const values = [name, phone, province.code, ward.code, detail, address];
  if (id) {
    ownedAddress(db, userId, id);
    db.prepare(`UPDATE customer_addresses SET name=?,phone=?,province_code=?,ward_code=?,address_detail=?,address=?
      WHERE user_id=? AND id=?`).run(...values, userId, id);
  } else {
    const { count } = db.prepare('SELECT COUNT(*) AS count FROM customer_addresses WHERE user_id=?').get(userId);
    if (count >= 20) throw new CheckoutError(400, 'Sổ địa chỉ đã đủ 20 địa chỉ.');
    id = db.prepare(`INSERT INTO customer_addresses(name,phone,province_code,ward_code,address_detail,address,user_id,is_default)
      VALUES (?,?,?,?,?,?,?,?)`).run(...values, userId, Number(count === 0)).lastInsertRowid;
  }
  if (body.is_default === true) setDefaultAddress(db, userId, id);
}

export function removeAddress(db, userId, id) {
  const current = ownedAddress(db, userId, id);
  db.prepare('DELETE FROM customer_addresses WHERE user_id=? AND id=?').run(userId, id);
  if (!current.is_default) return;
  const next = db.prepare('SELECT id FROM customer_addresses WHERE user_id=? ORDER BY id LIMIT 1').get(userId);
  if (next) setDefaultAddress(db, userId, next.id);
}
