import { migrateCustomers } from '../shop-shared/customers.mjs';
import { migrateCheckout, seedDemoCatalog } from '../shop-shared/checkout.mjs';
import { initialSpecs, additionalProducts } from './catalog-specs.mjs';
import { randomBytes, scryptSync, timingSafeEqual } from 'node:crypto';
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

export const products = [
  [
    "NEP-TS-M",
    "Áo thun Cotton Everyday",
    "Nếp Basics",
    "Size M · Trắng",
    249000,
    299000,
    24,
    "tee.png",
    "",
    "Áo cotton cổ tròn, phom thẳng dành cho trang phục hằng ngày.",
    "Áo"
  ],
  [
    "NEP-PO-L",
    "Áo polo Olive",
    "Nếp Basics",
    "Size L · Xanh olive",
    399000,
    449000,
    16,
    "polo.png",
    "",
    "Vải pique có độ thoáng, cổ bẻ và phom regular.",
    "Áo"
  ],
  [
    "NEP-LN-M",
    "Sơ mi Linen Sky",
    "Nếp Studio",
    "Size M · Xanh nhạt",
    549000,
    0,
    12,
    "linen.png",
    "",
    "Sơ mi dài tay phom rộng, chất liệu pha linen nhẹ.",
    "Áo"
  ],
  [
    "NEP-JN-30",
    "Jeans Straight Indigo",
    "Nếp Denim",
    "Size 30 · Chàm đậm",
    689000,
    749000,
    10,
    "jeans.png",
    "",
    "Quần jeans ống đứng, cạp vừa và vải denim đứng phom.",
    "Quần"
  ],
  [
    "NEP-TR-M",
    "Quần suông Sand",
    "Nếp Studio",
    "Size M · Be cát",
    589000,
    0,
    14,
    "trousers.png",
    "",
    "Quần ống suông xếp ly, cạp cao và có túi hai bên.",
    "Quần"
  ],
  [
    "NEP-JK-L",
    "Áo khoác Light Cream",
    "Nếp Studio",
    "Size L · Kem",
    799000,
    0,
    8,
    "jacket.png",
    "",
    "Áo khoác nhẹ khóa kéo, cổ bẻ và bo gấu.",
    "Áo khoác"
  ]
];

export function hashPassword(password) {
  const salt = randomBytes(16).toString('hex');
  return salt + ':' + scryptSync(password, salt, 64).toString('hex');
}

export function verifyPassword(password, encoded) {
  const [salt, hash] = encoded.split(':');
  return timingSafeEqual(Buffer.from(hash, 'hex'), scryptSync(password, salt, 64));
}

export function openStore(databasePath) {
  mkdirSync(dirname(databasePath), { recursive: true });
  const db = new DatabaseSync(databasePath);
  db.exec(`
    PRAGMA foreign_keys = ON;
    PRAGMA journal_mode = WAL;
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      phone TEXT NOT NULL, password_hash TEXT NOT NULL,
      role TEXT NOT NULL CHECK (role IN ('admin','customer'))
    );
    CREATE TABLE IF NOT EXISTS sessions (
      digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
      expires INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS products (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, brand TEXT NOT NULL, variant TEXT NOT NULL,
      price INTEGER NOT NULL, old_price INTEGER NOT NULL, stock INTEGER NOT NULL,
      image TEXT NOT NULL, badge TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
      active INTEGER NOT NULL DEFAULT 1,
      deleted_at TEXT
    );
    CREATE TABLE IF NOT EXISTS orders (
      id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
      address TEXT NOT NULL, phone TEXT NOT NULL, total INTEGER NOT NULL,
      payment_method TEXT NOT NULL, payment_status TEXT NOT NULL,
      status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS ix_orders_user_id ON orders(user_id, created_at);
    CREATE TABLE IF NOT EXISTS order_items (
      order_id TEXT NOT NULL REFERENCES orders(id), product_id TEXT NOT NULL REFERENCES products(id),
      name TEXT NOT NULL, price INTEGER NOT NULL, quantity INTEGER NOT NULL,
      PRIMARY KEY (order_id, product_id)
    );
    CREATE TABLE IF NOT EXISTS local_config (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS demo_payments (
      id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE REFERENCES orders(id),
      expires INTEGER NOT NULL
    );
  `);
  transaction(db, () => {
    if (!db.prepare('PRAGMA table_info(products)').all().some(column => column.name === 'deleted_at')) {
      db.exec('ALTER TABLE products ADD COLUMN deleted_at TEXT');
    }
  });
  seed(db);
  transaction(db, () => {
    migrateCheckout(db);
    const insert = db.prepare('INSERT OR IGNORE INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description,category) VALUES (?,?,?,?,?,?,?,?,?,?,?)');
    seedDemoCatalog(db, initialSpecs, additionalProducts, insert);
  });
  transaction(db, () => migrateCustomers(db));
  return db;
}

export function transaction(db, work) {
  db.exec('BEGIN IMMEDIATE');
  try {
    const result = work();
    db.exec('COMMIT');
    return result;
  } catch (error) {
    db.exec('ROLLBACK');
    throw error;
  }
}

function seed(db) {
  transaction(db, () => {
    if (db.prepare("SELECT 1 FROM local_config WHERE key = 'seed-v1'").get()) return;
    const insertUser = db.prepare('INSERT INTO users(name,email,phone,password_hash,role) VALUES (?,?,?,?,?)');
    const insertProduct = db.prepare('INSERT INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description,category) VALUES (?,?,?,?,?,?,?,?,?,?,?)');
    const insertOrder = db.prepare('INSERT INTO orders(id,user_id,address,phone,total,payment_method,payment_status,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)');
    const insertItem = db.prepare('INSERT INTO order_items VALUES (?,?,?,?,?)');
    insertUser.run('Quản trị Nếp Studio', 'admin@nep.test', '0900000100', hashPassword('NepAdmin!2026'), 'admin');
    const an = insertUser.run('Nguyễn Minh An', 'an@nep.test', '0900000101', hashPassword('NepDemo!2026'), 'customer').lastInsertRowid;
    const linh = insertUser.run('Trần Gia Linh', 'linh@nep.test', '0900000102', hashPassword('NepDemo!2026'), 'customer').lastInsertRowid;
    for (const item of products) insertProduct.run(...item);
    const seeds = [
      ['NEP-1001', an, 'Quận 3, TP. Hồ Chí Minh', '0900000101', 'delivered', 'paid', 0, 12],
      ['NEP-1002', an, 'Quận 3, TP. Hồ Chí Minh', '0900000101', 'shipping', 'paid', 2, 3],
      ['NEP-1003', linh, 'Quận Hải Châu, Đà Nẵng', '0900000102', 'confirmed', 'unpaid', 1, 1],
    ];
    for (const [id, user, address, phone, status, paid, productIndex, daysAgo] of seeds) {
      const [productId, name, , , price] = products[productIndex];
      const when = new Date(Date.now() - daysAgo * 86400000).toISOString();
      insertOrder.run(id, user, address, phone, price, paid === 'paid' ? 'demo' : 'cod', paid, status, when, when);
      insertItem.run(id, productId, name, price, 1);
      db.prepare('UPDATE products SET stock = stock - 1 WHERE id = ?').run(productId);
    }
    db.prepare('INSERT INTO local_config VALUES (?,?)').run('sync-token', randomBytes(32).toString('hex'));
    db.prepare('INSERT INTO local_config VALUES (?,?)').run('seed-v1', 'done');
  });
}
