import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { randomBytes, randomUUID } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { createServer } from 'node:net';
import { createServer as createHttpServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';
import test from 'node:test';

for (const [folder, prefix] of [['web demo', 'mach'], ['web-demo-2', 'nep']]) {
  test(folder + ' source writes', async t => {
    const temp = await mkdtemp(join(tmpdir(), 'shop-write-test-'));
    const listener = createServer().listen(0, '127.0.0.1');
    await once(listener, 'listening');
    const port = listener.address().port;
    await new Promise(resolve => listener.close(resolve));
    const token = randomBytes(32).toString('hex');
    const seen = new Set();
    const attempts = [];
    const callback = createHttpServer(async (req, res) => {
      let content = '';
      for await (const chunk of req) content += chunk;
      if (req.headers.authorization !== 'Bearer ' + token) {
        res.writeHead(401).end();
        return;
      }
      const { resource } = JSON.parse(content);
      attempts.push(resource);
      if (!seen.has(resource)) {
        seen.add(resource);
        res.writeHead(503).end();
        return;
      }
      res.writeHead(204).end();
    }).listen(0, '127.0.0.1');
    await once(callback, 'listening');
    const reconcileOrigin = 'http://127.0.0.1:' + callback.address().port;
    const child = spawn(process.execPath, ['server.mjs'], {
      cwd: fileURLToPath(new URL('../' + folder + '/', import.meta.url)),
      env: { ...process.env, SHOP_DB: join(temp, 'test.sqlite'), SHOP_PORT: String(port), SHOP_WRITE_TOKEN: token,
        SHOP_RECONCILE_ORIGIN: reconcileOrigin },
    });
    t.after(async () => {
      if (child.exitCode === null) {
        const closed = once(child, 'exit');
        child.kill();
        await closed;
      }
      await new Promise(resolve => callback.close(resolve));
      await rm(temp, { recursive: true, force: true });
    });
    const origin = 'http://127.0.0.1:' + port;
    const boot = await Promise.race([
      once(child.stdout, 'data'),
      once(child, 'exit').then(([code]) => { throw new Error('Shop exited ' + code); }),
    ]);
    assert.ok(boot);
    const catalog = async () => (await fetch(origin + '/api/shop/products')).json();
    const products = await catalog();
    const product = products.find(row => row.stock >= 2);
    assert.ok(product);
    const request = (path, method, body, extra = {}, auth = token) => fetch(origin + '/integration/manage' + path, {
      method, headers: { Authorization: 'Bearer ' + auth, 'Content-Type': 'application/json', ...extra },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const skuPath = '/products/' + product.id;
    assert.equal((await request(skuPath, 'GET', undefined, {}, 'wrong-token')).status, 401);
    const source = await (await request(skuPath, 'GET')).json();
    const headers = { 'If-Match': source.version, 'Idempotency-Key': randomUUID() };
    const updated = { ...source, active: true, name: source.name + ' Test', price: source.price + 1000 };
    const saved = await request(skuPath, 'PUT', updated, headers);
    assert.equal(saved.status, 200, await saved.clone().text());
    assert.equal((await request(skuPath, 'PUT', updated, headers)).status, 200);
    assert.equal((await request(skuPath, 'PUT', updated, { ...headers, 'Idempotency-Key': randomUUID() })).status, 409);
    assert.equal((await catalog()).find(row => row.id === source.id).price, updated.price);
    const newPath = '/products/QA-NEW-SKU';
    assert.equal((await request(newPath, 'PUT', updated, { 'If-Match': 'new', 'Idempotency-Key': randomUUID() })).status, 200);
    const createdSku = await (await request(newPath, 'GET')).json();
    assert.equal((await request(newPath, 'DELETE', undefined, {
      'If-Match': createdSku.version, 'Idempotency-Key': randomUUID(),
    })).status, 200);
    assert.equal((await catalog()).some(row => row.id === createdSku.id), false);

    const actor = randomUUID(), approver = randomUUID(), requestId = randomUUID();
    const draft = (action, input, user = actor, canApprove = false, id = requestId) =>
      request('/order-drafts', 'POST', { action, actor: user, canApprove, input, id });
    const details = { customer: prefix + '-customer-2', requestId, checkout: {
      items: [{ id: product.id, quantity: 1 }], province_code: '1', ward_code: '70',
      phone: '0987654321', address_detail: '57B Đinh Tiên Hoàng', payment_method: 'cod', confirm_address: true,
    } };
    const created = await draft('create', details);
    assert.equal(created.status, 200, await created.clone().text());
    const initial = await created.json();
    assert.equal((await (await draft('create', details)).json()).id, initial.id);
    assert.equal((await catalog()).find(row => row.id === source.id).stock, product.stock);
    const submitted = await (await draft('submit', { version: initial.version })).json();
    assert.equal(submitted.status, 'submitted');
    assert.equal((await draft('approve', { version: submitted.version })).status, 403);
    assert.equal((await draft('approve', { version: submitted.version }, actor, true)).status, 403);
    const [approved, retried] = await Promise.all([
      draft('approve', { version: submitted.version }, approver, true),
      draft('approve', { version: submitted.version }, approver, true),
    ]);
    assert.equal(approved.status, 200, await approved.clone().text());
    const order = await approved.json();
    assert.match(order.order_id, /^(MM|NEP)-/);
    const repeated = await retried.json();
    assert.equal(repeated.order_id, order.order_id);
    assert.equal((await catalog()).find(row => row.id === source.id).stock, product.stock - 1);
    const sqlite = new DatabaseSync(join(temp, 'test.sqlite'), { readOnly: true });
    const official = sqlite.prepare('SELECT id,updated_at,status,payment_status FROM orders WHERE id=?').get(order.order_id);
    sqlite.close();
    assert.equal(official.status, 'confirmed');
    assert.equal(official.payment_status, 'unpaid');
    const cancelled = await request('/orders/' + order.order_id, 'PATCH', {
      version: official.updated_at, status: 'cancelled',
    });
    assert.equal(cancelled.status, 200, await cancelled.clone().text());
    assert.equal((await catalog()).find(row => row.id === source.id).stock, product.stock);
    for (let tries = 0; attempts.length < 4 && tries < 50; tries++) {
      await new Promise(resolve => setTimeout(resolve, 250));
    }
    assert.deepEqual(attempts, ['orders', 'products', 'orders', 'products']);
  });
}
