import { createHash } from 'node:crypto';

const expiredReason = 'Quá thời hạn thanh toán 15 phút';

export function setupOrderNotifications(db, storeName, { chatbotReceipts = false, sync } = {}) {
  const columns = new Set(db.prepare('PRAGMA table_info(orders)').all().map(column => column.name));
  for (const name of ['cancellation_reason', 'cancellation_source', 'cancelled_by', 'cancelled_at']) {
    if (!columns.has(name)) db.exec('ALTER TABLE orders ADD COLUMN ' + name + ' TEXT');
  }
  db.exec(`
    CREATE TABLE IF NOT EXISTS order_notifications (
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
      order_id TEXT NOT NULL, status TEXT NOT NULL, payment_status TEXT NOT NULL,
      payment_method TEXT NOT NULL, reason TEXT, created_at TEXT NOT NULL, payment_deadline INTEGER
    );
    CREATE INDEX IF NOT EXISTS order_notifications_owner ON order_notifications(user_id,id);
    CREATE TRIGGER IF NOT EXISTS order_notifications_created AFTER INSERT ON demo_payments
    ${chatbotReceipts ? "WHEN (SELECT creation_source FROM orders WHERE id=NEW.order_id) IS NOT 'chatbot'" : ''}
    BEGIN
      INSERT INTO order_notifications(user_id,order_id,status,payment_status,payment_method,created_at,payment_deadline)
      SELECT user_id,id,status,payment_status,payment_method,created_at,NEW.expires FROM orders WHERE id=NEW.order_id;
    END;
    CREATE TRIGGER IF NOT EXISTS order_notifications_cod AFTER INSERT ON orders
    WHEN NEW.status='pending' AND NEW.payment_method='cod'
      ${chatbotReceipts ? "AND NEW.creation_source IS NOT 'chatbot'" : ''}
    BEGIN
      INSERT INTO order_notifications(user_id,order_id,status,payment_status,payment_method,created_at)
      VALUES(NEW.user_id,NEW.id,NEW.status,NEW.payment_status,NEW.payment_method,NEW.created_at);
    END;
    CREATE TRIGGER IF NOT EXISTS order_notifications_changed AFTER UPDATE ON orders
    WHEN OLD.status IS NOT NEW.status OR (OLD.payment_status='awaiting_payment' AND NEW.payment_status='paid'
      ${chatbotReceipts ? "AND NEW.creation_source IS NOT 'chatbot'" : ''})
    BEGIN
      INSERT INTO order_notifications(user_id,order_id,status,payment_status,payment_method,reason,created_at)
      VALUES(NEW.user_id,NEW.id,NEW.status,NEW.payment_status,NEW.payment_method,NEW.cancellation_reason,NEW.updated_at);
    END;
  `);
  const list = db.prepare('SELECT * FROM order_notifications WHERE user_id=? AND id>? ORDER BY id LIMIT 100');
  const time = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Ho_Chi_Minh' });
  if (sync) {
    db.exec(`CREATE TABLE IF NOT EXISTS order_notification_sync (
      id INTEGER PRIMARY KEY CHECK(id=1), cursor INTEGER NOT NULL
    ); INSERT OR IGNORE INTO order_notification_sync VALUES(1,0)`);
    const cursor = db.prepare('SELECT cursor FROM order_notification_sync WHERE id=1');
    const pending = db.prepare(`SELECT n.*, u.name AS customer_name, u.is_internal FROM order_notifications n
      JOIN users u ON u.id=n.user_id WHERE n.id>? ORDER BY n.id LIMIT 50`);
    const mark = db.prepare('UPDATE order_notification_sync SET cursor=max(cursor,?) WHERE id=1');
    const url = new URL('/api/v1/chat/storefront-order-notifications/' + sync.slug, sync.origin);
    let flushing = false;
    const flush = async () => {
      if (flushing) return;
      flushing = true;
      try {
        const rows = pending.all(cursor.get().cursor);
        if (!rows.length) return;
        const events = rows.flatMap(row => {
          if (row.is_internal) return [];
          const content = message(row);
          if (!content) return [];
          const eventId = createHash('sha256').update(JSON.stringify([
            row.id, row.order_id, row.user_id, row.created_at, row.status, row.payment_status,
          ])).digest('hex');
          return [{
            event_id: eventId, customer_id: sync.customerId(row.user_id),
            customer_name: row.customer_name.slice(0, 100), order_id: row.order_id,
            content, created_at: row.created_at,
          }];
        });
        if (events.length) {
          const response = await fetch(url, {
            method: 'POST', signal: AbortSignal.timeout(10000),
            headers: { Authorization: 'Bearer ' + sync.token, 'Content-Type': 'application/json' },
            body: JSON.stringify(events),
          });
          await response.body?.cancel();
          if (!response.ok) return;
        }
        mark.run(rows.at(-1).id);
      } catch {
        // Keep unacknowledged events in SQLite for the next attempt.
      } finally {
        flushing = false;
      }
    };
    setInterval(flush, 3000).unref();
    void flush();
  }

  function message(row) {
    const order = 'Đơn ' + row.order_id;
    switch (row.status) {
      case 'pending':
        if (row.payment_status === 'paid') return 'Cửa hàng đã ghi nhận thanh toán cho đơn ' + row.order_id + '. Đơn đang chờ cửa hàng xác nhận.';
        if (row.payment_method === 'cod') return 'Cửa hàng đã nhận đơn ' + row.order_id + '. Đơn đang chờ xác nhận. Bạn sẽ thanh toán khi nhận hàng.';
        return order + ' đang chờ thanh toán. Bạn vui lòng hoàn tất trước ' + time.format(row.payment_deadline) + '.';
      case 'confirmed': return order + ' của bạn đã được ' + storeName + ' xác nhận.';
      case 'shipping': return order + ' đang được giao. Bạn vui lòng để ý điện thoại để nhận hàng nhé.';
      case 'delivered': return order + ' đã được ghi nhận giao thành công.' + (row.payment_method === 'cod' ? ' Bạn đã thanh toán khi nhận hàng.' : ' Cảm ơn bạn đã mua hàng tại ' + storeName + '.');
      case 'cancelled':
        if (row.payment_status === 'expired') return order + ' đã tự hủy vì quá thời hạn thanh toán 15 phút. Nếu vẫn muốn mua, bạn có thể đặt đơn mới.';
        return storeName + ' đã hủy đơn ' + row.order_id + ' của bạn.'
          + (row.reason ? ' Lý do: ' + row.reason : '')
          + (row.payment_status === 'refunded' ? ' Giao dịch thanh toán mô phỏng đã được ghi nhận hoàn tiền.' : '');
    }
    return null;
  }

  return (userId, after) => {
    const rows = list.all(userId, after);
    return { cursor: rows.at(-1)?.id ?? after, more: rows.length === 100,
      messages: rows.flatMap(row => {
        const content = message(row);
        return content ? [{ id: row.id, content, created_at: row.created_at }] : [];
      }) };
  };
}

export function cancellationDetails(next, reason, actor, HttpError) {
  if (next !== 'cancelled') return [null, null, null];
  if (typeof reason !== 'string' || !reason.trim() || reason.trim().length > 500) {
    throw new HttpError(400, 'Nhập lý do hủy đơn từ 1 đến 500 ký tự.');
  }
  return [reason.trim(), 'store', actor];
}

export { expiredReason };

