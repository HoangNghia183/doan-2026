/**
 * Copy docs/views from repo root to client/src/docs/views (glob) and client/public/docs/views (fetch fallback).
 * Run from client folder: node scripts/copy-docs-views.js
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const clientDir = path.resolve(__dirname, '..');
// Docker: mount repo ./docs at /docs and set DOCS_VIEWS_SOURCE=/docs/views
const docsViewsSource = process.env.DOCS_VIEWS_SOURCE
  ? path.resolve(process.env.DOCS_VIEWS_SOURCE)
  : path.resolve(clientDir, '..', 'docs', 'views');
const srcDocsViews = path.join(clientDir, 'src', 'docs', 'views');
const publicDocsViews = path.join(clientDir, 'public', 'docs', 'views');

if (!fs.existsSync(docsViewsSource)) {
  console.warn('copy-docs-views: docs/views not found at', docsViewsSource);
  process.exit(0);
}

for (const dest of [srcDocsViews, publicDocsViews]) {
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  if (fs.existsSync(dest)) fs.rmSync(dest, { recursive: true });
  fs.cpSync(docsViewsSource, dest, { recursive: true });
}
console.log('copy-docs-views: copied docs/views to src/docs/views and public/docs/views');
