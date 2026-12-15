import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { once } from 'node:events';
import { mkdtempSync, rmSync, rmdirSync } from 'node:fs';
import { createServer } from 'node:net';
import { createServer as createHttpServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';

test('storefront checkout, payment history, and admin product deletion', { timeout: 25000 }, async () => {
  const portProbe = createServer();
  portProbe.listen(0, '127.0.0.1');
  await once(portProbe, 'listening');
  const { port } = portProbe.address();
  await new Promise(resolve => portProbe.close(resolve));
  const base = 'http://127.0.0.1:' + port;
  const temp = mkdtempSync(join(tmpdir(), 'mach-checkout-'));
  const file = join(temp, 'store.sqlite');
  const writeToken = randomUUID();
  const delivered = [];
  const notificationBatches = [];
  const adviceRequests = [];
  const searchRequests = [];
  const target = { guest_id: randomUUID(), conversation_id: randomUUID() };
  let handler = 'ai';
  const chatbot = createHttpServer(async (req, res) => {
    const url = new URL(req.url, 'http://localhost');
    if (url.pathname.endsWith('/handler-state')) {
      const tracked = url.searchParams.get('guest_id') === target.guest_id;
      return res.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify({
        handler: tracked ? handler : 'ai', conversation_id: tracked ? target.conversation_id : null,
      }));
    }
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    const body = JSON.parse(Buffer.concat(chunks).toString());
    if (url.pathname.endsWith('/storefront-order-notifications/mach-mobile-demo')) {
      notificationBatches.push(body);
      return res.writeHead(notificationBatches.length === 1 ? 503 : 204).end();
    }
    if (req.url.includes('/storefront-catalog/')) {
      searchRequests.push(body);
      const result = ['RAM MM-IP16 là bao nhiêu?', 'RAM iPhone 16 khi chơi game là bao nhiêu?'].includes(body.message)
        ? { content: 'iPhone 16 — RAM: 8 GB.', product_ids: ['MM-IP16'] }
        : body.message === 'giới thiệu điện thoại để chơi game'
          ? { content: 'Mẫu phù hợp', product_ids: ['MM-A36', 'MM-A56', 'MM-A56-256'] }
        : body.message === 'tư vấn điện thoại chụp ảnh'
          ? { content: 'Các sản phẩm bạn có thể xem', product_ids: ['MM-P9', 'MM-A36', 'MM-A56'] }
        : body.message.includes('du lịch') ? { content: 'Điện thoại và tai nghe', product_ids: ['MM-A1695', 'MM-S25U', 'MM-A1695', 'MM-CH520'] }
        : null;
      return res.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify(result));
    }
    if (req.url.includes('/storefront-advice-style/')) {
      adviceRequests.push(body);
      if (body.use === 'game') return res.writeHead(200, { 'Content-Type': 'application/json' }).end('{"style":1}');
      return res.writeHead(503).end();
    }
    delivered.push(body);
    res.writeHead(204).end();
  });
  chatbot.listen(0, '127.0.0.1');
  await once(chatbot, 'listening');
  const child = spawn(process.execPath, ['server.mjs'], {
    env: { ...process.env, SHOP_PORT: String(port), SHOP_DB: file, SHOP_PUBLIC_ORIGIN: base, SHOP_WRITE_TOKEN: writeToken,
      CHATBOT_API_ORIGIN: 'http://127.0.0.1:' + chatbot.address().port },
    stdio: ['ignore', 'pipe', 'inherit'],
  });

  async function request(path, { status = 200, method = 'GET', account, body, headers = {} } = {}) {
    const response = await fetch(base + path, {
      method,
      headers: {
        ...headers,
        ...(account ? { Cookie: account.cookie } : {}),
        ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    assert.equal(response.status, status, path);
    return response;
  }
  async function login(email, password = 'MachDemo!2026') {
    const response = await request('/api/shop/login', { method: 'POST', body: { email, password } });
    const account = await response.json();
    return { cookie: response.headers.get('Set-Cookie').split(';')[0], scope: account.chat_scope, guest: account.chat_guest_id };
  }
  async function send(account, content, status = 200, scope = account?.scope ?? 'anonymous') {
    const response = await request('/api/shop/chat/commerce', { status, method: 'POST', account,
      body: { content, scope, ...account?.target } });
    return response.json();
  }
  async function history(account, status = 200, scope = account?.scope ?? 'anonymous') {
    return (await (await request('/api/shop/chat/history?scope=' + scope, { account, status })).json()).messages;
  }
  async function stock(productId) {
    const products = await (await request('/api/shop/products')).json();
    return products.find(product => product.id === productId)?.stock;
  }
  async function checkout(account, method) {
    assert.match((await send(account, 'Tôi muốn đặt đơn hàng')).text, /sản phẩm nào/);
    assert.match((await send(account, 'tôi muốn đặt Galaxy Ultra S25')).text, /Galaxy S25 Ultra/);
    assert.match((await send(account, 'Đúng')).text, /số điện thoại/);
    const searchesBeforeDelivery = searchRequests.length;
    assert.equal((await send(account, '0901001005')).text,
      'Nhập địa chỉ nhận hàng. VD: 57 Vũ Trọng Phụng, Ba Đình, Hà Nội. Hãy nhập địa chỉ chính xác để chúng tôi có thể giao hàng tận tay đến bạn.');
    const shipping = await send(account, '57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội');
    assert.equal(searchRequests.length, searchesBeforeDelivery);
    assert.match(shipping.text, /mã giảm giá/);
    assert((await history(account)).some(message => message.content === shipping.text));
    assert.match((await send(account, 'Máy nào chơi game tốt?')).text, /Đơn nháp vẫn được giữ/);
    assert.match((await send(account, 'KHONGTONTAI')).text, /không khả dụng/);
    const available = await send(account, 'Shop có mã giảm giá nào không?');
    assert.match(available.text, /1\. DEMO50.*50\.000/);
    assert.doesNotMatch(available.text, /PRIVATE|EXPIRED|MINIMUM/);
    const review = await send(account, 'Chọn mã 1');
    assert.match(review.text, /Phí vận chuyển: 25\.000/);
    assert.match(review.text, /Giảm giá: 50\.000/);
    assert.match(review.text, /Nhắn “Xác nhận”/);
    const payment = await send(account, 'xac nhan');
    assert.deepEqual(payment.actions.map(action => action.label), ['Thanh toán khi nhận hàng', 'Thanh toán trực tuyến']);
    return send(account, method);
  }

  try {
    await Promise.race([
      once(child.stdout, 'data'),
      once(child, 'exit').then(([code]) => { throw new Error('Demo store exited: ' + code); }),
    ]);
    const an = await login('an@mach.test');
    an.target = { ...target, guest_id: an.guest };
    target.guest_id = an.guest;
    const linh = await login('linh@mach.test');
    const admin = await login('admin@mach.test', 'MachAdmin!2026');
    await request('/api/admin/coupons', { method: 'POST', account: admin, status: 201, body: {
      code: 'DEMO50', kind: 'fixed', value: 50000, min_subtotal: 0, max_uses: null, active: true, is_public: true,
    } });
    for (const extra of [
      { code: 'PRIVATE' },
      { code: 'EXPIRED', is_public: true, ends_at: '2020-01-01T00:00:00Z' },
      { code: 'MINIMUM', is_public: true, min_subtotal: 300000000 },
    ]) {
      await request('/api/admin/coupons', { method: 'POST', account: admin, status: 201, body: {
        kind: 'fixed', value: 50000, min_subtotal: 0, max_uses: null, active: true, ...extra,
      } });
    }
    await request('/api/admin/customers', { account: an, status: 403 });
    const matches = await (await request('/api/admin/customers?q=0300', { account: admin })).json();
    assert.deepEqual(matches, []);
    const [customer] = await (await request('/api/admin/customers?q=an%40mach.test', { account: admin })).json();
    const beforeEdit = await (await request('/api/admin/customers/' + customer.id, { account: admin })).json();
    const updated = await (await request('/api/admin/customers/' + customer.id, { method: 'PUT', account: admin, body: {
      name: customer.name, email: customer.email, phone: '0902001001',
    } })).json();
    assert.equal(updated.phone, '+84902001001');
    assert.equal(updated.id, customer.id);
    assert(beforeEdit.orders.some(order => order.id === 'MM-1001'));
    await request('/api/v1/chat/history?guest_id=' + encodeURIComponent(an.guest), { status: 403 });
    await request('/api/v1/chat/history?guest_id=' + encodeURIComponent(an.guest), { account: linh, status: 403 });
    const anOrders = await send(an, 'Tôi có những đơn nào?');
    assert.match(anOrders.text, /MM-1001/);
    assert.match(anOrders.text, /MM-1002/);
    assert.doesNotMatch(anOrders.text, /MM-1003/);
    assert.deepEqual(anOrders.presentation.items.map(item => item.title), ['MM-1002', 'MM-1001']);
    assert.equal(anOrders.presentation.items[0].details[0], 'Đang giao');
    assert.match((await send(linh, 'Đơn hàng của tôi')).text, /MM-1003/);
    assert.match((await send(linh, 'tra cứu MM-1001')).text, /Không tìm thấy/);
    assert.match((await send(null, 'xem đơn hàng')).text, /đăng nhập/);
    const specs = await send(null, 'RAM MM-IP16 là bao nhiêu?');
    assert.equal(specs.text, 'iPhone 16 — RAM: 8 GB.');
    assert.equal(specs.links[0].url, '/#product-MM-IP16');
    assert.equal(searchRequests.at(-1).message, 'RAM MM-IP16 là bao nhiêu?');
    await send(linh, 'Tôi có đơn nào?', 409, an.scope);
    assert.deepEqual((await history(an)).map(message => message.content), ['Tôi có những đơn nào?', anOrders.text]);
    assert((await history(linh)).every(message => !message.content.includes('MM-1002')));
    await history(linh, 409, an.scope);
    await history(null, 401);
    await history(admin, 403);
    const beforeHandoff = await history(an);
    handler = 'staff';
    assert.deepEqual(await send(an, 'Mình muốn đặt hàng 1 chiếc Iphone 16'), { handled: false, handler: 'staff' });
    assert.deepEqual(await history(an), beforeHandoff);
    handler = 'ai';
    const openOrders = await send(an, 'Hiện tại tôi đang có đơn hàng nào chưa hoàn thành');
    assert.match(openOrders.text, /Bạn có 1 đơn hàng chưa hoàn thành/);
    assert.match(openOrders.text, /MM-1002.*Đang giao/);
    assert.doesNotMatch(openOrders.text, /MM-1001|MM-1003/);
    assert.match((await send(an, 'Có bao nhiêu đơn đang được giao?')).text, /1 đơn hàng đang giao/);
    assert.match((await send(an, 'Đơn nào đã giao thành công?')).text, /MM-1001.*Đã giao/);
    assert.match((await send(linh, 'Đơn nào đã được xác nhận?')).text, /MM-1003.*Đã xác nhận/);
    assert.match((await send(an, 'Tôi có đơn đang giao hoặc đã giao không?')).text, /2 đơn hàng/);
    assert.match((await send(an, 'Đơn hàng đang giao và đã thanh toán')).text, /MM-1002.*Đang giao.*Đã thanh toán/);
    assert.match((await send(an, 'Đơn nào chưa thanh toán?')).text, /không có đơn hàng chưa thanh toán/);
    assert.match((await send(an, 'MM-1002 đã giao chưa?')).text, /MM-1002.*Đang giao/);
    assert.match((await send(null, 'Đơn đang giao')).text, /đăng nhập/);
    const family = (await send(an, 'tôi muốn mua iphone 16')).text.split('\n').slice(1);
    assert.equal(family.length, 2);
    assert(family.some(line => line.includes('iPhone 16 (')));
    assert(family.some(line => line.includes('iPhone 16 Plus (')));
    assert.match((await send(an, 'iPhone 16')).text, /Bạn muốn đặt iPhone 16 \(/);
    assert.match((await send(an, 'Đúng')).text, /số điện thoại người nhận/);
    await send(an, 'Hủy');
    const familyAgain = await send(an, 'tôi muốn mua iphone 16');
    const plusNumber = familyAgain.text.split('\n').find(line => line.includes('iPhone 16 Plus (')).split('.')[0];
    assert.match((await send(an, 'chọn loại thứ ' + plusNumber)).text, /Bạn muốn đặt iPhone 16 Plus \(/);
    await send(an, 'Hủy');
    const iphones = await send(an, 'tôi muốn mua iphone');
    assert.match(iphones.text, /2\. /);
    const second = iphones.text.split('\n').find(line => line.startsWith('2. ')).slice(3);
    assert((await send(an, 'chọn loại thứ 2')).text.includes(second));
    await send(an, 'Hủy');
    assert.match((await send(null, 'tôi muốn mua iphone 16')).text, /đăng nhập/);
    assert.match((await send(null, 'Xin chào')).text, /Mạch Mobile xin chào/);
    assert.match((await send(null, 'Có mã nào dùng được không?')).text, /DEMO50/);
    assert.doesNotMatch((await send(null, 'Có mã nào dùng được không?')).text, /PRIVATE|EXPIRED/);
    const game = await send(an, 'Tôi muốn mua điện thoại để chơi game');
    assert.match(game.text, /Snapdragon 8 Elite for Galaxy|Apple A1[89]/);
    assert.match(game.text, /Một lựa chọn khác là/);
    assert(game.links.length >= 2 && game.links.every(link => /^\/#product-MM-/.test(link.url)));
    assert.equal(adviceRequests.at(-1).use, 'game');
    assert.deepEqual(game.presentation.items.map(item => item.link), game.links);
    const savedGame = (await history(an)).find(message => message.content === game.text);
    assert.deepEqual(savedGame.presentation, game.presentation);
    assert.match((await send(an, 'lấy máy thứ hai')).text, /bao nhiêu chiếc/);
    assert.match((await send(an, 'Hủy')).text, /Đã dừng/);
    const beforeBudgetCalls = [searchRequests.length, adviceRequests.length];
    const budgetAdvice = await send(linh, 'Tôi muốn mua điện thoại dưới 18tr');
    assert.match(budgetAdvice.text, /ngân sách|gợi ý/);
    assert.doesNotMatch(budgetAdvice.text, /cao hơn/);
    assert.deepEqual([searchRequests.length, adviceRequests.length], beforeBudgetCalls);
    const links = result => result.links?.map(link => link.url.replace('/#product-', ''));
    const phones = (await (await request('/api/shop/products')).json())
      .filter(item => item.category === 'Điện thoại' && item.stock > 0)
      .sort((a, b) => b.price - a.price || a.id.localeCompare(b.id));
    const expectedPhones = filter => phones.filter(filter).slice(0, 6).map(item => item.id);
    const beforeGamingSearch = searchRequests.length;
    const gaming = await send(null, 'giới thiệu điện thoại để chơi game');
    assert.deepEqual(links(gaming), ['MM-S25', 'MM-S25U', 'MM-IP17']);
    assert.deepEqual(gaming.presentation.items.map(item => item.link), gaming.links);
    assert.match(gaming.text, /thường chơi game nào và dự kiến chi bao nhiêu/);

    const affordableGaming = await send(null, 'Giới thiệu điện thoại để chơi game dưới 10tr');
    assert.deepEqual(links(affordableGaming), ['MM-A56', 'MM-A36', 'MM-N14']);
    assert.match(affordableGaming.text, /game phổ thông.*giảm thiết lập đồ họa/);
    const cheapGaming = await send(null, 'Giới thiệu điện thoại chơi game giá rẻ');
    assert.deepEqual(links(cheapGaming), ['MM-N14', 'MM-A36', 'MM-A56']);
    const rangedGaming = await send(null, 'Điện thoại chơi game từ 20 đến 25tr');
    assert(links(rangedGaming).includes('MM-IP17'));
    assert(links(rangedGaming).every(id => phones.some(phone =>
      phone.id === id && phone.price >= 20000000 && phone.price <= 25000000)));
    assert.match((await send(null, 'Điện thoại chơi game dưới 1tr')).text, /chưa tìm được máy còn hàng/);
    assert.equal(searchRequests.length, beforeGamingSearch);
    const shopper = { cookie: '', target: { guest_id: randomUUID() } };
    const shopperPrompt = await send(shopper, 'giới thiệu điện thoại để chơi game');
    assert.match(shopperPrompt.presentation.footer, /thường chơi game nào và dự kiến chi bao nhiêu/);
    const genshin = await send(shopper, 'chơi Genshin, tầm 15 triệu');
    assert.match(genshin.presentation.intro, /Genshin Impact.*15\.000\.000/);
    assert.deepEqual(links(genshin), ['MM-IP16E', 'MM-P9', 'MM-A56-256']);
    assert.deepEqual(genshin.presentation.items.map(item => item.link), genshin.links);
    for (const item of genshin.presentation.items) {
      const phone = phones.find(phone => item.link.url === '/#product-' + phone.id);
      assert(phone.price <= 15000000);
      assert(item.details.some(detail => detail.includes(phone.specs.Chip) && detail.includes(phone.specs.RAM)));
    }
    assert.match(genshin.presentation.items[1].details.at(-1), /đồ họa thấp/);
    assert.doesNotMatch(genshin.text, /thường chơi game nào|dự kiến chi bao nhiêu/);

    const refined = await send(shopper, 'Dưới 10 triệu thôi');
    assert.match(refined.text, /Genshin Impact/);
    assert.deepEqual(links(refined), ['MM-A56-256']);
    const noSuitable = await send(shopper, 'Dưới 7 triệu thôi');
    assert.match(noSuitable.text, /chưa tìm được.*Genshin Impact/);
    assert(!noSuitable.links?.length);

    const secondShopper = { cookie: '', target: { guest_id: randomUUID() } };
    const genericAffordable = await send(secondShopper, 'Điện thoại chơi game dưới 10tr');
    assert.deepEqual(links(genericAffordable), ['MM-A56', 'MM-A36', 'MM-N14']);
    const gameAfterBudget = await send(secondShopper, 'Genshin');
    assert.match(gameAfterBudget.text, /Genshin Impact.*10\.000\.000/);
    assert.deepEqual(links(gameAfterBudget), ['MM-A56-256']);
    assert.equal(searchRequests.length, beforeGamingSearch);

    const multiplayerShopper = { cookie: '', target: { guest_id: randomUUID() } };
    const phoneBudget = await send(multiplayerShopper, 'Tìm điện thoại dưới 10 triệu');
    assert.deepEqual(links(phoneBudget), expectedPhones(phone => phone.price < 10000000));
    const pubg = await send(multiplayerShopper, 'chơi PUBG');
    assert.match(pubg.presentation.intro, /PUBG Mobile.*10\.000\.000/);
    assert.deepEqual(links(pubg), ['MM-A56', 'MM-A36']);
    assert(pubg.presentation.items.every(item => /PUBG Mobile.*đồ họa thấp/.test(item.details.at(-1))));

    const arena = await send(multiplayerShopper, 'Còn Liên Quân thì sao?');
    assert.match(arena.presentation.intro, /Liên Quân Mobile.*10\.000\.000/);
    assert.deepEqual(links(arena), ['MM-A56', 'MM-A36', 'MM-N14']);
    assert(arena.presentation.items.every(item => /120 Hz.*giao tranh.*nếu Liên Quân hỗ trợ/.test(item.details.at(-1))));

    const freeFire = await send(multiplayerShopper, 'Chơi Free Fire');
    assert.match(freeFire.presentation.intro, /Free Fire.*10\.000\.000/);
    assert.deepEqual(links(freeFire), ['MM-N14', 'MM-A36', 'MM-A56']);
    assert(freeFire.presentation.items.every(item => /chi phí thấp.*Bộ nhớ/.test(item.details.at(-1))));
    assert.deepEqual(freeFire.presentation.items.map(item => item.link), freeFire.links);

    const lowerFreeFire = await send(multiplayerShopper, 'Dưới 7.000.000 đồng thôi');
    assert.match(lowerFreeFire.presentation.intro, /Free Fire/);
    assert.deepEqual(links(lowerFreeFire), ['MM-N14', 'MM-A36']);
    const updatedArena = await send(multiplayerShopper, 'Liên Quân');
    assert.match(updatedArena.presentation.intro, /Liên Quân Mobile/);
    assert.deepEqual(links(updatedArena), ['MM-A36', 'MM-N14']);
    assert.equal(searchRequests.length, beforeGamingSearch);

    const bothGamesShopper = { cookie: '', target: { guest_id: randomUUID() } };
    const bothGames = await send(bothGamesShopper, 'mình chơi cả PUBG Mobile và Liên Quân, tầm 10 triệu');
    assert.match(bothGames.presentation.intro, /cả PUBG Mobile và Liên Quân Mobile.*10\.000\.000/);
    assert.deepEqual(links(bothGames), ['MM-A56', 'MM-A36']);
    assert.deepEqual(bothGames.presentation.items.map(item => item.link), bothGames.links);
    for (const item of bothGames.presentation.items) {
      const phone = phones.find(phone => item.link.url === '/#product-' + phone.id);
      assert(phone.stock > 0 && phone.price <= 10000000);
      const [pubgReason, arenaReason] = item.details.slice(-2);
      assert.match(pubgReason, /^PUBG Mobile — .*đồ họa thấp/);
      assert(pubgReason.includes(phone.specs.Chip));
      assert.match(arenaReason, /^Liên Quân Mobile — .*120 Hz.*nếu Liên Quân hỗ trợ/);
      assert(bothGames.text.includes(pubgReason) && bothGames.text.includes(arenaReason));
    }
    const lowerBothGames = await send(bothGamesShopper, 'Dưới 7 triệu thôi');
    assert.match(lowerBothGames.presentation.intro, /PUBG Mobile và Liên Quân Mobile.*7\.000\.000/);
    assert.deepEqual(links(lowerBothGames), ['MM-A36']);
    const onlyOneGameFits = await send(bothGamesShopper, 'Dưới 6 triệu thôi');
    assert.match(onlyOneGameFits.text, /chưa tìm được.*cả PUBG Mobile và Liên Quân Mobile/);
    assert(!onlyOneGameFits.links?.length);
    assert.equal(searchRequests.length, beforeGamingSearch);

    const namedGamingQuestion = 'RAM iPhone 16 khi chơi game là bao nhiêu?';
    assert.deepEqual(links(await send(null, namedGamingQuestion)), ['MM-IP16']);
    assert.equal(searchRequests.at(-1).message, namedGamingQuestion);

    const recommendations = await send(null, 'Tôi muốn mua điện thoại trong khoảng 25tr');
    assert.deepEqual(links(recommendations), expectedPhones(item => item.price <= 25000000));
    assert.equal(recommendations.presentation.numbered, true);
    assert.deepEqual(recommendations.presentation.items.map(item => item.link), recommendations.links);
    for (const item of recommendations.presentation.items) {
      const product = phones.find(phone => item.link.url === '/#product-' + phone.id);
      assert.equal(item.title, product.name);
      assert(item.details.includes(product.id));
    }
    assert.deepEqual(links(await send(null, 'Điện thoại dưới 23,99 triệu')),
      expectedPhones(item => item.price < 23990000));
    assert.deepEqual(links(await send(null, 'Điện thoại từ 20 đến 25tr')),
      expectedPhones(item => item.price >= 20000000 && item.price <= 25000000));
    assert.deepEqual(links(await send(null, 'Điện thoại từ 25tr trở xuống')),
      expectedPhones(item => item.price <= 25000000));
    assert.deepEqual(links(await send(null, 'Tư vấn giúp tôi trong khoảng 25tr')),
      expectedPhones(item => item.price <= 25000000).slice(0, 3));
    const beforeBrowseCalls = [searchRequests.length, adviceRequests.length];
    const power = await send(an, 'Tôi muốn mua sạc dự phòng');
    assert.deepEqual(links(await send(null, 'tôi mua sạc dự phòng')), ['MM-BEL20', 'MM-A1695']);
    assert.deepEqual(links(power), ['MM-BEL20', 'MM-A1695']);
    assert.match(power.text, /xem mẫu 1.*xem chi tiết/);
    assert.deepEqual([searchRequests.length, adviceRequests.length], beforeBrowseCalls);
    const secondPower = await send(an, 'Mẫu thứ hai');
    assert.match(secondPower.text, /Anker/);
    assert.doesNotMatch(secondPower.text, /bao nhiêu chiếc/);
    assert.match((await send(an, 'Hủy')).text, /chưa có phiên đặt hàng/);
    assert.deepEqual(links(await send(an, 'toi muon mua pin du phong toi da 1,5 trieu')), ['MM-BEL20']);
    const belkinDetails = await send(an, 'MM-BEL20');
    assert.match(belkinDetails.text, /Belkin/);
    assert.doesNotMatch(belkinDetails.text, /bao nhiêu chiếc/);
    assert.match((await send(an, 'Đặt mẫu này')).text, /Belkin.*bao nhiêu chiếc/);
    await send(an, 'Hủy');
    await send(an, 'Tôi muốn mua sạc dự phòng');
    const ankerDetails = await send(an, 'Chọn Anker');
    assert.match(ankerDetails.text, /Anker/);
    assert.doesNotMatch(ankerDetails.text, /bao nhiêu chiếc/);
    assert.match((await send(an, 'Hủy')).text, /chưa có phiên đặt hàng/);
    assert.match((await send(null, 'Tôi muốn mua sạc')).text, /loại sản phẩm/);
    assert.match((await send(null, 'Sạc dự phòng dưới 500 nghìn')).text, /chưa có/);
    assert.deepEqual(links(await send(null, 'Sạc dự phòng từ 1 đến 1,5 triệu')), ['MM-BEL20']);
    assert.deepEqual(links(await send(null, 'Sạc dự phòng từ 25.000 mAh, công suất từ 100 W')), ['MM-A1695']);
    assert.deepEqual(links(await send(null, 'Tôi muốn mua sạc dự phòng để đi du lịch')), ['MM-A1695']);
    const orderCount = async account => (await (await request('/api/shop/orders', { account })).json()).length;
    const countBeforeSony = await orderCount(an);
    const beforeSonyCalls = [searchRequests.length, adviceRequests.length];
    const headphones = await send(an, 'giới thiệu tai nghe');
    assert.equal(links(headphones)[1], 'MM-CH520');
    assert.match(headphones.presentation.footer, /xem mẫu 1/);
    for (const message of ['1', 'chon mau 1', 'xem mẫu 1', 'MM-RB6']) {
      const details = await send(an, message);
      assert.match(details.text, /Xiaomi Redmi Buds 6.*990[.]000/);
      assert.deepEqual(details.link, headphones.links[0]);
      assert.doesNotMatch(details.text, /bao nhiêu chiếc|số điện thoại|đăng nhập/);
    }
    const visitor = { cookie: '', target: { guest_id: randomUUID() } };
    await send(visitor, 'giới thiệu tai nghe');
    assert.match((await send(visitor, 'chọn mẫu 1')).text, /Xiaomi Redmi Buds 6/);
    assert.match((await send(visitor, 'Đặt mẫu này')).text, /đăng nhập/);
    for (const message of ['có', 'không muốn mua mẫu 1', 'đặt mẫu 9']) {
      const result = await send(an, message);
      assert.doesNotMatch(result.text || '', /bao nhiêu chiếc|số điện thoại|đăng nhập/);
    }
    assert.match((await send(an, 'Hủy')).text, /chưa có phiên đặt hàng/);
    assert.equal(await orderCount(an), countBeforeSony);
    assert.match((await send(an, 'giới thiệu cho tôi mẫu 2')).text, /Sony WH-CH520.*1[.]090[.]000/);
    assert.match((await send(an, 'Đặt mẫu này')).text, /Sony WH-CH520.*bao nhiêu chiếc/);
    assert.match((await send(an, '1')).text, /số điện thoại/);
    assert.match((await send(an, '00000')).text, /1\/3/);
    assert.match((await send(an, '0901001005')).text, /Nhập địa chỉ nhận hàng/);
    assert.match((await send(an, 'Hoàn Kiếm, Đà Nẵng')).text, /1\/3/);
    assert.match((await send(an, '57B Đinh Tiên Hoàng, Hoàn Kiếm, Hà Nội')).text, /mã giảm giá/);
    assert.match((await send(an, 'Bỏ qua')).text, /Giao đến: 57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Thành phố Hà Nội/);
    await send(an, 'Hủy');
    assert.match((await send(an, '57B Đinh Tiên Hoàng, Hoàn Kiếm, Hà Nội')).text, /chưa có đơn nháp/);
    await send(an, 'tôi muốn mua tai nghe');
    const sonyDetails = await send(an, '2');
    assert.match(sonyDetails.text, /Sony WH-CH520/);
    assert.doesNotMatch(sonyDetails.text, /bao nhiêu chiếc/);
    assert.match((await send(an, 'Đặt mẫu 2')).text, /Sony WH-CH520.*bao nhiêu chiếc/);
    await send(an, 'Hủy');
    await send(an, 'tôi muốn mua tai nghe');
    await send(an, 'giới thiệu cho tôi mẫu 2');
    assert.match((await send(an, 'tôi muốn đặt hàng sản phẩm tai nghe bạn vừa giới thiệu')).text, /Sony WH-CH520.*bao nhiêu chiếc/);
    await send(an, 'Hủy');
    assert.match((await send(an, 'giúp tôi đặt hàng tai nghe sony wh-ch520')).text, /Sony WH-CH520.*bao nhiêu chiếc/);
    await send(an, 'Hủy');
    assert.match((await send(an, 'tôi muốn mua điện thoại anker')).text, /thuộc loại Sạc dự phòng/);
    assert.match((await send(an, 'Tôi muốn mua sản phẩm Nokia Lumina')).text, /chưa tìm thấy sản phẩm/);
    await send(an, 'Hủy');
    assert.match((await send(an, 'giúp tôi đặt hàng một chiếc iphone 16 128gb')).text, /iPhone 16.*bao nhiêu chiếc|vài sản phẩm/);
    await send(an, 'Hủy');
    assert.deepEqual([searchRequests.length, adviceRequests.length], beforeSonyCalls);
    assert.equal(await orderCount(an), countBeforeSony);
    const aliases = '/api/admin/chat-category-aliases';
    await request(aliases, { account: an, status: 403 });
    await request(aliases, { account: admin, method: 'PUT', body: { 'Điện thoại': [], 'Tai nghe': [], 'Sạc dự phòng': ['pin mang theo'] } });
    assert.deepEqual(links(await send(null, 'Tôi muốn mua pin mang theo')), ['MM-BEL20', 'MM-A1695']);
    const beforeCameraSearch = searchRequests.length;
    const photography = await send(an, 'tư vấn điện thoại chụp ảnh');
    assert.deepEqual(links(photography), ['MM-S25U', 'MM-S25', 'MM-IP17']);
    assert.match(photography.text, /tele quang học 3× và 5×/);
    assert.match(photography.presentation.footer, /chân dung, phong cảnh hay ảnh ban đêm/);
    assert.deepEqual(photography.presentation.items.map(item => item.link), photography.links);
    const cameraShopper = { cookie: '', target: { guest_id: randomUUID() } };
    await send(cameraShopper, 'tư vấn điện thoại chụp ảnh');
    const landscape = await send(cameraShopper, 'Phong cảnh, tầm 15 triệu');
    assert.deepEqual(links(landscape), ['MM-P9', 'MM-P9A', 'MM-A56']);
    assert.match(landscape.text, /Camera góc siêu rộng 48 MP/);
    const cameraOnBudget = await send(cameraShopper, 'Dưới 10 triệu thôi');
    assert.deepEqual(links(cameraOnBudget), ['MM-A56', 'MM-A36']);
    assert.match(cameraOnBudget.text, /chụp phong cảnh/);
    assert.match((await send(cameraShopper, 'Còn chụp xa thì sao?')).text, /chưa tìm được điện thoại.*chụp xa/);
    assert.deepEqual(links(await send(null, 'Tư vấn điện thoại chụp chân dung')), ['MM-S25', 'MM-S25U', 'MM-IP17']);
    assert.equal(searchRequests.length, beforeCameraSearch);
    const warranty = await send(an, 'tôi hứng thú với điện thoại thứ 3, cho tôi biết chính sách bảo hành');
    assert.deepEqual(warranty.link, photography.links[2]);
    assert.match(warranty.text, /Bảo hành cửa hàng 12 tháng/);
    assert.deepEqual((await send(an, 'Mẫu này bảo hành bao lâu?')).link, photography.links[2]);
    assert.match((await send(an, 'Mẫu thứ 9 bảo hành thế nào?')).text, /số thứ tự hoặc tên máy/);
    const namedWarranty = await send(null, 'iPhone 16e bảo hành bao lâu?');
    assert.match(namedWarranty.text, /iPhone 16e.*12 tháng/);
    assert.match((await send(null, 'Shop bảo hành bao lâu?')).text, /Chính sách mặc định.*12 tháng/);
    assert.match((await send(null, 'Nokia 1100 bảo hành bao lâu?')).text, /tên hoặc mã sản phẩm/);
    const storefrontProducts = await (await request('/api/shop/products')).json();
    assert(storefrontProducts.every(product => product.specs['Bảo hành']?.includes('12 tháng')));

    const before = await stock('MM-S25U');
    const cod = await checkout(an, '1');
    assert.match(cod.text, /Chờ xác nhận/);
    assert.deepEqual(await send(an, 'Xác nhận'), cod);
    assert.equal(await stock('MM-S25U'), before - 1);

    const online = await checkout(an, '2');
    const paymentId = online.link.url.split('#pay-')[1];
    assert.match(paymentId, /^[a-f0-9]{48}$/);
    assert.equal(await stock('MM-S25U'), before - 2);
    const paymentPath = '/api/shop/payments/' + paymentId;
    assert.match((await request(paymentPath + '/qr', { account: an })).headers.get('content-type'), /image\/svg/);
    await request(paymentPath, { status: 401 });
    await request(paymentPath, { status: 404, account: linh });
    await request(paymentPath, { status: 404, account: linh, method: 'POST', body: {} });
    const pending = await (await request(paymentPath, { account: an })).json();
    assert.equal(pending.total, 27965000);
    assert.equal(pending.shipping_fee, 25000);
    assert.equal(pending.coupon_code, 'DEMO50');
    assert.equal(pending.payment_status, 'awaiting_payment');
    assert.equal(pending.invoice_url, null);
    const invoiceUrl = '/api/shop/orders/' + pending.order_id + '/invoice.pdf';
    await request(invoiceUrl, { account: an, status: 404 });
    await request('/api/admin/orders/' + pending.order_id, { status: 409, account: admin, method: 'PATCH', body: { status: 'confirmed' } });
    assert.match((await send(an, 'Tôi có đơn hàng nào đang chờ thanh toán?')).text, new RegExp(pending.order_id));
    assert.doesNotMatch((await send(an, 'Đơn nào đang chờ cửa hàng xác nhận?')).text, new RegExp(pending.order_id));
    const paid = await (await request(paymentPath, { account: an, method: 'POST', body: {} })).json();
    assert.equal(paid.payment_status, 'paid');
    assert.deepEqual(await (await request(paymentPath, { account: an, method: 'POST', body: {} })).json(), paid);
    for (let attempt = 0; attempt < 40 && !delivered.some(event => event.event === 'paid'); attempt++) {
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    const adviceEvents = delivered.filter(event => event.guest_id === cameraShopper.target.guest_id);
    assert(adviceEvents.length >= 4);
    assert(adviceEvents.every(event => event.event === 'turn' && event.conversation_id === null &&
      event.order_id === null && !event.order_contact));
    assert(adviceEvents.some(event => event.detail.customer === 'tư vấn điện thoại chụp ảnh' &&
      event.detail.assistant.includes('Galaxy S25 Ultra')));
    const paidEvents = delivered.filter(event => event.order_id === paid.order_id);
    assert.deepEqual(paidEvents.map(event => event.event), ['awaiting_payment', 'paid']);
    assert(paidEvents.every(event => event.conversation_id === target.conversation_id && event.guest_id === an.guest));
    const codId = /Đã đặt đơn (MM-[A-Z0-9]+)/.exec(cod.text)[1];
    const contactEvents = delivered.filter(event => event.order_contact);
    assert.deepEqual(contactEvents.map(event => event.order_id), [codId, paid.order_id]);
    assert(contactEvents.every(event => event.order_contact.recipient_name &&
      event.order_contact.phone === '+84901001005' && event.order_contact.address.includes('Đinh Tiên Hoàng')));
    const exposed = delivered.flatMap(event => Object.entries(event.detail || {})
      .filter(([, value]) => /0901001005|Đinh Tiên Hoàng|#pay-|\/qr/.test(value))
      .map(([field]) => event.event + ':' + field));
    assert.equal(exposed.length, 0, 'Private data in synced fields: ' + exposed.join(', '));
    assert(delivered.some(event => event.detail?.customer === 'Tôi muốn mua điện thoại để chơi game' &&
      /Snapdragon|Apple A1/.test(event.detail.assistant)));
    assert(delivered.some(event => event.detail?.customer === 'Shop có mã giảm giá nào không?' &&
      /DEMO50/.test(event.detail.assistant)));
    assert(delivered.some(event => event.detail?.customer === '[Đã ẩn số điện thoại]'));
    assert(delivered.some(event => event.detail?.customer === '[Đã ẩn địa chỉ giao hàng]' &&
      /mã giảm giá/.test(event.detail.assistant)));
    const checkoutHistory = await history(an);
    assert(checkoutHistory.some(message => message.sender === 'customer' && message.content === 'Xác nhận'));
    assert(checkoutHistory.some(message => message.qr === online.qr));
    const paidMessages = checkoutHistory.filter(message => message.content === 'Đơn ' + paid.order_id + ' đã thanh toán.');
    assert.equal(paidMessages.length, 1);
    assert.deepEqual(paidMessages[0].links[0], { url: invoiceUrl, label: 'Tải hóa đơn PDF' });
    const invoice = await request(invoiceUrl, { account: an });
    assert.equal(invoice.headers.get('content-type'), 'application/pdf');
    assert.match(invoice.headers.get('content-disposition'), /^attachment; filename="hoa-don-MM-/);
    assert.equal(Buffer.from(await invoice.arrayBuffer()).subarray(0, 5).toString(), '%PDF-');
    await request(invoiceUrl, { status: 401 });
    await request(invoiceUrl, { account: linh, status: 404 });
    assert((await history(linh)).every(message => !message.content.includes(paid.order_id)));
    assert.deepEqual(await history(await login('an@mach.test')), checkoutHistory);
    await request(paymentPath + '/qr', { status: 410, account: an });
    await request('/api/admin/orders/' + paid.order_id, { account: admin, method: 'PATCH', body: { status: 'confirmed' } });
    assert.match((await send(an, 'tra cứu ' + paid.order_id)).text, /Đã thanh toán/);

    const expiring = await checkout(an, '2');
    const expiredId = expiring.link.url.split('#pay-')[1];
    const fixture = new DatabaseSync(file);
    fixture.prepare('UPDATE demo_payments SET expires=0 WHERE id=?').run(expiredId);
    const syncToken = fixture.prepare("SELECT value FROM local_config WHERE key='sync-token'").get().value;
    fixture.close();
    const expired = await (await request('/api/shop/payments/' + expiredId, { account: an })).json();
    assert.equal(expired.payment_status, 'expired');
    assert.equal(expired.status, 'cancelled');
    const feedPath = account => '/api/shop/chat/order-notifications?scope=' + account.scope;
    const feed = async (account, after = 0) => (await request(feedPath(account) + '&after=' + after, { account })).json();
    const notifications = await feed(an);
    assert(notifications.messages.some(row => row.content.includes(paid.order_id + ' của bạn đã được Mạch Mobile xác nhận')));
    assert(notifications.messages.some(row => row.content.includes(expired.order_id + ' đã tự hủy vì quá thời hạn thanh toán 15 phút')));
    assert(!notifications.messages.some(row => row.content.includes('đã ghi nhận thanh toán cho đơn ' + paid.order_id)));
    assert.deepEqual((await feed(an, notifications.cursor)).messages, []);
    await request(feedPath(an), { status: 401 });
    await request(feedPath(an), { account: linh, status: 409 });
    const cancelPath = '/integration/manage/orders/' + paid.order_id;
    const orderToCancel = (await (await request('/api/shop/orders', { account: an })).json()).find(item => item.id === paid.order_id);
    const write = { Authorization: 'Bearer ' + writeToken };
    const cancel = { status: 'cancelled', version: orderToCancel.updated_at, actor: randomUUID(), reason: '  Sản phẩm hết hàng < kiểm thử  ' };
    await request(cancelPath, { method: 'PATCH', status: 400, headers: write, body: { ...cancel, reason: '   ' } });
    const cancelledOrder = await (await request(cancelPath, { method: 'PATCH', headers: write, body: cancel })).json();
    assert.equal(cancelledOrder.cancellation_reason, cancel.reason.trim());
    assert.equal(cancelledOrder.cancelled_by, cancel.actor);
    assert.equal(cancelledOrder.payment_status, 'refunded');
    assert.match((await send(an, 'Đơn hàng nào đã hủy và đã được hoàn tiền?')).text,
      new RegExp(paid.order_id + '.*Đã hủy.*Đã hoàn tiền'));
    assert.match((await send(an, 'Có đơn nào hết hạn thanh toán?')).text, new RegExp(expired.order_id));
    assert.doesNotMatch((await send(an, 'Tôi còn đơn hàng nào chưa hoàn thành?')).text,
      new RegExp('MM-1001|' + paid.order_id + '|' + expired.order_id));
    await request(cancelPath, { method: 'PATCH', headers: write, body: cancel });
    const cancellation = (await feed(an, notifications.cursor)).messages;
    assert.equal(cancellation.length, 1);
    assert(cancellation[0].content.includes(cancel.reason.trim()));
    assert(cancellation[0].content.includes('thanh toán mô phỏng đã được ghi nhận hoàn tiền'));
    assert(!(await feed(linh)).messages.some(row => row.content.includes(cancel.reason.trim())));
    for (let attempt = 0; attempt < 90 &&
        !(notificationBatches.length > 1 && notificationBatches.at(-1).some(row => row.content === cancellation[0].content)); attempt++) {
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    assert(notificationBatches.length > 1);
    assert.equal(notificationBatches[0][0].event_id, notificationBatches[1][0].event_id);
    const dashboardMessage = notificationBatches.at(-1).find(row => row.content === cancellation[0].content);
    assert.equal(dashboardMessage.order_id, paid.order_id);
    assert.equal(dashboardMessage.customer_id, an.guest.replace('storefront:', ''));
    assert.equal(await stock('MM-S25U'), before - 1);
    await request('/api/shop/payments/' + expiredId, { account: an, method: 'POST', status: 409, body: {} });
    const productPath = '/api/admin/products/MM-S25U';
    const orderBeforeDeletion = (await (await request('/api/shop/orders', { account: linh })).json())
      .find(order => order.id === 'MM-1003');
    await request(productPath, { method: 'DELETE', status: 401 });
    await request(productPath, { method: 'DELETE', account: linh, status: 403 });
    await request(productPath, { method: 'DELETE', account: admin });
    await request(productPath, { method: 'DELETE', account: admin, status: 404 });
    await request(productPath, { method: 'PUT', account: admin, body: {}, status: 404 });
    assert.equal(await stock('MM-S25U'), undefined);
    const adminCatalog = await (await request('/api/admin/products', { account: admin })).json();
    assert(!adminCatalog.some(product => product.id === 'MM-S25U'));
    const exported = await (await request('/integration/products', { headers: { Authorization: 'Bearer ' + syncToken } })).json();
    assert(!exported.products.some(product => product.id === 'MM-S25U'));
    assert.equal(exported.products.length, 16);
    assert.equal(exported.products.filter(p => p.category === 'Tai nghe').length, 3);
    assert.equal(exported.products.filter(p => p.category === 'Sạc dự phòng').length, 2);
    assert.equal(exported.products.find(product => product.id === 'MM-IP16').specs['Tần số quét'], '60 Hz');
    assert.equal(exported.products.find(product => product.id === 'MM-P9A').specs.Pin, '5100 mAh (điển hình)');
    const newSku = {
      id: 'MM-NOKIA-TEST', name: 'Nokia Lumina', brand: 'Nokia', variant: 'Đen',
      description: 'Mẫu kiểm thử nhập giá', image: 'midrange.png', active: true,
      price: 5799000, old_price: 6000000, stock: 20,
    };
    for (const id of ['MM-CH520', 'MM-A1695']) {
      const original = adminCatalog.find(product => product.id === id);
      const product = { ...original, id: id + '-TEST', active: true };
      await request('/api/admin/products', { method: 'POST', account: admin, status: 201, body: product });
      await request('/api/admin/products/' + product.id, {
        method: 'PUT', account: admin, status: 400, body: { ...product, specs: { RAM: '8 GB' } },
      });
      const source = await (await request('/integration/products', { headers: { Authorization: 'Bearer ' + syncToken } })).json();
      const copy = source.products.find(row => row.id === product.id);
      assert.equal(copy.category, original.category);
      assert.deepEqual(copy.specs, original.specs);
      assert(copy.images[0].endsWith('/assets/' + original.image));
    }
    const invalidImage = await request('/api/admin/products', {
      method: 'POST', account: admin, status: 400, body: { ...newSku, image: 'AAA' },
    });
    assert.match((await invalidImage.json()).error, /tệp ảnh/);
    await request('/api/admin/products', { method: 'POST', account: admin, status: 201, body: newSku });
    const saved = (await (await request('/api/shop/products')).json()).find(product => product.id === newSku.id);
    assert.deepEqual([saved.price, saved.old_price, saved.stock], [5799000, 6000000, 20]);
    await request('/api/admin/products/' + newSku.id, {
      method: 'PUT', account: admin, body: { ...newSku, active: false },
    });
    const integrationCatalog = await (await request('/integration/products', {
      headers: { Authorization: 'Bearer ' + syncToken },
    })).json();
    assert.equal(integrationCatalog.products.find(product => product.id === newSku.id).catalog_active, false);
    assert.equal(await stock(newSku.id), undefined);
    const orderAfterDeletion = (await (await request('/api/shop/orders', { account: linh })).json())
      .find(order => order.id === 'MM-1003');
    assert.deepEqual(orderAfterDeletion, orderBeforeDeletion);
    await request('/api/shop/orders', { method: 'POST', account: linh, status: 409, body: {
      address: '57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội', phone: '0901001005', payment_method: 'cod', items: [{ id: 'MM-S25U', quantity: 1 }],
    } });

    const exportedCustomers = await (await request('/integration/customers', { headers: { Authorization: 'Bearer ' + syncToken } })).json();
    const sourceCustomer = exportedCustomers.customers.find(row => row.email === 'an@mach.test');
    assert.equal(sourceCustomer.id, an.guest.replace('storefront:', ''));
    assert.equal(sourceCustomer.phone, '+84902001001');
    const exportedOrders = await (await request('/integration/orders', { headers: { Authorization: 'Bearer ' + syncToken } })).json();
    assert.equal(exportedOrders.orders.find(order => order.id === paid.order_id).creation_source, 'chatbot');
    assert.equal(exportedOrders.orders.find(order => order.id === 'MM-1001').creation_source, null);
    assert.equal(exportedOrders.orders.find(order => order.id === paid.order_id).discount_amount, 50000);
    assert.equal(exportedOrders.orders.find(order => order.id === paid.order_id).customer.id, sourceCustomer.id);
    assert.equal(exported.products.find(product => product.id === 'MM-A56-256').specs['Tần số quét'], '120 Hz');
    const accountPath = '/api/shop/account';
    const addressPath = accountPath + '/addresses';
    await request(accountPath, { status: 401 });
    const profile = await (await request(accountPath, { method: 'PUT', account: linh, body: {
      name: 'Linh kiểm thử', phone: '0902001002', email: 'different@example.test',
    } })).json();
    assert.equal(profile.name, 'Linh kiểm thử');
    assert.equal(profile.email, 'linh@mach.test');
    const address = { name: 'Người nhận khác', phone: '0901001005', province_code: '1', ward_code: '70', address_detail: '57B Đinh Tiên Hoàng' };
    await request(addressPath, { method: 'POST', account: linh, status: 400, body: { ...address, phone: '123' } });
    const firstAddress = (await (await request(addressPath, { method: 'POST', account: linh, body: address })).json()).addresses[0];
    assert.equal(firstAddress.is_default, true);
    const secondAddress = (await (await request(addressPath, { method: 'POST', account: linh, body: { ...address, name: 'Người nhận mặc định', phone: '0902001002', ward_code: '226', address_detail: '58 Quốc Tử Giám' } })).json()).addresses[1];
    assert.equal(secondAddress.is_default, false);
    await request(addressPath, { method: 'PATCH', account: an, status: 404, body: { id: secondAddress.id } });
    const reordered = await (await request(addressPath, { method: 'PATCH', account: linh, body: { id: secondAddress.id } })).json();
    assert.equal(reordered.addresses[0].id, secondAddress.id);
    assert.equal(reordered.addresses.filter(row => row.is_default).length, 1);
    const synced = await (await request('/integration/customers', { headers: { Authorization: 'Bearer ' + syncToken } })).json();
    assert.deepEqual(synced.customers.find(row => row.email === profile.email).addresses, reordered.addresses);
    const orderWithRecipient = await (await request('/api/shop/orders', { method: 'POST', account: linh, status: 201, body: {
      ...address, recipient_name: address.name, payment_method: 'cod', items: [{ id: 'MM-CH520', quantity: 1 }],
    } })).json();
    const orderHistory = await (await request('/api/shop/orders', { account: linh })).json();
    assert.equal(orderHistory.find(order => order.id === orderWithRecipient.id).recipient_name, address.name);
    Object.assign(target, { guest_id: linh.guest, conversation_id: randomUUID() });
    const messageFor = (response, label) => {
      const action = response.actions.find(action => action.label === label);
      assert(action, label);
      return action.message;
    };
    const initialCount = await orderCount(linh);
    const product = await send(linh, 'Tôi muốn đặt Samsung Galaxy S25');
    assert.match(product.text, /bao nhiêu chiếc/);
    assert.deepEqual(product.actions, []);
    const defaultDelivery = await send(linh, '1');
    assert.match(defaultDelivery.text, /Địa chỉ mặc định: Người nhận mặc định.*58 Quốc Tử Giám/);
    assert.deepEqual(defaultDelivery.actions.map(action => action.label), [
      'Xác nhận địa chỉ', 'Đổi địa chỉ', 'Nhập địa chỉ mới',
    ]);
    assert.deepEqual((await history(linh)).at(-1).actions, defaultDelivery.actions);
    const picker = await send(linh, messageFor(defaultDelivery, 'Đổi địa chỉ'));
    assert.match(picker.text, /Địa chỉ đã lưu 2: Người nhận khác · 57B Đinh Tiên Hoàng/);
    const couponStep = await send(linh, messageFor(picker, 'Chọn địa chỉ 2'));
    assert.deepEqual(couponStep.actions.map(action => action.label), ['Xem mã giảm giá', 'Bỏ qua mã giảm giá', 'Hủy']);
    const review = await send(linh, messageFor(couponStep, 'Bỏ qua mã giảm giá'));
    assert.match(review.text, /Người nhận: Người nhận khác · \+84901001005/);
    assert.deepEqual(review.actions.map(action => action.label), ['Xác nhận', 'Hủy']);
    const payment = await send(linh, messageFor(review, 'Xác nhận'));
    assert.deepEqual(payment.actions.map(action => action.label), ['Thanh toán khi nhận hàng', 'Thanh toán trực tuyến']);
    assert.equal(await orderCount(linh), initialCount);
    const confirmed = await send(linh, messageFor(payment, 'Thanh toán khi nhận hàng'));
    const savedOrder = (await (await request('/api/shop/orders', { account: linh })).json())
      .find(order => confirmed.text.includes(order.id));
    assert.equal(savedOrder.recipient_name, firstAddress.name);
    assert.equal(savedOrder.address, firstAddress.address);

    const fresh = await login('linh@mach.test');
    await send(fresh, 'Tôi muốn đặt Samsung Galaxy S25');
    await send(fresh, 'dung');
    await send(fresh, 'xac nhan dia chi');
    await send(fresh, 'bo qua ma giam gia');
    await send(fresh, 'xac nhan don hang');
    const confirmedDefault = await send(fresh, 'thanh toan khi nhan hang');
    const defaultOrder = (await (await request('/api/shop/orders', { account: fresh })).json())
      .find(order => confirmedDefault.text.includes(order.id));
    assert.equal(defaultOrder.recipient_name, secondAddress.name);
    assert.equal(defaultOrder.phone, secondAddress.phone);
    assert.equal(defaultOrder.address, secondAddress.address);

    await send(fresh, 'Tôi muốn đặt Samsung Galaxy S25');
    await send(fresh, '1');
    await send(fresh, 'nhap dia chi moi');
    await send(fresh, '0901001005');
    assert.match((await send(fresh, 'Phường Hoàn Kiếm, Đà Nẵng')).text, /1\/3.*Chọn đúng tỉnh/);
    await send(fresh, 'Hà Nội, Phường Hoàn Kiếm');
    const manualReview = await send(fresh, 'Bỏ qua');
    assert.match(manualReview.text, /Giao đến: Phường Hoàn Kiếm, Thành phố Hà Nội/);
    assert.doesNotMatch(manualReview.text, /chưa khớp/);
    const beforeCancel = await orderCount(fresh);
    const invalidReview = await send(fresh, 'àmnlkwnf');
    assert.match(invalidReview.text, /Lệnh không đúng \(1\/3\)/);
    assert.deepEqual(invalidReview.actions, manualReview.actions);
    assert.match((await send(fresh, 'khong ro')).text, /2\/3/);
    const cancelled = await send(fresh, 'van khong ro');
    assert.match(cancelled.text, /3\/3.*Đã hủy đơn nháp/);
    assert.deepEqual(cancelled.actions, []);
    assert.equal(await orderCount(fresh), beforeCancel);
    assert.deepEqual(await send(fresh, 'xac nhan'), { handled: false });
    await send(fresh, 'Tôi muốn đặt Samsung Galaxy S25');
    assert.match((await send(fresh, 'abc')).text, /1\/3/);
    assert.match((await send(fresh, 'huy')).text, /Đã dừng/);
    assert.deepEqual((await send(fresh, 'toi muon dat don hang')).actions, []);
    assert.match((await send(fresh, '???')).text, /1\/3/);
    await send(fresh, 'huy');
    const deliveryEvents = new DatabaseSync(file, { readOnly: true });
    const details = deliveryEvents.prepare('SELECT detail FROM commerce_chat_sync WHERE guest_id=?').all(linh.guest)
      .map(event => event.detail).join('\n');
    deliveryEvents.close();
    assert.match(details, /Đã ẩn thông tin giao hàng/);
    assert.doesNotMatch(details, /Người nhận mặc định|Người nhận khác|58 Quốc Tử Giám|100 Đinh Tiên Hoàng/);
    const kept = await (await request(addressPath, { method: 'DELETE', account: linh, body: { id: secondAddress.id } })).json();
    assert.equal(kept.addresses[0].id, firstAddress.id);
    assert.equal(kept.addresses[0].is_default, true);
    await request(accountPath + '/password', { method: 'PUT', account: linh, status: 400, body: {
      current_password: 'incorrect', password: 'NewPassword!2026',
    } });
    const secondSession = await login('linh@mach.test');
    await request(accountPath + '/password', { method: 'PUT', account: linh, body: {
      current_password: 'MachDemo!2026', password: 'NewPassword!2026',
    } });
    await request(accountPath, { account: secondSession, status: 401 });
    const reauthenticated = await login('linh@mach.test', 'NewPassword!2026');
    await request(accountPath, { account: reauthenticated });
    await request('/api/shop/logout', { account: an, method: 'POST' });
    await send(an, 'Đơn hàng của tôi', 409);
  } finally {
    if (child.exitCode === null) {
      const exited = once(child, 'exit');
      child.kill();
      await exited;
    }
    await new Promise(resolve => chatbot.close(resolve));
    for (const suffix of ['', '-shm', '-wal']) rmSync(file + suffix, { force: true });
    rmdirSync(temp);
  }
});
