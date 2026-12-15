import { askCancellationReason } from '/order-cancel.js';
import { renderCustomers } from '/customer-admin.js';
const view = document.querySelector('#view');
const accounts = document.querySelector('#account-links');
const notice = document.querySelector('#notice');
const header = document.querySelector('.site-header');
const navToggle = document.querySelector('.nav-toggle');
const icons = {
  stock: '<path d="M21 8v8a2 2 0 0 1-1 1.73l-7 4a2 2 0 0 1-2 0l-7-4A2 2 0 0 1 3 16V8a2 2 0 0 1 1-1.73l7-4a2 2 0 0 1 2 0l7 4A2 2 0 0 1 21 8Z"/><path d="m3.3 7 8.7 5 8.7-5M12 22V12"/>',
  card: '<rect width="20" height="14" x="2" y="5" rx="2"/><path d="M2 10h20m-16 5h4"/>',
  order: '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4V3h6v1m-6 6h6m-6 4h6m-6 4h3"/>',
  search: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.7-4.7"/>',
};
const icon = key => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${icons[key]}</svg>`;
const money = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });
const date = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeZone: 'Asia/Ho_Chi_Minh' });
const orderStatus = { pending: 'Chờ xác nhận', confirmed: 'Đã xác nhận', shipping: 'Đang giao', delivered: 'Đã giao', cancelled: 'Đã hủy' };
const payments = { paid: 'Đã thanh toán', unpaid: 'Chưa thanh toán', refunded: 'Đã hoàn tiền', awaiting_payment: 'Chờ thanh toán', expired: 'Thanh toán hết hạn' };
const transitions = { pending: ['confirmed', 'cancelled'], confirmed: ['shipping', 'cancelled'], shipping: ['delivered'] };
const revenueOrderStatuses = new Set(['confirmed', 'shipping', 'delivered']);
import { fieldsByType, imagesByType } from './product-types.js';
const state = { user: null, products: [], cart: {}, brand: 'Tất cả', query: '', checkout: false, returnTo: null, routeVersion: 0 };
let widgetScope;
let noticeTimer;
try {
  const saved = JSON.parse(localStorage.getItem('mach-cart') || '{}');
  state.cart = Object.fromEntries(Object.entries(saved).filter(([id, quantity]) => /^MM-[A-Z0-9-]+$/.test(id) && Number.isInteger(quantity) && quantity > 0 && quantity <= 20));
} catch {}

const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const href = value => '#' + encodeURIComponent(value);
const image = p => '/assets/' + encodeURIComponent(p.image);
const statusLabel = value => orderStatus[value] || value;
const paymentLabel = value => payments[value] || value;
const currentRoute = () => location.hash.slice(1) || 'home';

async function api(path, method = 'GET', body) {
  const response = await fetch(path, {
    method,
    ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Không thể xử lý yêu cầu.');
  return data;
}

function notify(message, error = false) {
  clearTimeout(noticeTimer);
  notice.textContent = message;
  notice.classList.toggle('error', error);
  noticeTimer = setTimeout(() => { notice.textContent = ''; }, 4200);
}

function go(route) {
  if (currentRoute() === route) void render();
  else location.hash = route;
}

function renderHeader() {
  accounts.innerHTML = state.user
    ? (state.user.role === 'admin' ? '<a href="#admin">Quản trị</a>' : '<a href="#account">Tài khoản</a>') + '<button class="text-button" data-action="logout">Thoát</button>'
    : '<a href="#login">Đăng nhập</a>';
  document.querySelector('#orders-link').href = state.user?.role === 'admin' ? '#admin-orders' : '#orders';
  const count = Object.values(state.cart).reduce((sum, qty) => sum + qty, 0);
  document.querySelector('#cart-count').textContent = count;
  document.querySelector('.cart-link').setAttribute('aria-label', 'Giỏ hàng, ' + count + ' sản phẩm');
  const route = currentRoute();
  for (const link of header.querySelectorAll('.nav a, .cart-link, #account-links a')) {
    const target = link.hash.slice(1);
    const current = route === target || (target === 'catalog' && route.startsWith('product-'));
    if (current) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}

function setNav(open) {
  header.classList.toggle('menu-open', open);
  navToggle.setAttribute('aria-expanded', String(open));
}

function stockLabel(product) {
  return product.stock ? 'Còn ' + product.stock + ' chiếc' : 'Hết hàng';
}

function saveCart() {
  localStorage.setItem('mach-cart', JSON.stringify(state.cart));
  renderHeader();
}

function renderCatalog() {
  const output = document.querySelector('#catalog-grid');
  const filters = document.querySelector('#brand-filters');
  if (!output || !filters) return;
  const brands = ['Tất cả', ...new Set(state.products.filter(p => !catalogType || p.category === catalogType).map(item => item.brand))];
  filters.innerHTML = brands.map(brand => `<button class="filter ${state.brand === brand ? 'selected' : ''}" aria-pressed="${state.brand === brand}" data-brand="${esc(brand)}">${esc(brand)}</button>`).join('');
  const query = state.query.trim().toLocaleLowerCase('vi');
  const visible = state.products.filter(p =>
    (!catalogType || p.category === catalogType) && (state.brand === 'Tất cả' || p.brand === state.brand) &&
    (!query || (p.name + ' ' + p.brand + ' ' + p.variant).toLocaleLowerCase('vi').includes(query))
  );
  document.querySelector('#catalog-count').textContent = visible.length + ' phiên bản';
  output.innerHTML = visible.length ? visible.map(p => `
    <article class="product" id="product-${esc(p.id)}">
      <a class="product-image" href="${href('product-' + p.id)}">
        <img src="${image(p)}" alt="Ảnh minh họa ${esc(p.name)}" width="627" height="627" loading="lazy">
      </a>
      <div class="product-body">
        <div class="product-id">
          <span class="sku">${esc(p.id)}</span>
          <span class="stock ${p.stock ? 'in-stock' : ''}">${stockLabel(p)}</span>
        </div>
        <h3><a href="${href('product-' + p.id)}">${esc(p.name)}</a></h3>
        <p class="variant">${esc(p.variant)}</p>
        ${p.badge && p.badge !== 'Bán chạy' ? `<p class="product-note">${esc(p.badge)}</p>` : ''}
        <div class="product-buy">
          <div class="product-price"><span class="price">${money.format(p.price)}</span>${p.old_price > p.price ? `<del>${money.format(p.old_price)}</del>` : ''}</div>
          <button class="button button-outline button-small" data-add="${esc(p.id)}" ${p.stock ? '' : 'disabled'} aria-label="${p.stock ? 'Thêm vào giỏ' : 'Hết hàng'}: ${esc(p.name)} ${esc(p.variant)}">${p.stock ? 'Thêm vào giỏ' : 'Hết hàng'}</button>
        </div>
      </div>
    </article>`).join('') : '<p class="empty">Không tìm thấy sản phẩm phù hợp</p>';
}

function home() {
  const featured = state.products.find(p => p.id === 'MM-S25U' && p.stock) || state.products.find(p => p.stock);
  view.innerHTML = `
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-copy">
        <h1 id="hero-title">Điện thoại và phụ kiện</h1>
        <div>
          <p>Chọn điện thoại, tai nghe hoặc sạc dự phòng và xem thông số của từng phiên bản.</p>
          <a class="button" href="#catalog">Xem danh mục</a>
        </div>
      </div>
      ${featured ? `<a class="hero-feature" href="${href('product-' + featured.id)}">
        <div class="hero-image"><img src="${image(featured)}" alt="Ảnh minh họa ${esc(featured.name)}" width="627" height="627" fetchpriority="high"></div>
        <div class="hero-caption">
          <div><span class="sku">${esc(featured.id)}</span><strong>${esc(featured.name)}</strong><small>${esc(featured.variant)}</small></div>
          <div><span class="price">${money.format(featured.price)}</span><small class="stock in-stock">${stockLabel(featured)}</small></div>
        </div>
      </a>` : '<div class="hero-feature"><img src="/assets/hero.png" width="1536" height="1024" alt="Ảnh minh họa hai điện thoại" fetchpriority="high"></div>'}
    </section>
    <div class="benefits">
      <div class="benefit">${icon('stock')}<span><strong>Tồn kho theo phiên bản</strong><small>Kiểm tra số lượng trước khi đặt</small></span></div>
      <div class="benefit">${icon('card')}<span><strong>Thanh toán</strong><small>COD hoặc thanh toán trực tuyến</small></span></div>
      <div class="benefit">${icon('order')}<span><strong>Theo dõi đơn</strong><small>Từ xác nhận đến giao hàng</small></span></div>
    </div>
    <section id="catalog" aria-labelledby="catalog-title">
      <div class="catalog-head">
        <div><h2 id="catalog-title">Sản phẩm</h2><p class="muted" id="catalog-count" aria-live="polite"></p></div>
        <label class="field">Loại sản phẩm<select id="catalog-type"><option value="">Tất cả</option>${Object.keys(fieldsByType).map(key => '<option' + (catalogType === key ? ' selected' : '') + '>' + esc(key) + '</option>').join('')}</select></label>
        <label class="search">${icon('search')}<input id="search" type="search" aria-label="Tìm sản phẩm" placeholder="Tên sản phẩm, hãng hoặc phiên bản" value="${esc(state.query)}"></label>
      </div>
      <div class="catalog-layout">
        <div class="filters" id="brand-filters" aria-label="Lọc theo hãng"></div>
        <div class="grid" id="catalog-grid"></div>
      </div>
    </section>`;
  renderCatalog();
  if (currentRoute() === 'catalog') document.querySelector('#catalog').scrollIntoView();
}

function detail(id) {
  const p = state.products.find(item => item.id === id);
  if (!p) return empty('Không tìm thấy sản phẩm này');
  view.innerHTML = `<section class="page product-detail">
    <a class="text-button back-link" href="#catalog">Tất cả sản phẩm</a>
    <div class="product-overview">
      <figure class="product-figure">
        <img src="${image(p)}" alt="Ảnh minh họa ${esc(p.name)}" width="627" height="627">
        <figcaption>Ảnh sản phẩm dùng để minh họa</figcaption>
      </figure>
      <div class="purchase-panel">
        <div class="product-id"><span class="sku">${esc(p.id)}</span><span class="stock ${p.stock ? 'in-stock' : ''}">${stockLabel(p)}</span></div>
        <h1>${esc(p.name)}</h1><p class="variant">${esc(p.variant)}</p>
        <div class="product-price"><span class="price">${money.format(p.price)}</span>${p.old_price > p.price ? `<del>${money.format(p.old_price)}</del>` : ''}</div>
        <p class="description">${esc(p.description)}</p>
        <button class="button" data-add="${esc(p.id)}" ${p.stock ? '' : 'disabled'}>${p.stock ? 'Thêm vào giỏ' : 'Hết hàng'}</button>
      </div>
    </div>
    ${renderSpecs(p)}
  </section>`;
}

function empty(message, link = '#catalog', label = 'Xem sản phẩm') {
  view.innerHTML = `<section class="page"><div class="panel empty"><h2>${esc(message)}</h2><a class="button" href="${link}">${label}</a></div></section>`;
}

function login(register = false) {
  const title = register ? 'Tạo tài khoản' : 'Đăng nhập';
  view.innerHTML = `<section class="page auth-page"><div class="panel narrow">
    <h1>${title}</h1><p class="muted">${register ? 'Lưu thông tin để đặt và theo dõi đơn hàng.' : 'Xem giỏ hàng và đơn đã đặt trên tài khoản của bạn.'}</p>
    <form class="fields" data-form="${register ? 'register' : 'login'}">
      ${register ? '<label class="field">Họ tên<input required name="name" autocomplete="name"></label><label class="field">Số điện thoại<input required name="phone" type="tel" autocomplete="tel"></label>' : ''}
      <label class="field">Email<input type="email" name="email" autocomplete="email" required></label>
      <label class="field">Mật khẩu<input type="password" name="password" autocomplete="${register ? 'new-password' : 'current-password'}" minlength="8" required></label>
      <button class="button" type="submit">${title}</button>
    </form>
    <p class="order-meta muted">${register ? 'Đã có tài khoản?' : 'Chưa có tài khoản?'} <a class="text-button" href="${register ? '#login' : '#register'}">${register ? 'Đăng nhập' : 'Đăng ký'}</a></p>
  </div></section>`;
}


function amounts(order) {
  const line = (label, amount, total = false) => `<div class="row line amount-line${total ? ' amount-total' : ''}"><span>${label}</span><strong>${money.format(amount)}</strong></div>`;
  return (order.subtotal == null ? '' : [
    line('Tạm tính tiền hàng', order.subtotal),
    line('Giảm giá' + (order.coupon_code ? ' (' + esc(order.coupon_code) + ')' : ''), -Math.abs(order.discount_amount) || 0),
    line('Phí vận chuyển', order.shipping_fee),
  ].join('')) + line('Tổng thanh toán', order.total, true);
}

const options = entries => entries.map(item => `<option value="${esc(item.code)}">${esc(item.name)}</option>`).join('');
const checkoutQuotes = new WeakMap();

function setWards(form) {
  const province = state.divisions?.find(item => item.code === form.elements.province_code.value);
  const ward = form.elements.ward_code;
  ward.innerHTML = '<option value="">Chọn xã/phường</option>' + options(province?.wards || []);
  ward.disabled = !province;
}

function resetQuote(form) {
  checkoutQuotes.delete(form);
  form.querySelector('[data-quote]').replaceChildren();
  form.querySelector('[type="submit"]').textContent = 'Tính tiền';
}

function showQuote(form, quote) {
  checkoutQuotes.set(form, quote);
  const verified = quote.address_status === 'verified';
  form.querySelector('[data-quote]').innerHTML = `<p class="quote-address">${esc(quote.address)}</p>
    <p class="muted">${verified ? 'Địa chỉ đã đối chiếu.' : 'Chưa xác minh được địa chỉ chi tiết.'}</p>
    ${!verified && quote.suggestion ? `<p>Gợi ý: ${esc(quote.suggestion)}</p>` : ''}
    ${verified ? '' : '<label class="field-check"><input type="checkbox" name="confirm_address" required> Tôi xác nhận địa chỉ đã nhập</label>'}
    ${amounts(quote)}`;
  form.querySelector('[type="submit"]').textContent = 'Xác nhận đặt hàng';
}

function renderSpecs(p) {
  const entries = Object.entries(p.specs || {});
  if (!entries.length) return '';
  return `<section class="spec-section" aria-labelledby="spec-title">
    <h2 id="spec-title">Cấu hình và thông số</h2>
    <dl class="product-specs">${entries.map(([label, value]) => `<div><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl>
  </section>`;
}

function couponEditor(coupon) {
  const c = coupon || { code: '', kind: 'fixed', value: '', min_subtotal: 0, active: 1, used: 0 };
  const vietnamTime = time => time ? new Date(Date.parse(time) + 7 * 3600 * 1000).toISOString().slice(0, 16) : '';
  return `<form class="fields" data-form="coupon" data-existing="${Boolean(coupon)}">
    <div class="two"><label class="field">Mã<input name="code" value="${esc(c.code)}" pattern="[A-Za-z0-9][A-Za-z0-9\\-]{2,23}" ${coupon ? 'readonly' : 'required'}></label>
    <label class="field">Kiểu giảm<select name="kind"><option value="fixed">Số tiền (₫)</option><option value="percent" ${c.kind === 'percent' ? 'selected' : ''}>Phần trăm</option></select></label></div>
    <div class="two"><label class="field">Mức giảm<input name="value" type="number" min="1" max="1000000000" value="${c.value}" required></label>
    <label class="field">Tiền hàng tối thiểu<input name="min_subtotal" type="number" min="0" max="1000000000" value="${c.min_subtotal}" required></label></div>
    <div class="two"><label class="field">Bắt đầu (giờ Việt Nam)<input name="starts_at" type="datetime-local" value="${vietnamTime(c.starts_at)}"></label>
    <label class="field">Kết thúc (giờ Việt Nam)<input name="ends_at" type="datetime-local" value="${vietnamTime(c.ends_at)}"></label></div>
    <div class="two"><label class="field">Giới hạn lượt dùng<input name="max_uses" type="number" min="1" max="1000000" value="${c.max_uses ?? ''}" placeholder="Không giới hạn"></label>
    <label class="field-check"><input type="checkbox" name="active" ${c.active ? 'checked' : ''}> Đang bật</label></div>
    <label class="field-check"><input type="checkbox" name="is_public" ${c.is_public ? 'checked' : ''}> Công bố mã trong chatbot</label>
    <button class="button button-small" type="submit">${coupon ? 'Lưu mã' : 'Tạo mã'}</button>
  </form>`;
}

function couponsPage(coupons) {
  view.innerHTML = `<section class="page"><h1>Mã giảm giá</h1>
    <nav class="filters admin-tabs" aria-label="Quản trị"><a class="filter" href="#admin">Sản phẩm</a>
      <a class="filter" href="#admin-orders">Đơn hàng</a>
      <a class="filter selected" href="#admin-coupons">Mã giảm giá</a><a class="filter" href="#admin-customers">Khách hàng</a></nav>
    <div class="shop-split"><div class="panel"><h2>Tạo mã</h2>${couponEditor()}</div>
    <div class="panel"><h2>Mã đã tạo</h2>${coupons.length ? coupons.map(c => `<details class="coupon-row">
      <summary>${esc(c.code)} · ${c.active ? 'Đang bật' : 'Đã tắt'} · ${c.used} lượt dùng</summary>
      ${couponEditor(c)}</details>`).join('') : '<p class="muted">Chưa có mã giảm giá.</p>'}</div></div></section>`;
}

let catalogType = '';

let accountData;
let savedAddresses = [];

function addressFields() {
  return `<div class="two">
    <label class="field">Tỉnh/thành<select name="province_code" required>
      <option value="">Chọn tỉnh/thành</option>${options(state.divisions || [])}</select></label>
    <label class="field">Xã/phường<select name="ward_code" required disabled><option value="">Chọn xã/phường</option></select></label>
  </div>
  <label class="field">Số nhà, đường, thôn<input name="address_detail" minlength="5" maxlength="200" autocomplete="street-address" required></label>`;
}

function fillShipping(form, data) {
  form.elements.phone.value = data.phone || '';
  form.elements.province_code.value = data.province_code || '';
  setWards(form);
  form.elements.ward_code.value = data.ward_code || '';
  form.elements.address_detail.value = data.address_detail || '';
}

function accountPage(account) {
  accountData = account;
  view.innerHTML = `<section class="page account-page">
    <div class="row"><h1>Tài khoản của tôi</h1><a class="button button-outline" href="#orders">Đơn hàng của tôi</a></div>
    <div class="account-grid">
      <section class="panel"><h2>Thông tin cá nhân</h2>
        <p class="muted">${esc(account.email)}</p>
        <form class="fields" data-form="account-profile">
          <label class="field">Họ và tên<input name="name" value="${esc(account.name)}" autocomplete="name" maxlength="100" required></label>
          <label class="field">Số điện thoại<input name="phone" type="tel" value="${esc(account.phone)}" autocomplete="tel" maxlength="35" required></label>
          <button class="button" type="submit">Lưu thông tin</button>
        </form>
      </section>
      <section class="panel"><h2>Đổi mật khẩu</h2>
        <form class="fields" data-form="account-password">
          <label class="field">Mật khẩu hiện tại<input name="current_password" type="password" autocomplete="current-password" maxlength="128" required></label>
          <label class="field">Mật khẩu mới<input name="password" type="password" autocomplete="new-password" minlength="8" maxlength="128" required></label>
          <label class="field">Nhập lại mật khẩu mới<input name="confirm_password" type="password" autocomplete="new-password" minlength="8" maxlength="128" required></label>
          <button class="button" type="submit">Đổi mật khẩu</button>
        </form>
      </section>
    </div>
    <section class="panel address-book">
      <div class="row"><h2>Địa chỉ</h2><button type="button" class="button button-outline" data-action="new-address">Thêm địa chỉ</button></div>
      ${account.addresses.length ? account.addresses.map(address => `<article class="address-entry">
        <p><strong>${esc(address.name)}</strong>${address.is_default ? ' <span class="badge">Mặc định</span>' : ''}</p>
        <p>${esc(address.phone)} · ${esc(address.address)}</p>
        <div class="row address-actions">
          <button type="button" class="text-button" data-action="edit-address" data-address="${address.id}">Sửa</button>
          ${address.is_default ? '' : `<button type="button" class="text-button" data-action="default-address" data-address="${address.id}">Đặt làm mặc định</button>`}
          <button type="button" class="text-button" data-action="delete-address" data-address="${address.id}">Xóa</button>
        </div>
      </article>`).join('') : '<p class="muted">Địa chỉ đầu tiên bạn lưu sẽ được dùng mặc định khi đặt hàng.</p>'}
    </section>
    <dialog id="address-editor" aria-labelledby="address-editor-title"></dialog>
  </section>`;
}

function editAddress(address) {
  const modal = view.querySelector('#address-editor');
  modal.innerHTML = `<form class="fields" data-form="account-address" data-id="${address?.id || ''}">
    <h2 id="address-editor-title">${address ? 'Sửa địa chỉ' : 'Thêm địa chỉ'}</h2>
    <label class="field">Tên người nhận<input name="name" value="${esc(address?.name || accountData.name)}" maxlength="100" required></label>
    <label class="field">Số điện thoại<input name="phone" value="${esc(address?.phone || accountData.phone)}" type="tel" maxlength="35" required></label>
    ${addressFields()}
    ${address?.is_default || !accountData.addresses.length ? '<p class="muted">Địa chỉ mặc định</p>' :
      '<label class="field-check"><input type="checkbox" name="is_default"> Đặt làm địa chỉ mặc định</label>'}
    <div class="row"><button class="button button-outline" type="button" data-action="close-address">Hủy</button>
      <button class="button" type="submit">Lưu địa chỉ</button></div>
  </form>`;
  if (address) fillShipping(modal.querySelector('form'), address);
  modal.showModal();
}

function applySavedAddress(form, address) {
  form.elements.recipient_name.value = address?.name || state.user.name;
  fillShipping(form, address || { phone: state.user.phone });
}

function cart() {
  const previous = view.querySelector('[data-form="checkout"]');
  const draft = previous && Object.fromEntries(new FormData(previous));
  const previouslySelected = previous?.querySelector('[data-saved-address]')?.value;
  const items = state.products.filter(p => state.cart[p.id]);
  if (!items.length) return empty('Giỏ hàng đang trống');
  const total = items.reduce((sum, p) => sum + p.price * state.cart[p.id], 0);
  view.innerHTML = `<section class="page"><h1>Giỏ hàng</h1><div class="shop-split checkout-split">
    <div class="panel cart-items"><h2>Sản phẩm trong giỏ</h2>
      ${items.map(p => `<div class="line cart-item">
        <div class="cart-product"><img src="${image(p)}" alt="" width="64" height="64"><div><strong><a href="${href('product-' + p.id)}">${esc(p.name)}</a></strong><br><small class="muted">${esc(p.variant)} · ${money.format(p.price)} / chiếc</small></div></div>
        <label class="qty"><span class="muted">SL</span><input type="number" min="1" max="${Math.min(p.stock, 20) || 1}" value="${state.cart[p.id]}" data-qty="${esc(p.id)}" aria-label="Số lượng ${esc(p.name)}"></label>
        <button class="text-button" data-remove="${esc(p.id)}">Xóa</button>
      </div>`).join('')}
      <div class="row line amount-total"><strong>Tạm tính tiền hàng</strong><span class="price">${money.format(total)}</span></div>
    </div>
    <div class="panel checkout-panel"><h2>Giao hàng và thanh toán</h2>
      ${state.user?.role === 'customer' ? `<form class="fields" data-form="checkout">
        ${savedAddresses.length ? `<label class="field">Địa chỉ đã lưu<select data-saved-address>
          <option value="">Nhập địa chỉ khác</option>${savedAddresses.map(address => `<option value="${address.id}">${esc(address.name)} · ${esc(address.address)}${address.is_default ? ' · Mặc định' : ''}</option>`).join('')}
        </select></label>` : ''}
        <label class="field">Người nhận<input name="recipient_name" autocomplete="name" maxlength="100" required></label>
        <label class="field">Số điện thoại<input name="phone" type="tel" autocomplete="tel" maxlength="35" required></label>
        ${addressFields()}
        <label class="field">Mã giảm giá<input name="coupon_code" maxlength="24" autocomplete="off"></label>
        <label class="field">Phương thức<select name="payment_method"><option value="cod">Thanh toán khi nhận hàng</option><option value="demo">Thanh toán trực tuyến</option></select></label>
        <div data-quote aria-live="polite"></div><button class="button" type="submit">Tính tiền</button></form>`
        : state.user?.role === 'admin' ? '<p class="muted">Hãy dùng tài khoản khách để đặt hàng.</p>'
        : '<p class="muted">Đăng nhập hoặc đăng ký để đặt hàng.</p><button class="button" data-action="checkout-login">Đăng nhập để đặt hàng</button>'}
    </div>
  </div></section>`;
  const form = view.querySelector('[data-form="checkout"]');
  if (!form) return;
  const select = form.querySelector('[data-saved-address]');
  const defaultAddress = savedAddresses.find(address => address.is_default);
  if (select) select.value = previouslySelected ?? String(defaultAddress?.id || '');
  if (draft) {
    fillShipping(form, draft);
    for (const key of ['recipient_name', 'coupon_code', 'payment_method']) form.elements[key].value = draft[key];
  } else {
    applySavedAddress(form, defaultAddress);
  }
}

function orders(list) {
  const stages = ['pending', 'confirmed', 'shipping', 'delivered'];
  view.innerHTML = `<section class="page"><h1>Đơn hàng của tôi</h1>
    <div class="order-list">${list.length ? list.map(order => `
      <article class="panel">
        <div class="row"><strong class="sku">${esc(order.id)}</strong><time class="muted" datetime="${esc(order.created_at)}">${date.format(new Date(order.created_at))}</time></div>
        <div class="order-meta"><span class="badge ${esc(order.status)}">${esc(statusLabel(order.status))}</span>
          <span class="badge ${esc(order.payment_status)}">${esc(paymentLabel(order.payment_status))}</span></div>
        ${order.cancellation_reason ? `<p class="order-meta">Lý do hủy: ${esc(order.cancellation_reason)}</p>` : ''}
        ${order.status === 'cancelled' ? '' : `<ol class="progress">${stages.map((stage, index) => `<li class="${index <= stages.indexOf(order.status) ? 'current' : ''}">${statusLabel(stage)}</li>`).join('')}</ol>`}
        ${order.items.map(item => `<div class="row line"><span>${esc(item.name)} × ${item.quantity}</span><span>${money.format(item.price * item.quantity)}</span></div>`).join('')}
        <p class="muted">${order.recipient_name ? esc(order.recipient_name) + " · " : ""}${esc(order.address)}${order.address_status && order.address_status !== "verified" ? " · Chưa xác minh" : ""}</p>${amounts(order)}
        ${order.status === 'pending' && order.payment_status === 'awaiting_payment' && order.payment_id
          ? `<a class="button button-small" href="${href('pay-' + order.payment_id)}">Tiếp tục thanh toán demo</a>` : ''}
      </article>`).join('') : '<div class="panel empty">Bạn chưa có đơn nào. <a class="text-button" href="#catalog">Chọn sản phẩm</a></div>'}</div>
  </section>`;
}

function showPayment(payment, id) {
  const pending = payment.status === 'pending' && payment.payment_status === 'awaiting_payment';
  view.innerHTML = `<section class="page payment-page"><div class="panel narrow">
    <h1>Thanh toán trực tuyến</h1>
    <p class="muted">Giao dịch này không trừ tiền.</p>
    <p class="sku">${esc(payment.order_id)}</p>${amounts(payment)}
    <div class="order-meta"><span class="badge ${esc(payment.payment_status)}">${esc(paymentLabel(payment.payment_status))}</span>
    <span class="badge">${esc(statusLabel(payment.status))}</span></div>
    ${pending ? `<img class="payment-qr" alt="QR thanh toán mô phỏng" src="/api/shop/payments/${esc(id)}/qr">` : ''}
    ${pending ? `<form class="fields" data-form="demo-payment" data-payment-id="${id}">
      <button class="button" type="submit">Xác nhận thanh toán</button>
    </form>` : ''}
    <p class="order-meta">${payment.invoice_url ? `<a class="text-button" href="${esc(payment.invoice_url)}" download>Tải hóa đơn PDF</a>` : ''}
    <a class="text-button" href="#orders">Về đơn hàng của tôi</a></p>
  </div></section>`;
}

function admin(products, orders, tab, aliases) {
  const revenue = orders
    .filter(order => order.payment_status === 'paid' && revenueOrderStatuses.has(order.status))
    .reduce((total, order) => total + order.total, 0);
  view.innerHTML = `<section class="page"><h1>Quản trị cửa hàng</h1>
    <div class="summary">
      <div class="panel stat"><span class="muted">Sản phẩm đang bán</span><b>${products.filter(p => p.active).length}</b></div>
      <div class="panel stat"><span class="muted">Đơn hàng</span><b>${orders.length}</b></div>
      <div class="panel stat"><span class="muted">Tổng doanh thu</span><b>${money.format(revenue)}</b></div>
    </div>
    <nav class="filters admin-tabs" aria-label="Quản trị">
      <a href="#admin" class="filter ${tab === 'products' ? 'selected' : ''}">Sản phẩm</a>
      <a href="#admin-orders" class="filter ${tab === 'orders' ? 'selected' : ''}">Đơn hàng</a>
      <a href="#admin-coupons" class="filter">Mã giảm giá</a>
      <a href="#admin-customers" class="filter">Khách hàng</a>
    </nav>
    ${tab === 'products' ? `<div class="panel">
      <div class="row"><h2>Quản lý sản phẩm</h2><button class="button button-small" data-product="">Thêm sản phẩm</button></div>
      <details>
        <summary>Cách gọi loại sản phẩm trong chatbot</summary>
        <form class="fields" data-form="chat-category-aliases">
          <p class="muted">Mỗi dòng một cách gọi bổ sung. Tên loại chuẩn luôn được nhận diện.</p>
          ${Object.keys(fieldsByType).map(category => `<label class="field">${esc(category)}
            <textarea name="${esc(category)}" rows="2">${esc((aliases[category] || []).join('\n'))}</textarea>
          </label>`).join('')}
          <button type="submit" class="button button-small">Lưu cách gọi</button>
        </form>
      </details>
      <div class="table-wrap"><table class="admin-table" role="table"><thead><tr role="row"><th scope="col">Sản phẩm</th><th scope="col">Mã</th><th scope="col" class="amount">Giá</th><th scope="col" class="amount">Tồn kho</th><th scope="col">Hiển thị</th><th scope="col">Thao tác</th></tr></thead>
        <tbody>${products.map(p => `<tr role="row"><td role="cell" class="table-title"><strong>${esc(p.name)}</strong><br><small class="muted">${esc(p.variant)}</small></td>
          <td role="cell" data-label="Mã" class="sku">${esc(p.id)}</td><td role="cell" data-label="Giá" class="amount">${money.format(p.price)}</td><td role="cell" data-label="Tồn kho" class="amount">${p.stock}</td><td role="cell" data-label="Hiển thị">${p.active ? 'Đang bán' : 'Đã ẩn'}</td>
          <td role="cell" data-label="Thao tác"><div class="product-actions"><button class="text-button" data-product="${esc(p.id)}">Chỉnh sửa</button>
          <button class="text-button text-danger" data-delete-product="${esc(p.id)}" aria-label="Xóa ${esc(p.name)}">Xóa</button>
          </div></td></tr>`).join('')}</tbody></table></div>
      </div><dialog id="product-editor" aria-labelledby="product-editor-title"></dialog><dialog id="product-delete" aria-labelledby="product-delete-title"></dialog>`
      : `<div class="panel admin-orders"><h2>Quản lý đơn hàng</h2>
      <div class="table-wrap"><table class="admin-table" role="table"><thead><tr role="row"><th scope="col">Đơn</th><th scope="col">Khách hàng</th><th scope="col" class="amount">Tổng tiền</th><th scope="col">Thanh toán</th><th scope="col">Trạng thái</th><th scope="col">Thao tác</th></tr></thead>
        <tbody>${orders.map(order => `<tr role="row"><td role="cell" class="table-title"><strong class="sku">${esc(order.id)}</strong><br><small class="muted">${date.format(new Date(order.created_at))}</small></td>
          <td role="cell" data-label="Khách hàng">${esc(order.creation_source === 'facebook' ? order.recipient_name : order.customer_name)}<br><small class="muted">${order.creation_source === 'facebook' ? 'Facebook Fanpage' : esc(order.customer_email)}</small></td>
          <td role="cell" data-label="Tổng tiền" class="amount">${money.format(order.total)}</td><td role="cell" data-label="Thanh toán">${esc(paymentLabel(order.payment_status))}</td>
          <td role="cell" data-label="Trạng thái">${transitions[order.status]?.length ? `<select data-order="${esc(order.id)}" aria-label="Trạng thái ${esc(order.id)}">
            <option value="${esc(order.status)}">${esc(statusLabel(order.status))}</option>
            ${transitions[order.status].filter(next => order.payment_status !== 'awaiting_payment' || next === 'cancelled').map(next => `<option value="${next}">${statusLabel(next)}</option>`).join('')}</select>`
            : `<span class="badge">${esc(statusLabel(order.status))}</span>`}</td>
          <td role="cell" data-label="Thao tác"><button class="text-button" data-order-detail="${esc(order.id)}">Chi tiết</button></td></tr>`).join('')}</tbody></table></div>
      </div><dialog id="order-detail" aria-labelledby="order-detail-title"></dialog>`}
  </section>`;

  for (const button of view.querySelectorAll('[data-product]')) {
    button.addEventListener('click', () => editProduct(products.find(p => p.id === button.dataset.product)));
  }
  for (const button of view.querySelectorAll('[data-delete-product]')) {
    button.addEventListener('click', () => confirmProductDelete(products.find(p => p.id === button.dataset.deleteProduct)));
  }
  for (const button of view.querySelectorAll('[data-order-detail]')) {
    button.addEventListener('click', () => showAdminOrder(orders.find(order => order.id === button.dataset.orderDetail)));
  }
}

function showAdminOrder(order) {
  const modal = document.querySelector('#order-detail');
  modal.innerHTML = `<h2 id="order-detail-title">Đơn ${esc(order.id)}</h2>
    <div class="order-meta"><span class="badge">${esc(statusLabel(order.status))}</span><span class="badge">${esc(paymentLabel(order.payment_status))}</span></div>
    <p><strong>${esc(order.recipient_name || order.customer_name)}</strong><br>${order.creation_source === 'facebook' ? 'Facebook Fanpage' : esc(order.customer_email)}<br>${esc(order.phone)}<br>${esc(order.address)}</p>
    ${order.items.map(item => `<div class="row line"><span>${esc(item.name)} × ${item.quantity}</span><span>${money.format(item.price * item.quantity)}</span></div>`).join('')}
    ${amounts(order)}
    <button class="button button-outline" data-action="close-order">Đóng</button>`;
  modal.showModal();
}

function editProduct(product, category = product?.category) {
  const modal = document.querySelector('#product-editor');
  if (!category) {
    modal.innerHTML = '<h2 id="product-editor-title">Thêm sản phẩm</h2><label class="field">Loại sản phẩm<select data-pick-type><option value="">Chọn loại sản phẩm</option>' +
      Object.keys(fieldsByType).map(key => '<option>' + esc(key) + '</option>').join('') +
      '</select></label><button type="button" class="button button-outline" data-action="close-editor">Hủy</button>';
    modal.querySelector('[data-pick-type]').onchange = event => {
      if (event.target.value) editProduct(null, event.target.value);
    };
    modal.showModal();
    return;
  }
  const specFields = fieldsByType[category];
  const productImages = imagesByType[category];
  const p = product || { id: '', name: '', brand: '', variant: '', price: '', old_price: 0, stock: 0, image: 'iphone.png', badge: '', description: '', active: 1 };
  modal.innerHTML = `<form class="fields" data-form="product" data-existing="${Boolean(product)}">
    <h2 id="product-editor-title">${product ? 'Chỉnh sửa sản phẩm' : 'Thêm sản phẩm'}</h2>
    <input type="hidden" name="category" value="${esc(category)}"><p>Loại sản phẩm · ${esc(category)}</p><div class="two"><label class="field">Mã sản phẩm<input name="id" value="${esc(p.id)}" pattern="[A-Z0-9]+(?:-[A-Z0-9]+)*" minlength="3" maxlength="40" ${product ? 'readonly' : 'required'} placeholder="MM-MODEL"></label>
    <label class="field">Tên<input name="name" value="${esc(p.name)}" required></label>
    <label class="field">Hãng<input name="brand" value="${esc(p.brand)}" required></label>
    <label class="field">Phiên bản<input name="variant" value="${esc(p.variant)}" required></label>
    <label class="field">Giá bán (₫)<input type="number" name="price" min="1" value="${p.price}" required></label>
    <label class="field">Giá gốc (₫)<input type="number" name="old_price" min="0" value="${p.old_price}" required></label>
    <label class="field">Tồn kho<input type="number" name="stock" min="0" value="${p.stock}" required></label>
    <label class="field">Nhãn<input name="badge" value="${esc(p.badge)}"></label></div>
    <label class="field">Ảnh minh họa<select name="image">${Object.entries(productImages).map(([file, label]) => `<option value="${file}" ${file === p.image ? 'selected' : ''}>${label}</option>`).join('')}</select></label>
    <label class="field">Mô tả<textarea name="description" required>${esc(p.description)}</textarea></label>
    <fieldset class="product-spec-fields"><legend>Thông tin sản phẩm</legend><div class="two">
      ${specFields.map(label => `<label class="field">${esc(label)}<input name="spec:${esc(label)}" maxlength="350" value="${esc(p.specs?.[label] || '')}"></label>`).join('')}
    </div></fieldset>
    <label class="field-check"><input type="checkbox" name="active" ${p.active ? 'checked' : ''}> Hiện trên cửa hàng</label>
    <div class="row"><button class="button button-outline" type="button" data-action="close-editor">Hủy</button><button class="button" type="submit">Lưu sản phẩm</button></div>
  </form>`;
  modal.showModal();
}

function confirmProductDelete(product) {
  const modal = document.querySelector('#product-delete');
  modal.innerHTML = `<form class="fields" data-form="delete-product">
    <h2 id="product-delete-title">Xóa sản phẩm?</h2>
    <input type="hidden" name="id" value="${esc(product.id)}">
    <p><strong>${esc(product.name)}</strong> sẽ bị gỡ khỏi danh mục. Bạn vẫn có thể xem sản phẩm trong các đơn hàng đã đặt.</p>
    <div class="row"><button class="button button-outline" type="button" data-action="close-product-delete" autofocus>Hủy</button>
    <button class="button button-danger" type="submit">Xóa sản phẩm</button></div>
  </form>`;
  modal.showModal();
}

async function render() {
  const route = currentRoute();
  const visit = ++state.routeVersion;
  view.dataset.page = route.startsWith('admin') ? 'admin' : route;
  setNav(false);
  renderHeader();
  try {
    if (route === 'home' || route === 'catalog') home();
    else if (route === 'login' || route === 'register') login(route === 'register');
    else if (route === 'account' || route === 'cart') {
      if (state.user?.role !== 'customer') {
        if (route === 'cart') { savedAddresses = []; cart(); }
        else if (state.user?.role === 'admin') go('admin');
        else { state.returnTo = 'account'; empty('Đăng nhập để xem tài khoản', '#login', 'Đăng nhập'); }
        return;
      }
      const [account, divisions] = await Promise.all([api('/api/shop/account'), state.divisions || api('/api/shop/divisions')]);
      if (visit !== state.routeVersion) return;
      state.divisions = divisions;
      savedAddresses = account.addresses;
      if (route === 'account') accountPage(account);
      else cart();
    }
    else if (route.startsWith('product-')) detail(decodeURIComponent(route.slice(8)));
    else if (/^pay-[a-f0-9]{48}$/.test(route)) {
      if (state.user?.role !== 'customer') {
        state.returnTo = route;
        empty('Đăng nhập tài khoản khách để thanh toán', '#login', 'Đăng nhập');
      } else {
        const id = route.slice(4);
        const info = await api('/api/shop/payments/' + id);
        if (visit === state.routeVersion) showPayment(info, id);
      }
    }
    else if (route === 'orders' && state.user?.role === 'customer') {
      const data = await api('/api/shop/orders');
      if (visit === state.routeVersion) orders(data);
    } else if (route === 'admin-customers' && state.user?.role === 'admin') {
      renderCustomers({ view, api, esc, amounts, statusLabel, notify });
    } else if (route === 'admin-coupons' && state.user?.role === 'admin') {
      const coupons = await api('/api/admin/coupons');
      if (visit === state.routeVersion) couponsPage(coupons);
    } else if (route.startsWith('admin') && state.user?.role === 'admin') {
      const tab = route === 'admin-orders' ? 'orders' : 'products';
      const [productRows, orderRows, aliases] = await Promise.all([
        api('/api/admin/products'), api('/api/admin/orders'),
        tab === 'products' ? api('/api/admin/chat-category-aliases') : null,
      ]);
      if (visit === state.routeVersion) admin(productRows, orderRows, tab, aliases);
    } else if (route === 'orders' && state.user?.role === 'admin') go('admin-orders');
    else if (route === 'orders' || route.startsWith('admin')) empty('Đăng nhập để tiếp tục', '#login', 'Đăng nhập');
    else empty('Không tìm thấy trang');
    if (route !== 'catalog') window.scrollTo(0, 0);
  } catch (error) {
    if (visit === state.routeVersion) empty(error.message, '#home', 'Trang chủ');
  }
}

document.addEventListener('click', async event => {
  const button = event.target.closest('button');
  if (!button) return;
  const { action, add, remove, brand } = button.dataset;
  if (action === 'toggle-nav') setNav(navToggle.getAttribute('aria-expanded') !== 'true');
  if (action === 'skip-content') view.focus();
  if (brand) {
    state.brand = brand;
    renderCatalog();
    view.querySelector('[data-brand][aria-pressed="true"]')?.focus();
  }
  if (add) {
    const p = state.products.find(item => item.id === add);
    const next = (state.cart[add] || 0) + 1;
    if (!p || next > Math.min(p.stock, 20)) return notify('Sản phẩm không đủ số lượng trong kho.', true);
    state.cart[add] = next;
    saveCart();
    notify('Đã thêm ' + p.name + ' vào giỏ.');
  }
  if (remove) {
    delete state.cart[remove];
    saveCart();
    cart();
  }
  if (action === 'checkout-login') { state.checkout = true; go('login'); }
  if (action === 'new-address' || action === 'edit-address') {
    editAddress(accountData.addresses.find(address => address.id === Number(button.dataset.address)));
  }
  if (action === 'close-address') view.querySelector('#address-editor').close();
  if (action === 'default-address' || action === 'delete-address') {
    if (action === 'delete-address' && !window.confirm('Xóa địa chỉ này khỏi sổ địa chỉ?')) return;
    button.disabled = true;
    try {
      const method = action === 'default-address' ? 'PATCH' : 'DELETE';
      const { addresses } = await api('/api/shop/account/addresses', method, { id: Number(button.dataset.address) });
      if (currentRoute() === 'account' && button.isConnected) accountPage({ ...accountData, addresses });
      notify(action === 'default-address' ? 'Đã đổi địa chỉ mặc định.' : 'Đã xóa địa chỉ.');
    } catch (error) { notify(error.message, true); }
    finally { button.disabled = false; }
  }
  if (action === 'close-editor') document.querySelector('#product-editor').close();
  if (action === 'close-product-delete') document.querySelector('#product-delete').close();
  if (action === 'close-order') document.querySelector('#order-detail').close();
  if (action === 'logout') {
    try {
      await api('/api/shop/logout', 'POST');
      state.user = null;
      state.returnTo = null;
      renderHeader();
      changeWidgetSession();
      go('home');
    } catch (error) { notify(error.message, true); }
  }
});

header.querySelector('.nav').addEventListener('click', event => {
  if (event.target.closest('a')) setNav(false);
});

document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && navToggle.getAttribute('aria-expanded') === 'true') {
    setNav(false);
    navToggle.focus();
  }
});

view.addEventListener('input', event => {
  const form = event.target.closest('[data-form="checkout"]');
  if (form && event.target.name !== 'confirm_address') {
    if (event.target.name === 'province_code') setWards(form);
    resetQuote(form);
  }
  if (event.target.name === 'province_code' && event.target.form?.dataset.form === 'account-address') setWards(event.target.form);
  if (event.target.id === 'search') {
    state.query = event.target.value;
    renderCatalog();
  }
});

view.addEventListener('change', async event => {
  if (event.target.matches('[data-saved-address]')) {
    const address = savedAddresses.find(item => String(item.id) === event.target.value);
    applySavedAddress(event.target.form, address);
    resetQuote(event.target.form);
    return;
  }
  if (event.target.id === 'catalog-type') { catalogType = event.target.value; state.brand = 'Tất cả'; renderCatalog(); return; }
  const { qty, order } = event.target.dataset;
  if (qty) {
    const product = state.products.find(p => p.id === qty);
    const next = Math.floor(Number(event.target.value));
    if (product && Number.isFinite(next) && product.stock > 0) state.cart[qty] = Math.min(20, product.stock, Math.max(1, next));
    saveCart();
    cart();
  }
  if (order) {
    const status = event.target.value;
    event.target.disabled = true;
    try {
      const reason = status === 'cancelled' ? await askCancellationReason() : undefined;
      if (reason === null) { void render(); return; }
      await api('/api/admin/orders/' + encodeURIComponent(order), 'PATCH', { status, reason });
      notify('Đã cập nhật trạng thái đơn.');
      state.products = await api('/api/shop/products');
    } catch (error) { notify(error.message, true); }
    void render();
  }
});

view.addEventListener('submit', async event => {
  event.preventDefault();
  const form = event.target;
  const button = form.querySelector('button[type="submit"]');
  const data = Object.fromEntries(new FormData(form));
  if (button) button.disabled = true;
  try {
    switch (form.dataset.form) {
      case 'chat-category-aliases': {
        const aliases = Object.fromEntries(Object.entries(data).map(([category, value]) =>
          [category, value.split(/\r?\n/).map(line => line.trim()).filter(Boolean)]));
        await api('/api/admin/chat-category-aliases', 'PUT', aliases);
        notify('Đã lưu cách gọi cho chatbot.');
        break;
      }
      case 'login':
      case 'register':
        state.user = await api('/api/shop/' + form.dataset.form, 'POST', data);
        renderHeader();
        changeWidgetSession();
        go(state.user.role === 'admin' ? 'admin' : state.returnTo || (state.checkout ? 'cart' : 'home'));
        state.returnTo = null;
        state.checkout = false;
        break;
      case 'account-profile': {
        const account = await api('/api/shop/account', 'PUT', data);
        if (form.isConnected) {
          state.user = { ...state.user, name: account.name, phone: account.phone };
          accountPage(account);
        }
        notify('Đã lưu thông tin tài khoản.');
        break;
      }
      case 'account-password':
        if (data.password !== data.confirm_password) throw new Error('Mật khẩu nhập lại chưa khớp.');
        state.user = await api('/api/shop/account/password', 'PUT', { current_password: data.current_password, password: data.password });
        changeWidgetSession();
        form.reset();
        notify('Đã đổi mật khẩu và đăng xuất các phiên khác.');
        break;
      case 'account-address': {
        const id = Number(form.dataset.id);
        const { addresses } = await api('/api/shop/account/addresses', id ? 'PUT' : 'POST', {
          ...data, id, is_default: data.is_default === 'on',
        });
        if (form.isConnected) {
          form.closest('dialog').close();
          accountPage({ ...accountData, addresses });
        }
        notify('Đã lưu địa chỉ.');
        break;
      }
      case 'checkout': {
        data.items = state.products.filter(p => state.cart[p.id]).map(p => ({ id: p.id, quantity: state.cart[p.id] }));
        const quote = checkoutQuotes.get(form);
        if (!quote) {
          const requestKey = JSON.stringify(Object.fromEntries(new FormData(form)));
          const next = await api('/api/shop/quote', 'POST', data);
          if (form.isConnected && requestKey === JSON.stringify(Object.fromEntries(new FormData(form)))) showQuote(form, next);
          break;
        }
        data.confirm_address = data.confirm_address === 'on';
        data.expected_quote = quote;
        const order = await api('/api/shop/orders', 'POST', data);
        state.cart = {};
        saveCart();
        notify('Đã đặt đơn ' + order.id);
        go(order.payment_id ? 'pay-' + order.payment_id : 'orders');
        void api('/api/shop/products').then(products => { state.products = products; }).catch(() => {});
        break;
      }
      case 'coupon': {
        const existing = form.dataset.existing === 'true';
        for (const key of ['value', 'min_subtotal']) data[key] = Number(data[key]);
        data.max_uses = data.max_uses ? Number(data.max_uses) : null;
        for (const key of ['starts_at', 'ends_at']) data[key] = data[key] ? data[key] + ':00+07:00' : null;
        data.active = data.active === 'on';
        data.is_public = data.is_public === 'on';
        await api('/api/admin/coupons' + (existing ? '/' + encodeURIComponent(data.code) : ''), existing ? 'PUT' : 'POST', data);
        notify('Đã lưu mã giảm giá.');
        void render();
        break;
      }
      case 'product': {
        const specFields = fieldsByType[data.category];
        data.specs = Object.fromEntries(specFields.map(label => [label, data['spec:' + label] || '']));
        for (const label of specFields) delete data['spec:' + label];
        for (const name of ['price', 'old_price', 'stock']) data[name] = Number(data[name]);
        data.active = data.active === 'on';
        if (form.dataset.existing === 'true') await api('/api/admin/products/' + encodeURIComponent(data.id), 'PUT', data);
        else await api('/api/admin/products', 'POST', data);
        notify('Đã lưu sản phẩm.');
        state.products = await api('/api/shop/products');
        void render();
        break;
      }
      case 'delete-product':
        await api('/api/admin/products/' + encodeURIComponent(data.id), 'DELETE');
        state.products = state.products.filter(product => product.id !== data.id);
        delete state.cart[data.id];
        saveCart();
        form.closest('dialog')?.close();
        notify('Đã xóa sản phẩm.');
        void render();
        break;
      case 'demo-payment': {
        const payment = await api('/api/shop/payments/' + form.dataset.paymentId, 'POST', {});
        notify('Đã thanh toán mô phỏng.');
        void render();
        if (payment.creation_source === 'chatbot') window.ChatWidget?.open();
        break;
      }
    }
  } catch (error) {
    if (form.dataset.form === 'checkout' && checkoutQuotes.has(form)) resetQuote(form);
    notify(error.message, true);
  } finally { if (button) button.disabled = false; }
});

function embedWidget() {
  const next = state.user?.chat_scope || 'anonymous';
  if (widgetScope === next) return;
  widgetScope = next;
  window.ChatWidget?.destroy();
  document.querySelector('#mach-widget-script')?.remove();
  const script = document.createElement('script');
  script.id = 'mach-widget-script';
  script.src = '/widget.js';
  script.dataset.orgId = 'mach-mobile-demo';
  script.dataset.language = 'vi';
  script.dataset.commerceEndpoint = '/api/shop/chat/commerce';
  if (state.user?.role === 'customer') {
    script.dataset.commerceHistoryEndpoint = '/api/shop/chat/history';
    script.dataset.orderNotificationsEndpoint = '/api/shop/chat/order-notifications';
  }
  script.dataset.sessionScope = next;
  if (state.user?.chat_guest_id) script.dataset.guestId = state.user.chat_guest_id;
  script.async = true;
  document.body.append(script);
}

function changeWidgetSession() {
  embedWidget();
  localStorage.setItem('mach-account-changed', String(Date.now()));
}

async function refreshAccount() {
  try {
    const user = await api('/api/shop/me');
    if ((user?.chat_scope || 'anonymous') === widgetScope) return;
    state.user = user;
    renderHeader();
    embedWidget();
    await render();
  } catch {}
}

try {
  [state.user, state.products] = await Promise.all([api('/api/shop/me'), api('/api/shop/products')]);
  renderHeader();
  await render();
  window.addEventListener('hashchange', () => void render());
  window.addEventListener('focus', () => void refreshAccount());
  window.addEventListener('storage', event => {
    if (event.key !== 'mach-account-changed') return;
    state.user = null;
    window.ChatWidget?.destroy();
    document.querySelector('#mach-widget-script')?.remove();
    widgetScope = undefined;
    renderHeader();
    void render();
    void refreshAccount();
  });
} catch (error) {
  empty(error.message, '#home', 'Trang chủ');
}
embedWidget();
