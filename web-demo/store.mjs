import { migrateAddressBook } from './account.mjs';
import { migrateCustomers } from '../shop-shared/customers.mjs';
import { migrateCheckout, seedDemoCatalog } from '../shop-shared/checkout.mjs';
import { installAccessoryCatalog } from './accessories.mjs';
import { initialSpecs, additionalProducts, demoWarranty } from './catalog-specs.mjs';
import { randomBytes, scryptSync, timingSafeEqual } from 'node:crypto';
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

export const products = [
  ['MM-IP16', 'iPhone 16', 'Apple', '128 GB · Xanh lưu ly', 18990000, 21990000, 18, 'iphone.png', 'Bán chạy', 'Thiết kế gọn tay, màn hình sắc nét và camera linh hoạt cho những khoảnh khắc hằng ngày.'],
  ['MM-S25U', 'Galaxy S25 Ultra', 'Samsung', '256 GB · Titan xám', 27990000, 31990000, 12, 'galaxy.png', 'Cao cấp', 'Dòng Galaxy cao cấp với màn hình lớn, camera đa tiêu cự và bút S Pen.'],
  ['MM-P9', 'Google Pixel 9', 'Google', '128 GB · Xanh bạc hà', 14990000, 16990000, 9, 'pixel.png', '', 'Trải nghiệm Android gọn gàng và khả năng chụp ảnh điện toán.'],
  ['MM-A56', 'Galaxy A56 5G', 'Samsung', '128 GB · Hồng phấn', 8490000, 9990000, 25, 'midrange.png', 'Giá tốt', 'Một lựa chọn 5G tầm trung cho công việc, giải trí và kết nối mỗi ngày.'],
  ['MM-IP16E', 'iPhone 16e', 'Apple', '128 GB · Đen', 13990000, 15990000, 14, 'galaxy.png', '', 'Phiên bản iPhone với thiết kế tối giản, phù hợp nhu cầu sử dụng hằng ngày.'],
  ['MM-N14', 'Redmi Note 14', 'Xiaomi', '128 GB · Tím', 4690000, 5490000, 30, 'midrange.png', '', 'Điện thoại phổ thông cho học tập, liên lạc và giải trí cơ bản.'],
];

export function hashPassword(password) {
  const salt = randomBytes(16).toString('hex');
  return salt + ':' + scryptSync(password, salt, 64).toString('hex');
}

export function verifyPassword(password, encoded) {
  const [salt, hash] = encoded.split(':');
  return timingSafeEqual(Buffer.from(hash, 'hex'), scryptSync(password, salt, 64));
}

const commerceChatSyncTable = `
    CREATE TABLE IF NOT EXISTS commerce_chat_sync (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      event_id TEXT NOT NULL UNIQUE,
      user_id INTEGER REFERENCES users(id),
      guest_id TEXT NOT NULL, conversation_id TEXT,
      order_id TEXT, event TEXT NOT NULL, created_at TEXT NOT NULL,
      delivered INTEGER NOT NULL DEFAULT 0, detail TEXT
    );`;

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
      image TEXT NOT NULL, badge TEXT NOT NULL, description TEXT NOT NULL,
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
    CREATE TABLE IF NOT EXISTS chat_checkout (
      session_digest TEXT PRIMARY KEY REFERENCES sessions(digest) ON DELETE CASCADE,
      draft TEXT NOT NULL, expires INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS demo_payments (
      id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE REFERENCES orders(id),
      expires INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS commerce_chat_turns (
      id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
      content TEXT, reply TEXT NOT NULL, created_at TEXT NOT NULL,
      payment_order_id TEXT UNIQUE REFERENCES orders(id)
    );
    CREATE INDEX IF NOT EXISTS ix_commerce_chat_turns_user ON commerce_chat_turns(user_id, id);
    ${commerceChatSyncTable}
  `);
  transaction(db, () => {
    if (!db.prepare('PRAGMA table_info(products)').all().some(column => column.name === 'deleted_at')) {
      db.exec('ALTER TABLE products ADD COLUMN deleted_at TEXT');
    }
    const syncColumns = db.prepare('PRAGMA table_info(commerce_chat_sync)').all();
    if (!syncColumns.some(column => column.name === 'detail')) {
      db.exec('ALTER TABLE commerce_chat_sync ADD COLUMN detail TEXT');
    }
    if (syncColumns.some(column => ['user_id', 'conversation_id'].includes(column.name) && column.notnull)) {
      const columns = 'id,event_id,user_id,guest_id,conversation_id,order_id,event,created_at,delivered,detail';
      db.exec(`
        ALTER TABLE commerce_chat_sync RENAME TO commerce_chat_sync_previous;
        ${commerceChatSyncTable}
        INSERT INTO commerce_chat_sync (${columns}) SELECT ${columns} FROM commerce_chat_sync_previous;
        DROP TABLE commerce_chat_sync_previous;
      `);
    }
    db.exec(`
      CREATE INDEX IF NOT EXISTS ix_commerce_chat_sync_pending ON commerce_chat_sync(delivered, id);
      CREATE INDEX IF NOT EXISTS ix_commerce_chat_sync_order ON commerce_chat_sync(user_id, order_id);
    `);
    if (!db.prepare('PRAGMA table_info(orders)').all().some(column => column.name === 'facebook_conversation_id')) {
      db.exec('ALTER TABLE orders ADD COLUMN facebook_conversation_id TEXT');
    }
    if (!db.prepare('PRAGMA table_info(orders)').all().some(column => column.name === 'creation_source')) {
      db.exec('ALTER TABLE orders ADD COLUMN creation_source TEXT');
      db.exec(`UPDATE orders SET creation_source='chatbot' WHERE EXISTS (
        SELECT 1 FROM commerce_chat_sync event
        WHERE event.order_id=orders.id AND event.user_id=orders.user_id AND event.event IN ('cod_created','awaiting_payment')
      ) OR EXISTS (
        SELECT 1 FROM commerce_chat_turns turn WHERE turn.user_id=orders.user_id
        AND (json_extract(turn.reply, '$.text') LIKE 'Đã đặt đơn ' || orders.id || ' ·%'
          OR json_extract(turn.reply, '$.text') LIKE 'Đơn ' || orders.id || ' · Chờ thanh toán ·%')
      )`);
    }
  });
  seed(db);
  transaction(db, () => {
    migrateCheckout(db);
    installAccessoryCatalog(db);
    const insert = db.prepare('INSERT OR IGNORE INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description) VALUES (?,?,?,?,?,?,?,?,?,?)');
    seedDemoCatalog(db, initialSpecs, additionalProducts, insert);
    if (db.prepare("INSERT OR IGNORE INTO local_config VALUES ('demo-iphone-ram-v1','1')").run().changes) {
      const fillMissingRam = db.prepare("UPDATE products SET specs=json_set(coalesce(specs, '{}'), '$.RAM', ?) WHERE id=? AND deleted_at IS NULL AND trim(coalesce(json_extract(specs, '$.RAM'), ''))=''");
      for (const id of ['MM-IP16', 'MM-IP16E', 'MM-IP16P', 'MM-IP17']) {
        fillMissingRam.run(initialSpecs[id].RAM, id);
      }
    }
    const defaultWarranty = db.prepare(`UPDATE products
      SET specs=json_set(coalesce(specs, '{}'), '$."Bảo hành"', ?)
      WHERE deleted_at IS NULL AND (
        trim(coalesce(json_extract(specs, '$."Bảo hành"'), ''))=''
        OR trim(json_extract(specs, '$."Bảo hành"'))='Chưa công bố trong bản demo'
      )`);
    if (db.prepare("INSERT OR IGNORE INTO local_config VALUES ('demo-warranty-v1','1')").run().changes) {
      defaultWarranty.run(demoWarranty);
    }
  });
  transaction(db, () => { migrateCustomers(db); migrateAddressBook(db); });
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
    const insertProduct = db.prepare('INSERT INTO products(id,name,brand,variant,price,old_price,stock,image,badge,description) VALUES (?,?,?,?,?,?,?,?,?,?)');
    const insertOrder = db.prepare('INSERT INTO orders(id,user_id,address,phone,total,payment_method,payment_status,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)');
    const insertItem = db.prepare('INSERT INTO order_items VALUES (?,?,?,?,?)');
    insertUser.run('Quản trị Mạch Mobile', 'admin@mach.test', '0900000100', hashPassword('MachAdmin!2026'), 'admin');
    const an = insertUser.run('Nguyễn Minh An', 'an@mach.test', '0900000101', hashPassword('MachDemo!2026'), 'customer').lastInsertRowid;
    const linh = insertUser.run('Trần Gia Linh', 'linh@mach.test', '0900000102', hashPassword('MachDemo!2026'), 'customer').lastInsertRowid;
    for (const item of products) insertProduct.run(...item);
    const seeds = [
      ['MM-1001', an, 'Quận 3, TP. Hồ Chí Minh', '0900000101', 'delivered', 'paid', 0, 12],
      ['MM-1002', an, 'Quận 3, TP. Hồ Chí Minh', '0900000101', 'shipping', 'paid', 2, 3],
      ['MM-1003', linh, 'Quận Hải Châu, Đà Nẵng', '0900000102', 'confirmed', 'unpaid', 1, 1],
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
