/**
 * Chat widget app: mount logic, session, WS, UI updates, event delegation.
 * All DOM access via mountPoint (no document.getElementById).
 */

import {
  generateUUID,
  getGuestId,
  setConversationId,
  setGuestId,
} from '../core/session.js';

// Marked.js for markdown parsing (loaded via CDN)
let marked = null;
async function loadMarked() {
  if (marked) return marked;
  try {
    // Use ESM import from CDN
    const module = await import('https://cdn.jsdelivr.net/npm/marked@12.0.0/lib/marked.esm.js');
    marked = module.marked;
    // Configure marked for safe HTML
    marked.setOptions({
      breaks: true, // Convert \n to <br>
      gfm: true, // GitHub Flavored Markdown
    });
  } catch (e) {
    console.warn('Failed to load marked.js:', e);
  }
  return marked;
}

// Sanitize HTML — dùng chung cho parseMarkdown và các nơi khác
function sanitizeHtml(html) {
  if (!html) return '';
  const template = document.createElement('template');
  template.innerHTML = String(html);
  const root = template.content;
  root.querySelectorAll('script, style, iframe, object, embed, form').forEach((node) => node.remove());
  root.querySelectorAll('*').forEach((el) => {
    for (const attr of Array.from(el.attributes)) {
      const name = attr.name.toLowerCase();
      const value = (attr.value || '').trim().toLowerCase();
      if (name.startsWith('on')) {
        el.removeAttribute(attr.name);
        continue;
      }
      if ((name === 'href' || name === 'src') && value.startsWith('javascript:')) {
        el.removeAttribute(attr.name);
      }
    }
  });
  return template.innerHTML;
}

function escapeHtml(text) {
  const element = document.createElement('div');
  element.textContent = text == null ? '' : String(text);
  return element.innerHTML;
}

// Parse markdown to HTML (with fallback)
function parseMarkdown(text) {
  if (!text) return '';
  if (!marked) {
    // Fallback: basic formatting
    const escaped = escapeHtml(text);
    return escaped
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.+?)\*/g, '<em>$1</em>')
      .replace(/\n/g, '<br>');
  }
  return sanitizeHtml(marked.parse(text));
}

const CONNECTING_MSG = 'Đang kết nối bạn với nhân viên hỗ trợ...';

const HANDLER_MODE_STORAGE_KEY = 'chat_widget_handler_mode';

function isNearLatest(messages) {
  return Boolean(messages && messages.scrollHeight - messages.clientHeight - messages.scrollTop <= 24);
}

function showLatest(messages) {
  if (messages) messages.scrollTop = messages.scrollHeight;
}

/**
 * @param {HTMLElement} mountPoint - Widget root (inside shadow or div)
 * @param {{ orgId: string, apiBase: string, wsBase: string, token?: string }} config
 * @param {{ containerDestroy: () => void, clearGlobal?: () => void }} lifecycle
 * @returns {{ open: () => void, close: () => void, destroy: () => void }}
 */
export function runApp(mountPoint, config, lifecycle) {
  const { containerDestroy, clearGlobal } = lifecycle || {};
  const byId = (id) => mountPoint.querySelector('#' + id);
  const API_BASE_URL = config.apiBase;
  const WS_BASE_URL = config.wsBase;
  const isDev =
    (typeof import.meta !== 'undefined' &&
      import.meta.env &&
      import.meta.env.DEV === true) ||
    (typeof window !== 'undefined' &&
      (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'));

  function debugLog(...args) {
    if (!isDev) return;
    if (typeof console !== 'undefined' && typeof console.log === 'function') {
      console.log('[ChatWidget][dev]', ...args);
    }
  }

  const sessionScope = config.sessionScope;
  let guestId = config.guestId || getGuestId(sessionScope);
  let conversationId = null;
  let privateMessages = [];
  const orderNotifications = [];
  const readOrderKey = 'chat_widget_orders_read:' + config.orgId + ':' + sessionScope;
  let orderCursor = 0;
  let readOrderCursor = 0;
  let orderPoll;
  let pollingOrders = false;
  let destroyed = false;
  if (config.orderNotificationsEndpoint) {
    try { readOrderCursor = Number(localStorage.getItem(readOrderKey)) || 0; } catch (_) {}
  }
  let commerceSending = false;
  let conversationStatus = 'ai_handling';
  let isTyping = false;
  let websocket = null;
  /** @type {ReturnType<typeof setInterval> | null} */
  let wsPingTimer = null;
  let unreadCount = 0;
  let isWidgetOpen = false;
  let assignedStaffId = null;
  let assignedStaffName = null;
  let lastStaffMessageTime = null;
  let assignmentTime = null;
  const staffResponseTimeout = 3600000;
  // Command tracking (custom / commands only; không còn /gapnhanvien)
  let customerMessageCount = 0;
  /** @type {'ai'|'staff'} */
  let widgetHandlerMode = 'ai';
  /** True when conversation already escalated or was loaded as non-AI */
  let staffEscalateRequested = false;
  /** Dedup: set of AI message IDs that were already rendered via SSE stream */
  const _renderedAiMessageIds = new Set();
  /** True while an SSE AI stream is actively writing to the DOM */
  let _aiStreamActive = false;

  function readStoredHandlerMode() {
    try {
      const v = sessionStorage.getItem(HANDLER_MODE_STORAGE_KEY);
      if (v === 'ai' || v === 'staff') return v;
    } catch (_) {}
    return 'ai';
  }

  function persistHandlerMode(mode) {
    try {
      sessionStorage.setItem(HANDLER_MODE_STORAGE_KEY, mode);
    } catch (_) {}
  }

  function normalizeConversationStatus(raw) {
    if (raw == null || raw === '' || raw === 'none') return 'ai_handling';
    return String(raw).toLowerCase();
  }

  /** Chỉ cập nhật UI + sessionStorage, không gọi API */
  function applyLocalHandlerMode(mode, persist = true) {
    widgetHandlerMode = mode === 'staff' ? 'staff' : 'ai';
    if (persist) persistHandlerMode(widgetHandlerMode);
    updateHandlerToggleUI();
    updateStaffWaitingPanel();
  }

  async function pushHandlingModeToServer(mode) {
    const res = await fetch(`${API_BASE_URL}/chat/handling-mode`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({
        guest_id: guestId,
        org_id: config.orgId,
        mode: mode === 'staff' ? 'staff' : 'ai',
        language: config.language || 'vi',
      }),
    });
    let data = {};
    try {
      data = await res.json();
    } catch (_) {}
    if (!res.ok) {
      throw new Error(data.detail || 'handling-mode failed');
    }
    if (data.success === false && data.staff_unavailable) {
      conversationStatus = normalizeConversationStatus(data.status);
      staffEscalateRequested = false;
      applyLocalHandlerMode('ai', true);
      addSystemMessage(data.message || '');
      updateStatusUI();
      updateStaffHandlerButtonVisibility();
      return data;
    }
    conversationStatus = normalizeConversationStatus(data.status);
    staffEscalateRequested = conversationStatus !== 'ai_handling';
    if (data.staff_id) {
      assignedStaffId = data.staff_id;
      assignedStaffName = data.staff_name || null;
    }
    updateStatusUI(data.staff_name);
    return data;
  }

  /** Người dùng bấm AI / Nhân viên — đồng bộ DB giống dashboard */
  async function setWidgetHandlerModeFromUser(desired) {
    const mode = desired === 'staff' ? 'staff' : 'ai';
    if (mode === widgetHandlerMode) return;
    if (!conversationId) {
      const ok = await startConversation();
      if (!ok) return;
    }
    try {
      const data = await pushHandlingModeToServer(mode);
      if (data && data.success === false) return;
    } catch (_) {
      addSystemMessage(
        (config.language || 'vi') === 'en'
          ? 'Could not switch mode. Please try again.'
          : 'Không thể đổi chế độ xử lý. Vui lòng thử lại.'
      );
      return;
    }
    applyLocalHandlerMode(mode, true);
    updateStaffHandlerButtonVisibility();
  }

  function syncHandlerModeFromConversationStatus() {
    const mode = conversationStatus === 'staff_handling' ? 'staff' : 'ai';
    applyLocalHandlerMode(mode, true);
  }

  function isStaffMode() {
    return widgetHandlerMode === 'staff' || conversationStatus === 'staff_handling';
  }

  function updateHandlerToggleUI() {
    mountPoint.querySelectorAll('[data-action="set-handler"]').forEach((btn) => {
      const v = btn.getAttribute('data-value');
      const active = v === widgetHandlerMode;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function updateStaffWaitingPanel() {
    const el = byId('staff-waiting-panel');
    if (!el) return;
    const show = widgetHandlerMode === 'staff';
    el.hidden = !show;
    el.classList.toggle('show', show);
  }

  function canShowStaffHandlerButton() {
    return true;
  }

  function updateStaffHandlerButtonVisibility() {
    const btn = byId('handler-btn-staff');
    const toggle = byId('handler-mode-toggle');
    const show = canShowStaffHandlerButton();
    if (btn) {
      btn.hidden = !show;
      btn.setAttribute('aria-hidden', show ? 'false' : 'true');
    }
    if (toggle) {
      toggle.classList.toggle('staff-option-available', show);
    }
  }

  /** @type {ReturnType<typeof setTimeout> | null} */
  let proactiveOpenTimerId = null;

  // Widget settings (fetched from API; proactive_chat from GET /settings/widget/public/:id)
  let widgetSettings = {
    org_name: 'AI Assistant',
    org_slug: null,
    welcome_message: null,
    placeholder_text: 'Nhập tin nhắn',
    custom_commands: [],
    theme: null,
    proactive_chat: { enabled: false, delay_seconds: 30, greeting_message: null },
  };

  function normalizeWidgetTheme(rawTheme) {
    const t = rawTheme && typeof rawTheme === 'object' ? rawTheme : {};
    const str = (k, fallback) =>
      typeof t[k] === 'string' && t[k].trim() !== '' ? t[k].trim() : fallback;
    return {
      primary_color:       str('primary_color',       '#1e3a5f'),
      background_theme:    str('background_theme',    'default'),
      ai_bubble_bg:        str('ai_bubble_bg',        '#ffffff'),
      ai_bubble_text:      str('ai_bubble_text',      '#1e293b'),
      customer_bubble_bg:  str('customer_bubble_bg',  ''),   // '' = use primary
      customer_bubble_text:str('customer_bubble_text','#ffffff'),
      staff_bubble_bg:     str('staff_bubble_bg',     '#eff6ff'),
      staff_bubble_text:   str('staff_bubble_text',   '#1e40af'),
    };
  }

  function updateProactiveTeaser() {
    const teaser = byId('chatbot-proactive-teaser');
    const teaserText = byId('chatbot-proactive-teaser-text');
    if (!teaser || !teaserText) return;
    const pc = normalizeProactiveChat(widgetSettings.proactive_chat);
    const msg =
      typeof pc.greeting_message === 'string' && pc.greeting_message.trim() !== ''
        ? pc.greeting_message.trim()
        : '';
    const show = !isWidgetOpen && pc.enabled && msg !== '';
    teaser.hidden = !show;
    if (show) teaserText.textContent = msg;
  }

  function applyThemeStyles() {
    const theme = normalizeWidgetTheme(widgetSettings.theme);
    const mp = mountPoint;

    // Primary / header color
    mp.style.setProperty('--primary', theme.primary_color);
    mp.style.setProperty('--primary-hover', theme.primary_color);
    mp.style.setProperty('--primary-border', `${theme.primary_color}66`);
    mp.style.setProperty('--primary-muted',  `${theme.primary_color}1A`);

    // Bubble colors
    mp.style.setProperty('--bubble-ai-bg',          theme.ai_bubble_bg);
    mp.style.setProperty('--bubble-ai-text',         theme.ai_bubble_text);
    mp.style.setProperty('--bubble-customer-bg',
      theme.customer_bubble_bg !== '' ? theme.customer_bubble_bg : theme.primary_color);
    mp.style.setProperty('--bubble-customer-text',   theme.customer_bubble_text);
    mp.style.setProperty('--bubble-staff-bg',        theme.staff_bubble_bg);
    mp.style.setProperty('--bubble-staff-text',      theme.staff_bubble_text);

    // Chat area background
    const bgMap = {
      default:          '#f8fafc',
      'gradient-blue':  'linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%)',
      'gradient-green': 'linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%)',
      dark:             '#0f172a',
      minimal:          '#f8fafc',
    };
    const bgValue = bgMap[theme.background_theme] || bgMap.default;
    const messages = byId('chatbot-messages');
    const welcome  = byId('welcome-section');
    if (messages) messages.style.background = bgValue;
    if (welcome)  welcome.style.background  = bgValue;
  }

  /** Normalize proactive_chat from API (booleans / strings / missing keys). */
  function normalizeProactiveChat(pc) {
    const o = pc && typeof pc === 'object' ? pc : {};
    const en = o.enabled;
    const enabled = en === true || en === 'true' || en === 1;
    let sec = Number(o.delay_seconds);
    if (!Number.isFinite(sec)) sec = 30;
    sec = Math.min(600, Math.max(5, sec));
    const gm = o.greeting_message;
    const greeting =
      typeof gm === 'string' && gm.trim() !== '' ? gm.trim() : null;
    return { enabled, delay_seconds: sec, greeting_message: greeting };
  }

  async function fetchWidgetSettings() {
    try {
      if (config.orgId) {
        const res = await fetch(`${API_BASE_URL}/settings/widget/public/${encodeURIComponent(String(config.orgId).trim())}`);
        if (!res.ok) {
          if (typeof console !== 'undefined' && console.warn) {
            console.warn('[ChatWidget] Public settings HTTP', res.status, API_BASE_URL);
          }
          return;
        }
        const data = await res.json();
        widgetSettings = { ...widgetSettings, ...data };
        widgetSettings.proactive_chat = normalizeProactiveChat(
          data.proactive_chat != null ? data.proactive_chat : widgetSettings.proactive_chat,
        );
        applyWidgetSettings();
      }
    } catch (e) {
      if (typeof console !== 'undefined' && console.warn) {
        console.warn('[ChatWidget] Public settings fetch failed', e);
      }
    }
  }

  function applyWidgetSettings() {
    // Update organization name in header
    const orgTitle = byId('org-title');
    if (orgTitle && widgetSettings.org_name) {
      orgTitle.textContent = widgetSettings.org_name;
    }

    const inputEl = byId('chatbot-input');
    if (inputEl) {
      const langEn = (config.language || 'vi') === 'en';
      const raw = (widgetSettings.placeholder_text || '').trim();
      // Dùng nguyên văn từ API — không nối thêm hint (tránh trùng "… / để xem lệnh" + "gõ / để lệnh")
      if (raw) {
        inputEl.placeholder = raw;
      } else {
        inputEl.placeholder = langEn ? 'Type a message' : 'Nhập tin nhắn';
      }
      autoResize(inputEl);
    }
    updateStaffHandlerButtonVisibility();
    const welcomeSection = byId('welcome-section');
    const welcomeOrg = byId('welcome-org-name');
    if (welcomeOrg && widgetSettings.org_name) {
      welcomeOrg.textContent = widgetSettings.org_name;
    }
    if (
      welcomeSection &&
      widgetSettings.welcome_message != null &&
      widgetSettings.welcome_message !== ''
    ) {
      const p = byId('welcome-intro');
      if (p) p.textContent = widgetSettings.welcome_message;
    } else if (welcomeSection) {
      const p = byId('welcome-intro');
      const pc = widgetSettings.proactive_chat;
      const g =
        pc && typeof pc.greeting_message === 'string' && pc.greeting_message.trim() !== ''
          ? pc.greeting_message.trim()
          : '';
      if (p && g) p.textContent = g;
    }

    applyThemeStyles();
    updateProactiveTeaser();
    scheduleProactiveAutoOpen();
  }

  function clearProactiveAutoOpenTimer() {
    if (proactiveOpenTimerId) {
      clearTimeout(proactiveOpenTimerId);
      proactiveOpenTimerId = null;
      debugLog('Cleared proactive auto-open timer.');
    }
  }

  /** Auto-open widget after delay (admin: Proactive Chat). */
  function scheduleProactiveAutoOpen() {
    clearProactiveAutoOpenTimer();
    const pc = normalizeProactiveChat(widgetSettings.proactive_chat);
    widgetSettings.proactive_chat = pc;
    if (!pc.enabled) {
      debugLog('Proactive auto-open disabled.');
      return;
    }
    if (isWidgetOpen) {
      debugLog('Skip proactive auto-open because widget is already open.');
      return;
    }
    const sec = pc.delay_seconds;
    const startedAt = Date.now();
    debugLog(`Scheduling proactive auto-open in ${sec}s.`);
    proactiveOpenTimerId = setTimeout(() => {
      proactiveOpenTimerId = null;
      const waitedMs = Date.now() - startedAt;
      if (!isWidgetOpen) {
        debugLog(`Auto-opening widget after ${Math.round(waitedMs / 1000)}s.`);
        open();
      } else {
        debugLog(`Timer fired after ${Math.round(waitedMs / 1000)}s but widget already open.`);
      }
    }, sec * 1000);
  }

  function createCommandSuggestionsUI() {
    if (byId('command-suggestions')) return;
    const inputWrapper = mountPoint.querySelector('.chatbot-input .input-wrapper');
    if (!inputWrapper) return;
    const suggestionsDiv = document.createElement('div');
    suggestionsDiv.id = 'command-suggestions';
    suggestionsDiv.className = 'command-suggestions';
    suggestionsDiv.style.cssText =
      'display:none;position:absolute;bottom:100%;left:0;right:0;margin-bottom:8px;background:white;border:1px solid #e2e8f0;border-radius:12px;box-shadow:0 4px 12px rgba(0,0,0,0.1);max-height:200px;overflow-y:auto;z-index:9999;';
    const wrap = inputWrapper.parentElement;
    if (wrap) {
      wrap.style.position = 'relative';
      wrap.insertBefore(suggestionsDiv, inputWrapper);
    } else {
      inputWrapper.style.position = 'relative';
      inputWrapper.appendChild(suggestionsDiv);
    }
  }

  function getAvailableCommands() {
    const commands = [];
    if (
      Array.isArray(widgetSettings.custom_commands) &&
      widgetSettings.custom_commands.length > 0
    ) {
      for (const cmd of widgetSettings.custom_commands) {
        commands.push({
          name: cmd.name.startsWith('/') ? cmd.name : '/' + cmd.name,
          label: cmd.label,
          message: cmd.message,
          type: 'custom',
          disabled: false,
        });
      }
    }
    return commands;
  }

  function showCommandSuggestions(filter = '') {
    const suggestionsEl = byId('command-suggestions');
    if (!suggestionsEl) return;
    const commands = getAvailableCommands();
    const term = (filter && filter.length > 1 ? filter.slice(1) : '').toLowerCase();
    const filtered = term
      ? commands.filter((c) => c.name.toLowerCase().replace(/^\//, '').includes(term))
      : commands;
    if (filtered.length === 0) {
      suggestionsEl.style.display = 'none';
      return;
    }
    suggestionsEl.innerHTML = filtered
      .map((cmd) => {
        const dis = cmd.disabled ? 'true' : '';
        const opacity = cmd.disabled ? '0.6' : '1';
        return `<div class="command-item" data-command="${escapeHtml(cmd.name)}" data-type="${cmd.type}" data-disabled="${dis}" ${cmd.message ? `data-message="${escapeHtml(cmd.message)}"` : ''} style="padding:10px 14px;cursor:${cmd.disabled ? 'default' : 'pointer'};border-bottom:1px solid #f1f5f9;transition:background 0.15s;opacity:${opacity}">
        <div style="font-weight:500;color:#6366f1;font-size:13px;">${escapeHtml(cmd.name)}</div>
        <div style="font-size:12px;color:#64748b;">${escapeHtml(cmd.label)}</div>
      </div>`;
      })
      .join('');
    suggestionsEl.querySelectorAll('.command-item').forEach((item) => {
      const disabled = item.getAttribute('data-disabled') === 'true';
      if (!disabled) {
        item.addEventListener('mouseenter', () => {
          item.style.background = '#f8fafc';
        });
        item.addEventListener('mouseleave', () => {
          item.style.background = '';
        });
        item.addEventListener('mousedown', (ev) => {
          ev.preventDefault();
        });
        item.addEventListener('click', () => {
          selectCommand(
            item.getAttribute('data-command'),
            item.getAttribute('data-type'),
            item.getAttribute('data-message')
          );
        });
      }
    });
    suggestionsEl.style.display = 'block';
  }

  function hideCommandSuggestions() {
    const suggestionsEl = byId('command-suggestions');
    if (suggestionsEl) suggestionsEl.style.display = 'none';
  }

  function selectCommand(cmdName, cmdType, cmdMessage) {
    const input = byId('chatbot-input');
    if (!input) return;
    if (cmdType === 'custom' && cmdMessage) {
      input.value = cmdMessage;
      hideCommandSuggestions();
      input.focus({ preventScroll: true });
      sendMessage();
    } else {
      input.value = cmdName;
      hideCommandSuggestions();
      input.focus({ preventScroll: true });
    }
  }

  function handleInputChange(e) {
    const value = (e && e.target ? e.target.value : '') || '';
    if (value.startsWith('/')) {
      createCommandSuggestionsUI();
      showCommandSuggestions(value);
    } else {
      hideCommandSuggestions();
    }
  }

  async function init() {
    if (!guestId) {
      guestId = generateUUID();
      setGuestId(guestId, sessionScope);
    }
    createCommandSuggestionsUI();
    if (config.orderNotificationsEndpoint) {
      void refreshOrderNotifications();
      orderPoll = setInterval(refreshOrderNotifications, 3000);
    }
    await fetchWidgetSettings();
    void loadMarked(); // Preload marked.js
  }

  function authHeaders() {
    const h = { 'Content-Type': 'application/json' };
    if (config.token) h['Authorization'] = 'Bearer ' + config.token;
    return h;
  }

  function open() {
    clearProactiveAutoOpenTimer();
    const container = byId('chatbot-widget-container');
    const button = byId('chatbot-widget-button');
    const chatIcon = byId('chat-icon');
    const closeIcon = byId('close-icon');
    if (!container || !button) return;
    container.classList.add('open');
    container.setAttribute('aria-hidden', 'false');
    button.classList.add('open');
    if (chatIcon) chatIcon.style.display = 'none';
    if (closeIcon) closeIcon.style.display = 'block';
    isWidgetOpen = true;
    updateProactiveTeaser();
    unreadCount = 0;
    markOrderNotificationsRead();
    updateNotificationBadge();
    loadConversation().then(() => {
      const input = byId('chatbot-input');
      if (input) {
        autoResize(input);
        input.focus({ preventScroll: true });
      }
    });
  }

  function close() {
    const container = byId('chatbot-widget-container');
    const button = byId('chatbot-widget-button');
    const chatIcon = byId('chat-icon');
    const closeIcon = byId('close-icon');
    if (!container || !button) return;
    container.classList.remove('open');
    container.setAttribute('aria-hidden', 'true');
    button.classList.remove('open');
    if (chatIcon) chatIcon.style.display = 'block';
    if (closeIcon) closeIcon.style.display = 'none';
    isWidgetOpen = false;
    updateProactiveTeaser();
  }

  function toggle() {
    const container = byId('chatbot-widget-container');
    if (container && container.classList.contains('open')) close();
    else open();
  }

  let loadingConversation = null;

  function loadConversation() {
    loadingConversation ??= restoreConversation().finally(() => { loadingConversation = null; });
    return loadingConversation;
  }

  async function restoreConversation() {
    try {
      if (!guestId) {
        debugLog('loadConversation: guestId chưa có, bỏ qua');
        return;
      }
      const orgParam =
        config.orgId != null && String(config.orgId).trim() !== ''
          ? `&org_id=${encodeURIComponent(String(config.orgId).trim())}`
          : '';
      debugLog('loadConversation: gọi API history', { guestId, orgParam });
      const [data] = await Promise.all([
        fetch(`${API_BASE_URL}/chat/history?guest_id=${encodeURIComponent(guestId)}${orgParam}`, {
          headers: authHeaders(),
        }).then(res => res.ok ? res.json() : null).catch(() => null),
        restoreCommerceHistory(),
      ]);
      if (!data && !privateMessages.length && !orderNotifications.length) throw new Error('Không tải được lịch sử hội thoại.');
      debugLog('loadConversation: nhận data', {
        conversation_id: data?.conversation_id,
        messageCount: data?.messages?.length ?? 0,
        status: data?.status,
      });
      const history = Array.isArray(data?.messages) ? data.messages : [];
      if (data) {
        conversationId = data.conversation_id || null;
        conversationStatus = normalizeConversationStatus(data.status);
        staffEscalateRequested = conversationStatus !== 'ai_handling';
        setConversationId(conversationId, sessionScope);
      }
      if (history.length || privateMessages.length || orderNotifications.length) {
        const welcome = byId('welcome-section');
        if (welcome) welcome.style.display = 'none';
        // Xóa messages cũ (cả .message lẫn .staff-assignment-card)
        const messagesEl = byId('chatbot-messages');
        const previousMessages = messagesEl?.querySelectorAll('.message, .staff-assignment-card');
        const followLatest = !previousMessages?.length || isNearLatest(messagesEl);
        const previousTop = messagesEl?.scrollTop ?? 0;
        previousMessages?.forEach((message) => message.remove());
        assignedStaffId = null;
        assignedStaffName = null;
        lastStaffMessageTime = null;
        assignmentTime = null;
        customerMessageCount = 0;
        let staffName = null;
        const messages = privateMessages.length || orderNotifications.length
          ? [...history, ...privateMessages, ...orderNotifications].sort((a, b) => a.created_at.localeCompare(b.created_at))
          : history;
        for (const msg of messages) {
          if (msg.orderNotification) {
            renderOrderNotification(msg, false);
            continue;
          }
          if (msg.local) {
            renderCommerceMessage(msg, false);
            if (msg.sender === 'customer') customerMessageCount++;
            continue;
          }
          if (msg.metadata && msg.metadata.type === 'staff_assignment') {
            staffName = msg.metadata.staff_name;
            assignedStaffId = msg.metadata.staff_id;
            assignedStaffName = staffName;
            assignmentTime = new Date(msg.created_at).getTime();
            lastStaffMessageTime = null;
            addStaffAssignmentMessage(msg.content, msg.metadata.staff_name, msg.created_at, false);
          } else {
            if (msg.sender === 'customer') customerMessageCount++;
            if (msg.sender === 'staff') {
              const t = new Date(msg.created_at).getTime();
              if (!lastStaffMessageTime || t > lastStaffMessageTime) lastStaffMessageTime = t;
            }
            if (
              msg.sender === 'system' &&
              (msg.content || '').trim() === CONNECTING_MSG &&
              assignedStaffId
            )
              continue;
            addMessageToUI(msg.sender, msg.content, msg.created_at, false);
          }
        }
        updateStatusUI(staffName);
        if (followLatest) showLatest(messagesEl);
        else if (messagesEl) messagesEl.scrollTop = previousTop;
      } else {
        debugLog('loadConversation: không có hội thoại cũ → hiện welcome screen');
        const welcome = byId('welcome-section');
        if (welcome) welcome.style.display = 'block';
        customerMessageCount = 0;
        assignedStaffId = null;
        assignedStaffName = null;
        lastStaffMessageTime = null;
        assignmentTime = null;
      }
      if (conversationId) {
        connectWebSocket();
        syncHandlerModeFromConversationStatus();
      }
      updateStaffHandlerButtonVisibility();
    } catch (err) {
      debugLog('loadConversation: lỗi', err && (err.message || err));
      const welcome = byId('welcome-section');
      if (welcome) welcome.style.display = 'block';
      customerMessageCount = 0;
      staffEscalateRequested = false;
      assignedStaffId = null;
      assignedStaffName = null;
      lastStaffMessageTime = null;
      assignmentTime = null;
      updateStaffHandlerButtonVisibility();
    }
  }

  function markOrderNotificationsRead() {
    if (!config.orderNotificationsEndpoint || orderCursor <= readOrderCursor) return;
    readOrderCursor = orderCursor;
    try { localStorage.setItem(readOrderKey, String(readOrderCursor)); } catch (_) {}
  }

  function renderOrderNotification(notification, animate = true) {
    const messages = byId('chatbot-messages');
    const followLatest = animate && isNearLatest(messages);
    const bubble = addMessageToUI('ai', notification.content, notification.created_at, animate, true, false)
      ?.querySelector('.bubble');
    if (!bubble) return;
    const link = document.createElement('a');
    link.href = '/#orders';
    link.textContent = 'Xem đơn hàng';
    link.addEventListener('click', close);
    bubble.append(document.createElement('br'), link);
    if (followLatest) showLatest(messages);
  }

  async function refreshOrderNotifications() {
    if (pollingOrders || destroyed || !sessionScope) return;
    pollingOrders = true;
    try {
      const url = new URL(config.orderNotificationsEndpoint, window.location.origin);
      if (url.origin !== window.location.origin) return;
      let more;
      do {
        url.searchParams.set('scope', sessionScope);
        url.searchParams.set('after', String(orderCursor));
        const response = await fetch(url, { credentials: 'same-origin', signal: AbortSignal.timeout(5000) });
        if (!response.ok || destroyed) return;
        const batch = await response.json();
        if (destroyed || !Array.isArray(batch.messages) || !Number.isSafeInteger(batch.cursor)) return;
        for (const row of batch.messages) {
          const notification = { ...row, orderNotification: true };
          orderNotifications.push(notification);
          if (!loadingConversation) renderOrderNotification(notification);
          if (!isWidgetOpen && row.id > readOrderCursor) unreadCount++;
        }
        more = batch.more && batch.cursor > orderCursor;
        orderCursor = batch.cursor;
      } while (more && !destroyed);
      if (isWidgetOpen) markOrderNotificationsRead();
      updateNotificationBadge();
    } catch (error) {
      debugLog('order notifications', error.message);
    } finally {
      pollingOrders = false;
    }
  }

  async function startConversation() {
    try {
      const res = await fetch(`${API_BASE_URL}/chat/start`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ guest_id: guestId, channel: 'widget', org_id: config.orgId }),
      });
      const data = await res.json();
      if (!res.ok || !data.conversation_id) throw new Error(`HTTP ${res.status}`);
      conversationId = data.conversation_id;
      conversationStatus = normalizeConversationStatus(data.status);
      staffEscalateRequested = conversationStatus !== 'ai_handling';
      setConversationId(conversationId, sessionScope);
      const welcome = byId('welcome-section');
      if (welcome) welcome.style.display = 'none';

      // If this is a brand-new conversation and backend returned a greeting,
      // render it immediately as the first bot bubble (before WS connects).
      if (data.is_new && data.greeting_message && data.greeting_message.trim()) {
        addMessageToUI('ai', data.greeting_message, new Date().toISOString(), true);
      }

      connectWebSocket();
      syncHandlerModeFromConversationStatus();
      return true;
    } catch (_) {
      addSystemMessage('Xin lỗi, không thể kết nối. Vui lòng thử lại sau.');
      return false;
    }
  }

  function connectWebSocket() {
    if (!conversationId) return;
    if (websocket && (websocket.readyState === WebSocket.OPEN || websocket.readyState === WebSocket.CONNECTING)) {
      return;
    }
    try {
      if (wsPingTimer) {
        clearInterval(wsPingTimer);
        wsPingTimer = null;
      }
      try {
        if (websocket) websocket.close();
      } catch (_) {}
      websocket = null;
      const url = `${WS_BASE_URL}/chat/ws/${conversationId}`;
      websocket = new WebSocket(url);
      websocket.onopen = () => {
        wsPingTimer = setInterval(() => {
          try {
            if (websocket && websocket.readyState === WebSocket.OPEN) {
              websocket.send(JSON.stringify({ type: 'ping' }));
            }
          } catch (_) {}
        }, 25000);
      };
      websocket.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data);
          handleWebSocketMessage(data);
        } catch (err) {
          console.warn('[widget-ws] onmessage parse/handle', err);
        }
      };
      websocket.onclose = () => {
        if (wsPingTimer) {
          clearInterval(wsPingTimer);
          wsPingTimer = null;
        }
        websocket = null;
        if (conversationId && isWidgetOpen) setTimeout(connectWebSocket, 3000);
      };
      websocket.onerror = () => {};
    } catch (_) {}
  }

  function handleWebSocketMessage(data) {
    switch (data.type) {
      case 'connected':
      case 'pong':
        break;
      case 'new_message':
        if (!data.message || typeof data.message !== 'object') break;
        if (data.message.metadata?.type === 'storefront_event') break;
        if (data.message.sender === 'customer') break;
        if (data.message.metadata && data.message.metadata.type === 'staff_assignment') {
          const sn = data.message.metadata.staff_name;
          const sid = data.message.metadata.staff_id;
          assignedStaffId = sid;
          assignedStaffName = sn;
          assignmentTime = new Date(data.message.created_at).getTime();
          lastStaffMessageTime = null;
          addStaffAssignmentMessage(data.message.content, sn, data.message.created_at);
          conversationStatus = 'staff_handling';
          syncHandlerModeFromConversationStatus();
          updateStatusUI(sn);
          updateStaffHandlerButtonVisibility();
        } else if (data.message.sender === 'staff') {
          lastStaffMessageTime = new Date(data.message.created_at).getTime();
          addMessageToUI(data.message.sender, data.message.content, data.message.created_at);
        } else {
          if (isStaffMode() && data.message.sender === 'ai') break;
          // Skip AI messages already rendered by SSE stream (dedup guard)
          const msgId = data.message.id || data.message.message_id;
          if (_aiStreamActive || (msgId && _renderedAiMessageIds.has(msgId))) break;
          addMessageToUI(data.message.sender, data.message.content, data.message.created_at);
        }
        if (!isWidgetOpen) {
          unreadCount++;
          updateNotificationBadge();
        }
        break;
      case 'staff_assigned':
        conversationStatus = 'staff_handling';
        syncHandlerModeFromConversationStatus();
        const staffName =
          data.staff_name ||
          (data.message && data.message.metadata && data.message.metadata.staff_name);
        const staffId = data.message && data.message.metadata && data.message.metadata.staff_id;
        assignedStaffId = staffId;
        assignedStaffName = staffName;
        lastStaffMessageTime = null;
        addStaffAssignmentMessage(
          (data.message && data.message.content) || '',
          staffName,
          data.message && data.message.created_at
        );
        updateStatusUI(staffName);
        updateStaffHandlerButtonVisibility();
        if (!isWidgetOpen) {
          unreadCount++;
          updateNotificationBadge();
        }
        if (isWidgetOpen) loadConversation();
        break;
      case 'status_change':
        conversationStatus = normalizeConversationStatus(data.status || conversationStatus);
        staffEscalateRequested = conversationStatus !== 'ai_handling';
        syncHandlerModeFromConversationStatus();
        updateStatusUI(data.staff_name);
        updateStaffHandlerButtonVisibility();
        if (data.message) {
          const isConn = (data.message || '').trim() === CONNECTING_MSG;
          if (!isConn || !assignedStaffId) addSystemMessage(data.message);
        }
        break;
      default:
        break;
    }
  }

  function commerceLink(item) {
    if (typeof item?.url !== 'string' || typeof item.label !== 'string') return null;
    try {
      const url = new URL(item.url, window.location.origin);
      if (url.origin !== window.location.origin || !['http:', 'https:'].includes(url.protocol)) return null;
      const link = document.createElement('a');
      link.href = url.href;
      link.textContent = item.label;
      link.addEventListener('click', close);
      return link;
    } catch {
      return null;
    }
  }

  function renderCommerceList(bubble, presentation) {
    const inlineLinks = new Set();
    if (!Array.isArray(presentation?.items) || !presentation.items.length ||
        presentation.items.some(item => typeof item?.title !== 'string' || !Array.isArray(item.details))) {
      return inlineLinks;
    }

    const block = document.createElement('div');
    block.className = 'commerce-list-block';
    function appendParagraph(value) {
      if (typeof value !== 'string' || !value.trim()) return;
      const paragraph = document.createElement('p');
      paragraph.textContent = value;
      block.append(paragraph);
    }
    appendParagraph(presentation.intro);
    const list = document.createElement(presentation.numbered ? 'ol' : 'ul');
    list.className = 'commerce-list';
    if (!presentation.numbered) list.classList.add('commerce-list-plain');
    for (const item of presentation.items) {
      const entry = document.createElement('li');
      const title = document.createElement('strong');
      title.className = 'commerce-list-title';
      title.textContent = item.title;
      entry.append(title);
      for (const detail of item.details) {
        if (typeof detail !== 'string' || !detail.trim()) continue;
        const line = document.createElement('span');
        line.className = 'commerce-list-detail';
        line.textContent = detail;
        entry.append(line);
      }
      const link = commerceLink(item.link);
      if (link) {
        link.className = 'commerce-list-link';
        entry.append(link);
        inlineLinks.add(link.href);
      }
      list.append(entry);
    }
    block.append(list);
    appendParagraph(presentation.footer);
    bubble.replaceChildren(block);
    return inlineLinks;
  }

  function renderCommerceMessage(message, animate = true) {
    const messages = byId('chatbot-messages');
    const followLatest = animate && isNearLatest(messages);
    const element = addMessageToUI(message.sender, message.content, message.created_at, animate, true, false);
    const bubble = element?.querySelector('.bubble');
    if (!bubble) return;
    const inlineLinks = renderCommerceList(bubble, message.presentation);
    bubble.closest('.message')?.parentElement?.querySelector('.commerce-actions')?.remove();
    if (message === privateMessages.at(-1) && !isStaffMode() && Array.isArray(message.actions) && message.actions.length) {
      const actions = document.createElement('div');
      actions.className = 'commerce-actions';
      for (const item of message.actions) {
        if (typeof item.label !== 'string' || typeof item.message !== 'string') continue;
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = item.label;
        button.addEventListener('click', async () => {
          if (!actions.isConnected || commerceSending || isStaffMode()) return;
          const buttons = actions.querySelectorAll('button');
          buttons.forEach(control => { control.disabled = true; });
          try {
            await sendMessage(item.message);
          } finally {
            if (actions.isConnected) buttons.forEach(control => { control.disabled = false; });
            else byId('chatbot-input')?.focus({ preventScroll: true });
          }
        });
        actions.append(button);
      }
      if (actions.childElementCount) {
        bubble.append(actions);
      }
    }
    for (const item of message.links || (message.link ? [message.link] : [])) {
      const link = commerceLink(item);
      if (link && !inlineLinks.has(link.href)) bubble.append(document.createElement('br'), link);
    }
    if (message.qr) {
      const url = new URL(message.qr, window.location.origin);
      if (url.origin === window.location.origin) {
        const qr = document.createElement('img');
        qr.src = url.href;
        qr.alt = 'Mã QR thanh toán mô phỏng';
        qr.addEventListener('error', () => qr.remove(), { once: true });
        bubble.append(qr);
      }
    }
    if (followLatest) showLatest(messages);
  }

  async function restoreCommerceHistory() {
    if (!config.commerceHistoryEndpoint || !sessionScope) return;
    try {
      const url = new URL(config.commerceHistoryEndpoint, window.location.origin);
      if (url.origin !== window.location.origin) return;
      url.searchParams.set('scope', sessionScope);
      const response = await fetch(url, { credentials: 'same-origin' });
      if (!response.ok) return;
      const { messages } = await response.json();
      if (!Array.isArray(messages)) return;
      privateMessages = messages.map(message => ({ ...message, local: true }));
    } catch (error) {
      debugLog('restoreCommerceHistory: lỗi', error.message);
    }
  }

  async function tryCommerceMessage(content) {
    if (!config.commerceEndpoint) return false;
    const url = new URL(config.commerceEndpoint, window.location.origin);
    if (url.origin !== window.location.origin) throw new Error('Địa chỉ cửa hàng không hợp lệ.');
    const response = await fetch(url, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, scope: sessionScope, guest_id: guestId, conversation_id: conversationId }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Cửa hàng gặp lỗi. Vui lòng thử lại.');
    if (result.handler === 'staff') {
      conversationStatus = 'staff_handling';
      syncHandlerModeFromConversationStatus();
      updateStatusUI();
      return false;
    }
    if (!result.handled) return false;

    const createdAt = new Date().toISOString();
    const messages = [
      { local: true, sender: 'customer', content, created_at: createdAt },
      {
        local: true, sender: 'ai', content: result.text, link: result.link, links: result.links,
        presentation: result.presentation, qr: result.qr, actions: result.actions, created_at: createdAt,
      },
    ];
    for (const message of messages) {
      privateMessages.push(message);
      renderCommerceMessage(message);
    }
    customerMessageCount++;
    updateStaffHandlerButtonVisibility();
    return true;
  }

  async function sendMessage(actionMessage) {
    const input = byId('chatbot-input');
    if (!input) return;
    const message = (actionMessage ?? input.value ?? '').trim();
    if (!message || commerceSending || (actionMessage && isStaffMode())) return;

    if (config.commerceEndpoint && !isStaffMode()) {
      commerceSending = true;
      try {
        await loadingConversation;
        if (!conversationId && config.commerceHistoryEndpoint) await startConversation();
        if (!guestId) {
          guestId = generateUUID();
          setGuestId(guestId, sessionScope);
        }
        if (!isStaffMode() && await tryCommerceMessage(message)) {
          if (!actionMessage && input.value.trim() === message) input.value = '';
          autoResize(input);
          return;
        }
      } catch (error) {
        addSystemMessage(error.message || 'Không kết nối được với cửa hàng. Vui lòng thử lại.');
        return;
      } finally {
        commerceSending = false;
      }
    }

    if (actionMessage) {
      addSystemMessage('Lựa chọn này không còn khả dụng. Vui lòng tiếp tục phiên đặt hàng hiện tại.');
      return;
    }
    await loadingConversation;
    if (!conversationId) {
      const ok = await startConversation();
      if (!ok) return;
    }
    input.value = '';
    autoResize(input);
    addMessageToUI('customer', message);
    customerMessageCount++;
    updateStaffHandlerButtonVisibility();

    if (isStaffMode()) {
      await sendStaffModeMessage(message);
      return;
    }

    // Use streaming endpoint for AI responses
    if (conversationStatus === 'ai_handling') {
      await sendMessageWithStreaming(message);
    } else {
      // Non-streaming for staff handling
      showTyping();
      try {
        const res = await fetch(`${API_BASE_URL}/chat/message`, {
          method: 'POST',
          headers: authHeaders(),
          body: JSON.stringify({ guest_id: guestId, content: message, org_id: config.orgId }),
        });
        const data = await res.json();
        hideTyping();
        conversationStatus = normalizeConversationStatus(
          data.conversation_status || conversationStatus
        );
        staffEscalateRequested = conversationStatus !== 'ai_handling';
        syncHandlerModeFromConversationStatus();
        updateStatusUI();
        if (data.message && data.message.sender !== 'customer') {
          addMessageToUI(data.message.sender, data.message.content, data.message.created_at);
        }
        if (data.escalated && !assignedStaffId) addSystemMessage(CONNECTING_MSG);
      } catch (_) {
        hideTyping();
        addSystemMessage('Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.');
      }
    }
  }

  async function sendStaffModeMessage(messageText) {
    if (conversationStatus === 'ai_handling') {
      const data = await pushHandlingModeToServer('staff');
      if (!data || data.success === false) return;
    }

    await sendMessageWithStreaming(messageText, {
      widget_handler_mode: 'staff',
      language: config.language || 'vi',
    });
    updateStaffHandlerButtonVisibility();
  }

  // Streaming message handler using SSE
  async function sendMessageWithStreaming(message, streamExtra) {
    const messagesContainer = byId('chatbot-messages');
    if (!messagesContainer) return;

    const extra =
      streamExtra && typeof streamExtra === 'object' && !Array.isArray(streamExtra) ? streamExtra : {};

    let div = null;
    let bubble = null;
    let fullContent = '';

    if (extra.widget_handler_mode !== 'staff') showTyping();

    try {
      const response = await fetch(`${API_BASE_URL}/chat/message-stream`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({
          guest_id: guestId,
          content: message,
          org_id: config.orgId,
          ...extra,
        }),
      });

      if (!response.ok) {
        throw new Error('Stream request failed');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              const followLatest = isNearLatest(messagesContainer);
              hideTyping();
              if (isStaffMode() && ['content', 'info', 'error'].includes(data.type)) continue;

              if (data.type === 'debounced') {
                /* Merged server-side; AI sẽ tới qua WebSocket new_message */
                _aiStreamActive = false;
                return;
              }

              if (!div && ['content', 'error', 'info'].includes(data.type)) {
                div = document.createElement('div');
                div.className = 'message ai';
                div.innerHTML =
                  '<span class="sender-label">AI Assistant</span><div class="bubble streaming-bubble"></div>';
                messagesContainer.appendChild(div);
                bubble = div.querySelector('.bubble');
              }

              if (data.type === 'content') {
                _aiStreamActive = true;
                fullContent += data.text;
                bubble.innerHTML = parseMarkdown(fullContent);
              } else if (data.type === 'done') {
                _aiStreamActive = false;
                if (data.message_id) _renderedAiMessageIds.add(data.message_id);
                if (!div) return;
                bubble.classList.remove('streaming-bubble');
                const timestamp = document.createElement('span');
                timestamp.className = 'time';
                timestamp.textContent = formatTime(new Date().toISOString());
                div.append(timestamp);
              } else if (data.type === 'error') {
                _aiStreamActive = false;
                bubble.textContent = data.text || 'Có lỗi xảy ra.';
              } else if (data.type === 'info') {
                bubble.textContent = data.text;
              }
              if (followLatest) showLatest(messagesContainer);
            } catch (_) {}
          }
        }
      }
      hideTyping(); // just in case
    } catch (e) {
      hideTyping();
      _aiStreamActive = false;
      if (isStaffMode()) {
        addSystemMessage('Chưa gửi được tin nhắn đến nhân viên. Vui lòng thử lại.');
        return;
      }
      if (bubble) bubble.textContent = 'Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.';
      else if (messagesContainer) {
        const errDiv = document.createElement('div');
        errDiv.className = 'message ai';
        errDiv.innerHTML =
          '<span class="sender-label">AI Assistant</span><div class="bubble">Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.</div>';
        messagesContainer.appendChild(errDiv);
      }
    }
  }

  function sendQuickMessage(message) {
    const input = byId('chatbot-input');
    if (input) input.value = message;
    sendMessage();
  }

  function looksLikeChatImageUrlForWidget(url) {
    if (!url || typeof url !== 'string') return false;
    const s = url.toLowerCase();
    if (s.includes('fbcdn.net')) return true;
    if (s.includes('cloudinary.com')) return true;
    return /\.(jpg|jpeg|png|gif|webp|bmp)(\?|#|$)/i.test(url);
  }

  function extractImageUrlsFromPlainText(text) {
    if (!text || typeof text !== 'string') return [];
    const seen = [];
    const add = (u) => {
      const x = (u || '').trim();
      if (!x || seen.includes(x)) return;
      if (!/^https:\/\//i.test(x)) return;
      if (!looksLikeChatImageUrlForWidget(x)) return;
      seen.push(x);
    };
    let m;
    const fb = /https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi;
    while ((m = fb.exec(text)) !== null) add(m[0]);
    const cl = /https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi;
    while ((m = cl.exec(text)) !== null) add(m[0]);
    return seen;
  }

  function stripEmbeddedImageLikeUrls(s) {
    let out = s;
    out = out.replace(/!\[[^\]]*\]\([^)]+\)/g, '');
    out = out.replace(/https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi, '');
    out = out.replace(/https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi, '');
    out = out.replace(
      /https?:\/\/[^\s]+\.(jpg|jpeg|png|gif|webp|bmp)(\?[^\s]*)?/gi,
      '',
    );
    return out.replace(/[ \t]{2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  }

  function stripImagePartsFromPlainText(text) {
    if (!text || typeof text !== 'string') return '';
    const lines = text.split('\n');
    const kept = [];
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const t = line.trim();
      const lab = t.match(/^\[[^\]]+\]\s+(https?:\/\/\S+)/i);
      if (lab && looksLikeChatImageUrlForWidget(lab[1])) continue;
      if (/^https?:\/\/[^\s]*\.fbcdn\.net[^\s]*$/i.test(t)) continue;
      kept.push(line);
    }
    let s = kept.join('\n').trim();
    s = s.replace(/!\[[^\]]*\]\([^)]+\)/g, '').trim();
    s = stripEmbeddedImageLikeUrls(s);
    return s;
  }

  function buildCustomerBubbleHtml(content) {
    const raw = content != null ? String(content) : '';
    const urls = extractImageUrlsFromPlainText(raw);
    const textOnly = stripImagePartsFromPlainText(raw);
    const parts = [];
    for (let j = 0; j < urls.length; j++) {
      parts.push(
        '<img src="' +
          escapeHtml(urls[j]) +
          '" alt="" class="widget-inline-img" loading="lazy" referrerpolicy="no-referrer" />'
      );
    }
    if (textOnly) {
      parts.push(
        '<span class="widget-customer-text">' +
          escapeHtml(textOnly).replace(/\n/g, '<br/>') +
          '</span>'
      );
    }
    if (parts.length) return parts.join('');
    return escapeHtml(raw);
  }

  function addMessageToUI(sender, content, timestamp, animate = true, plainText = false, scroll = animate) {
    const messagesContainer = byId('chatbot-messages');
    const welcome = byId('welcome-section');
    if (!messagesContainer) return;
    const followLatest = scroll && isNearLatest(messagesContainer);
    if (welcome) welcome.style.display = 'none';
    const div = document.createElement('div');
    div.className = `message ${sender}`;
    if (!animate) div.style.animation = 'none';
    let senderLabel = '';
    if (sender === 'ai') senderLabel = '<span class="sender-label">AI Assistant</span>';
    else if (sender === 'staff') senderLabel = '<span class="sender-label">Nhân viên hỗ trợ</span>';
    const time = timestamp ? formatTime(timestamp) : formatTime(new Date().toISOString());

    // Use markdown for AI; customer plain text may embed [Anh]/[Ảnh] + fbcdn URLs → render <img>
    const isAI = sender === 'ai';
    let bubbleContent;
    if (plainText) bubbleContent = escapeHtml(content).replace(/\n/g, '<br>');
    else if (isAI) bubbleContent = parseMarkdown(content);
    else if (sender === 'customer') bubbleContent = buildCustomerBubbleHtml(content);
    else bubbleContent = escapeHtml(content);

    div.innerHTML = `${senderLabel}<div class="bubble">${bubbleContent}</div><span class="time">${time}</span>`;
    messagesContainer.appendChild(div);
    if (followLatest) showLatest(messagesContainer);
    return div;
  }

  function removeConnectingSystemMessage() {
    const container = byId('chatbot-messages');
    if (!container) return;
    container.querySelectorAll('.message.system').forEach((el) => {
      const b = el.querySelector('.bubble');
      if (b && b.textContent.trim() === CONNECTING_MSG) el.remove();
    });
  }

  function addStaffAssignmentMessage(content, staffName, timestamp, scroll = true) {
    const messagesContainer = byId('chatbot-messages');
    const followLatest = scroll && isNearLatest(messagesContainer);
    removeConnectingSystemMessage();
    const welcome = byId('welcome-section');
    if (!messagesContainer) return;
    if (welcome) welcome.style.display = 'none';

    const div = document.createElement('div');
    div.className = 'staff-assignment-card';
    const time = timestamp ? formatTime(timestamp) : formatTime(new Date().toISOString());
    const name = staffName || 'Nhân viên hỗ trợ';

    // Icons
    const userIcon =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="8" r="5"/></svg>';
    const checkIcon =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>';
    const clockIcon =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';

    div.innerHTML = `
      <div class="staff-header">
        <div class="staff-avatar">${userIcon}</div>
        <div class="staff-info">
          <div class="staff-title">${checkIcon} Nhân viên hỗ trợ đã được gán</div>
          <div class="staff-name">${escapeHtml(name)}</div>
        </div>
      </div>
      ${content ? `<div class="staff-message">${escapeHtml(content)}</div>` : ''}
      <div class="staff-time">${clockIcon} ${time}</div>
    `;
    messagesContainer.appendChild(div);
    if (followLatest) showLatest(messagesContainer);
  }

  function addSystemMessage(content) {
    addMessageToUI('system', content);
  }

  function showTyping() {
    if (isTyping) return;
    isTyping = true;
    const messagesContainer = byId('chatbot-messages');
    if (!messagesContainer) return;
    const followLatest = isNearLatest(messagesContainer);
    const div = document.createElement('div');
    div.className = 'message bot';
    div.id = 'typing-indicator';
    const ind = document.createElement('div');
    ind.className = 'typing-indicator';
    ind.innerHTML = '<span></span><span></span><span></span>';
    div.appendChild(ind);
    messagesContainer.appendChild(div);
    if (followLatest) showLatest(messagesContainer);
  }

  function hideTyping() {
    const el = byId('typing-indicator');
    if (el) el.remove();
    isTyping = false;
  }

  let currentStaffName = null;
  function updateStatusUI(staffName) {
    if (staffName) currentStaffName = staffName;
    const avatarStatus = byId('avatar-status');
    const statusText = byId('status-text');
    const statusBanner = byId('status-banner');
    const bannerText = byId('banner-text');
    const langEn = (config.language || 'vi') === 'en';
    if (!avatarStatus || !statusBanner) return;
    avatarStatus.className = 'avatar-status';
    statusBanner.className = 'status-banner';
    if (statusText) {
      statusText.classList.remove('status-online-label', 'status-muted');
    }
    switch (conversationStatus) {
      case 'ai_handling':
        if (statusText) {
          statusText.textContent = langEn ? 'ONLINE' : 'TRỰC TUYẾN';
          statusText.classList.add('status-online-label');
        }
        statusBanner.classList.remove('show');
        currentStaffName = null;
        break;
      case 'needs_staff':
        avatarStatus.classList.add('waiting');
        if (statusText) {
          statusText.textContent = langEn ? 'Waiting for staff' : 'Đang chờ nhân viên';
          statusText.classList.add('status-muted');
        }
        statusBanner.classList.add('show', 'waiting');
        if (bannerText)
          bannerText.textContent = langEn
            ? 'In queue for an agent...'
            : 'Đang xếp hàng chờ nhân viên hỗ trợ...';
        currentStaffName = null;
        break;
      case 'staff_handling':
        avatarStatus.classList.add('staff');
        if (statusText) {
          statusText.textContent = currentStaffName
            ? langEn
              ? `Chat with ${currentStaffName}`
              : `Đang chat với ${currentStaffName}`
            : langEn
              ? 'Speaking with staff'
              : 'Đang chat với nhân viên';
          statusText.classList.add('status-muted');
        }
        if (bannerText)
          bannerText.textContent = currentStaffName
            ? langEn
              ? `${currentStaffName} is helping you`
              : `${currentStaffName} đang hỗ trợ bạn`
            : langEn
              ? 'A team member is helping you'
              : 'Nhân viên đang hỗ trợ bạn';
        statusBanner.classList.add('show', 'staff');
        break;
      case 'resolved':
      case 'closed':
        avatarStatus.classList.add('offline');
        if (statusText) {
          statusText.textContent = langEn ? 'Conversation ended' : 'Cuộc hội thoại đã kết thúc';
          statusText.classList.add('status-muted');
        }
        statusBanner.classList.add('show');
        if (bannerText)
          bannerText.textContent = langEn ? 'Thank you for chatting with us!' : 'Cảm ơn bạn đã sử dụng dịch vụ!';
        currentStaffName = null;
        break;
      default:
        break;
    }
  }

  function updateNotificationBadge() {
    const badge = byId('notification-badge');
    if (!badge) return;
    if (unreadCount > 0) {
      badge.textContent = unreadCount > 9 ? '9+' : String(unreadCount);
      badge.classList.add('show');
    } else {
      badge.classList.remove('show');
    }
  }

  function formatTime(iso) {
    const d = new Date(iso);
    return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  }

  function autoResize(textarea) {
    if (!textarea) return;
    const v = (textarea.value || '').trim();
    if (!v) {
      textarea.style.removeProperty('height');
      textarea.style.overflowY = 'hidden';
      return;
    }
    textarea.style.overflowY = 'auto';
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  function onClick(e) {
    const target = e.target && e.target.closest && e.target.closest('[data-action]');
    if (!target) return;
    const action = target.getAttribute('data-action');
    if (action === 'toggle') toggle();
    else if (action === 'send') sendMessage();
    else if (action === 'set-handler') {
      const v = target.getAttribute('data-value');
      if (v === 'ai' || v === 'staff') void setWidgetHandlerModeFromUser(v);
    } else if (action === 'quick') {
      const msg = target.getAttribute('data-message');
      if (msg) sendQuickMessage(msg);
    }
  }

  void init().catch(() => {});
  applyLocalHandlerMode(readStoredHandlerMode() === 'staff' ? 'staff' : 'ai', false);
  updateStaffHandlerButtonVisibility();
  mountPoint.addEventListener('click', onClick);

  const inputEl = byId('chatbot-input');
  if (inputEl) {
    inputEl.addEventListener('keydown', handleKeyDown);
    inputEl.addEventListener('input', function (e) {
      autoResize(this);
      handleInputChange(e);
    });
    inputEl.addEventListener('blur', function () {
      // Delay hide to allow click on suggestions
      setTimeout(hideCommandSuggestions, 200);
    });
    autoResize(inputEl);
  }

  function destroy() {
    destroyed = true;
    clearInterval(orderPoll);
    isWidgetOpen = false;
    clearProactiveAutoOpenTimer();
    mountPoint.removeEventListener('click', onClick);
    const inputEl = byId('chatbot-input');
    if (inputEl) {
      inputEl.removeEventListener('keydown', handleKeyDown);
    }
    if (wsPingTimer) {
      clearInterval(wsPingTimer);
      wsPingTimer = null;
    }
    if (websocket) {
      try {
        websocket.close();
      } catch (_) {}
      websocket = null;
    }
    if (typeof clearGlobal === 'function') clearGlobal();
    if (typeof containerDestroy === 'function') containerDestroy();
  }

  return { open, close, destroy };
}
