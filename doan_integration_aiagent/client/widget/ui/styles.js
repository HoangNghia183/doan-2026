/**
 * Widget styles. Injected into Shadow DOM.
 * Uses BeVietnam from client/src/assets (host must serve at /fonts/BeVietnam-Regular.ttf).
 * @param {{ position?: string, theme?: string }} config
 * @param {string} [fontBase] - Origin for font URL, e.g. window.location.origin or script origin
 */
export function getWidgetStyles(config, fontBase = '') {
  const pos = config.position === 'left' ? 'left' : 'right';
  const isLeft = pos === 'left';
  const edge = isLeft ? 'left' : 'right';
  const edgeVal = '24px';
  const panelEdge = '96px';
  const fontUrl = fontBase ? `${fontBase.replace(/\/$/, '')}/fonts/BeVietnam-Regular.ttf` : '';

  // @font-face đã inject vào document.head (bootstrap.js) để tải font đúng cách
  return `
:root, .chat-widget-inner {
  --primary: #16546b;
  --primary-hover: #113f50;
  --primary-muted: #e4f0f3;
  --primary-border: #c7dce3;
  --gray-50: #f4f6f7;
  --gray-100: #f1f5f9;
  --gray-200: #d7dee2;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #5a6b77;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #17242c;
  --widget-font: ${fontUrl ? "'BeVietnam', sans-serif" : 'sans-serif'};
  /* Message bubble colors — overridden at runtime by applyThemeStyles() */
  --bubble-ai-bg: #ffffff;
  --bubble-ai-text: #1e293b;
  --bubble-customer-bg: var(--primary);
  --bubble-customer-text: #ffffff;
  --bubble-staff-bg: #eff6ff;
  --bubble-staff-text: #1e40af;
}
.chat-widget-inner {
  font-family: var(--widget-font);
}
.chat-widget-inner * { box-sizing: border-box; margin: 0; padding: 0; }

.chatbot-proactive-teaser {
  position: fixed; bottom: 96px; ${edge}: ${edgeVal};
  max-width: min(320px, calc(100vw - 120px));
  padding: 10px 12px; border-radius: 14px 14px 4px 14px;
  background: #fff; color: var(--gray-700); font-size: 13px; line-height: 1.35;
  border: 1px solid var(--gray-200); box-shadow: 0 10px 30px rgba(15, 23, 42, 0.14);
  z-index: 9997;
}
.chatbot-proactive-teaser::after {
  content: ''; position: absolute; bottom: -7px; ${edge}: 18px;
  width: 12px; height: 12px; background: #fff;
  border-right: 1px solid var(--gray-200); border-bottom: 1px solid var(--gray-200);
  transform: rotate(45deg);
}

#chatbot-widget-button {
  position: fixed; bottom: 24px; ${edge}: ${edgeVal};
  width: 60px; height: 60px; border-radius: 50%;
  background: var(--primary); border: none; cursor: pointer;
  box-shadow: 0 4px 14px rgba(30,58,95,0.3);
  display: flex; align-items: center; justify-content: center; font-size: 24px;
  transition: all 0.3s cubic-bezier(0.4,0,0.2,1); z-index: 9998;
}
#chatbot-widget-button:hover {
  background: var(--primary-hover);
  box-shadow: 0 6px 20px rgba(30,58,95,0.35);
}
#chatbot-widget-button.open {
  background: var(--primary-hover);
  box-shadow: 0 4px 14px rgba(21,42,69,0.4);
}
#chatbot-widget-button .lucide-icon { display: inline-flex; align-items: center; justify-content: center; color: white; }
#chatbot-widget-button .lucide-icon svg { width: 28px; height: 28px; }
.chat-widget-inner .lucide-icon { display: inline-flex; align-items: center; justify-content: center; }
.chat-widget-inner .lucide-icon svg { flex-shrink: 0; }
.lucide-icon-sm svg { width: 20px; height: 20px; }
.lucide-icon-xs svg { width: 16px; height: 16px; }
.chatbot-header .avatar .lucide-icon svg { width: 28px; height: 28px; color: white; }
.chatbot-header .close-btn .lucide-icon svg { width: 18px; height: 18px; color: white; }

.staff-waiting-panel {
  display: none; padding: 12px 16px; background: var(--gray-50);
  border-bottom: 1px solid var(--gray-200);
}
.staff-waiting-panel.show { display: block; }
.staff-waiting-inner {
  display: flex; align-items: flex-start; gap: 12px;
  padding: 12px 14px; background: white; border-radius: 14px;
  border: 1px solid var(--primary-border); box-shadow: 0 2px 8px rgba(30,58,95,0.08);
}
.staff-waiting-pulse {
  color: var(--primary); flex-shrink: 0;
  animation: cw-wait-pulse 1.8s ease-in-out infinite;
}
@keyframes cw-wait-pulse { 0%,100%{ opacity: 1; transform: scale(1);} 50%{ opacity: 0.65; transform: scale(0.96);} }
.staff-waiting-text { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.staff-waiting-text strong { font-size: 14px; font-weight: 700; color: var(--gray-800); }
.staff-waiting-text span { font-size: 12px; color: var(--gray-600); line-height: 1.4; }

.notification-badge {
  position: absolute; top: -4px; right: -4px;
  width: 20px; height: 20px; background: #f56565; border-radius: 50%;
  display: none; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 600; color: white; border: 2px solid white;
}
.notification-badge.show { display: flex; }

#chatbot-widget-container {
  position: fixed; bottom: ${panelEdge}; ${edge}: ${edgeVal};
  width: 400px; max-width: calc(100vw - 48px); height: 600px; max-height: 85vh;
  background: white; border-radius: 20px;
  box-shadow: 0 12px 48px rgba(0,0,0,0.15);
  display: none; flex-direction: column; overflow: hidden; z-index: 9999;
  animation: cw-slideUp 0.3s cubic-bezier(0.4,0,0.2,1);
}
#chatbot-widget-container.open { display: flex; }
@keyframes cw-slideUp {
  from { opacity: 0; transform: translateY(24px) scale(0.96); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.chatbot-header {
  background: var(--primary); color: white; padding: 16px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; position: relative;
  flex-shrink: 0;
}
.chatbot-header .header-brand {
  display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1;
}
.chatbot-header .avatar-wrap {
  position: relative; flex-shrink: 0;
}
.chatbot-header .avatar {
  width: 44px; height: 44px; border-radius: 50%;
  background: rgba(255,255,255,0.15); backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center; font-size: 22px;
  border: 2px solid rgba(255,255,255,0.25);
}
.chatbot-header .avatar-status {
  position: absolute; bottom: 2px; right: 2px;
  width: 10px; height: 10px; border-radius: 50%;
  background: #22c55e; border: 2px solid var(--primary);
  animation: cw-pulse 2s infinite;
}
.chatbot-header .avatar-status.waiting { background: #f59e0b; }
.chatbot-header .avatar-status.staff { background: #38bdf8; animation: none; }
.chatbot-header .avatar-status.offline { background: var(--gray-400); animation: none; }
.chatbot-header .info { flex: 1; min-width: 0; }
.chatbot-header .info h3 { font-size: 16px; font-weight: 700; margin-bottom: 2px; letter-spacing: -0.02em; }
.chatbot-header .status { display: flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 600; letter-spacing: 0.06em; }
.chatbot-header .status-online-label { color: #86efac; }
.chatbot-header .status-muted { color: rgba(255,255,255,0.85); font-weight: 500; letter-spacing: 0; }
@keyframes cw-pulse { 0%,100%{opacity:1} 50%{opacity:0.6} }
@keyframes cw-blink { 0%,100%{opacity:1} 50%{opacity:0.35} }
.chatbot-header .header-actions {
  display: flex; align-items: center; gap: 8px; flex-shrink: 0;
}
.handler-mode-toggle {
  display: inline-flex; background: rgba(0,0,0,0.2);
  border-radius: 10px; padding: 3px; gap: 2px;
}
.handler-mode-btn {
  border: none; background: transparent; color: rgba(255,255,255,0.85);
  font-size: 11px; font-weight: 600; padding: 6px 10px; border-radius: 8px;
  cursor: pointer; transition: background 0.2s, color 0.2s;
  font-family: inherit;
}
.handler-mode-btn:hover { color: white; }
.handler-mode-btn.active {
  background: rgba(255,255,255,0.95); color: var(--primary);
  box-shadow: 0 1px 3px rgba(0,0,0,0.12);
}
.handler-mode-toggle.staff-option-available .handler-mode-btn[data-value="ai"] {
  border-radius: 8px 0 0 8px;
}
.handler-mode-toggle.staff-option-available .handler-mode-btn[data-value="staff"] {
  border-radius: 0 8px 8px 0;
}
.handler-mode-toggle:not(.staff-option-available) .handler-mode-btn[data-value="ai"] {
  border-radius: 8px;
}
.handler-mode-btn[hidden] {
  display: none !important;
}
.chatbot-header .header-escalate-btn {
  background: rgba(255,255,255,0.2); border: none; height: 32px; padding: 0 12px;
  border-radius: 16px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  gap: 6px; font-size: 12px; font-weight: 500; color: white; transition: all 0.2s;
}
.chatbot-header .header-escalate-btn:hover:not(:disabled) { background: rgba(255,255,255,0.3); }
.chatbot-header .header-escalate-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.chatbot-header .header-escalate-btn .lucide-icon-xs svg { width: 14px; height: 14px; color: white; }
.chatbot-header .close-btn {
  background: rgba(255,255,255,0.2); border: none; width: 32px; height: 32px;
  border-radius: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  transition: background 0.2s;
}
.chatbot-header .close-btn:hover { background: rgba(255,255,255,0.3); }
.chatbot-header .close-btn svg { width: 18px; height: 18px; color: white; }

.status-banner {
  padding: 12px 16px; background: var(--gray-100); display: none;
  align-items: center; gap: 10px; font-size: 13px; color: var(--gray-700);
  border-bottom: 1px solid var(--gray-200);
}
.status-banner.show { display: flex; }
.status-banner.waiting {
  background: var(--primary-muted); color: var(--primary-hover);
  border-bottom-color: var(--primary-border);
}
.status-banner.staff {
  background: var(--primary-muted); color: var(--primary-hover);
  border-bottom-color: var(--primary-border);
}
.status-banner svg { width: 18px; height: 18px; flex-shrink: 0; }

.chatbot-messages {
  flex: 1; min-height: 0; padding: 20px; overflow-y: auto; background: var(--gray-50);
  scroll-behavior: auto;
}
.chatbot-messages::-webkit-scrollbar { width: 6px; }
.chatbot-messages::-webkit-scrollbar-track { background: transparent; }
.chatbot-messages::-webkit-scrollbar-thumb { background: var(--gray-300); border-radius: 3px; }

.message { margin-bottom: 16px; display: flex; flex-direction: column; animation: cw-fadeIn 0.3s; }
@keyframes cw-fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
.message.bot, .message.ai, .message.staff, .message.system { align-items: flex-start; }
.message.user, .message.customer { align-items: flex-end; }
.message .sender-label { font-size: 11px; color: var(--gray-500); margin-bottom: 4px; display: flex; align-items: center; gap: 4px; }
.message .sender-label svg { width: 12px; height: 12px; }
.bubble {
  max-width: 80%; padding: 12px 16px; border-radius: 16px; line-height: 1.5; font-size: 14px;
  word-wrap: break-word; box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.message.bot .bubble, .message.ai .bubble {
  background: var(--bubble-ai-bg); color: var(--bubble-ai-text); border-bottom-left-radius: 4px;
}
.message.staff .bubble {
  background: var(--bubble-staff-bg); color: var(--bubble-staff-text);
  border: 1px solid var(--primary-border); border-bottom-left-radius: 4px;
}
.message.user .bubble, .message.customer .bubble {
  background: var(--bubble-customer-bg); color: var(--bubble-customer-text); border-bottom-right-radius: 4px;
}
.message.system .bubble {
  background: var(--primary-muted); color: var(--gray-700); font-size: 13px; font-style: italic;
  border-radius: 12px; border: 1px solid var(--primary-border);
}

/* Staff assignment card */
.staff-assignment-card {
  background: var(--primary-muted);
  border: 1px solid var(--primary-border);
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 16px;
  animation: cw-fadeIn 0.3s;
  box-shadow: 0 2px 8px rgba(30, 58, 95, 0.08);
}
.staff-assignment-card .staff-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.staff-assignment-card .staff-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.3);
}
.staff-assignment-card .staff-avatar svg {
  width: 22px;
  height: 22px;
  color: white;
}
.staff-assignment-card .staff-info {
  flex: 1;
  min-width: 0;
}
.staff-assignment-card .staff-title {
  font-size: 12px;
  color: var(--primary);
  font-weight: 500;
  margin-bottom: 2px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.staff-assignment-card .staff-title svg {
  width: 14px;
  height: 14px;
}
.staff-assignment-card .staff-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--gray-800);
  line-height: 1.3;
}
.staff-assignment-card .staff-message {
  font-size: 14px;
  color: var(--gray-700);
  line-height: 1.5;
  padding: 10px 12px;
  background: white;
  border-radius: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--gray-200);
}
.staff-assignment-card .staff-time {
  font-size: 11px;
  color: var(--gray-500);
  display: flex;
  align-items: center;
  gap: 4px;
}
.staff-assignment-card .staff-time svg {
  width: 12px;
  height: 12px;
}
.message .time { font-size: 10px; color: var(--gray-400); margin-top: 4px; }

/* Markdown formatting inside bubbles */
.bubble strong { font-weight: 600; }
.bubble em { font-style: italic; }
.bubble ul, .bubble ol { padding-left: 20px; margin: 8px 0; }
.bubble li { margin: 4px 0; }
.bubble p { margin: 0 0 8px 0; }
.bubble p:last-child { margin-bottom: 0; }
.bubble a { color: var(--primary); text-decoration: underline; }
.commerce-list-block { display: grid; gap: 8px; overflow-wrap: anywhere; }
.commerce-list-block p { margin: 0; white-space: pre-line; }
.bubble .commerce-list { margin: 0; padding-inline-start: 1.5em; }
.bubble ol.commerce-list { list-style: decimal; }
.bubble .commerce-list-plain { list-style: none; padding-inline-start: 0; }
.bubble .commerce-list li { margin: 0; padding: 8px 0; border-top: 1px solid var(--gray-200); }
.bubble .commerce-list li:last-child { padding-bottom: 4px; }
.commerce-list li::marker { font-weight: 600; }
.commerce-list-title, .commerce-list-detail { display: block; }
.commerce-list-detail { margin-top: 2px; font-variant-numeric: tabular-nums; }
.bubble .commerce-list-link {
  display: inline-flex; min-height: 32px; align-items: center;
  font-weight: 500; text-underline-offset: 3px;
}
.commerce-list-link:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; border-radius: 2px; }
.commerce-actions { display: grid; gap: 6px; margin-top: 10px; }
.commerce-actions button {
  min-height: 44px; padding: 6px 9px; border: 1px solid var(--primary);
  border-radius: 8px; color: var(--primary); background: transparent;
  font: inherit; font-weight: 600; text-align: left; cursor: pointer;
}
.commerce-actions button:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.commerce-actions button:disabled { opacity: 0.55; cursor: wait; }
.bubble code {
  background: var(--gray-100); padding: 2px 6px; border-radius: 4px;
  font-family: monospace; font-size: 13px;
}
.bubble pre {
  background: var(--gray-100); padding: 12px; border-radius: 8px;
  overflow-x: auto; margin: 8px 0; font-size: 13px;
}
.bubble pre code { background: transparent; padding: 0; }

/* Images inside bubbles (markdown product images) */
.bubble img {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  margin: 6px 0;
  display: inline-block;
  vertical-align: top;
  cursor: pointer;
  transition: opacity 0.2s;
}
.bubble img:hover { opacity: 0.9; }
.bubble p img {
  max-width: 140px;
  max-height: 140px;
  object-fit: cover;
  border-radius: 8px;
  margin: 4px 4px 4px 0;
}

/* Streaming animation */
.streaming-bubble::after {
  content: '▋';
  display: inline-block;
  animation: cw-cursor-blink 0.7s infinite;
  color: var(--primary);
}
@keyframes cw-cursor-blink { 0%,100%{opacity:1} 50%{opacity:0} }

.typing-indicator {
  display: flex; gap: 5px; padding: 14px 18px; background: white; border-radius: 16px;
  width: fit-content; box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.typing-indicator span {
  width: 8px; height: 8px; border-radius: 50%; background: var(--primary);
  animation: cw-typing 1.4s infinite;
}
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
@keyframes cw-typing { 0%,60%,100%{transform:translateY(0);opacity:0.4} 30%{transform:translateY(-8px);opacity:1} }

.quick-actions {
  padding: 12px 16px; background: white; border-top: 1px solid var(--gray-100);
  display: none; gap: 8px; flex-wrap: wrap;
}
.quick-actions.show { display: flex; }
.quick-action-btn {
  padding: 8px 14px; border: 1px solid var(--gray-200); border-radius: 20px;
  background: white; color: var(--gray-700); font-size: 13px; cursor: pointer; transition: all 0.2s;
}
.quick-action-btn:hover { background: var(--gray-50); border-color: var(--primary); color: var(--primary); }

.chatbot-input {
  padding: 16px; border-top: 1px solid var(--gray-200); background: white;
  display: flex; gap: 12px; align-items: flex-end;
}
.chatbot-input .input-wrapper { flex: 1; position: relative; }
.chatbot-input textarea {
  width: 100%; box-sizing: border-box;
  padding: 12px 16px; border: 1px solid var(--gray-200); border-radius: 22px;
  font-size: 14px; font-family: inherit; outline: none;
  resize: none; max-height: 120px; min-height: 56px;
  line-height: 1.4;
  overflow-x: hidden; overflow-y: hidden;
  word-wrap: break-word; overflow-wrap: break-word; white-space: pre-wrap;
  transition: border-color 0.2s, box-shadow 0.2s;
  scrollbar-width: thin; scrollbar-color: transparent transparent;
  vertical-align: top;
  -webkit-appearance: none; appearance: none;
}
.chatbot-input textarea:not(:placeholder-shown) {
  overflow-y: auto;
}
.chatbot-input textarea:hover { scrollbar-color: var(--gray-300) transparent; }
.chatbot-input textarea::-webkit-scrollbar { width: 4px; }
.chatbot-input textarea::-webkit-scrollbar-track { background: transparent; }
.chatbot-input textarea::-webkit-scrollbar-thumb { background: transparent; border-radius: 2px; transition: background 0.2s; }
.chatbot-input textarea:hover::-webkit-scrollbar-thumb { background: rgba(100,116,139,0.3); }
.chatbot-input textarea:focus { border-color: var(--primary); box-shadow: 0 0 0 2px rgba(30,58,95,0.15); }
.chatbot-input textarea:disabled { background: var(--gray-100); cursor: not-allowed; }
.chatbot-input textarea::placeholder {
  color: var(--gray-400);
  opacity: 1;
  line-height: 1.4;
}
.chatbot-input .actions { display: flex; gap: 8px; }
.chatbot-input button {
  width: 44px; height: 44px; border-radius: 50%; border: none; cursor: pointer;
  display: flex; align-items: center; justify-content: center; transition: all 0.2s;
}
.chatbot-input .send-btn { background: var(--primary); color: white; }
.chatbot-input .send-btn:hover:not(:disabled) {
  background: var(--primary-hover);
  box-shadow: 0 4px 12px rgba(30,58,95,0.3);
}
.chatbot-input .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.chatbot-input .send-btn svg { width: 20px; height: 20px; }

.welcome-section { padding: 20px 16px 24px; text-align: left; background: var(--gray-50); }
.welcome-hero { text-align: center; margin-bottom: 20px; }
.welcome-bot-icon {
  width: 72px; height: 72px; margin: 0 auto 16px; border-radius: 50%;
  background: var(--primary); color: white; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 8px 24px rgba(30,58,95,0.25);
}
.welcome-bot-icon svg { width: 36px; height: 36px; }
.welcome-section h4 { font-size: 22px; font-weight: 700; color: var(--gray-900); margin-bottom: 10px; }
.welcome-section .welcome-hero p { font-size: 14px; color: var(--gray-600); line-height: 1.55; margin: 0 auto; max-width: 320px; }
.welcome-suggestions-label {
  font-size: 10px; font-weight: 600; letter-spacing: 0.12em; color: var(--gray-400);
  margin-bottom: 10px; text-align: left;
}
.welcome-cards { display: flex; flex-direction: column; gap: 10px; }
.welcome-card {
  display: flex; align-items: center; gap: 12px; width: 100%;
  padding: 14px 14px 14px 12px; background: white; border: 1px solid var(--gray-200);
  border-radius: 14px; cursor: pointer; text-align: left; transition: box-shadow 0.2s, border-color 0.2s, transform 0.15s;
  font-family: inherit; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.welcome-card:hover {
  border-color: var(--primary-border); box-shadow: 0 4px 14px rgba(30,58,95,0.1); transform: translateY(-1px);
}
.welcome-card-icon {
  width: 44px; height: 44px; flex-shrink: 0; border-radius: 12px; background: var(--gray-100);
  display: flex; align-items: center; justify-content: center; color: var(--gray-600);
}
.welcome-card-icon svg { width: 22px; height: 22px; }
.welcome-card-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.welcome-card-title { font-size: 14px; font-weight: 700; color: var(--gray-800); }
.welcome-card-sub { font-size: 12px; color: var(--gray-500); line-height: 1.35; }
.welcome-card-chevron { flex-shrink: 0; color: var(--gray-300); display: flex; align-items: center; }
.welcome-card-chevron svg { width: 18px; height: 18px; }

.chat-widget-inner :focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) {
  .chat-widget-inner *, .chat-widget-inner *::before, .chat-widget-inner *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}

@media (max-width: 480px) {
  .chatbot-input { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
  #chatbot-widget-container { width: 100%; height: 100dvh; bottom: 0; left: 0; right: 0; border-radius: 0; }
  #chatbot-widget-button { bottom: 16px; }
  .chatbot-proactive-teaser { bottom: 84px; ${edge}: 16px; max-width: calc(100vw - 88px); }
}
`.trim();
}
