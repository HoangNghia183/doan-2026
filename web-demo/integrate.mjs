import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const db = new DatabaseSync(process.env.SHOP_DB || join(root, 'data', 'shop.sqlite'), { readOnly: true });
const token = db.prepare("SELECT value FROM local_config WHERE key='sync-token'").get().value;
db.close();
const code = readFileSync(join(root, 'integrate.py')).toString('base64');
const result = spawnSync('docker', [
  'compose', '-f', join(root, '..', 'doan_integration_aiagent', 'docker-compose.yml'),
  'exec', '-T', 'backend', 'python', '-c',
  "exec(__import__('base64').b64decode('" + code + "'))",
], {
  input: JSON.stringify({
    token,
    accessories: process.argv.includes('--accessories'),
    origin: process.env.SHOP_SYNC_ORIGIN || 'http://host.docker.internal:' + (process.env.SHOP_PORT || 3100),
    publicOrigin: process.env.SHOP_PUBLIC_ORIGIN || 'http://localhost:' + (process.env.SHOP_PORT || 3100),
    setup: process.argv.includes('--setup'),
    refreshMappings: process.argv.includes('--refresh-mappings'),
    checkout: process.argv.includes('--checkout'),
    customersOnly: process.argv.includes('--customers'),
    widgetTheme: process.argv.includes('--widget-theme'),
    localAi: process.argv.includes('--local-ai'),
  }),
  stdio: ['pipe', 'inherit', 'inherit'],
});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
