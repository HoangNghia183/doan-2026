const TAG_LABELS: Record<string, string> = {
  faq: 'Câu hỏi thường gặp',
  policy: 'Chính sách',
  onboarding: 'Hội nhập',
  operations: 'Vận hành',
  legal: 'Pháp lý',
  tax: 'Thuế',
  'labor-law': 'Lao động',
  'social-insurance': 'BHXH/BHYT',
  'consumer-rights': 'Quyền lợi người tiêu dùng',
  ecommerce: 'Thương mại điện tử',
  'ecommerce-law': 'Pháp lý TMĐT',
  customer: 'Khách hàng',
  staff: 'Nhân viên',
  shipping: 'Vận chuyển',
  website: 'Website',
  document: 'Tài liệu',
  privacy: 'Quyền riêng tư',
};

export function formatTagLabel(tag: string): string {
  return TAG_LABELS[tag] || tag;
}
