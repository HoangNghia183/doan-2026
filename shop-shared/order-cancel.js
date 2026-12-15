export function askCancellationReason() {
  const dialog = document.createElement('dialog');
  dialog.setAttribute('aria-labelledby', 'order-cancel-title');
  dialog.innerHTML = `
    <form method="dialog" class="fields">
      <h2 id="order-cancel-title">Hủy đơn hàng</h2>
      <label class="field">Lý do hủy đơn
        <textarea name="reason" maxlength="500" rows="3" required autofocus></textarea>
      </label>
      <p>Khách hàng sẽ nhìn thấy lý do này.</p>
      <div class="actions">
        <button type="button" class="button secondary">Quay lại</button>
        <button type="submit" class="button">Xác nhận hủy đơn</button>
      </div>
    </form>`;
  const form = dialog.querySelector('form');
  const reason = form.elements.reason;
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!reason.value.trim()) {
      reason.setCustomValidity('Vui lòng nhập lý do hủy đơn.');
      reason.reportValidity();
    } else dialog.close('confirmed');
  });
  reason.addEventListener('input', () => reason.setCustomValidity(''));
  dialog.querySelector('button[type="button"]').onclick = () => dialog.close();
  document.body.append(dialog);
  return new Promise(resolve => {
    dialog.addEventListener('close', () => {
      resolve(dialog.returnValue === 'confirmed' ? reason.value.trim() : null);
      dialog.remove();
    }, { once: true });
    dialog.showModal();
  });
}
