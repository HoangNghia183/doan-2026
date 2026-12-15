import { CheckoutError } from '../shop-shared/checkout.mjs';
import { cameraReason, rankCameraPhones } from './camera-advice.mjs';

export const money = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });
export const couponQuestion = /\b(?:(?:xem|liet ke|goi y) (?:cac )?ma(?: giam gia| dung duoc)|(?:co|con|dung) (?:the )?(?:ma(?: giam gia)?|voucher|coupon) (?:nao|gi|duoc)|(?:ma(?: giam gia)?|voucher|coupon|uu dai|khuyen mai) (?:nao|gi)|dang co (?:uu dai|khuyen mai)|(?:co|con) (?:uu dai|khuyen mai))\b/;
export const couponPrompt = 'Nhập mã giảm giá, nhắn “Xem mã dùng được” hoặc “Bỏ qua”.';

export function budgetFrom(text) {
  const match = /\b(\d{1,3}(?:[.,]\d{1,3})?)\s*(trieu|tr|cu)\b/.exec(text);
  if (!match) return null;
  const before = text.slice(0, match.index);
  const after = text.slice(match.index + match[0].length);
  const strict = /\bduoi\s*$/.test(before);
  return { amount: Math.round(Number(match[1].replace(',', '.')) * 1e6), strict,
    ceiling: strict || /\b(?:toi da|khong qua|khong vuot(?: qua)?|khoang|tam|quanh|xap xi)(?:\s+gia)?\s*$/.test(before)
      || /^\s+tro xuong\b/.test(after) };
}

const games = [
  { name: 'Genshin Impact', pattern: /\bgenshin(?: impact)?\b/, demanding: true },
  { name: 'Honkai', pattern: /\bhonkai\b/ },
  { name: 'PUBG Mobile', pattern: /\bpubg(?: mobile)?\b/, minRam: 8, compare: comparePubg, reason: pubgReason },
  { name: 'Liên Quân Mobile', pattern: /\b(?:lien quan mobile|(?:choi|danh|doi sang)(?: ca)? lien quan)\b|\b(?:con|va|lan|voi) lien quan(?=$| (?:\d|(?:thi|tam|duoi|khoang|toi da|voi|va|lan)\b))|^lien quan(?:$| (?=\d|tam\b|duoi\b|khoang\b|toi da\b|thi\b))/,
    minRam: 6, compare: compareArena, reason: arenaReason },
  { name: 'Tốc Chiến', pattern: /\btoc chien\b/ },
  { name: 'Free Fire', pattern: /\bfree fire\b/, minRam: 4, compare: compareFreeFire, reason: freeFireReason },
];

export const gamesFrom = text => games.filter(game => game.pattern.test(text));

export function useFrom(text, gameProfiles = gamesFrom(text)) {
  if (gameProfiles.length || /\b(?:game|gaming)\b/.test(text)) return 'game';
  if (/\b(?:chup (?:anh|chan dung|phong canh|dem|xa)|quay (?:video|phim)|camera (?:tot|dep))\b/.test(text)) return 'camera';
  if (/\b(?:pin trau|pin lau|pin ben|dung ca ngay)\b/.test(text)) return 'battery';
  return null;
}

// Conservative grouping for the exact chips in the demo catalog. Unknown chips
// remain unranked and can still be described using their published specs.
const gamingChip = new Map([
  ['Snapdragon 8 Elite for Galaxy', 3], ['Apple A19', 3], ['Apple A18', 3],
  ['Google Tensor G4', 2], ['Exynos 1580', 2],
  ['Snapdragon 6 Gen 3', 1], ['MediaTek Helio G99-Ultra', 1],
].map(([name, rank]) => [name.toLowerCase(), rank]));
const performanceTier = 3;
const chipRank = product => gamingChip.get((product.specs.Chip || '').trim().toLowerCase()) || 0;
const ram = product => Number(/^\d+/.exec(product.specs.RAM || '')?.[0]) || 0;
const refresh = product => Number(/(\d+)\s*Hz/i.exec(product.specs['Tần số quét'] || '')?.[1]) || 0;

function comparePubg(a, b) {
  return chipRank(b) - chipRank(a) || ram(b) - ram(a) || refresh(b) - refresh(a) || a.price - b.price;
}

function compareArena(a, b) {
  return refresh(b) - refresh(a) || chipRank(b) - chipRank(a) || ram(b) - ram(a) || a.price - b.price;
}

function compareFreeFire(a, b) {
  return a.price - b.price || chipRank(b) - chipRank(a);
}

export function advise(products, preference) {
  const { budget, use, economy, priceLimited, gameProfiles = [], photoScene } = preference;
  const demanding = gameProfiles.some(game => game.demanding);
  const profileRam = Math.max(0, ...gameProfiles.map(game => game.minRam || (game.demanding ? 6 : 0)));
  const active = products.filter(p => p.stock > 0 && (!p.category || p.category === 'Điện thoại'));
  const eligible = active.filter(p => !budget || (budget.strict
    ? p.price < budget.amount
    : p.price <= budget.amount * (budget.ceiling || use === 'game' || use === 'camera' ? 1 : 1.1)));
  let ranked = eligible;
  if (use === 'game') {
    const performance = eligible.filter(product => chipRank(product) === performanceTier);
    const affordable = eligible.filter(product => chipRank(product) > 0 && chipRank(product) < performanceTier);
    if (profileRam) {
      // A shared recommendation must clear the highest threshold of the games named.
      const candidates = budget || priceLimited ? eligible : economy ? affordable : demanding ? performance : eligible;
      const minChip = demanding ? 2 : 1;
      ranked = candidates.filter(product => chipRank(product) >= minChip && ram(product) >= profileRam);
    } else {
      ranked = economy || (!performance.length && (budget || priceLimited)) ? affordable : performance;
    }
  }
  const delta = p => budget ? Math.abs(budget.amount - p.price) : p.price;
  if (use === 'camera') ranked = rankCameraPhones(eligible, photoScene, economy);
  else ranked.sort((a, b) => {
    if (budget?.ceiling && !use) return b.price - a.price;
    if (budget && !use) return delta(a) - delta(b);
    if (use === 'game') {
      if (economy && !budget && !priceLimited) return compareFreeFire(a, b);
      if (demanding) {
        return chipRank(b) - chipRank(a) || ram(b) - ram(a) ||
          (parseInt(b.specs['Dung lượng'], 10) || 0) - (parseInt(a.specs['Dung lượng'], 10) || 0) || a.price - b.price;
      }
      if (gameProfiles.length > 1) return comparePubg(a, b);
      const gameCompare = gameProfiles[0]?.compare;
      if (gameCompare) return gameCompare(a, b);
      return chipRank(b) - chipRank(a) || refresh(b) - refresh(a) || ram(b) - ram(a) || a.price - b.price;
    }
    if (use === 'battery') return Number(Boolean(b.specs.Pin)) - Number(Boolean(a.specs.Pin)) || delta(a) - delta(b);
    return delta(a) - delta(b);
  });
  const seen = new Set();
  const suggestions = ranked.filter(p => {
    if (seen.has(p.name)) return false;
    seen.add(p.name);
    return true;
  }).slice(0, 3);
  return budget?.ceiling && use === 'battery' ? suggestions.sort((a, b) => b.price - a.price) : suggestions;
}

function pubgReason(product) {
  const { Chip, RAM } = product.specs;
  const setting = chipRank(product) === performanceTier
    ? 'Cấu hình mình ưu tiên nếu bạn muốn chừa dư sức xử lý cho các trận PUBG Mobile.'
    : 'Khi chơi PUBG Mobile, nên bắt đầu với đồ họa thấp và chọn mức khung hình game hỗ trợ trên máy.';
  return Chip + ', RAM ' + RAM + '. ' + setting;
}

function arenaReason(product, compact) {
  const { Chip, RAM, 'Tần số quét': screen } = product.specs;
  const display = refresh(product) > 60
    ? 'Màn hình ' + screen + ' có lợi khi rê bản đồ hoặc giao tranh nếu Liên Quân hỗ trợ mức khung hình tương ứng.'
    : 'Khi giao tranh trong Liên Quân, nên chọn mức khung hình máy duy trì ổn định.';
  return compact ? display : Chip + ', RAM ' + RAM + '. ' + display;
}

function freeFireReason(product) {
  const { Chip, RAM, 'Dung lượng': storage } = product.specs;
  return Chip + ', RAM ' + RAM + ' cho nhu cầu chơi Free Fire với chi phí thấp.' +
    (storage ? ' Bộ nhớ ' + storage + ' để cài game và tải thêm tài nguyên.' : '');
}

function gameReason(product, game, compact = false) {
  if (game.reason) return game.reason(product, compact);
  const { Chip, RAM, 'Dung lượng': storage, 'Tần số quét': screen } = product.specs;
  const configuration = [Chip, RAM && 'RAM ' + RAM].filter(Boolean).join(' và ');
  if (game.demanding) {
    const storageNote = storage && 'Bộ nhớ ' + storage + ' cho game và các bản cập nhật.';
    const reason = chipRank(product) === performanceTier
      ? configuration + ', cấu hình mình ưu tiên cho ' + game.name + '.'
      : configuration + '. Nên bắt đầu ở mức đồ họa thấp rồi điều chỉnh theo trải nghiệm.';
    return [reason, storageNote].filter(Boolean).join(' ');
  }
  return [configuration + ' để cân nhắc cho ' + game.name + '.',
    screen && 'Màn hình ' + screen + ' giúp chuyển động mượt hơn khi game hỗ trợ.'].filter(Boolean).join(' ');
}

export function adviceReply(products, { budget, use, priceLimited, economy, gameProfiles = [], photoScene }, style = 0) {
  const gaming = use === 'game';
  const gameNames = new Intl.ListFormat('vi').format(gameProfiles.map(game => game.name));
  const gameContext = (gameProfiles.length === 2 ? 'cả ' : '') + gameNames;
  const constrained = Boolean(budget || priceLimited || economy);
  const camera = use === 'camera';
  const photoPurpose = photoScene?.label ?? 'chụp ảnh';
  if (!products.length) return {
    items: [],
    intro: camera
      ? 'Mình chưa tìm được điện thoại còn hàng phù hợp để ' + photoPurpose +
        (constrained ? ' trong mức giá bạn nêu.' : '.')
      : gameNames
      ? 'Mình chưa tìm được máy còn hàng phù hợp để chơi ' + gameContext + (constrained ? ' theo ngân sách bạn nêu.' : '.')
      : gaming
      ? constrained
        ? 'Mình chưa tìm được máy còn hàng phù hợp với các điều kiện chơi game bạn nêu. Bạn thường chơi game nào để mình lọc thêm?'
        : 'Hiện chưa có mẫu còn hàng trong nhóm ưu tiên cho game nặng. Bạn thường chơi game nào và dự kiến chi bao nhiêu?'
      : budget
        ? 'Hiện mình chưa có máy còn hàng trong tầm ' + money.format(budget.amount) + '. Bạn muốn mình tìm ở tầm giá khác không ạ?'
        : 'Hiện cửa hàng chưa có máy còn hàng để giới thiệu. Bạn có muốn xem danh mục không ạ?',
  };
  const intro = gameNames
    ? 'Để chơi ' + gameContext + (budget ? ' với ngân sách ' + (budget.strict ? 'dưới ' : 'tối đa ') + money.format(budget.amount)
      : priceLimited ? ' trong khoảng giá bạn nêu' : '') + ', mình gợi ý các mẫu còn hàng sau:'
    : gaming ? chipRank(products[0]) === performanceTier
    ? 'Các mẫu mình ưu tiên cho nhu cầu chơi game, dựa trên chip và màn hình:'
    : 'Đây là các mẫu giá dễ tiếp cận hơn cho game phổ thông. Với game nặng, bạn có thể cần giảm thiết lập đồ họa:'
    : camera ? 'Các mẫu mình ưu tiên để ' + photoPurpose +
      (budget ? ' với ngân sách ' + (budget.strict ? 'dưới ' : 'tối đa ') + money.format(budget.amount)
        : priceLimited ? ' trong khoảng giá bạn nêu' : '') + ':'
    : budget ? 'Đây là những mẫu mình gợi ý theo ngân sách của bạn:'
      : 'Bạn có thể cân nhắc những mẫu sau:';
  const benefit = {
    'Chip': 'để bạn đối chiếu với yêu cầu cấu hình của game',
    'Màn hình': 'cho không gian hiển thị khi chơi hoặc xem nội dung',
    'Tần số quét': 'để chuyển động trông mượt hơn ở nội dung hỗ trợ',
    'RAM': 'hữu ích khi chuyển giữa game và ứng dụng',
    'Dung lượng': use === 'game' ? 'để dành chỗ cho game và các bản cập nhật' : 'để lưu ứng dụng và dữ liệu',
    'Pin': 'để bạn cân nhắc theo nhu cầu sử dụng',
    'Sạc': 'để đối chiếu với bộ sạc bạn đang dùng',
  };
  const angles = use === 'game' ? [
    ['Chip', 'Màn hình', 'RAM'], ['Tần số quét', 'RAM', 'Chip'], ['Dung lượng', 'Pin', 'Chip'],
  ] : use === 'battery' ? [['Pin', 'Sạc'], ['Pin', 'Màn hình'], ['Pin', 'Dung lượng']]
      : [['Chip', 'RAM'], ['Màn hình', 'Tần số quét'], ['Dung lượng', 'Pin']];
  const openings = ['Bạn có thể cân nhắc', 'Một lựa chọn khác là', 'Mẫu đáng xem thêm là'];
  const items = products.map((product, i) => {
    const keys = angles[i].filter(key => product.specs[key]).slice(0, 2);
    const reasons = camera ? [cameraReason(product, photoScene)]
      : gameProfiles.length > 1
      ? gameProfiles.map(game => game.name + ' — ' + gameReason(product, game, true))
      : gameProfiles.length ? [gameReason(product, gameProfiles[0])]
        : keys.length ? [keys.map(key => key + ' ' + product.specs[key] + ', ' + benefit[key]).join('; ') + '.'] : [];
    const over = budget && product.price > budget.amount ? ' (cao hơn mức bạn nêu ' + money.format(product.price - budget.amount) + ')' : '';
    const price = money.format(product.price) + over;
    return {
      title: product.name,
      details: [product.variant, price, ...reasons].filter(Boolean),
      plainText: openings[(i + style) % openings.length] + ' ' + product.name + ' (' + product.variant +
        ') — ' + price + '.' + (reasons.length ? (gameProfiles.length > 1 ? '\n' : ' ') +
          reasons.join('\n') : ''),
    };
  });
  const next = gameNames ? constrained ? '' : 'Bạn dự kiến chi bao nhiêu để mình lọc sát hơn ạ?'
    : gaming ? constrained ? 'Bạn thường chơi game nào để mình lọc thêm ạ?'
    : 'Bạn thường chơi game nào và dự kiến chi bao nhiêu để mình lọc thêm ạ?'
    : camera ? photoScene ? (constrained ? '' : 'Bạn dự kiến chi bao nhiêu để mình lọc thêm?')
      : constrained ? 'Bạn thường chụp chân dung, phong cảnh hay ảnh ban đêm?'
        : 'Bạn thường chụp chân dung, phong cảnh hay ảnh ban đêm, và dự kiến chi bao nhiêu?'
    : 'Bạn ưu tiên cấu hình, pin hay camera hơn ạ?';
  return { intro, items, footer: next };
}

export function publicCoupons(db, subtotal, quote) {
  return db.prepare('SELECT code, kind, value, min_subtotal FROM coupons WHERE is_public=1 ORDER BY code').all()
    .flatMap(coupon => {
      try {
        const totals = quote(coupon.code, subtotal ?? Math.max(1, coupon.min_subtotal));
        return [{ ...coupon, discount: totals.discount_amount }];
      } catch (error) {
        if (!(error instanceof CheckoutError) && !error.status) throw error;
        return [];
      }
    });
}

export function couponListText(coupons, hasCart) {
  if (!coupons.length) return hasCart
    ? 'Hiện chưa có mã công khai dùng được cho đơn này. Bạn có thể nhập mã riêng hoặc nhắn “Bỏ qua”.'
    : 'Hiện cửa hàng chưa có mã công khai khả dụng. Bạn có thể nhập mã riêng khi đặt hàng.';
  return [hasCart ? 'Các mã dùng được cho đơn này:' : 'Các mã công khai hiện có:',
    ...coupons.map((c, i) => (i + 1) + '. ' + c.code + ' — giảm ' +
      (hasCart || c.kind === 'fixed' ? money.format(hasCart ? c.discount : c.value) : c.value + '%') +
      (c.min_subtotal ? ' cho tiền hàng từ ' + money.format(c.min_subtotal) : '')),
    hasCart ? 'Nhập mã hoặc nhắn “Chọn mã 1” theo số trong danh sách. Bạn cũng có thể nhắn “Bỏ qua”.'
      : 'Bạn chọn máy trước, mình sẽ kiểm tra mã dùng được và tính số tiền giảm cho đơn nhé.',
  ].join('\n');
}
