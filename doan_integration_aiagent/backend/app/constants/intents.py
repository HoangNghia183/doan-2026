"""
Canonical intent definitions shared across the system.
Add new intents here only — all other files reference this list.
"""
from typing import TypedDict


class IntentMeta(TypedDict):
    slug: str
    label_vi: str
    description_vi: str
    example_user_message: str
    example_assistant_style: str
    needs_products: bool
    needs_knowledge_base: bool


CANONICAL_INTENTS: list[IntentMeta] = [
    {
        "slug": "greeting",
        "label_vi": "Chào hỏi",
        "description_vi": "Khách chào hỏi hoặc bắt đầu cuộc trò chuyện",
        "example_user_message": "Xin chào! Shop còn mở cửa không?",
        "example_assistant_style": "Thân thiện, ngắn gọn, hỏi nhu cầu khách",
        "needs_products": False,
        "needs_knowledge_base": False,
    },
    {
        "slug": "product_query",
        "label_vi": "Hỏi sản phẩm",
        "description_vi": "Hỏi về sản phẩm cụ thể, tìm kiếm, so sánh, hỏi giá",
        "example_user_message": "Áo thun này có màu trắng size L không? Giá bao nhiêu?",
        "example_assistant_style": "Chi tiết, nêu rõ giá và thuộc tính, kèm hình ảnh",
        "needs_products": True,
        "needs_knowledge_base": False,
    },
    {
        "slug": "promotion_query",
        "label_vi": "Hỏi khuyến mãi",
        "description_vi": "Hỏi về khuyến mãi, giảm giá, voucher, mã giảm giá",
        "example_user_message": "Shop có mã giảm giá nào không? Đơn bao nhiêu được miễn ship?",
        "example_assistant_style": "Tích cực, nêu rõ điều kiện và hạn sử dụng",
        "needs_products": True,
        "needs_knowledge_base": True,
    },
    {
        "slug": "order_tracking",
        "label_vi": "Theo dõi đơn hàng",
        "description_vi": "Hỏi trạng thái đơn hàng, vị trí giao hàng, thời gian nhận hàng",
        "example_user_message": "Đơn hàng DH-001 của tôi đến đâu rồi? Khi nào giao?",
        "example_assistant_style": "Rõ ràng, cung cấp trạng thái và dự kiến giao hàng",
        "needs_products": False,
        "needs_knowledge_base": True,
    },
    {
        "slug": "order_query",
        "label_vi": "Truy vấn đơn hàng",
        "description_vi": "Hỏi về đơn hàng, hủy đơn, thay đổi địa chỉ, thanh toán",
        "example_user_message": "Tôi muốn đổi địa chỉ giao hàng của đơn DH-002 được không?",
        "example_assistant_style": "Hướng dẫn quy trình, yêu cầu thông tin cần thiết",
        "needs_products": False,
        "needs_knowledge_base": True,
    },
    {
        "slug": "contact_collection",
        "label_vi": "Thu thập thông tin liên hệ",
        "description_vi": "Khách cung cấp hoặc AI thu thập tên, SĐT, địa chỉ để liên hệ",
        "example_user_message": "Tôi là Nguyễn Văn An, SĐT 0901234567, muốn được tư vấn thêm",
        "example_assistant_style": "Xác nhận thông tin đã nhận, hẹn nhân viên liên hệ",
        "needs_products": False,
        "needs_knowledge_base": False,
    },
    {
        "slug": "contact_request",
        "label_vi": "Yêu cầu tư vấn",
        "description_vi": "Khách yêu cầu được nhân viên tư vấn trực tiếp, xin thông tin liên hệ",
        "example_user_message": "Cho tôi xin số hotline để tôi gọi trực tiếp",
        "example_assistant_style": "Cung cấp kênh liên hệ, đề nghị để lại thông tin",
        "needs_products": False,
        "needs_knowledge_base": False,
    },
    {
        "slug": "complaint",
        "label_vi": "Khiếu nại",
        "description_vi": "Khách phàn nàn, không hài lòng, sản phẩm lỗi, muốn đổi trả",
        "example_user_message": "Sản phẩm tôi nhận bị lỗi, tôi muốn đổi trả",
        "example_assistant_style": "Xin lỗi, đồng cảm, hướng dẫn quy trình đổi trả",
        "needs_products": False,
        "needs_knowledge_base": True,
    },
    {
        "slug": "escalate",
        "label_vi": "Chuyển nhân viên",
        "description_vi": "Khách yêu cầu gặp người thật, không muốn chat với AI",
        "example_user_message": "Cho tôi nói chuyện với nhân viên thật, không cần AI",
        "example_assistant_style": "Lịch sự, thông báo chuyển tiếp, yêu cầu chờ",
        "needs_products": False,
        "needs_knowledge_base": False,
    },
    {
        "slug": "product_count",
        "label_vi": "Hỏi số lượng sản phẩm",
        "description_vi": "Hỏi về tổng số sản phẩm, còn hàng bao nhiêu loại, số lượng kho",
        "example_user_message": "Shop bạn đang có bao nhiêu loại sản phẩm?",
        "example_assistant_style": "Ngắn gọn, nêu số liệu cụ thể",
        "needs_products": False,
        "needs_knowledge_base": False,
    },
    {
        "slug": "general",
        "label_vi": "Câu hỏi chung",
        "description_vi": "Câu hỏi không thuộc các danh mục cụ thể ở trên",
        "example_user_message": "Shop có giao hàng tận nơi không? Có nhận ship COD không?",
        "example_assistant_style": "Linh hoạt, dựa trên kiến thức cơ sở dữ liệu và sản phẩm",
        "needs_products": True,
        "needs_knowledge_base": True,
    },
]

# Set of valid slugs for fast validation
VALID_INTENT_SLUGS: set[str] = {i["slug"] for i in CANONICAL_INTENTS}

# Alias mapping: old/variant slugs → canonical slug
INTENT_ALIAS_MAP: dict[str, str] = {
    "escalation": "escalate",
    "contact_info": "contact_collection",
    "order": "order_query",
    "order_status": "order_tracking",
    "faq": "general",
    "unknown": "general",
}


def normalize_intent(slug: str) -> str:
    """Normalize an intent slug to its canonical form. Returns 'general' if unknown."""
    slug = slug.strip().lower()
    if slug in VALID_INTENT_SLUGS:
        return slug
    return INTENT_ALIAS_MAP.get(slug, "general")


def is_valid_intent(slug: str) -> bool:
    """Check if a slug is a valid canonical intent."""
    return slug in VALID_INTENT_SLUGS
