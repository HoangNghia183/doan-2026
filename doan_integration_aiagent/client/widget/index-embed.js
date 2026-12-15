/**
 * Widget embed entry. Build output: single IIFE bundle (widget.js).
 * Usage: <script src="https://example.com/widget.js"></script>
 * Config: window.ChatWidgetConfig = { orgId, token?, theme?, position?, language?, apiBase?, wsBase? }
 */

import { bootstrap } from './embed/bootstrap.js'

bootstrap()
