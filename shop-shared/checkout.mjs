import { readFileSync } from 'node:fs';
import { parsePhoneNumberFromString } from 'libphonenumber-js/max';

export const divisions = JSON.parse(readFileSync(new URL('./vietnam-divisions.json', import.meta.url), 'utf8'));
const provinces = new Map(divisions.map(p => [p.code, p]));
const references = [
  ['1', '70', '57B Đinh Tiên Hoàng'],
  ['1', '226', '58 Quốc Tử Giám'],
];

export class CheckoutError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const fold = value => value.toLowerCase().replaceAll('đ', 'd').normalize('NFD')
  .replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim();
const locality = value => fold(value).replace(/^(?:thanh pho|tp|tinh|phuong|xa|dac khu) /, '');

export function normalizePhone(input) {
  if (typeof input !== 'string' || input.length > 35 || !/^\+?[0-9 ().-]+$/.test(input.trim())) return null;
  const number = parsePhoneNumberFromString(input, { defaultCountry: 'VN', extract: false });
  return number?.country === 'VN' && number.isValid() ? number.number : null;
}

export function addressParts(data, { allowLocalityOnly = false } = {}) {
  let province = provinces.get(data.province_code);
  let ward = province?.wards.find(item => item.code === data.ward_code);
  let detail = typeof data.address_detail === 'string' ? data.address_detail.trim() : '';
  if (!data.province_code && !data.ward_code && typeof data.address === 'string') {
    const parts = data.address.split(allowLocalityOnly ? /[,;\r\n]+/ : ',').map(part => part.trim());
    if (allowLocalityOnly) {
      while (parts.at(-1) === '') parts.pop();
    }
    if (parts.length >= (allowLocalityOnly ? 2 : 3)) {
      province = divisions.find(item => locality(item.name) === locality(parts.at(-1)));
      ward = province?.wards.find(item => locality(item.name) === locality(parts.at(-2)));
      if (!ward && allowLocalityOnly && parts.length === 2) {
        const reversedProvince = divisions.find(item => locality(item.name) === locality(parts[0]));
        const reversedWard = reversedProvince?.wards.find(item => locality(item.name) === locality(parts[1]));
        if (reversedWard) {
          province = reversedProvince;
          ward = reversedWard;
        }
      }
      detail = parts.slice(0, -2).join(', ');
    }
  }
  if (!province || !ward) {
    const issue = province ? 'Chưa tìm thấy xã/phường thuộc ' + province.name + '.' : 'Chưa xác định được tỉnh/thành.';
    throw new CheckoutError(400, 'Chọn đúng tỉnh/thành và xã/phường. ' + issue + ' Ví dụ: 57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội.');
  }
  if (detail.length > 200 || /[\x00-\x1f]/.test(detail) || (!allowLocalityOnly && (detail.length < 5 || !/\p{L}/u.test(detail)))) {
    throw new CheckoutError(400, 'Nhập địa chỉ chi tiết, ví dụ số nhà, đường hoặc tên thôn.');
  }
  return { province, ward, detail, address: [detail, ward.name, province.name].filter(Boolean).join(', ') };
}

export async function verifyAddress({ province, ward, detail, address }) {
  if (references.some(([p, w, value]) => p === province.code && w === ward.code && fold(detail) === fold(value))) {
    return { status: 'verified', suggestion: address };
  }
  const fallback = { status: 'unverified', suggestion: null };
  if (!process.env.SHOP_ADDRESS_SEARCH_URL) return fallback;
  try {
    const url = new URL(process.env.SHOP_ADDRESS_SEARCH_URL);
    for (const [key, value] of Object.entries({ q: address, addressdetails: '1', countrycodes: 'vn', format: 'jsonv2', limit: '3' })) {
      url.searchParams.set(key, value);
    }
    const response = await fetch(url, { signal: AbortSignal.timeout(3500) });
    if (!response.ok) return fallback;
    const results = await response.json();
    if (!Array.isArray(results)) return fallback;
    const local = results.filter(({ address: a }) => a?.country_code === 'vn' &&
      [a.city, a.state, a.province].some(value => value && locality(value) === locality(province.name)));
    const inWard = local.filter(({ address: a }) => [a.suburb, a.quarter, a.city_district, a.village, a.municipality, a.town]
      .some(value => value && locality(value) === locality(ward.name)));
    const exact = inWard.find(({ address: a }) => a.house_number && a.road &&
      fold(detail) === fold(a.house_number + ' ' + a.road));
    const suggestion = (exact || inWard[0] || local[0])?.display_name || null;
    return { status: exact ? 'verified' : suggestion ? 'partial' : 'unverified', suggestion };
  } catch {
    return fallback;
  }
}

export function shippingRates(hanoi, nationwide) {
  function read(key, fallback) {
    const raw = process.env[key];
    const value = raw === undefined ? fallback : Number(raw);
    if (raw?.trim() === '' || !Number.isSafeInteger(value) || value < 0 || value > 10000000) {
      throw new Error(key + ' phải là số nguyên VND hợp lệ.');
    }
    return value;
  }
  return { hanoi: read('SHOP_HANOI_FEE', hanoi), nationwide: read('SHOP_NATIONWIDE_FEE', nationwide) };
}

export function migrateCheckout(db) {
  const additions = {
    orders: { subtotal: 'INTEGER', discount_amount: 'INTEGER', shipping_fee: 'INTEGER', coupon_code: 'TEXT', address_status: 'TEXT' },
    products: { specs: 'TEXT' },
  };
  for (const [table, fields] of Object.entries(additions)) {
    const existing = db.prepare('PRAGMA table_info(' + table + ')').all().map(column => column.name);
    for (const [name, type] of Object.entries(fields)) {
      if (!existing.includes(name)) db.exec('ALTER TABLE ' + table + ' ADD COLUMN ' + name + ' ' + type);
    }
  }
  db.exec("CREATE TABLE IF NOT EXISTS coupons (code TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK (kind IN ('fixed','percent')), value INTEGER NOT NULL, min_subtotal INTEGER NOT NULL, max_uses INTEGER, starts_at TEXT, ends_at TEXT, active INTEGER NOT NULL); CREATE INDEX IF NOT EXISTS orders_coupon_status ON orders(coupon_code,status)");
  if (!db.prepare('PRAGMA table_info(coupons)').all().some(column => column.name === 'is_public')) {
    db.exec('ALTER TABLE coupons ADD COLUMN is_public INTEGER NOT NULL DEFAULT 0');
  }
}

export function seedDemoCatalog(db, defaults, additionalProducts, insertProduct) {
  const migration = 'checkout-catalog-v2';
  if (db.prepare('SELECT 1 FROM local_config WHERE key=?').get(migration)) return;
  for (const row of additionalProducts) insertProduct.run(...row);

  const find = db.prepare('SELECT specs FROM products WHERE id=? AND deleted_at IS NULL');
  const update = db.prepare('UPDATE products SET specs=? WHERE id=?');
  for (const [id, suggested] of Object.entries(defaults)) {
    const row = find.get(id);
    if (!row) continue;
    const specs = JSON.parse(row.specs || '{}');
    const missing = Object.entries(suggested).filter(([key]) => !specs[key]?.trim());
    if (missing.length) update.run(JSON.stringify({ ...specs, ...Object.fromEntries(missing) }), id);
  }
  db.prepare("INSERT INTO local_config VALUES (?,'1')").run(migration);
}

export function saveCoupon(db, body, existingCode = null) {
  const code = typeof body.code === 'string' ? body.code.trim().toUpperCase() : '';
  const { kind, value, min_subtotal: minimum, max_uses: uses, active } = body;
  const integer = (n, min, max) => Number.isSafeInteger(n) && n >= min && n <= max;
  function date(raw) {
    if (raw == null || raw === '') return null;
    if (typeof raw !== 'string' || !/(?:Z|[+-]\d{2}:\d{2})$/.test(raw) || !Number.isFinite(Date.parse(raw))) {
      throw new CheckoutError(400, 'Ngày áp dụng không hợp lệ.');
    }
    return new Date(raw).toISOString();
  }
  const start = date(body.starts_at);
  const end = date(body.ends_at);
  if (!/^[A-Z0-9][A-Z0-9-]{2,23}$/.test(code) || (existingCode && code !== existingCode) ||
      !['fixed', 'percent'].includes(kind) || !integer(value, 1, kind === 'percent' ? 100 : 1000000000) ||
      !integer(minimum, 0, 1000000000) || (uses !== null && !integer(uses, 1, 1000000)) ||
      typeof active !== 'boolean' || (start && end && start >= end)) {
    throw new CheckoutError(400, 'Kiểm tra mã, mức giảm, giới hạn lượt dùng và thời gian áp dụng.');
  }
  const exists = db.prepare('SELECT 1 FROM coupons WHERE code=?').get(code);
  if (exists && !existingCode) throw new CheckoutError(409, 'Mã giảm giá đã tồn tại.');
  if (!exists && existingCode) throw new CheckoutError(404, 'Không tìm thấy mã giảm giá.');
  if (body.is_public !== undefined && typeof body.is_public !== 'boolean') {
    throw new CheckoutError(400, 'Cài đặt công bố mã không hợp lệ.');
  }
  db.prepare(`INSERT INTO coupons (code,kind,value,min_subtotal,max_uses,starts_at,ends_at,active,is_public)
    VALUES (?,?,?,?,?,?,?,?,coalesce(?,0)) ON CONFLICT(code) DO UPDATE SET
    kind=excluded.kind,value=excluded.value,min_subtotal=excluded.min_subtotal,max_uses=excluded.max_uses,
    starts_at=excluded.starts_at,ends_at=excluded.ends_at,active=excluded.active,is_public=coalesce(?,coupons.is_public)`)
    .run(code, kind, value, minimum, uses, start, end, Number(active), body.is_public === undefined ? null : Number(body.is_public), body.is_public === undefined ? null : Number(body.is_public));
  return { code };
}

export function quoteTotals(db, subtotal, rawCode, provinceCode, rates) {
  if (rawCode != null && typeof rawCode !== 'string') throw new CheckoutError(400, 'Mã giảm giá không hợp lệ.');
  const code = rawCode?.trim().toUpperCase() || null;
  let discount = 0;
  if (code) {
    if (!/^[A-Z0-9][A-Z0-9-]{2,23}$/.test(code)) throw new CheckoutError(400, 'Mã giảm giá không hợp lệ.');
    const coupon = db.prepare('SELECT * FROM coupons WHERE code=?').get(code);
    const now = new Date().toISOString();
    if (!coupon?.active || (coupon.starts_at && now < coupon.starts_at) || (coupon.ends_at && now >= coupon.ends_at)) {
      throw new CheckoutError(400, 'Mã giảm giá không khả dụng hoặc đã hết hạn.');
    }
    if (subtotal < coupon.min_subtotal) throw new CheckoutError(400, 'Tiền hàng chưa đạt mức tối thiểu của mã giảm giá.');
    if (coupon.max_uses !== null && db.prepare("SELECT COUNT(*) AS uses FROM orders WHERE coupon_code=? AND status!='cancelled'").get(code).uses >= coupon.max_uses) {
      throw new CheckoutError(409, 'Mã giảm giá đã hết lượt sử dụng.');
    }
    discount = Math.min(subtotal, coupon.kind === 'fixed' ? coupon.value : Math.floor(subtotal * coupon.value / 100));
  }
  const shipping = provinceCode === '1' ? rates.hanoi : rates.nationwide;
  return { subtotal, discount_amount: discount, shipping_fee: shipping, coupon_code: code, total: subtotal - discount + shipping };
}

export function variantAttributes(product) {
  const options = Object.fromEntries(Object.entries(product.specs)
    .filter(([key]) => ['RAM', 'Dung lượng', 'Màu', 'Size'].includes(key)));
  return Object.keys(options).length ? options : { 'Phiên bản': product.variant };
}

export function saveSpecs(db, id, raw, fields) {
  if (raw === undefined) return;
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new CheckoutError(400, 'Thông số phải là một nhóm thuộc tính.');
  const specs = {};
  for (const [name, value] of Object.entries(raw)) {
    if (!fields.includes(name) || typeof value !== 'string' || value.length > 350) throw new CheckoutError(400, 'Thông số sản phẩm không hợp lệ.');
    if (value.trim()) specs[name] = value.trim();
  }
  db.prepare('UPDATE products SET specs=? WHERE id=?').run(JSON.stringify(specs), id);
}
