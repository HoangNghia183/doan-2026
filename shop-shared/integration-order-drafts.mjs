import { addressParts, divisions, verifyAddress } from './checkout.mjs';

export function integrationOrderDrafts({ db, transaction, orderQuote, writeOrder, HttpError, shopPrefix, authorize, readJson, json }) {
  db.exec(`CREATE TABLE IF NOT EXISTS integration_order_drafts (
    id TEXT PRIMARY KEY, actor TEXT NOT NULL, customer_id INTEGER NOT NULL,
    payload TEXT NOT NULL, status TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1,
    reason TEXT, order_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  )`);
  const serialize = row => ({ ...row, payload: JSON.parse(row.payload) });
  const find = id => db.prepare('SELECT * FROM integration_order_drafts WHERE id=?').get(id);
  function quoteFor(payload, checked) {
    const { subtotal, discount_amount, shipping_fee, total } = orderQuote(payload, checked.parts);
    return { subtotal, discount_amount, shipping_fee, total };
  }

  async function dispatch(action, id, actor, canApprove, selfApprove, input) {
    if (action === 'divisions') return divisions;
    if (action === 'list') {
      const sql = 'SELECT * FROM integration_order_drafts WHERE ' +
        (canApprove ? "(actor=? OR status IN ('submitted','approved'))" : 'actor=?') +
        ' ORDER BY updated_at DESC LIMIT 100';
      return { drafts: db.prepare(sql).all(actor).map(serialize) };
    }
    if (action === 'queue') {
      if (!canApprove) throw new HttpError(403, 'Cần quyền duyệt đơn.');
      return { drafts: db.prepare(`SELECT id, updated_at AS submitted_at FROM integration_order_drafts
        WHERE status='submitted' ORDER BY updated_at,id LIMIT 5`).all() };
    }

    const before = action === 'create' ? null : find(id);
    if (action !== 'create' && (!before || (before.actor !== actor && !canApprove))) {
      throw new HttpError(404, 'Không tìm thấy đơn nháp.');
    }
    let payload;
    let checked;
    let customer;
    if (['create', 'edit', 'submit', 'approve', 'quote'].includes(action)) {
      payload = action === 'create' || action === 'edit' ? input.checkout : JSON.parse(before.payload);
      if (action === 'edit') payload = { ...payload, conversation_id: JSON.parse(before.payload).conversation_id };
      const externalId = action === 'create' ? input.customer : shopPrefix + '-customer-' + before.customer_id;
      if (typeof externalId !== 'string' || !externalId.startsWith(shopPrefix + '-customer-')) {
        throw new HttpError(400, 'Mã khách hàng không hợp lệ.');
      }
      const customerId = externalId.slice(shopPrefix.length + 10);
      customer = /^\d{1,15}$/.test(customerId) && db.prepare("SELECT id,phone FROM users WHERE id=? AND role='customer' AND is_internal=0").get(customerId);
      if (!customer) throw new HttpError(404, 'Không tìm thấy tài khoản khách tại shop.');
      if (!payload || typeof payload !== 'object' || payload.payment_method !== 'cod') {
        throw new HttpError(400, 'Đơn do nhân viên lập hỗ trợ thanh toán khi nhận hàng.');
      }
      const parts = addressParts(payload);
      const verification = await verifyAddress(parts);
      checked = { parts, verification };
    }
    return transaction(db, () => {
      const now = new Date().toISOString();
      if (action === 'create') {
        const draftId = input.requestId;
        const duplicate = find(draftId);
        if (duplicate) {
          const { expected_quote: previousQuote, ...existingPayload } = JSON.parse(duplicate.payload);
          if (duplicate.actor !== actor || duplicate.customer_id !== customer.id ||
              JSON.stringify(existingPayload) !== JSON.stringify(payload)) throw new HttpError(409, 'Mã yêu cầu đã được dùng.');
          return serialize(duplicate);
        }
        payload = { ...payload, expected_quote: quoteFor(payload, checked) };
        db.prepare(`INSERT INTO integration_order_drafts
          (id,actor,customer_id,payload,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?)`)
          .run(draftId, actor, customer.id, JSON.stringify(payload), 'draft', now, now);
        return serialize(find(draftId));
      }
      const draft = find(id);
      if (!draft) throw new HttpError(404, 'Không tìm thấy đơn nháp.');
      if (action === 'approve' && !canApprove) throw new HttpError(403, 'Tài khoản chưa được cấp quyền duyệt đơn.');
      if (action === 'approve' && draft.actor === actor && !selfApprove) throw new HttpError(403, 'Cần người duyệt khác người lập đơn.');
      if (action === 'approve' && draft.status === 'approved') return serialize(draft);
      if (draft.version !== input.version) throw new HttpError(409, 'Đơn nháp đã thay đổi. Hãy tải lại.');
      if (action === 'quote') {
        if (draft.actor !== actor || !payload.conversation_id || !['draft', 'returned'].includes(draft.status)) {
          throw new HttpError(409, 'Chỉ gửi báo giá từ nháp của bạn đã liên kết hội thoại.');
        }
        return { ...serialize(draft), quote: quoteFor(payload, checked) };
      }

      if (action === 'edit' || action === 'remove' || action === 'submit') {
        if (draft.actor !== actor || !['draft', 'returned'].includes(draft.status)) {
          throw new HttpError(409, 'Chỉ người lập được sửa, xóa hoặc gửi duyệt nháp chưa được duyệt.');
        }
        if (action === 'remove') {
          db.prepare('DELETE FROM integration_order_drafts WHERE id=?').run(id);
          return { id, status: 'removed' };
        }
        const quote = quoteFor(payload, checked);
        if (action === 'submit' && payload.expected_quote &&
            Object.keys(quote).some(key => quote[key] !== payload.expected_quote[key])) {
          throw new HttpError(409, 'Báo giá đã đổi. Hãy sửa và lưu lại nháp để khách kiểm tra báo giá mới.');
        }
        payload = { ...payload, expected_quote: quote };
        db.prepare('UPDATE integration_order_drafts SET payload=?,status=?,reason=NULL,version=version+1,updated_at=? WHERE id=?')
          .run(JSON.stringify(payload), action === 'submit' ? 'submitted' : 'draft', now, id);
      } else if (action === 'return' || action === 'approve') {
        if (!canApprove || draft.status !== 'submitted') throw new HttpError(409, 'Đơn chưa sẵn sàng để duyệt.');
        if (action === 'return') {
          if (typeof input.reason !== 'string' || !input.reason.trim() || input.reason.length > 500) {
            throw new HttpError(400, 'Nhập lý do trả lại đơn.');
          }
          db.prepare("UPDATE integration_order_drafts SET status='returned',reason=?,version=version+1,updated_at=? WHERE id=?")
            .run(input.reason, now, id);
        } else {
          const order = writeOrder(customer, payload, checked);
          db.prepare("UPDATE orders SET status='confirmed',updated_at=? WHERE id=?").run(now, order.id);
          db.prepare("UPDATE integration_order_drafts SET status='approved',order_id=?,version=version+1,updated_at=? WHERE id=?")
            .run(order.id, now, id);
        }
      } else {
        throw new HttpError(405, 'Thao tác không hợp lệ.');
      }
      return serialize(find(id));
    });
  }

  return async function handle(req, res) {
    authorize(req, HttpError);
    if (req.method !== 'POST') throw new HttpError(405, 'Phương thức không hợp lệ.');
    const { action, id, actor, canApprove, selfApprove, input = {} } = await readJson(req);
    const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    if (!uuid.test(actor) ||
        (action === 'create' && !uuid.test(input.requestId)) ||
        (!['list', 'create', 'divisions', 'queue'].includes(action) && !uuid.test(id))) {
      throw new HttpError(400, 'Mã yêu cầu không hợp lệ.');
    }
    return json(res, await dispatch(action, id, actor, canApprove === true, selfApprove === true, input));
  };
}
