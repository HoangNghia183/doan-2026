// Camera capabilities for known Mạch Mobile models, based on manufacturer specs.
// The tier is a storefront recommendation priority, not a measured image quality score.
const profiles = new Map(Object.entries({
  'Galaxy S25 Ultra': { tier: 3, main: 200, ultraWide: 50, tele: [3, 5], lowLight: 'Camera chính có OIS và khẩu độ f/1.7', video: 'quay 4K và có chống rung quang học ở camera chính' },
  'Galaxy S25': { tier: 3, main: 50, ultraWide: 12, tele: [3], lowLight: 'Camera chính có OIS và khẩu độ f/1.8', video: 'quay 4K và có chống rung quang học ở camera chính' },
  'iPhone 17': { tier: 3, main: 48, ultraWide: 48, crop2x: true, lowLight: 'Camera chính có chống rung dịch chuyển cảm biến và chế độ Ban đêm', video: 'quay 4K Dolby Vision và có chống rung dịch chuyển cảm biến ở camera chính' },
  'Google Pixel 9': { tier: 2, main: 50, ultraWide: 48, crop2x: true, lowLight: 'Có Night Sight để chụp cảnh thiếu sáng', video: 'quay 4K và có chống rung quang học ở camera chính' },
  'Google Pixel 9a': { tier: 2, main: 48, ultraWide: 13, lowLight: 'Có Night Sight để chụp cảnh thiếu sáng' },
  'iPhone 16': { tier: 2, main: 48, ultraWide: 12, crop2x: true, lowLight: 'Camera chính có chống rung dịch chuyển cảm biến và chế độ Ban đêm', video: 'quay 4K Dolby Vision và có chống rung dịch chuyển cảm biến ở camera chính' },
  'iPhone 16 Plus': { tier: 2, main: 48, ultraWide: 12, crop2x: true, lowLight: 'Camera chính có chống rung dịch chuyển cảm biến và chế độ Ban đêm', video: 'quay 4K Dolby Vision và có chống rung dịch chuyển cảm biến ở camera chính' },
  'iPhone 16e': { tier: 1, main: 48, crop2x: true, lowLight: 'Camera chính có OIS và chế độ Ban đêm', video: 'quay 4K Dolby Vision và có OIS ở camera chính' },
  'Galaxy A56 5G': { tier: 1, main: 50, ultraWide: 12, lowLight: 'Camera chính có OIS, giúp giảm rung tay khi chụp cảnh tĩnh', basic: true },
  'Galaxy A36 5G': { tier: 1, main: 50, ultraWide: 8, lowLight: 'Camera chính có OIS, giúp giảm rung tay khi chụp cảnh tĩnh', basic: true },
  'Redmi Note 14': { tier: 1, main: 108, basic: true },
}));

const scenes = [
  { id: 'zoom', label: 'chụp xa', pattern: /\b(?:chup xa|zoom(?: quang(?: hoc)?)?|tele(?:photo)?|san khau|concert)\b/ },
  { id: 'portrait', label: 'chụp chân dung', pattern: /\b(?:chan dung|xoa phong)\b/ },
  { id: 'landscape', label: 'chụp phong cảnh', pattern: /\b(?:phong canh|goc (?:sieu )?rong)\b/ },
  { id: 'night', label: 'chụp ban đêm', pattern: /\b(?:ban dem|chup dem|thieu sang|anh dem|night mode)\b/ },
  { id: 'video', label: 'quay video', pattern: /\b(?:quay video|quay phim|vlog)\b/ },
];

export const photoSceneFrom = text => scenes.find(scene => scene.pattern.test(text));

const profileFor = product => product.specs.Camera ? profiles.get(product.name) : undefined;
const lens = profile => profile.tele.join('× và ') + '×';
const maxTele = profile => profile.tele?.at(-1) ?? 0;

function score(profile, scene) {
  const optical = maxTele(profile);
  switch (scene?.id) {
    case 'zoom': return optical;
    case 'portrait': return optical ? 300 + profile.tier : profile.crop2x ? 200 + profile.tier : 0;
    case 'landscape': return profile.ultraWide ? 10 * profile.tier + profile.ultraWide : 0;
    case 'night': return profile.lowLight ? profile.tier : 0;
    case 'video': return profile.video ? profile.tier : 0;
    default: return 100 * profile.tier + 10 * optical + Math.floor((profile.ultraWide ?? 0) / 5);
  }
}

export function rankCameraPhones(products, scene, economy) {
  return products.flatMap(product => {
    const profile = profileFor(product);
    const priority = profile ? score(profile, scene) : 0;
    return priority ? [{ product, priority }] : [];
  }).sort((a, b) => economy ? a.product.price - b.product.price || b.priority - a.priority
    : b.priority - a.priority || a.product.price - b.product.price)
    .map(({ product }) => product);
}

export function cameraReason(product, scene) {
  const profile = profileFor(product);
  if (scene?.id === 'zoom' || (scene?.id === 'portrait' && profile.tele)) {
    return 'Tele quang học ' + lens(profile) + (scene.id === 'zoom'
      ? ' giúp lấy khung hình hẹp hơn khi chủ thể ở xa.' : ' phù hợp khi cần đứng xa hơn để lấy khung chân dung.');
  }
  if (scene?.id === 'portrait') return 'Mức 2× lấy từ camera chính, phù hợp với khung chân dung hẹp. Máy không có ống kính tele riêng.';
  if (scene?.id === 'landscape') return 'Camera góc siêu rộng ' + profile.ultraWide + ' MP giúp lấy nhiều cảnh hơn trong một khung hình.';
  if (scene?.id === 'night') return profile.lowLight + '.';
  if (scene?.id === 'video') return 'Hỗ trợ ' + profile.video + '.';
  if (profile.tele) return 'Góc siêu rộng ' + profile.ultraWide + ' MP cho phong cảnh, tele quang học ' + lens(profile) + ' cho chân dung hoặc chủ thể ở xa.';
  if (profile.basic) return 'Camera chính ' + profile.main + ' MP cho ảnh thường ngày trong tầm giá. Máy không có ống kính tele riêng.';
  const wide = profile.ultraWide ? ' và camera góc siêu rộng ' + profile.ultraWide + ' MP cho ảnh nhóm hoặc phong cảnh' : '';
  return 'Camera chính ' + profile.main + ' MP' + wide + '. ' +
    (profile.crop2x ? 'Mức 2× lấy từ camera chính.' : 'Máy không có ống kính tele riêng.');
}
