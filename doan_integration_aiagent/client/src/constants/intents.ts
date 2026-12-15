/**
 * Canonical intent definitions — single source of truth for frontend.
 * Add new intents here only; all components reference this list.
 */

export interface IntentMeta {
  slug: string;
  label: string;
  description: string;
  exampleUserMessage: string;
  exampleAssistantStyle: string;
  needsProducts: boolean;
  needsKnowledgeBase: boolean;
  icon: string; // lucide icon name
  color: string; // tailwind color tokens
}

export const CANONICAL_INTENTS: IntentMeta[] = [
  {
    slug: 'greeting',
    label: 'Chào hỏi',
    description: 'Khách chào hỏi hoặc bắt đầu cuộc trò chuyện',
    exampleUserMessage: 'Xin chào! Shop còn mở cửa không?',
    exampleAssistantStyle: 'Thân thiện, ngắn gọn, hỏi nhu cầu khách',
    needsProducts: false,
    needsKnowledgeBase: false,
    icon: 'Hand',
    color: 'emerald',
  },
  {
    slug: 'product_query',
    label: 'Hỏi sản phẩm',
    description: 'Tìm kiếm, hỏi giá, so sánh, hỏi thuộc tính sản phẩm',
    exampleUserMessage: 'Áo thun này có màu trắng size L không? Giá bao nhiêu?',
    exampleAssistantStyle: 'Chi tiết, nêu rõ giá và thuộc tính, kèm hình ảnh',
    needsProducts: true,
    needsKnowledgeBase: false,
    icon: 'ShoppingBag',
    color: 'blue',
  },
  {
    slug: 'promotion_query',
    label: 'Hỏi khuyến mãi',
    description: 'Hỏi về khuyến mãi, giảm giá, voucher, mã giảm giá',
    exampleUserMessage: 'Shop có mã giảm giá nào không? Đơn bao nhiêu được miễn ship?',
    exampleAssistantStyle: 'Tích cực, nêu rõ điều kiện và hạn sử dụng',
    needsProducts: true,
    needsKnowledgeBase: true,
    icon: 'Tag',
    color: 'orange',
  },
  {
    slug: 'order_tracking',
    label: 'Theo dõi đơn hàng',
    description: 'Hỏi trạng thái đơn hàng, vị trí giao hàng, thời gian nhận hàng',
    exampleUserMessage: 'Đơn hàng DH-001 của tôi đến đâu rồi? Khi nào giao?',
    exampleAssistantStyle: 'Rõ ràng, cung cấp trạng thái và dự kiến giao hàng',
    needsProducts: false,
    needsKnowledgeBase: true,
    icon: 'Truck',
    color: 'violet',
  },
  {
    slug: 'order_query',
    label: 'Truy vấn đơn hàng',
    description: 'Hủy đơn, thay đổi địa chỉ, hỏi về thanh toán',
    exampleUserMessage: 'Tôi muốn đổi địa chỉ giao hàng của đơn DH-002 được không?',
    exampleAssistantStyle: 'Hướng dẫn quy trình, yêu cầu thông tin cần thiết',
    needsProducts: false,
    needsKnowledgeBase: true,
    icon: 'ClipboardList',
    color: 'indigo',
  },
  {
    slug: 'contact_collection',
    label: 'Thu thập liên hệ',
    description: 'AI thu thập tên, SĐT, địa chỉ để nhân viên follow-up',
    exampleUserMessage: 'Tôi là Nguyễn Văn An, SĐT 0901234567, muốn được tư vấn thêm',
    exampleAssistantStyle: 'Xác nhận thông tin đã nhận, hẹn nhân viên liên hệ',
    needsProducts: false,
    needsKnowledgeBase: false,
    icon: 'UserCheck',
    color: 'teal',
  },
  {
    slug: 'contact_request',
    label: 'Yêu cầu tư vấn',
    description: 'Khách muốn nhân viên gọi lại hoặc tư vấn trực tiếp',
    exampleUserMessage: 'Cho tôi xin số hotline để tôi gọi trực tiếp',
    exampleAssistantStyle: 'Cung cấp kênh liên hệ, đề nghị để lại thông tin',
    needsProducts: false,
    needsKnowledgeBase: false,
    icon: 'Phone',
    color: 'cyan',
  },
  {
    slug: 'complaint',
    label: 'Khiếu nại',
    description: 'Phàn nàn, không hài lòng, sản phẩm lỗi, muốn đổi trả',
    exampleUserMessage: 'Sản phẩm tôi nhận bị lỗi, tôi muốn đổi trả',
    exampleAssistantStyle: 'Xin lỗi, đồng cảm, hướng dẫn quy trình đổi trả',
    needsProducts: false,
    needsKnowledgeBase: true,
    icon: 'AlertCircle',
    color: 'red',
  },
  {
    slug: 'escalate',
    label: 'Chuyển nhân viên',
    description: 'Khách yêu cầu gặp người thật, không muốn chat với AI',
    exampleUserMessage: 'Cho tôi nói chuyện với nhân viên thật',
    exampleAssistantStyle: 'Lịch sự, thông báo chuyển tiếp, yêu cầu chờ',
    needsProducts: false,
    needsKnowledgeBase: false,
    icon: 'HeadphonesIcon',
    color: 'pink',
  },
  {
    slug: 'product_count',
    label: 'Hỏi số lượng sản phẩm',
    description: 'Hỏi về tổng số loại sản phẩm, số lượng kho',
    exampleUserMessage: 'Shop bạn đang có bao nhiêu loại sản phẩm?',
    exampleAssistantStyle: 'Ngắn gọn, nêu số liệu cụ thể',
    needsProducts: false,
    needsKnowledgeBase: false,
    icon: 'BarChart3',
    color: 'amber',
  },
  {
    slug: 'general',
    label: 'Câu hỏi chung',
    description: 'Câu hỏi không thuộc các danh mục cụ thể ở trên',
    exampleUserMessage: 'Shop có giao hàng tận nơi không? Có nhận ship COD không?',
    exampleAssistantStyle: 'Linh hoạt, dựa trên kiến thức cơ sở dữ liệu',
    needsProducts: true,
    needsKnowledgeBase: true,
    icon: 'MessageCircle',
    color: 'slate',
  },
];

export const INTENT_MAP: Record<string, IntentMeta> = Object.fromEntries(
  CANONICAL_INTENTS.map((i) => [i.slug, i]),
);

export const VALID_INTENT_SLUGS = new Set(CANONICAL_INTENTS.map((i) => i.slug));
