import { fieldsByType } from './public/product-types.js';

export const foldCatalogText = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
const words = text => foldCatalogText(text).replace(/[^a-z0-9]+/g, ' ').trim();
const matchPhrase = (text, phrase) => (' ' + text + ' ').includes(' ' + phrase + ' ');
const defaults = { 'Điện thoại': ['smartphone'], 'Tai nghe': ['headphone', 'earbuds'],
  'Sạc dự phòng': ['pin dự phòng', 'power bank', 'powerbank'] };
const demand = /\b(?:mua|dat hang|muon dat|tim|xem|liet ke|tu van|goi y|gioi thieu|nen mua|shop co|cua hang co)\b/;
const currency = '(trieu|tr|cu|nghin|ngan|k|dong|vnd|d|₫)';
const amount = '(\\d+(?:[.,]\\d+)*)\\s*' + currency;
const compare = '(khong vuot qua|khong qua|toi da|it nhat|toi thieu|duoi|tren|tu|<=|>=|<|>)';
const priceLimit = new RegExp(compare + '\\s*' + amount + '(?![a-z0-9])', 'g');
const priceRange = new RegExp('(?:\\btu\\s+)?(\\d+(?:[.,]\\d+)*)\\s*' + currency + '?\\s*(?:den|toi|[-–—])\\s*' + amount + '(?![a-z0-9])', 'g');
const approximatePrice = new RegExp('\\b(?:khoang|tam|quanh|xap xi)\\s+(?:gia\\s+)?' + amount + '(?![a-z0-9])', 'g');
const priceAndBelow = new RegExp('\\b(?:tu\\s+)?' + amount + '\\s+tro xuong\\b', 'g');
const upperPriceOperators = new Set(['duoi', '<', 'khong vuot qua', 'khong qua', 'toi da', '<=']);
const measurements = new RegExp(compare + '\\s*(\\d+(?:[.,]\\d+)*)\\s*(mah|gb|hz|gio|w)\\b', 'g');
const moneyScale = { trieu: 1e6, tr: 1e6, cu: 1e6, nghin: 1e3, ngan: 1e3, k: 1e3 };

function number(value) {
  return Number(/^\d{1,3}(?:[.,]\d{3})+$/.test(value) ? value.replace(/[.,]/g, '') : value.replace(',', '.'));
}

function meets(value, operator, threshold) {
  if (!Number.isFinite(value)) return false;
  if (operator === 'duoi' || operator === '<') return value < threshold;
  if (operator === 'tren' || operator === '>') return value > threshold;
  if (upperPriceOperators.has(operator)) return value <= threshold;
  return value >= threshold;
}

const attributesByUnit = {
  mah: [['dung luong pin', 'Dung lượng pin'], ['pin', 'Pin']],
  gb: [['ram', 'RAM'], ['bo nho trong', 'Dung lượng'], ['dung luong', 'Dung lượng']],
  hz: [['tan so quet', 'Tần số quét']],
  gio: [['thoi luong nghe', 'Thời lượng nghe']],
  w: [['cong suat', 'Công suất đầu ra'], ['dau ra', 'Công suất đầu ra'], ['sac', 'Sạc']],
};

export function browseRequest(content, aliases = {}) {
  const text = words(content);
  const raw = foldCatalogText(content);
  const matches = Object.keys(fieldsByType).flatMap(category =>
    [category, ...defaults[category], ...(aliases[category] || [])].map(words)
      .filter(phrase => phrase && matchPhrase(text, phrase)).map(phrase => ({ category, phrase })));
  // E.g. the shorter "sạc" alias must not override "sạc dự phòng".
  const specific = matches.filter(match => !matches.some(other => other.phrase !== match.phrase && matchPhrase(other.phrase, match.phrase)));
  const categories = [...new Set(specific.map(match => match.category))];
  const asksToBrowse = demand.test(text) || /\b(?:nao|con hang|co san)\b/.test(text);
  if (!categories.length) {
    return (asksToBrowse || text === 'sac') && /(?:^| )sac(?: a| nhe)?$/.test(text) ? { ambiguous: true } : null;
  }
  const ranges = [...raw.matchAll(priceRange)];
  const withoutRanges = raw.replace(priceRange, '');
  const prices = [...withoutRanges.replace(priceAndBelow, '').matchAll(priceLimit)]
    .map(([, op, value, unit]) => [op, number(value) * (moneyScale[unit] || 1)]);
  for (const pattern of [approximatePrice, priceAndBelow]) {
    for (const [, value, unit] of withoutRanges.matchAll(pattern)) {
      prices.push(['<=', number(value) * (moneyScale[unit] || 1)]);
    }
  }
  for (const [, low, lowUnit, high, highUnit] of ranges) {
    prices.push(['>=', number(low) * (moneyScale[lowUnit || highUnit] || 1)], ['<=', number(high) * (moneyScale[highUnit] || 1)]);
  }
  const specs = [...raw.matchAll(measurements)].map(match => {
    const [, op, value, unit] = match;
    const before = words(raw.slice(0, match.index)).split(' ').slice(-5).join(' ');
    const fields = fieldsByType[categories[0]];
    const available = attributesByUnit[unit].filter(([, label]) => fields.includes(label));
    const field = (available.find(([alias]) => matchPhrase(before, alias)) || (available.length === 1 ? available[0] : []))[1];
    return { op, bound: number(value), unit, field };
  });
  if (!asksToBrowse && !specific.some(({ phrase }) => phrase === text) && !prices.length && !specs.length) return null;
  if (categories.length !== 1) return { ambiguous: true };
  const { category, phrase } = specific[0];
  return { category, phrase, prices, specs,
    priceDescending: prices.some(([op]) => upperPriceOperators.has(op)),
    advice: /\b(?:de|phu hop voi) (?:di du lich|di lam|di hoc|mang di|nghe nhac|chay bo)\b/.test(text),
    canonical: phrase === words(category) ? content : category + ' — ' + content,
    unclearPrice: /\b(?:duoi|toi da|khong qua|tren|it nhat|toi thieu)\s*\d/.test(raw) && !prices.length && !specs.length,
  };
}

export function browseProducts(products, request) {
  const matching = products.filter(product => product.category === request.category && product.stock > 0 &&
    request.prices.every(([op, amount]) => meets(product.price, op, amount)) &&
    request.specs.every(({ op, bound, field, unit }) => {
      const value = foldCatalogText(String(product.specs[field] || ''));
      // Multiple published values or ranges need a more precise interpretation.
      const found = [...value.matchAll(new RegExp('(\\d+(?:[.,]\\d+)*)\\s*' + unit + '\\b', 'g'))];
      return found.length === 1 && !/\d\s*[-–—]\s*\d/.test(value) && meets(number(found[0][1]), op, bound);
    }));
  const direction = request.priceDescending ? -1 : 1;
  return [...new Map(matching.map(product => [product.id, product])).values()]
    .sort((a, b) => direction * (a.price - b.price) || a.id.localeCompare(b.id));
}
