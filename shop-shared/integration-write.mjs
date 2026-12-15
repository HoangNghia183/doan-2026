import { createHash, timingSafeEqual } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const hash = value => createHash('sha256').update(value).digest('hex');

function loadToken(root) {
  let token = process.env.SHOP_WRITE_TOKEN;
  if (token === undefined && !process.env.SHOP_DB) {
    try {
      token = readFileSync(join(root, 'data', 'integration-write-token'), 'utf8').trim();
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
  return token;
}

export function integrationAuthorization(root, HttpError) {
  const token = loadToken(root);
  const expected = token?.length >= 32 && Buffer.from(hash('Bearer ' + token));
  return req => {
    if (!expected || !timingSafeEqual(
      Buffer.from(hash(req.headers.authorization || '')), expected,
    )) throw new HttpError(401, 'Thiếu quyền ghi dữ liệu đồng bộ.');
  };
}

export function startShopReconciliation({ db, root, slug, apiOrigin, customerChanges = false }) {
  const token = loadToken(root);
  if (!apiOrigin || !token || token.length < 32) return;
  db.exec(`CREATE TABLE IF NOT EXISTS integration_changes (
    resource TEXT PRIMARY KEY, revision TEXT NOT NULL
  )`);
  const resources = { products: 'products', orders: 'orders', ...(customerChanges ? { users: 'customers', customer_addresses: 'customers' } : {}) };
  for (const [table, resource] of Object.entries(resources)) {
    for (const event of ['INSERT', 'UPDATE', 'DELETE']) {
      db.exec(`CREATE TRIGGER IF NOT EXISTS integration_changes_${table}_${event.toLowerCase()}
        AFTER ${event} ON ${table} BEGIN
          INSERT INTO integration_changes(resource,revision) VALUES ('${resource}',lower(hex(randomblob(16))))
          ON CONFLICT(resource) DO UPDATE SET revision=excluded.revision;
        END`);
    }
  }
  const pending = db.prepare('SELECT resource,revision FROM integration_changes ORDER BY resource');
  const acknowledge = db.prepare('DELETE FROM integration_changes WHERE resource=? AND revision=?');
  let flushing = false;
  const url = new URL('/api/v1/order-sync/source-change/' + slug, apiOrigin);
  const timer = setInterval(async () => {
    if (flushing) return;
    flushing = true;
    try {
      for (const change of pending.all()) {
        const response = await fetch(url, {
          method: 'POST', signal: AbortSignal.timeout(12000),
          headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
          body: JSON.stringify({ resource: change.resource }),
        });
        await response.body?.cancel();
        if (response.ok) acknowledge.run(change.resource, change.revision);
      }
    } catch {
      // Leave the revision in SQLite so an unavailable dashboard can catch up after restart.
    } finally {
      flushing = false;
    }
  }, 5000);
  timer.unref();
}

export function integrationWrite({ db, transaction, readJson, json, catalog, saveProduct, HttpError, authorize }) {
  db.exec(`CREATE TABLE IF NOT EXISTS integration_writes (
    id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL
  )`);

  function getProduct(id) {
    const product = catalog(false).find(row => row.id === id);
    return product ? { ...product, version: hash(JSON.stringify(product)) } : null;
  }

  return async function handle(req, res, id) {
    authorize(req);

    if (req.method === 'GET') {
      const product = getProduct(id);
      if (!product) throw new HttpError(404, 'Không tìm thấy SKU.');
      return json(res, product);
    }
    if (!['PUT', 'DELETE'].includes(req.method)) throw new HttpError(405, 'Phương thức không hợp lệ.');
    const requestId = req.headers['idempotency-key'];
    if (typeof requestId !== 'string' || !/^[a-zA-Z0-9_-]{16,100}$/.test(requestId)) {
      throw new HttpError(400, 'Mã yêu cầu không hợp lệ.');
    }
    const body = req.method === 'PUT' ? await readJson(req) : {};
    const version = req.headers['if-match'];
    const fingerprint = hash(JSON.stringify([req.method, id, version, body]));
    const result = transaction(db, () => {
      const prior = db.prepare('SELECT fingerprint,result FROM integration_writes WHERE id=?').get(requestId);
      if (prior) {
        if (prior.fingerprint !== fingerprint) throw new HttpError(409, 'Mã yêu cầu đã dùng cho thao tác khác.');
        return JSON.parse(prior.result);
      }
      const existing = getProduct(id);
      if (version !== (existing?.version ?? 'new')) throw new HttpError(409, 'SKU đã thay đổi. Hãy tải lại trước khi lưu.');
      if (!existing && db.prepare('SELECT 1 FROM products WHERE id=?').get(id)) {
        throw new HttpError(409, 'Mã SKU đã có trong lịch sử shop. Hãy chọn mã mới.');
      }
      if (req.method === 'DELETE') {
        if (!existing) throw new HttpError(404, 'Không tìm thấy SKU.');
        db.prepare('UPDATE products SET active=0 WHERE id=?').run(id);
      } else {
        saveProduct(id, body);
      }
      const saved = getProduct(id);
      db.prepare('INSERT INTO integration_writes VALUES (?,?,?)').run(requestId, fingerprint, JSON.stringify(saved));
      return saved;
    });
    return json(res, result);
  };
}
