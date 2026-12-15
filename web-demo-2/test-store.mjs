import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtempSync, rmSync, rmdirSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';

test('storefront purchase, account isolation, catalog and order exports', { timeout: 20000 }, async () => {
  const probe = createServer().listen(0, '127.0.0.1');
  await once(probe, 'listening');
  const { port } = probe.address();
  await new Promise(resolve => probe.close(resolve));
  const origin = 'http://127.0.0.1:' + port;
  const temp = mkdtempSync(join(tmpdir(), 'nep-store-'));
  const file = join(temp, 'shop.sqlite');
  const server = spawn(process.execPath, [fileURLToPath(new URL('./server.mjs', import.meta.url))], {
    env: { ...process.env, SHOP_HOST: '127.0.0.1', SHOP_PORT: String(port), SHOP_DB: file, SHOP_PUBLIC_ORIGIN: origin },
    stdio: ['ignore', 'pipe', 'inherit'],
  });
  async function request(path, { method = 'GET', cookie, body, status = 200, token } = {}) {
    const response = await fetch(origin + path, {
      method,
      headers: { ...(body && { 'Content-Type': 'application/json' }),
        ...(cookie && { Cookie: cookie }), ...(token && { Authorization: 'Bearer ' + token }) },
      ...(body && { body: JSON.stringify(body) }),
    });
    assert.equal(response.status, status, path);
    return response;
  }
  async function account(email, password = 'NepDemo!2026', register = {}) {
    const response = await request(Object.keys(register).length ? '/api/shop/register' : '/api/shop/login', {
      method: 'POST', body: { email, password, ...register },
    });
    return response.headers.get('set-cookie').split(';', 1)[0];
  }
  async function json(path, options) { return (await request(path, options)).json(); }

  try {
    await Promise.race([
      once(server.stdout, 'data'),
      once(server, 'exit').then(([code]) => { throw new Error('Store exited with code ' + code); }),
    ]);
    assert.match(await (await request('/')).text(), /Nếp Studio/);
    await request('/assets/hero.png');
    await request('/widget.js', { status: 404 });
    const products = await json('/api/shop/products');
    assert.equal(products.length, 12);
    assert.equal(products.find(item => item.id === 'NEP-TR-M').specs['Độ co giãn'], 'Ít');
    assert.equal(products.find(item => item.id === 'NEP-JN-W-32').specs.Size, '32');
    await Promise.all(products.map(product => request('/assets/' + product.image)));
    const an = await account('an@nep.test');
    const linh = await account('linh@nep.test');
    const admin = await account('admin@nep.test', 'NepAdmin!2026');
    const customer = await account('demo-new@nep.test', undefined, { name: 'Khách kiểm thử', phone: '0901001001' });
    assert.deepEqual((await json('/api/shop/orders', { cookie: an })).map(order => order.id).sort(), ['NEP-1001', 'NEP-1002']);
    assert.deepEqual((await json('/api/shop/orders', { cookie: linh })).map(order => order.id), ['NEP-1003']);
    assert.deepEqual(await json('/api/shop/orders', { cookie: customer }), []);
    await request('/api/admin/orders', { cookie: customer, status: 403 });

    const coupon = { code: 'TEST10', kind: 'percent', value: 10, min_subtotal: 100000, max_uses: 1, active: true };
    await request('/api/admin/coupons', { cookie: customer, method: 'POST', body: coupon, status: 403 });
    await request('/api/admin/coupons', { cookie: admin, method: 'POST', body: coupon, status: 201 });
    await request('/api/admin/coupons', { cookie: admin, method: 'POST', status: 201, body: {
      ...coupon, code: 'EXPIRED', ends_at: '2000-01-01T00:00:00Z',
    } });
    const checkout = { province_code: '79', ward_code: '26740', address_detail: '10 Đường kiểm thử',
      confirm_address: true, phone: '0901001001', coupon_code: coupon.code,
      items: [{ id: products[0].id, quantity: 2 }], total: 1 };
    await request('/api/shop/quote', { cookie: customer, method: 'POST', status: 400,
      body: { ...checkout, payment_method: 'demo', ward_code: '70' } });
    await request('/api/shop/quote', { cookie: customer, method: 'POST', status: 400,
      body: { ...checkout, payment_method: 'demo', phone: '001234567890' } });
    await request('/api/shop/quote', { cookie: customer, method: 'POST', status: 400,
      body: { ...checkout, payment_method: 'demo', coupon_code: 'EXPIRED' } });
    const quote = await json('/api/shop/quote', { cookie: customer, method: 'POST',
      body: { ...checkout, payment_method: 'demo' } });
    assert.equal(quote.address_status, 'unverified');
    assert.equal(quote.shipping_fee, 35000);
    assert.equal(quote.discount_amount, 49800);
    assert.equal(quote.total, 483200);
    await request('/api/shop/orders', { cookie: customer, method: 'POST', status: 400,
      body: { ...checkout, payment_method: 'demo', confirm_address: false } });
    await request('/api/shop/orders', { cookie: customer, method: 'POST', status: 409,
      body: { ...checkout, payment_method: 'demo', expected_quote: { ...quote, shipping_fee: 0 } } });
    const order = await json('/api/shop/orders', { cookie: customer, method: 'POST', status: 201,
      body: { ...checkout, payment_method: 'demo' } });
    assert.equal(order.total, quote.total);
    assert.equal(order.payment_status, 'awaiting_payment');
    const paymentPath = '/api/shop/payments/' + order.payment_id;
    await request(paymentPath, { cookie: linh, status: 404 });
    const updatePath = '/api/admin/orders/' + order.id;
    await request(updatePath, { cookie: admin, method: 'PATCH', body: { status: 'confirmed' }, status: 409 });
    const paid = await json(paymentPath, { cookie: customer, method: 'POST', body: {} });
    assert.equal(paid.payment_status, 'paid');
    assert.deepEqual(await json(paymentPath, { cookie: customer, method: 'POST', body: {} }), paid);
    for (const status of ['confirmed', 'shipping', 'delivered']) {
      assert.equal((await json(updatePath, { cookie: admin, method: 'PATCH', body: { status } })).status, status);
    }
    await request('/api/shop/orders', { cookie: customer, method: 'POST', status: 409,
      body: { ...checkout, payment_method: 'cod' } });
    const other = { ...coupon, code: 'CAN-REUSE' };
    await request('/api/admin/coupons', { cookie: admin, method: 'POST', body: other, status: 201 });
    const placeCod = () => json('/api/shop/orders', { cookie: customer, method: 'POST', status: 201,
      body: { ...checkout, payment_method: 'cod', coupon_code: other.code } });
    const cancelled = await placeCod();
    const reason = 'Sản phẩm không còn đúng kích cỡ khách đã chọn.';
    await request('/api/admin/orders/' + cancelled.id, { cookie: admin, method: 'PATCH', body: { status: 'cancelled' }, status: 400 });
    await request('/api/admin/orders/' + cancelled.id, { cookie: admin, method: 'PATCH', body: { status: 'cancelled', reason } });
    const owner = await json('/api/shop/me', { cookie: customer });
    const feedPath = '/api/shop/chat/order-notifications?scope=' + owner.chat_scope;
    const feed = await json(feedPath, { cookie: customer });
    assert(feed.messages.some(row => row.content.includes(order.id + ' đã được ghi nhận giao thành công')));
    assert.equal(feed.messages.filter(row => row.content.includes(reason)).length, 1);
    assert.deepEqual((await json(feedPath + '&after=' + feed.cursor, { cookie: customer })).messages, []);
    await request(feedPath, { cookie: linh, status: 409 });
    const cod = await placeCod();
    assert.equal(cod.payment_status, 'unpaid');
    assert.equal(cod.payment_id, null);
    assert.equal((await json('/api/shop/products'))[0].stock, products[0].stock - 4);

    const sample = { ...products[0], id: 'NEP-TEST-XL', variant: 'Size XL · Trắng', active: true };
    await request('/api/admin/products', { method: 'POST', cookie: admin, body: sample, status: 201 });
    await request('/api/admin/products/' + sample.id, { method: 'PUT', cookie: admin, body: { ...sample, stock: 5 } });
    assert.equal((await json('/api/shop/products')).find(item => item.id === sample.id).stock, 5);
    await request('/api/admin/products/' + sample.id, { method: 'DELETE', cookie: admin });
    await request('/integration/products', { status: 401 });
    await request('/integration/customers', { status: 401 });
    await request('/api/admin/customers', { cookie: customer, status: 403 });
    const [profile] = await json('/api/admin/customers?q=demo-new', { cookie: admin });
    const detail = await json('/api/admin/customers/' + profile.id, { cookie: admin });
    assert(detail.orders.some(entry => entry.id === order.id));
    assert(!JSON.stringify(detail).includes('payment_id'));
    await request('/api/admin/customers/' + profile.id, { cookie: admin, method: 'PUT', status: 409,
      body: { name: profile.name, email: 'an@nep.test', phone: '0901001005' } });
    await request('/api/admin/customers/' + profile.id, { cookie: admin, method: 'PUT',
      body: { name: profile.name, email: 'demo-updated@nep.test', phone: '0901001005' } });
    await request('/integration/orders', { token: 'invalid', status: 401 });
    const db = new DatabaseSync(file, { readOnly: true });
    const token = db.prepare("SELECT value FROM local_config WHERE key='sync-token'").get().value;
    db.close();
    const exported = await json('/integration/products', { token });
    assert.equal(exported.products.length, 12);
    assert(exported.products.every(row => row.category && row.images[0].startsWith(origin)));
    const orders = await json('/integration/orders', { token });
    const exportedCustomers = await json('/integration/customers', { token });
    const syncedProfile = exportedCustomers.customers.find(row => row.email === 'demo-updated@nep.test');
    assert.equal(syncedProfile.id, 'nep-customer-' + profile.id);
    assert.equal(syncedProfile.phone, '+84901001005');
    assert(!JSON.stringify(exportedCustomers).includes('password'));
    assert.equal(orders.orders.find(entry => entry.id === order.id).customer.id, syncedProfile.id);
    assert.equal(orders.orders.find(entry => entry.id === order.id).customer.email, 'demo-updated@nep.test');
    assert.equal(orders.orders.find(entry => entry.id === order.id).payment_status, 'paid');
    assert.equal(orders.orders.find(entry => entry.id === order.id).shipping_fee, 35000);
    assert.equal(orders.orders.find(entry => entry.id === order.id).customer.phone, '+84901001001');
    assert.equal(exported.products.find(product => product.id === 'NEP-LN-L').variant_attributes.Size, 'L');
    assert(!JSON.stringify(orders).includes('payment_id'));
  } finally {
    if (server.exitCode === null) {
      const completed = once(server, 'exit');
      server.kill();
      await completed;
    }
    for (const suffix of ['', '-shm', '-wal']) rmSync(file + suffix, { force: true });
    rmdirSync(temp);
  }
});
