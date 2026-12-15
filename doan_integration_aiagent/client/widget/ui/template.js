/** Lucide-style SVG icons (viewBox 0 0 24 24, stroke) */
const ICONS = {
  messageCircle:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>',
  x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',
  send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>',
  user: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="8" r="5"/></svg>',
  clock:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
  bot: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/></svg>',
  package:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>',
  box: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>',
  headset:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5Zm0 0a9 9 0 1 1 18 0"/><path d="M21 11v5a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3Z"/></svg>',
  chevron: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>',
}

/**
 * Widget HTML template. No inline handlers; use data-action for delegation.
 * @param {{ position?: string, language?: string }} config
 */
export function getWidgetTemplate(config) {
  const lang = config.language || 'vi'
  const t =
    lang === 'en'
      ? {
          welcome: 'Hello!',
          introPrefix: "I'm a virtual assistant from ",
          introSuffix: '. I can help you explore products and get answers right away.',
          suggestionsLabel: 'SUGGESTIONS FOR YOU',
          card1t: 'Learn about products',
          card1s: 'Browse catalog & features',
          card2t: 'Check stock',
          card2s: 'See available quantity',
          card3t: 'Live support',
          card3s: 'Connect with our team',
          placeholder: 'Type a message',
          q1: 'Best sellers',
          q2: 'Promotions',
          q3: 'Delivery',
          statusOnline: 'ONLINE',
          handlerAi: 'AI',
          handlerStaff: 'Staff',
          handlerGroup: 'Response mode',
          staffWaitingTitle: 'Waiting for staff',
          staffWaitingHint: 'A team member will join the chat shortly.',
        }
      : {
          welcome: 'Xin chào!',
          introPrefix: 'Tôi là trợ lý ảo từ ',
          introSuffix:
            '. Tôi có thể giúp bạn tìm hiểu sản phẩm và giải đáp các thắc mắc ngay lập tức.',
          suggestionsLabel: 'GỢI Ý CHO BẠN',
          card1t: 'Tìm hiểu sản phẩm',
          card1s: 'Xem danh mục & tính năng',
          card2t: 'Kiểm tra tồn kho',
          card2s: 'Số lượng khả dụng thực tế',
          card3t: 'Hỗ trợ trực tiếp',
          card3s: 'Kết nối với nhân viên tư vấn',
          placeholder: 'Nhập tin nhắn',
          q1: 'Bán chạy',
          q2: 'Khuyến mãi',
          q3: 'Giao hàng',
          statusOnline: 'TRỰC TUYẾN',
          handlerAi: 'AI',
          handlerStaff: 'Nhân viên',
          handlerGroup: 'Chế độ xử lý',
          staffWaitingTitle: 'Đang chờ nhân viên hỗ trợ',
          staffWaitingHint: 'Nhân viên sẽ phản hồi bạn trong giây lát.',
        }
  const placeholder = t.placeholder || 'Nhập tin nhắn — / để xem lệnh'

  return `
<div id="chatbot-proactive-teaser" class="chatbot-proactive-teaser" hidden>
  <p id="chatbot-proactive-teaser-text"></p>
</div>
<button type="button" id="chatbot-widget-button" data-action="toggle" aria-label="Toggle chat">
  <span id="chat-icon" class="lucide-icon">${ICONS.messageCircle}</span>
  <span id="close-icon" class="lucide-icon" style="display:none">${ICONS.x}</span>
  <span class="notification-badge" id="notification-badge" aria-hidden="true">0</span>
</button>

<div id="chatbot-widget-container" role="dialog" aria-label="Chat" aria-hidden="true">
  <div class="chatbot-header">
    <div class="header-brand">
      <div class="avatar-wrap">
        <div class="avatar"><span class="lucide-icon">${ICONS.bot}</span></div>
        <span class="avatar-status" id="avatar-status" aria-hidden="true"></span>
      </div>
      <div class="info">
        <h3 id="org-title">AI Assistant</h3>
        <div class="status">
          <span id="status-text" class="status-online-label">${escapeHtml(t.statusOnline)}</span>
        </div>
      </div>
    </div>
    <div class="header-actions">
      <div class="handler-mode-toggle" id="handler-mode-toggle" role="group" aria-label="${escapeAttr(t.handlerGroup)}">
        <button type="button" class="handler-mode-btn active" data-action="set-handler" data-value="ai" aria-pressed="true" title="AI">${escapeHtml(t.handlerAi)}</button>
        <button type="button" id="handler-btn-staff" class="handler-mode-btn" data-action="set-handler" data-value="staff" aria-pressed="false" title="${escapeAttr(t.handlerStaff)}" hidden>${escapeHtml(t.handlerStaff)}</button>
      </div>
      <button type="button" class="close-btn" data-action="toggle" aria-label="Close"><span class="lucide-icon lucide-icon-sm">${ICONS.x}</span></button>
    </div>
  </div>

  <div class="status-banner" id="status-banner">
    <span class="lucide-icon lucide-icon-sm">${ICONS.clock}</span>
    <span id="banner-text">Đang kết nối với nhân viên hỗ trợ...</span>
  </div>

  <div class="staff-waiting-panel" id="staff-waiting-panel" hidden>
    <div class="staff-waiting-inner">
      <span class="lucide-icon lucide-icon-sm staff-waiting-pulse">${ICONS.headset}</span>
      <div class="staff-waiting-text">
        <strong id="staff-waiting-title">${escapeHtml(t.staffWaitingTitle)}</strong>
        <span id="staff-waiting-hint">${escapeHtml(t.staffWaitingHint)}</span>
      </div>
    </div>
  </div>

  <div class="chatbot-messages" id="chatbot-messages">
    <div class="welcome-section" id="welcome-section">
      <div class="welcome-hero">
        <div class="welcome-bot-icon" aria-hidden="true">${ICONS.bot}</div>
        <h4>${t.welcome} 👋</h4>
        <p id="welcome-intro">${escapeHtml(t.introPrefix)}<span id="welcome-org-name">Demo Organization</span>${escapeHtml(t.introSuffix)}</p>
      </div>
      <p class="welcome-suggestions-label">${escapeHtml(t.suggestionsLabel)}</p>
      <div class="welcome-cards">
        <button type="button" class="welcome-card" data-action="quick" data-message="${escapeAttr(t.card1t)}">
          <span class="welcome-card-icon">${ICONS.package}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${escapeHtml(t.card1t)}</span>
            <span class="welcome-card-sub">${escapeHtml(t.card1s)}</span>
          </span>
          <span class="welcome-card-chevron">${ICONS.chevron}</span>
        </button>
        <button type="button" class="welcome-card" data-action="quick" data-message="${escapeAttr(t.card2t)}">
          <span class="welcome-card-icon">${ICONS.box}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${escapeHtml(t.card2t)}</span>
            <span class="welcome-card-sub">${escapeHtml(t.card2s)}</span>
          </span>
          <span class="welcome-card-chevron">${ICONS.chevron}</span>
        </button>
        <button type="button" class="welcome-card" data-action="quick" data-message="${escapeAttr(t.card3t)}">
          <span class="welcome-card-icon">${ICONS.headset}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${escapeHtml(t.card3t)}</span>
            <span class="welcome-card-sub">${escapeHtml(t.card3s)}</span>
          </span>
          <span class="welcome-card-chevron">${ICONS.chevron}</span>
        </button>
      </div>
    </div>
  </div>

  <div class="quick-actions" id="quick-actions">
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${escapeAttr(t.q1 || 'Bán chạy')}">${escapeHtml(t.q1 || 'Bán chạy')}</button>
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${escapeAttr(t.q2 || 'Khuyến mãi')}">${escapeHtml(t.q2 || 'Khuyến mãi')}</button>
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${escapeAttr(t.q3 || 'Giao hàng')}">${escapeHtml(t.q3 || 'Giao hàng')}</button>
  </div>

  <div class="chatbot-input">
    <div class="input-wrapper">
      <textarea id="chatbot-input" rows="1" placeholder="${escapeAttr(placeholder)}" aria-label="Message"></textarea>
    </div>
    <div class="actions">
      <button type="button" class="send-btn" data-action="send" id="send-btn" aria-label="Send"><span class="lucide-icon lucide-icon-sm">${ICONS.send}</span></button>
    </div>
  </div>

</div>
`.trim()
}

function escapeAttr(s) {
  if (s == null) return ''
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

function escapeHtml(s) {
  if (s == null) return ''
  const div = { innerHTML: '' }
  const d = typeof document !== 'undefined' ? document.createElement('div') : div
  d.textContent = s
  return d.innerHTML || String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}
