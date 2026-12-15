import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openStore } from './store.mjs';

const root = fileURLToPath(new URL('.', import.meta.url));
const db = openStore(process.env.SHOP_DB || join(root, 'data', 'shop.sqlite'));
try {
  process.stdout.write(db.prepare("SELECT value FROM local_config WHERE key = 'sync-token'").get().value + '\n');
} finally {
  db.close();
}
