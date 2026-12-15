/**
 * Build chatbot-widget.js from widget.html (run with Node)
 * Usage: node build-widget-embed.js   hoặc  npm run build:widget
 *
 * Widget embed dùng CSS thuần (từ <style> trong widget.html), không dùng Tailwind runtime.
 * CSS được minify bằng clean-css nếu đã cài (npm i -D clean-css).
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const widgetPath = path.join(__dirname, 'widget.html');
const outPath = path.join(__dirname, 'chatbot-widget.js');
const html = fs.readFileSync(widgetPath, 'utf8');

// Chỉ lấy block <style> trong head (CSS thuần, không Tailwind)
const styleMatch = html.match(/<style>([\s\S]*?)<\/style>/);
let css = styleMatch ? styleMatch[1].trim() : '';

// Minify CSS: dùng clean-css nếu đã cài (npm i -D clean-css), nếu không thì minify cơ bản
try {
  const { default: CleanCSS } = await import('clean-css');
  const out = new CleanCSS({ level: 2 }).minify(css);
  if (out.styles) css = out.styles;
} catch {
  css = css
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

css = css
  .replace(/\r\n/g, '\n')
  .replace(/\\/g, '\\\\')
  .replace(/`/g, '\\`')
  .replace(/\$\{/g, '\\${');

// Nội dung body: từ <body> tới <script> (chỉ phần HTML widget, không chứa script)
const bodyStart = html.indexOf('<body>');
const bodyEnd = html.indexOf('</body>');
const bodyBlock = bodyStart >= 0 && bodyEnd > bodyStart ? html.slice(bodyStart + 6, bodyEnd) : '';
const scriptOpen = bodyBlock.lastIndexOf('<script>');
const widgetBody = scriptOpen >= 0 ? bodyBlock.slice(0, scriptOpen).trim() : bodyBlock.trim();
const widgetBodyEscaped = widgetBody
  .replace(/\r\n/g, '\n')
  .replace(/\\/g, '\\\\')
  .replace(/`/g, '\\`')
  .replace(/\$\{/g, '\\${')
  .replace(/<\/script>/gi, '<\\/script>');

// Script logic: từ thẻ <script> cuối trong body tới </script> (trước </body>)
const scriptStart = bodyBlock.lastIndexOf('<script>') + 8;
const scriptEnd = bodyBlock.lastIndexOf('</script>');
let script = scriptStart <= scriptEnd && scriptEnd >= 0
  ? bodyBlock.slice(scriptStart, scriptEnd).trim()
  : '';

// Remove hardcoded API/WS URLs - they are passed as runWidget(API_BASE_URL, WS_BASE_URL)
script = script.replace(/\s*const API_BASE_URL = '[^']*';\s*\n\s*const WS_BASE_URL = '[^']*';\s*\n/, '');
// Add assignmentTime if missing
if (!/let assignmentTime\s*=/.test(script) && !/var assignmentTime\s*=/.test(script)) {
  script = script.replace(/(let lastStaffMessageTime = null;)/, '$1\n    let assignmentTime = null;');
}
// Replace DOMContentLoaded init with boot call
script = script.replace(/\s*document\.addEventListener\('DOMContentLoaded', init\);\s*$/, '');

const out = `/* chatbot-widget.js - Embeddable chat widget (no gradients).
 * Usage: <script src="/chatbot-widget.js" data-api-base="https://your-api.com/api/v1"></script>
 * Optional: data-ws-base="wss://your-api.com/api/v1" (default: derived from data-api-base)
 */
(function(){
  var scripts = document.getElementsByTagName('script');
  var self = null;
  for (var i = scripts.length - 1; i >= 0; i--) {
    if (/chatbot-widget\\.js/.test(scripts[i].src || '')) { self = scripts[i]; break; }
  }
  self = self || document.currentScript;
  var apiBase = (self && self.getAttribute('data-api-base')) || 'http://localhost:8000/api/v1';
  var wsBase = (self && self.getAttribute('data-ws-base')) || apiBase.replace(/^http/, 'ws');

  var CSS = \`${css}\`;

  var HTML = \`${widgetBodyEscaped}\`;

  function runWidget(API_BASE_URL, WS_BASE_URL) {
    var GUEST_ID_KEY = 'chatbot_guest_id';
    var CONVERSATION_KEY = 'chatbot_conversation_id';
    var guestId = null;
    var conversationId = null;
    var conversationStatus = 'ai_handling';
    var isTyping = false;
    var websocket = null;
    var unreadCount = 0;
    var isWidgetOpen = false;
    var escalateButtonDisabled = false;
    var lastEscalateTime = null;
    var assignedStaffId = null;
    var assignedStaffName = null;
    var lastStaffMessageTime = null;
    var assignmentTime = null;
    var escalateCooldown = 60000;
    var staffResponseTimeout = 3600000;
    var CONNECTING_MSG = 'Đang kết nối bạn với nhân viên hỗ trợ...';

${script}

    window.toggleWidget = toggleWidget;
    window.sendQuickMessage = sendQuickMessage;
    window.sendMessage = sendMessage;
    window.requestHumanAgent = requestHumanAgent;
    window.handleKeyDown = handleKeyDown;
    window.autoResize = autoResize;
    function boot(){ init(); }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
    else boot();
  }

  function inject() {
    var style = document.createElement('style');
    style.id = 'chatbot-widget-styles';
    style.textContent = CSS;
    (document.head || document.documentElement).appendChild(style);
    var wrap = document.createElement('div');
    wrap.id = 'chatbot-widget-root';
    wrap.innerHTML = HTML;
    document.body.appendChild(wrap);
    runWidget(apiBase, wsBase);
  }
  if (document.body) inject();
  else document.addEventListener('DOMContentLoaded', inject);
})();
`;

fs.writeFileSync(outPath, out, 'utf8');
console.log('Wrote ' + outPath);
console.log('Size: ' + (out.length / 1024).toFixed(1) + ' KB');
