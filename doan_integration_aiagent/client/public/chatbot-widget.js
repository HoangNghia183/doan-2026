/* chatbot-widget.js - Embeddable chat widget (no gradients).
 * Usage: <script src="/chatbot-widget.js" data-api-base="https://your-api.com/api/v1"></script>
 * Optional: data-ws-base="wss://your-api.com/api/v1" (default: derived from data-api-base)
 */
(function(){
  var scripts = document.getElementsByTagName('script');
  var self = null;
  for (var i = scripts.length - 1; i >= 0; i--) {
    if (/chatbot-widget\.js/.test(scripts[i].src || '')) { self = scripts[i]; break; }
  }
  self = self || document.currentScript;
  var apiBase = (self && self.getAttribute('data-api-base')) || 'http://localhost:8000/api/v1';
  var wsBase = (self && self.getAttribute('data-ws-base')) || apiBase.replace(/^http/, 'ws');

  var CSS = ``;

  var HTML = `<h1>Demo widget theo kiến trúc embed</h1>
    <p>
      Config qua <code>window.ChatWidgetConfig</code> trước khi load script. Public API:
      <code>window.ChatWidget.open()</code>, <code>.close()</code>, <code>.destroy()</code>,
      <code>.getConfig()</code>.
    </p>
    <pre><code>window.ChatWidgetConfig = {
  orgId: 'default',
  // Optional: apiBase/wsBase for external domains.
  // If omitted, widget uses current origin + /api/v1.
  theme: 'light',
  position: 'right',
  language: 'vi'
};</code></pre>
    <p>
      Sau khi widget load, mở console và thử: <code>ChatWidget.open()</code>,
      <code>ChatWidget.close()</code>, <code>ChatWidget.getConfig()</code>.
    </p>`;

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

;(function (w, d, s, o, f, js, fjs) {
        w['ChatWidget'] = o
        w[o] =
          w[o] ||
          function () {
            ;(w[o].q = w[o].q || []).push(arguments)
          }
        js = d.createElement(s)
        fjs = d.getElementsByTagName(s)[0]
        js.id = o
        js.src = f
        js.async = 1
        fjs.parentNode.insertBefore(js, fjs)
      })(window, document, 'script', 'chatWidget', '/widget.js')
      console.log(chatWidget)
      chatWidget('init', { orgId: 'f6240cef-56b2-4ac4-a659-02f4f6339515' })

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
