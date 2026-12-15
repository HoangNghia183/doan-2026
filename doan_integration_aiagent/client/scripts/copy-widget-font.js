/**
 * Copy BeVietnam-Regular.ttf to public/fonts for widget embed.
 * Run: node scripts/copy-widget-font.js
 */
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(__dirname, '..')
const src = path.join(root, 'src', 'assets', 'fonts', 'BeVietnam-Regular.ttf')
const dir = path.join(root, 'public', 'fonts')
const dest = path.join(dir, 'BeVietnam-Regular.ttf')

if (!fs.existsSync(src)) {
  console.warn('BeVietnam-Regular.ttf not found at', src)
  process.exit(0)
}
if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true })
fs.copyFileSync(src, dest)
console.log('Copied BeVietnam-Regular.ttf to public/fonts/')
