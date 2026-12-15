export function renderCustomers({ view, api, esc, amounts, statusLabel, notify }) {
  view.innerHTML = `<section class="page"><h1>Khách hàng</h1>
    <nav class="filters admin-tabs" aria-label="Quản trị">
      <a class="filter" href="#admin">Sản phẩm</a><a class="filter" href="#admin-orders">Đơn hàng</a>
      <a class="filter" href="#admin-coupons">Mã giảm giá</a><a class="filter selected" href="#admin-customers">Khách hàng</a>
    </nav>
    <div class="shop-split">
      <div class="panel">
        <form data-customer-search class="fields">
          <label class="field">Tìm khách hàng<input name="q" maxlength="255" placeholder="Tên, email hoặc số điện thoại"></label>
          <button type="submit" class="button button-small">Tìm</button>
        </form>
        <div data-customer-list aria-live="polite"></div>
      </div>
      <div class="panel" data-customer-detail><p class="muted">Chọn một khách hàng để xem hồ sơ và đơn hàng.</p></div>
    </div></section>`;
  const page = view.firstElementChild;
  const list = page.querySelector('[data-customer-list]');
  const detail = page.querySelector('[data-customer-detail]');
  let search = '';
  let offset = 0;
  let listRequest = 0;
  let detailRequest = 0;

  async function load() {
    const request = ++listRequest;
    list.textContent = 'Đang tải khách hàng…';
    try {
      const params = new URLSearchParams({ q: search, offset });
      const customers = await api('/api/admin/customers?' + params);
      if (request !== listRequest || !page.isConnected) return;
      list.innerHTML = customers.map(customer => `<div class="row line">
        <span><strong>${esc(customer.name)}</strong><br><small class="muted">${esc(customer.email)} · ${esc(customer.phone)} · ${customer.order_count} đơn</small></span>
        <button type="button" class="text-button" data-shop-customer="${customer.id}" aria-label="Xem ${esc(customer.name)}">Xem hồ sơ</button>
      </div>`).join('') || '<p class="muted">Không tìm thấy khách hàng.</p>';
      list.insertAdjacentHTML('beforeend', `<div class="row">
        <button type="button" class="text-button" data-customer-page="-1" ${offset ? '' : 'disabled'}>Trang trước</button>
        <button type="button" class="text-button" data-customer-page="1" ${customers.length < 50 ? 'disabled' : ''}>Trang sau</button>
      </div>`);
    } catch (error) {
      if (request === listRequest) list.textContent = error.message;
    }
  }

  async function open(id) {
    const request = ++detailRequest;
    detail.textContent = 'Đang tải hồ sơ…';
    try {
      const customer = await api('/api/admin/customers/' + id);
      if (request !== detailRequest || !page.isConnected) return;
      detail.innerHTML = `<h2>${esc(customer.name)}</h2>
        <form class="fields" data-customer-editor="${customer.id}">
          <label class="field">Họ tên<input name="name" maxlength="100" required value="${esc(customer.name)}"></label>
          <label class="field">Email<input type="email" name="email" maxlength="254" required value="${esc(customer.email)}"></label>
          <label class="field">Số điện thoại<input type="tel" name="phone" required value="${esc(customer.phone)}"></label>
          <button class="button button-small" type="submit">Lưu hồ sơ</button>
        </form>
        <h3>Lịch sử đơn hàng</h3>
        ${customer.orders.map(order => `<details class="coupon-row">
          <summary>${esc(order.id)} · ${esc(statusLabel(order.status))}</summary>
          ${order.items.map(item => `<p>${esc(item.name)} × ${item.quantity}</p>`).join('')}
          ${amounts(order)}
        </details>`).join('') || '<p class="muted">Khách chưa có đơn hàng.</p>'}`;
    } catch (error) {
      if (request === detailRequest) detail.textContent = error.message;
    }
  }

  page.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (button?.dataset.shopCustomer) void open(button.dataset.shopCustomer);
    if (button?.dataset.customerPage) {
      offset = Math.max(0, offset + Number(button.dataset.customerPage) * 50);
      void load();
    }
  });
  page.addEventListener('submit', async event => {
    event.preventDefault();
    event.stopPropagation();
    const form = event.target;
    const data = Object.fromEntries(new FormData(form));
    if (form.hasAttribute('data-customer-search')) {
      search = data.q;
      offset = 0;
      void load();
      return;
    }
    const button = form.querySelector('button[type=submit]');
    button.disabled = true;
    try {
      await api('/api/admin/customers/' + form.dataset.customerEditor, 'PUT', data);
      notify('Đã lưu hồ sơ khách hàng.');
      if (form.isConnected) void open(form.dataset.customerEditor);
      void load();
    } catch (error) {
      notify(error.message, true);
    } finally {
      button.disabled = false;
    }
  });
  void load();
}
