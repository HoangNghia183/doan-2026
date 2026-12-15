# Widget Embed (theo docs/WIDGET-EMBED-ARCHITECTURE.md)

## Cấu trúc

- `core/config.js` — Merge `window.ChatWidgetConfig` + data-attributes + defaults
- `core/session.js` — guestId, conversationId, persist, reconnect (localStorage)
- `embed/bootstrap.js` — Guard, config, container, mount, expose API
- `embed/container.js` — Root + Shadow DOM, injectStyles, destroy
- `embed/api.js` — Public API: open, close, destroy, getConfig
- `ui/app.js` — Logic chat (WS, HTTP, UI, event delegation)
- `ui/styles.js` — CSS inject vào Shadow DOM
- `ui/template.js` — HTML template, i18n (vi/en)
- `index-embed.js` — Entry → gọi bootstrap()

## Build

Từ thư mục `client`:

```bash
npm run build:widget:embed
```

Ra file `client/public/widget.js`. Host chỉ cần:

```html
<script>
  window.ChatWidgetConfig = {
    botId: 'your-bot-id',
    apiBase: 'https://your-api.com/api/v1',
    wsBase: 'wss://your-api.com/api/v1',
    theme: 'light',
    position: 'right',
    language: 'vi'
  };
</script>
<script src="https://your-cdn.com/widget.js"></script>
```

## Demo

- `client/public/embed-widget-demo.html` — Dùng sau khi build, mở qua `npm run dev` rồi vào `/embed-widget-demo.html`.

## API công khai

- `window.ChatWidget.open()` — Mở panel
- `window.ChatWidget.close()` — Đóng panel
- `window.ChatWidget.destroy()` — Unmount và xóa DOM
- `window.ChatWidget.getConfig()` — Trả về config hiện tại
