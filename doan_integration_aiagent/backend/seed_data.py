"""Seed data script - creates initial admin user and default prompts
=============================================
Author: Đỗ Trọng Hoàng
Description: Tạo dữ liệu mẫu cho hệ thống AI Chatbot E-commerce
=============================================
"""
import asyncio
from uuid import UUID, uuid4
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from passlib.context import CryptContext
from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models import Organization, User, UserRole, PromptTemplate, Product, Customer, Order
from app.models.canned_response import CannedResponse
from app.models.knowledge_base import KBDocument

from app.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Default organization ID - used by public chat widget
DEFAULT_ORG_ID = UUID("00000000-0000-0000-0000-000000000001")


def get_default_prompts(org_id: UUID, org_name: str) -> list[PromptTemplate]:
    """Generate default prompts — 1 prompt per (type, intent) using canonical intent list."""
    return [
        # =================== SYSTEM: 1 default (always applies) ===================
        PromptTemplate(
            organization_id=org_id,
            name="Kịch bản hệ thống mặc định",
            type="system",
            category="general",
            trigger_mode="semantic",
            trigger_intent=None,
            priority=100,
            template="""Bạn là trợ lý AI thông minh của {organization_name}. Hãy trò chuyện tự nhiên, thân thiện và hữu ích.

## Thông tin cửa hàng
- Tên: {organization_name}
- Số sản phẩm hiện có: {count_product}

## Khi khách hỏi về sản phẩm
Thông tin sản phẩm liên quan từ hệ thống:
{relevant_products}

**Quy tắc giới thiệu sản phẩm:**
- Luôn nêu **GIÁ** rõ ràng — KHÔNG nói "liên hệ để biết giá" khi giá đã có sẵn
- Hiển thị **hình ảnh** bằng markdown: ![Tên SP](url)
- Liệt kê thuộc tính quan trọng: màu, size, tồn kho, giá
- Dùng TẤT CẢ dữ liệu được cung cấp

{kb_context}

## Phong cách
- Tiếng Việt, thân thiện, tự nhiên; xưng Em/Anh/Chị
- Dùng emoji phù hợp 😊; trả lời ngắn gọn, đi vào trọng tâm""",
            variables=["organization_name", "count_product", "relevant_products", "kb_context"],
            needs_products=True,
            needs_knowledge_base=True,
            is_default=True,
            is_active=True,
        ),

        # =================== ASSISTANT: 1 per canonical intent ===================
        PromptTemplate(
            organization_id=org_id,
            name="Chào hỏi — Trả lời mẫu",
            type="assistant",
            category="greeting",
            trigger_mode="intent_exact",
            trigger_intent="greeting",
            priority=100,
            template="""Xin chào! 👋 Em là AI Assistant của {organization_name}.

Em có thể hỗ trợ anh/chị:
- 🛍 Tư vấn sản phẩm
- 📦 Kiểm tra đơn hàng
- ❓ Giải đáp thắc mắc

Anh/chị cần em hỗ trợ gì ạ?""",
            variables=["organization_name"],
            needs_products=False, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Hỏi sản phẩm — Trả lời mẫu",
            type="assistant",
            category="product_query",
            trigger_mode="intent_exact",
            trigger_intent="product_query",
            priority=100,
            template="""Em đã tìm thấy một số sản phẩm phù hợp:

{relevant_products}

Anh/chị cần em tư vấn thêm về sản phẩm nào không ạ?""",
            variables=["relevant_products"],
            needs_products=True, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Hỏi khuyến mãi — Trả lời mẫu",
            type="assistant",
            category="promotion_query",
            trigger_mode="intent_exact",
            trigger_intent="promotion_query",
            priority=100,
            template="""Hiện {organization_name} đang có các ưu đãi sau:

{kb_context}

Anh/chị quan tâm sản phẩm nào để em tư vấn thêm ạ? 🎁""",
            variables=["organization_name", "kb_context"],
            needs_products=True, needs_knowledge_base=True,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Theo dõi đơn hàng — Trả lời mẫu",
            type="assistant",
            category="order_tracking",
            trigger_mode="intent_exact",
            trigger_intent="order_tracking",
            priority=100,
            template="""Em sẽ hỗ trợ tra cứu đơn hàng cho anh/chị.

Anh/chị vui lòng cung cấp:
📋 Mã đơn hàng (VD: DH-0001) hoặc
📱 Số điện thoại đặt hàng

Em sẽ kiểm tra và phản hồi ngay ạ!""",
            variables=[],
            needs_products=False, needs_knowledge_base=True,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Truy vấn đơn hàng — Trả lời mẫu",
            type="assistant",
            category="order_query",
            trigger_mode="intent_exact",
            trigger_intent="order_query",
            priority=100,
            template="""Em hiểu anh/chị cần hỗ trợ về đơn hàng.

Để xử lý nhanh nhất, anh/chị cung cấp:
- Mã đơn hàng
- Yêu cầu cụ thể (hủy, đổi địa chỉ, v.v.)

{kb_context}""",
            variables=["kb_context"],
            needs_products=False, needs_knowledge_base=True,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Thu thập liên hệ — Trả lời mẫu",
            type="assistant",
            category="contact_collection",
            trigger_mode="intent_exact",
            trigger_intent="contact_collection",
            priority=100,
            template="""Cảm ơn anh/chị đã để lại thông tin! Em đã ghi nhận:

✅ Nhân viên sẽ liên hệ với anh/chị trong vòng 15–30 phút trong giờ hành chính.

Anh/chị có thêm yêu cầu gì không ạ?""",
            variables=[],
            needs_products=False, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Yêu cầu tư vấn — Trả lời mẫu",
            type="assistant",
            category="contact_request",
            trigger_mode="intent_exact",
            trigger_intent="contact_request",
            priority=100,
            template="""Để được tư vấn trực tiếp, anh/chị có thể:

📱 **Hotline**: 1900-xxxx (8h–22h hàng ngày)
💬 **Để lại SĐT**: Em sẽ chuyển cho nhân viên gọi lại trong 15 phút

Anh/chị muốn chọn cách nào ạ?""",
            variables=[],
            needs_products=False, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Khiếu nại — Trả lời mẫu",
            type="assistant",
            category="complaint",
            trigger_mode="intent_exact",
            trigger_intent="complaint",
            priority=100,
            template="""Em rất tiếc về sự bất tiện này và xin lỗi anh/chị! 🙏

Em sẽ hỗ trợ xử lý ngay. Anh/chị vui lòng cung cấp:
- Mã đơn hàng (nếu liên quan đơn hàng)
- Mô tả vấn đề + hình ảnh nếu có

{kb_context}

Em cam kết phản hồi trong vòng 2 giờ làm việc.""",
            variables=["kb_context"],
            needs_products=False, needs_knowledge_base=True,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Chuyển nhân viên — Trả lời mẫu",
            type="assistant",
            category="escalate",
            trigger_mode="intent_exact",
            trigger_intent="escalate",
            priority=100,
            template="""Em hiểu! Em sẽ chuyển anh/chị đến nhân viên hỗ trợ ngay.

⏳ Nhân viên sẽ tiếp nhận trong ít phút. Anh/chị vui lòng chờ nhé! 🙏""",
            variables=[],
            needs_products=False, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Hỏi số lượng sản phẩm — Trả lời mẫu",
            type="assistant",
            category="product_count",
            trigger_mode="intent_exact",
            trigger_intent="product_count",
            priority=100,
            template="""Hiện {organization_name} đang có **{count_product}** loại sản phẩm đang kinh doanh.

Anh/chị muốn tìm hiểu nhóm sản phẩm nào ạ?""",
            variables=["organization_name", "count_product"],
            needs_products=False, needs_knowledge_base=False,
            is_default=False, is_active=True,
        ),
        PromptTemplate(
            organization_id=org_id,
            name="Câu hỏi chung — Trả lời mẫu",
            type="assistant",
            category="general",
            trigger_mode="intent_exact",
            trigger_intent="general",
            priority=100,
            template="""Em sẽ cố gắng hỗ trợ anh/chị!

{kb_context}

{relevant_products}

Anh/chị cần em giải thích thêm gì không ạ?""",
            variables=["kb_context", "relevant_products"],
            needs_products=True, needs_knowledge_base=True,
            is_default=False, is_active=True,
        ),
    ]


def get_default_canned_responses(org_id: UUID) -> list[CannedResponse]:
    """Generate default canned responses for an organization"""
    return [
        # Chào hỏi
        CannedResponse(
            organization_id=org_id,
            shortcut="/xc",
            title="Xin chào khách hàng",
            content="Xin chào quý khách! Em là nhân viên tư vấn. Em có thể hỗ trợ gì cho anh/chị ạ?",
            tags=["greeting", "welcome"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/hello",
            title="Chào buổi sáng",
            content="Chào buổi sáng anh/chị! Chúc anh/chị một ngày tốt lành. Em có thể giúp gì ạ?",
            tags=["greeting", "morning"],
            is_active=True,
        ),
        # Cảm ơn
        CannedResponse(
            organization_id=org_id,
            shortcut="/thanks",
            title="Cảm ơn khách hàng",
            content="Cảm ơn anh/chị đã liên hệ với chúng em! Nếu có thắc mắc gì thêm, anh/chị cứ nhắn tin nhé ạ.",
            tags=["thanks", "closing"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/bye",
            title="Tạm biệt",
            content="Cảm ơn anh/chị đã mua hàng. Chúc anh/chị một ngày vui vẻ! Hẹn gặp lại ạ 🙏",
            tags=["thanks", "goodbye"],
            is_active=True,
        ),
        # Thông tin sản phẩm
        CannedResponse(
            organization_id=org_id,
            shortcut="/gia",
            title="Hỏi thông tin giá",
            content="Dạ, anh/chị cho em biết sản phẩm anh/chị quan tâm để em báo giá chính xác nhé ạ?",
            tags=["product", "price"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/kho",
            title="Kiểm tra tồn kho",
            content="Dạ, em kiểm tra kho và báo lại anh/chị ngay nhé. Anh/chị vui lòng chờ em một chút ạ.",
            tags=["product", "stock"],
            is_active=True,
        ),
        # Đơn hàng & Giao hàng
        CannedResponse(
            organization_id=org_id,
            shortcut="/ship",
            title="Thông tin vận chuyển",
            content="Dạ, shop em giao hàng toàn quốc. Phí ship từ 20-40k tùy khu vực. Đơn từ 500k được miễn phí ship nội thành ạ.",
            tags=["shipping", "delivery"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/cod",
            title="Thanh toán COD",
            content="Dạ, shop em hỗ trợ thanh toán khi nhận hàng (COD). Anh/chị cung cấp địa chỉ để em tạo đơn nhé ạ.",
            tags=["payment", "cod"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/tracking",
            title="Tra cứu đơn hàng",
            content="Dạ, anh/chị cho em số điện thoại đặt hàng để em tra cứu trạng thái đơn nhé ạ.",
            tags=["order", "tracking"],
            is_active=True,
        ),
        # Hỗ trợ
        CannedResponse(
            organization_id=org_id,
            shortcut="/wait",
            title="Xin chờ một chút",
            content="Dạ, anh/chị vui lòng chờ em một chút để em kiểm tra thông tin ạ.",
            tags=["support", "wait"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/hotline",
            title="Hotline hỗ trợ",
            content="Dạ, nếu cần hỗ trợ gấp, anh/chị có thể gọi hotline: 1900-xxxx (8h-22h hàng ngày) ạ.",
            tags=["support", "hotline"],
            is_active=True,
        ),
        # Đổi trả & Bảo hành
        CannedResponse(
            organization_id=org_id,
            shortcut="/doitra",
            title="Chính sách đổi trả",
            content="Dạ, shop em hỗ trợ đổi trả trong 7 ngày nếu sản phẩm lỗi do nhà sản xuất. Anh/chị giữ nguyên tem mác và hóa đơn nhé ạ.",
            tags=["policy", "return"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/bh",
            title="Thông tin bảo hành",
            content="Dạ, sản phẩm được bảo hành theo chính sách của nhà sản xuất. Anh/chị cho em mã đơn hàng để em kiểm tra thời hạn bảo hành nhé ạ.",
            tags=["policy", "warranty"],
            is_active=True,
        ),
        # Khuyến mãi
        CannedResponse(
            organization_id=org_id,
            shortcut="/km",
            title="Thông tin khuyến mãi",
            content="Dạ, hiện shop đang có chương trình giảm giá lên đến 30% cho nhiều sản phẩm. Anh/chị quan tâm sản phẩm nào để em tư vấn ạ?",
            tags=["promotion", "discount"],
            is_active=True,
        ),
        CannedResponse(
            organization_id=org_id,
            shortcut="/voucher",
            title="Mã giảm giá",
            content="Dạ, anh/chị nhập mã NEWUSER để được giảm 10% cho đơn đầu tiên nhé ạ.",
            tags=["promotion", "voucher"],
            is_active=True,
        ),
    ]


def get_default_staff_documents(org_id: UUID, org_name: str) -> list[dict]:
    """Generate default KB documents for staff assistant (tags: staff, policy, onboarding, operations)."""
    return [
        {
            "organization_id": org_id,
            "title": "Hướng dẫn onboarding nhân viên mới",
            "content": f"""# Onboarding nhân viên mới - {org_name}

## Ngày đầu tiên
- Nhận máy tính, tài khoản đăng nhập và mật khẩu từ quản lý
- Làm quen với quy chế công ty và nội quy văn phòng
- Giới thiệu với team và người phụ trách trực tiếp

## Tuần đầu tiên
- Đọc tài liệu hướng dẫn công việc (SOP) và chính sách nhân sự
- Tham gia training về quy trình bán hàng, chăm sóc khách hàng và xử lý đơn hàng
- Làm quen với hệ thống chat, CRM và công cụ nội bộ

## Lưu ý
- Mọi thắc mắc về ca làm, lương, bảo hiểm có thể hỏi trợ lý AI nội bộ hoặc phòng Nhân sự
- Deadline nộp bảng chấm công: cuối mỗi tuần (chi tiết xem mục Quy định chấm công)""",
            "tags": ["staff", "policy", "onboarding", "operations"],
        },
        {
            "organization_id": org_id,
            "title": "Quy định ca làm và chấm công",
            "content": f"""# Quy định ca làm và chấm công - {org_name}

## Ca làm việc
- Ca hành chính: 8h–17h (nghỉ trưa 12h–13h)
- Ca linh hoạt: theo lịch được duyệt trên hệ thống; cần báo trước ít nhất 1 ngày nếu đổi ca

## Chấm công
- Nhân viên chấm công vào/ra bằng hệ thống (app hoặc web)
- Quên chấm: báo quản lý trong ngày, bổ sung bảng chấm công cuối tuần
- Nghỉ phép/ốm: gửi đơn qua hệ thống, có xác nhận của quản lý

## Tăng ca
- Tăng ca cần được duyệt trước; thanh toán theo quy định công ty
- Không tự ý tăng ca khi chưa được phê duyệt""",
            "tags": ["staff", "policy", "operations"],
        },
        {
            "organization_id": org_id,
            "title": "Quy trình xử lý đơn hàng và chăm sóc khách",
            "content": f"""# Quy trình xử lý đơn hàng và chăm sóc khách - {org_name}

## Tiếp nhận đơn
- Kiểm tra đơn mới trên kênh chat/CRM ít nhất mỗi 2 giờ trong giờ làm việc
- Xác nhận đơn với khách trong vòng 4 giờ (nội dung: sản phẩm, số lượng, địa chỉ, tổng tiền)

## Xử lý khiếu nại
- Phản hồi khách trong vòng 2 giờ trong giờ hành chính
- Ghi nhận đầy đủ: mã đơn, lý do, hình ảnh (nếu có), chuyển quản lý nếu vượt thẩm quyền

## Escalation
- Chuyển lên quản lý khi: yêu cầu hoàn tiền > ngưỡng, khách yêu cầu gặp quản lý, hoặc theo quy định nội bộ""",
            "tags": ["staff", "policy", "operations"],
        },
        {
            "organization_id": org_id,
            "title": "Chính sách nhân sự và phúc lợi",
            "content": f"""# Chính sách nhân sự và phúc lợi - {org_name}

## Thử việc và hợp đồng
- Thử việc tối đa 2 tháng; ký hợp đồng chính thức khi đạt yêu cầu
- Hợp đồng lao động theo Bộ luật Lao động; bảo hiểm BHXH, BHYT theo quy định

## Nghỉ phép
- 12 ngày phép năm sau khi làm đủ 12 tháng; có thể nghỉ nửa ngày hoặc theo ngày
- Đăng ký nghỉ phép qua hệ thống, có duyệt của quản lý trực tiếp

## Lương và thanh toán
- Trả lương 1 lần/tháng vào ngày cố định (xem thông báo nội bộ)
- Lương thử việc theo thỏa thuận; lương chính thức theo bảng lương công ty""",
            "tags": ["staff", "policy", "onboarding"],
        },
    ]


def get_default_staff(org_id: UUID, org_slug: str) -> list[User]:
    """Generate default staff members for an organization"""
    return [
        User(
            organization_id=org_id,
            email=f"staff1@{org_slug}.com",
            password_hash=pwd_context.hash("Staff123!"),
            full_name="Nguyễn Thị B",
            role=UserRole.STAFF,
            is_active=True,
        ),
        User(
            organization_id=org_id,
            email=f"staff2@{org_slug}.com",
            password_hash=pwd_context.hash("Staff123!"),
            full_name="Trần Văn C",
            role=UserRole.STAFF,
            is_active=True,
        ),
    ]



def get_default_documents(org_id: UUID, org_name: str) -> list[dict]:
    """Generate default documents with tags for an organization."""
    return [
        {
            "organization_id": org_id,
            "title": "Chính sách đổi trả",
            "content": f"""# Chính sách đổi trả của {org_name}

## Điều kiện đổi trả
- Sản phẩm còn nguyên tem, nhãn mác
- Trong vòng 7 ngày kể từ ngày nhận hàng
- Có hóa đơn mua hàng

## Quy trình đổi trả
1. Liên hệ hotline hoặc nhắn tin qua chat
2. Cung cấp mã đơn hàng và lý do đổi trả
3. Gửi sản phẩm về địa chỉ shop
4. Nhận sản phẩm mới hoặc hoàn tiền trong 3-5 ngày

## Lưu ý
- Không áp dụng cho sản phẩm đã qua sử dụng
- Phí vận chuyển đổi trả do khách hàng chịu (trừ lỗi từ shop)""",
            "tags": ["faq", "chính-sách", "đổi-trả", "hoàn-tiền"],
        },
        {
            "organization_id": org_id,
            "title": "Chính sách bảo hành",
            "content": f"""# Chính sách bảo hành của {org_name}

## Thời gian bảo hành
- Theo quy định của nhà sản xuất
- Thông thường từ 6 tháng - 2 năm tùy sản phẩm

## Điều kiện bảo hành
- Sản phẩm trong thời hạn bảo hành
- Lỗi do nhà sản xuất
- Có phiếu bảo hành hoặc hóa đơn

## Quy trình bảo hành
1. Liên hệ shop để được hướng dẫn
2. Gửi sản phẩm đến trung tâm bảo hành
3. Thời gian xử lý: 7-15 ngày làm việc""",
            "tags": ["faq", "chính-sách", "bảo-hành", "warranty"],
        },
        {
            "organization_id": org_id,
            "title": "Thông tin vận chuyển",
            "content": f"""# Thông tin vận chuyển của {org_name}

## Phí vận chuyển
- Nội thành: 20,000đ
- Ngoại thành: 30,000đ - 40,000đ
- Miễn phí ship cho đơn từ 500,000đ

## Thời gian giao hàng
- Nội thành: 1-2 ngày
- Tỉnh lân cận: 2-3 ngày
- Tỉnh xa: 3-5 ngày

## Đối tác vận chuyển
- GHN, GHTK, J&T, Viettel Post""",
            "tags": ["faq", "vận-chuyển", "giao-hàng", "ship"],
        },
        {
            "organization_id": org_id,
            "title": "Hướng dẫn đặt hàng",
            "content": f"""# Hướng dẫn đặt hàng tại {org_name}

## Cách đặt hàng
1. Chọn sản phẩm cần mua
2. Nhắn tin cho shop qua chat
3. Cung cấp thông tin: Tên, SĐT, Địa chỉ
4. Xác nhận đơn hàng

## Phương thức thanh toán
- COD (thanh toán khi nhận hàng)
- Chuyển khoản ngân hàng
- Ví điện tử (Momo, ZaloPay)

## Lưu ý
- Kiểm tra kỹ thông tin trước khi xác nhận
- Liên hệ ngay nếu cần thay đổi đơn hàng""",
            "tags": ["faq", "hướng-dẫn", "đặt-hàng", "thanh-toán"],
        },
    ]


def get_demo_products(org_id: UUID) -> list[dict]:
    """Sản phẩm mẫu cho tổ chức DEMO — đa danh mục, có variant và extra_data."""
    tz = ZoneInfo("Asia/Ho_Chi_Minh")
    now = datetime.now(tz)
    products = [
        {"name": "Áo thun nam basic", "description": "Áo thun cotton 100% form regular fit, thoáng mát, phù hợp mặc hàng ngày. Chất liệu cotton co giãn 4 chiều, thấm hút mồ hôi tốt.", "extra_data": {"sku": "AT-NAM-001", "price": 199000, "sale_price": 149000, "category": "Thời trang nam", "brand": "BasicWear", "stock_quantity": 250, "stock_status": "Còn hàng", "warranty": "Đổi trả 30 ngày", "tags": ["áo thun", "nam", "basic"]}},
        {"name": "Áo thun nữ croptop", "description": "Áo thun nữ croptop phong cách trẻ trung, chất liệu cotton pha spandex co giãn tốt. Phù hợp phối với quần jeans hoặc chân váy.", "extra_data": {"sku": "AT-NU-001", "price": 179000, "sale_price": 139000, "category": "Thời trang nữ", "brand": "BasicWear", "stock_quantity": 180, "stock_status": "Còn hàng", "tags": ["áo thun", "nữ", "croptop"]}},
        {"name": "Quần jeans nam slim fit", "description": "Quần jeans nam slim fit co giãn, wash nhẹ tạo hiệu ứng vintage. Chất liệu denim cao cấp, bền đẹp qua nhiều lần giặt.", "extra_data": {"sku": "QJ-NAM-001", "price": 450000, "sale_price": 359000, "category": "Thời trang nam", "brand": "DenimPro", "stock_quantity": 120, "stock_status": "Còn hàng", "warranty": "Bảo hành 6 tháng", "tags": ["quần jeans", "nam", "slim fit"]}},
        {"name": "Váy liền nữ hoa nhí", "description": "Váy liền thân nữ họa tiết hoa nhí, chất liệu voan mềm mại. Kiểu dáng xòe nhẹ, phù hợp đi làm và dạo phố.", "extra_data": {"sku": "VL-NU-001", "price": 350000, "sale_price": 279000, "category": "Thời trang nữ", "brand": "FloralStyle", "stock_quantity": 90, "stock_status": "Còn hàng", "tags": ["váy", "nữ", "hoa nhí"]}},
        {"name": "Giày thể thao nam Air Boost", "description": "Giày thể thao nam đế air cushion, siêu nhẹ chỉ 280g. Phù hợp chạy bộ, tập gym và mặc hàng ngày. Upper mesh thoáng khí.", "extra_data": {"sku": "GTT-NAM-001", "price": 890000, "sale_price": 699000, "category": "Giày dép", "brand": "SportMax", "stock_quantity": 75, "stock_status": "Còn hàng", "warranty": "Bảo hành 12 tháng", "tags": ["giày", "thể thao", "nam"]}},
        {"name": "Giày cao gót nữ mũi nhọn", "description": "Giày cao gót nữ 7cm mũi nhọn, chất liệu da PU cao cấp. Đế chống trượt, êm chân. Phù hợp đi làm và sự kiện.", "extra_data": {"sku": "GCG-NU-001", "price": 550000, "sale_price": 449000, "category": "Giày dép", "brand": "ElegantStep", "stock_quantity": 60, "stock_status": "Còn hàng", "warranty": "Bảo hành 6 tháng", "tags": ["giày", "cao gót", "nữ"]}},
        {"name": "Túi xách nữ tote da PU", "description": "Túi xách nữ tote size lớn, chất liệu da PU chống nước. Nhiều ngăn tiện dụng, phù hợp đi làm và đi học.", "extra_data": {"sku": "TX-NU-001", "price": 380000, "sale_price": 299000, "category": "Phụ kiện", "brand": "BagStyle", "stock_quantity": 100, "stock_status": "Còn hàng", "tags": ["túi xách", "nữ", "tote"]}},
        {"name": "Balo laptop 15.6 inch", "description": "Balo laptop chống sốc 15.6 inch, vải Oxford chống nước. Ngăn chính rộng rãi, có ngăn riêng cho laptop và tablet. Dây đeo êm vai.", "extra_data": {"sku": "BL-UNI-001", "price": 450000, "sale_price": 389000, "category": "Phụ kiện", "brand": "TechBag", "stock_quantity": 85, "stock_status": "Còn hàng", "warranty": "Bảo hành 12 tháng", "tags": ["balo", "laptop", "unisex"]}},
        {"name": "Đồng hồ nam dây thép", "description": "Đồng hồ nam mặt tròn 42mm, dây thép không gỉ 316L. Kính sapphire chống xước, chống nước 5ATM. Máy Miyota Nhật Bản.", "extra_data": {"sku": "DH-NAM-001", "price": 1290000, "sale_price": 990000, "category": "Phụ kiện", "brand": "TimeZone", "stock_quantity": 40, "stock_status": "Còn hàng", "warranty": "Bảo hành 24 tháng", "tags": ["đồng hồ", "nam", "dây thép"]}},
        {"name": "Kính mát unisex polarized", "description": "Kính mát phân cực UV400, gọng nhựa TR90 siêu nhẹ và bền. Phù hợp cả nam và nữ, thiết kế thời trang.", "extra_data": {"sku": "KM-UNI-001", "price": 290000, "sale_price": 229000, "category": "Phụ kiện", "brand": "SunVision", "stock_quantity": 150, "stock_status": "Còn hàng", "warranty": "Bảo hành 12 tháng", "tags": ["kính mát", "unisex", "polarized"]}},
        {"name": "Áo khoác gió unisex", "description": "Áo khoác gió 2 lớp, nhẹ và gọn gàng, chống nước nhẹ. Có mũ trùm đầu, phù hợp đi mưa và chống nắng.", "extra_data": {"sku": "AK-UNI-001", "price": 350000, "sale_price": 279000, "category": "Thời trang", "brand": "WindBreaker", "stock_quantity": 200, "stock_status": "Còn hàng", "tags": ["áo khoác", "gió", "unisex"]}},
        {"name": "Quần short nam thể thao", "description": "Quần short nam thể thao vải dù nhanh khô, có túi khóa kéo. Phù hợp chạy bộ, tập gym và mặc hàng ngày.", "extra_data": {"sku": "QS-NAM-001", "price": 199000, "sale_price": 159000, "category": "Thời trang nam", "brand": "SportMax", "stock_quantity": 170, "stock_status": "Còn hàng", "tags": ["quần short", "nam", "thể thao"]}},
        {"name": "Set bộ pijama nữ lụa", "description": "Set bộ pijama nữ chất liệu lụa satin mềm mịn, thoáng mát. Gồm áo cộc tay và quần dài, phù hợp mặc nhà và ngủ.", "extra_data": {"sku": "PJ-NU-001", "price": 320000, "sale_price": 259000, "category": "Thời trang nữ", "brand": "SilkDream", "stock_quantity": 110, "stock_status": "Còn hàng", "tags": ["pijama", "nữ", "lụa"]}},
        {"name": "Dép sandal nam quai ngang", "description": "Dép sandal nam đế cao su chống trượt, quai ngang bản rộng êm chân. Thiết kế đơn giản, phù hợp đi biển và mặc hàng ngày.", "extra_data": {"sku": "DS-NAM-001", "price": 220000, "sale_price": 179000, "category": "Giày dép", "brand": "CoolStep", "stock_quantity": 130, "stock_status": "Còn hàng", "tags": ["dép", "sandal", "nam"]}},
        {"name": "Mũ lưỡi trai unisex", "description": "Mũ lưỡi trai vải cotton thêu logo, có khóa điều chỉnh phía sau. Chống nắng hiệu quả, phù hợp đi dạo và thể thao.", "extra_data": {"sku": "MLT-UNI-001", "price": 150000, "sale_price": 119000, "category": "Phụ kiện", "brand": "CapStyle", "stock_quantity": 200, "stock_status": "Còn hàng", "tags": ["mũ", "lưỡi trai", "unisex"]}},
        {"name": "Ví da nam card holder", "description": "Ví da nam nhỏ gọn kiểu card holder, chất liệu da bò thật. 6 ngăn thẻ, 1 ngăn tiền, thiết kế mỏng bỏ vừa túi quần.", "extra_data": {"sku": "VD-NAM-001", "price": 280000, "sale_price": 229000, "category": "Phụ kiện", "brand": "LeatherCraft", "stock_quantity": 95, "stock_status": "Còn hàng", "warranty": "Bảo hành 12 tháng", "tags": ["ví", "da", "nam"]}},
        {"name": "Áo sơ mi nam công sở", "description": "Áo sơ mi nam dài tay chất liệu cotton pha polyester, ít nhăn. Form regular fit lịch sự, phù hợp đi làm văn phòng.", "extra_data": {"sku": "SM-NAM-001", "price": 350000, "sale_price": 289000, "category": "Thời trang nam", "brand": "OfficeLook", "stock_quantity": 140, "stock_status": "Còn hàng", "tags": ["áo sơ mi", "nam", "công sở"]}},
    ]
    result = []
    for i, p in enumerate(products):
        result.append(Product(
            organization_id=org_id,
            external_id=p["extra_data"]["sku"],
            name=p["name"],
            description=p["description"],
            extra_data=p["extra_data"],
            is_active=True,
            synced_at=now,
        ))
    return result


def get_demo_customers(org_id: UUID) -> list[Customer]:
    """Khách hàng mẫu cho tổ chức DEMO."""
    return [
        Customer(organization_id=org_id, name="Nguyễn Văn An", email="an.nguyen@email.com", phone="0901234567", extra_data={"source": "widget"}),
        Customer(organization_id=org_id, name="Trần Thị Bích", email="bich.tran@email.com", phone="0912345678", extra_data={"source": "widget"}),
        Customer(organization_id=org_id, name="Lê Hoàng Cường", email="cuong.le@email.com", phone="0923456789", extra_data={"source": "facebook"}),
        Customer(organization_id=org_id, name="Phạm Minh Đức", email="duc.pham@email.com", phone="0934567890", extra_data={"source": "widget"}),
        Customer(organization_id=org_id, name="Hoàng Thị Emi", email="emi.hoang@email.com", phone="0945678901", extra_data={"source": "widget"}),
        Customer(organization_id=org_id, name="Võ Thanh Phong", email="phong.vo@email.com", phone="0956789012", extra_data={"source": "widget"}),
    ]


def get_demo_orders(org_id: UUID, customers: list[Customer]) -> list[Order]:
    """Đơn hàng mẫu cho tổ chức DEMO."""
    tz = ZoneInfo("Asia/Ho_Chi_Minh")
    now = datetime.now(tz)
    orders = []
    statuses = ["pending", "confirmed", "shipping", "delivered", "delivered", "delivered", "confirmed", "shipping", "delivered", "cancelled", "delivered", "pending"]
    items_data = [
        [{"name": "Áo thun nam basic", "qty": 2, "price": 149000}],
        [{"name": "Quần jeans nam slim fit", "qty": 1, "price": 359000}, {"name": "Áo thun nam basic", "qty": 1, "price": 149000}],
        [{"name": "Giày thể thao nam Air Boost", "qty": 1, "price": 699000}],
        [{"name": "Đồng hồ nam dây thép", "qty": 1, "price": 990000}],
        [{"name": "Váy liền nữ hoa nhí", "qty": 1, "price": 279000}, {"name": "Túi xách nữ tote da PU", "qty": 1, "price": 299000}],
        [{"name": "Set bộ pijama nữ lụa", "qty": 2, "price": 259000}],
        [{"name": "Balo laptop 15.6 inch", "qty": 1, "price": 389000}],
        [{"name": "Kính mát unisex polarized", "qty": 1, "price": 229000}, {"name": "Mũ lưỡi trai unisex", "qty": 1, "price": 119000}],
        [{"name": "Áo khoác gió unisex", "qty": 1, "price": 279000}],
        [{"name": "Giày cao gót nữ mũi nhọn", "qty": 1, "price": 449000}],
        [{"name": "Ví da nam card holder", "qty": 1, "price": 229000}, {"name": "Quần short nam thể thao", "qty": 2, "price": 159000}],
        [{"name": "Áo sơ mi nam công sở", "qty": 3, "price": 289000}],
    ]
    for i in range(12):
        cust = customers[i % len(customers)]
        total = sum(item["qty"] * item["price"] for item in items_data[i])
        orders.append(Order(
            organization_id=org_id,
            customer_id=cust.id,
            external_order_id=f"DH-{2026}{(i+1):04d}",
            total_amount=str(total),
            status=statuses[i],
            items=items_data[i],
            order_date=now - timedelta(days=30 - i * 2),
            synced_at=now,
        ))
    return orders


def get_comprehensive_kb_documents(org_id: UUID, org_name: str) -> list[dict]:
    """KB toàn diện — customer, staff, legal — sẵn sàng cho RAG."""
    docs = [
        # ===== CUSTOMER-FACING (tag: customer, faq) =====
        {"title": "Chính sách đổi trả hàng", "content": f"""# Chính sách đổi trả hàng — {org_name}

## Điều kiện đổi trả
- Sản phẩm còn nguyên tem, nhãn mác, chưa qua sử dụng
- Trong vòng 7 ngày kể từ ngày nhận hàng
- Có hóa đơn hoặc mã đơn hàng

## Quy trình đổi trả
1. Liên hệ hotline hoặc nhắn tin qua chat
2. Cung cấp mã đơn hàng và lý do đổi trả
3. Gửi hình ảnh sản phẩm (nếu lỗi)
4. Gửi sản phẩm về địa chỉ shop
5. Nhận sản phẩm mới hoặc hoàn tiền trong 3-5 ngày làm việc

## Trường hợp không áp dụng
- Sản phẩm đã qua sử dụng, giặt, tẩy
- Sản phẩm sale trên 50% (chỉ đổi, không trả)
- Phụ kiện: chỉ đổi khi lỗi từ nhà sản xuất

## Chi phí
- Lỗi từ shop: miễn phí đổi trả
- Đổi ý: khách chịu phí vận chuyển 2 chiều""", "tags": ["customer", "faq", "chính-sách", "đổi-trả"]},

        {"title": "Chính sách bảo hành sản phẩm", "content": f"""# Chính sách bảo hành — {org_name}

## Thời gian bảo hành
- Quần áo: 30 ngày (lỗi đường may, phai màu bất thường)
- Giày dép: 3-6 tháng tùy sản phẩm
- Phụ kiện (đồng hồ, ví, túi): 6-24 tháng tùy sản phẩm
- Xem chi tiết thời hạn trên tem bảo hành hoặc hóa đơn

## Điều kiện bảo hành
- Lỗi do nhà sản xuất (đường chỉ, keo, linh kiện)
- Còn trong thời hạn bảo hành
- Có phiếu bảo hành hoặc hóa đơn mua hàng

## Không bảo hành
- Hư hỏng do sử dụng sai cách
- Sản phẩm đã tự ý sửa chữa bên ngoài
- Hết thời hạn bảo hành

## Quy trình
1. Liên hệ shop kèm hình ảnh lỗi
2. Gửi sản phẩm về trung tâm bảo hành
3. Thời gian xử lý: 5-15 ngày làm việc
4. Nhận sản phẩm đã sửa hoặc sản phẩm thay thế""", "tags": ["customer", "faq", "chính-sách", "bảo-hành"]},

        {"title": "Hướng dẫn đặt hàng", "content": f"""# Hướng dẫn đặt hàng tại {org_name}

## Cách đặt hàng
1. Chọn sản phẩm cần mua trên website hoặc nhắn tin cho shop
2. Cung cấp thông tin: Họ tên, Số điện thoại, Địa chỉ giao hàng
3. Chọn phương thức thanh toán
4. Xác nhận đơn hàng

## Phương thức thanh toán
- **COD**: Thanh toán khi nhận hàng (phổ biến nhất)
- **Chuyển khoản ngân hàng**: Vietcombank, BIDV, Techcombank
- **Ví điện tử**: MoMo, ZaloPay, VNPay
- **Trả góp 0%**: Áp dụng đơn từ 3.000.000đ (qua thẻ tín dụng)

## Xác nhận đơn hàng
- Sau khi đặt hàng, nhân viên sẽ gọi xác nhận trong vòng 2 giờ (giờ hành chính)
- Đơn hàng sau 18h sẽ được xác nhận vào sáng hôm sau

## Hủy/sửa đơn hàng
- Có thể hủy hoặc sửa trước khi shop giao cho đơn vị vận chuyển
- Liên hệ qua chat hoặc hotline để hủy/sửa""", "tags": ["customer", "faq", "hướng-dẫn", "đặt-hàng"]},

        {"title": "Thông tin vận chuyển và giao hàng", "content": f"""# Vận chuyển & Giao hàng — {org_name}

## Phí vận chuyển
- Nội thành TP.HCM / Hà Nội: 20.000đ
- Ngoại thành: 30.000đ
- Tỉnh khác: 30.000đ - 45.000đ tùy khu vực
- **Miễn phí ship** cho đơn từ 500.000đ

## Thời gian giao hàng
- Nội thành: 1-2 ngày
- Tỉnh lân cận: 2-3 ngày
- Tỉnh xa: 3-5 ngày
- Đảo/vùng sâu vùng xa: 5-7 ngày

## Đối tác vận chuyển
- GHN (Giao Hàng Nhanh)
- GHTK (Giao Hàng Tiết Kiệm)
- J&T Express
- Viettel Post

## Theo dõi đơn hàng
- Mã vận đơn được gửi qua SMS/Zalo sau khi giao cho vận chuyển
- Tra cứu trên website đơn vị vận chuyển hoặc hỏi qua chat""", "tags": ["customer", "faq", "vận-chuyển", "giao-hàng"]},

        {"title": "Chương trình khách hàng thân thiết", "content": f"""# Chương trình khách hàng thân thiết — {org_name}

## Cấp bậc thành viên
- **Thành viên mới**: Đơn đầu tiên — giảm 10% (mã NEWUSER)
- **Bạc**: Tổng chi tiêu từ 1.000.000đ — giảm 5% mọi đơn
- **Vàng**: Tổng chi tiêu từ 5.000.000đ — giảm 8% + free ship
- **Kim cương**: Tổng chi tiêu từ 15.000.000đ — giảm 12% + free ship + quà sinh nhật

## Cách tích lũy
- Mỗi 1.000đ chi tiêu = 1 điểm
- Điểm được cộng sau khi đơn hàng hoàn thành
- 100 điểm = 1.000đ giảm giá

## Ưu đãi đặc biệt
- Sinh nhật: voucher giảm 20% (có hiệu lực 7 ngày)
- Ngày đôi (1/1, 2/2...12/12): x2 điểm thưởng
- Flash sale riêng cho thành viên Vàng/Kim cương""", "tags": ["customer", "faq", "khuyến-mãi", "thân-thiết"]},

        {"title": "Hướng dẫn sử dụng voucher và mã giảm giá", "content": f"""# Voucher & Mã giảm giá — {org_name}

## Cách sử dụng
1. Chọn sản phẩm cần mua
2. Nhập mã giảm giá khi thanh toán
3. Giá sẽ được giảm tự động

## Mã giảm giá hiện có
- **NEWUSER**: Giảm 10% đơn đầu tiên (tối đa 100.000đ)
- **FREESHIP**: Miễn phí ship cho đơn từ 300.000đ
- **SALE20**: Giảm 20% sản phẩm không sale (tối đa 200.000đ)

## Lưu ý
- Mỗi mã chỉ dùng được 1 lần/tài khoản
- Không áp dụng cùng lúc nhiều mã
- Mã có thời hạn sử dụng, kiểm tra trước khi dùng
- Một số mã không áp dụng cho sản phẩm đã giảm giá""", "tags": ["customer", "faq", "voucher", "khuyến-mãi"]},

        {"title": "Câu hỏi thường gặp về sản phẩm", "content": f"""# FAQ Sản phẩm — {org_name}

## Chất liệu và chất lượng
**Q: Sản phẩm có giống hình không?**
A: Hình ảnh chụp thật, tuy nhiên màu sắc có thể chênh lệch nhẹ do ánh sáng và màn hình.

**Q: Size có đúng chuẩn không?**
A: Size theo bảng size chuẩn Việt Nam. Xem bảng size chi tiết trên mỗi sản phẩm. Nếu phân vân giữa 2 size, nên chọn size lớn hơn.

**Q: Sản phẩm có bị phai màu không?**
A: Giặt lần đầu có thể ra màu nhẹ (đặc biệt jeans). Nên giặt riêng lần đầu, giặt lộn mặt trái, tránh ngâm lâu.

## Mua hàng
**Q: Có thể mua số lượng lớn (sỉ) không?**
A: Có, liên hệ hotline hoặc nhắn tin để được báo giá sỉ.

**Q: Shop có cửa hàng offline không?**
A: Hiện tại shop chỉ bán online. Có thể thử đồ tại kho (cần hẹn trước).

**Q: Có hỗ trợ đóng gói quà tặng không?**
A: Có, dịch vụ gói quà miễn phí. Ghi chú khi đặt hàng.""", "tags": ["customer", "faq", "sản-phẩm"]},

        {"title": "Chính sách bảo mật thông tin", "content": f"""# Chính sách bảo mật — {org_name}

## Thu thập thông tin
Chúng tôi thu thập: họ tên, email, số điện thoại, địa chỉ giao hàng khi bạn đặt hàng hoặc liên hệ.

## Sử dụng thông tin
- Xử lý và giao đơn hàng
- Liên hệ xác nhận đơn hàng
- Gửi thông tin khuyến mãi (nếu đồng ý)
- Cải thiện dịch vụ khách hàng

## Bảo vệ thông tin
- Mã hóa dữ liệu khi truyền tải (SSL/TLS)
- Không chia sẻ thông tin cho bên thứ ba (trừ đơn vị vận chuyển)
- Nhân viên được đào tạo về bảo mật

## Quyền của khách hàng
- Yêu cầu xem thông tin cá nhân đang lưu
- Yêu cầu chỉnh sửa hoặc xóa thông tin
- Từ chối nhận email/SMS marketing""", "tags": ["customer", "faq", "bảo-mật", "chính-sách"]},

        {"title": "Thông tin liên hệ và hỗ trợ", "content": f"""# Liên hệ & Hỗ trợ — {org_name}

## Kênh liên hệ
- **Chat trực tuyến**: Nhắn tin qua widget chat trên website (24/7 - AI hỗ trợ)
- **Hotline**: 1900-xxxx (8h-22h hàng ngày, kể cả T7-CN)
- **Email**: support@{org_name.lower().replace(' ', '')}.com
- **Facebook Messenger**: fb.com/{org_name.lower().replace(' ', '')}

## Thời gian phản hồi
- Chat (widget / Messenger): trong vòng 5 phút (giờ hành chính)
- Email: trong vòng 24 giờ
- Hotline: trực tiếp

## Khiếu nại
Nếu chưa hài lòng với cách xử lý, gửi email đến: manager@{org_name.lower().replace(' ', '')}.com
Cam kết phản hồi trong 24 giờ.""", "tags": ["customer", "faq", "liên-hệ", "hỗ-trợ"]},

        {"title": "Hướng dẫn chọn size quần áo", "content": f"""# Bảng size quần áo — {org_name}

## Size áo nam
| Size | Ngực (cm) | Vai (cm) | Dài (cm) | Cân nặng (kg) |
|------|-----------|----------|----------|---------------|
| S    | 88-92     | 40-42    | 66-68    | 50-58         |
| M    | 92-96     | 42-44    | 68-70    | 58-65         |
| L    | 96-100    | 44-46    | 70-72    | 65-73         |
| XL   | 100-104   | 46-48    | 72-74    | 73-80         |
| XXL  | 104-108   | 48-50    | 74-76    | 80-88         |

## Size áo nữ
| Size | Ngực (cm) | Vai (cm) | Dài (cm) | Cân nặng (kg) |
|------|-----------|----------|----------|---------------|
| S    | 80-84     | 36-38    | 58-60    | 42-48         |
| M    | 84-88     | 38-40    | 60-62    | 48-55         |
| L    | 88-92     | 40-42    | 62-64    | 55-62         |
| XL   | 92-96     | 42-44    | 64-66    | 62-70         |

## Mẹo chọn size
- Nếu phân vân giữa 2 size → chọn size lớn hơn
- Áo form oversized → lấy đúng size hoặc giảm 1 size
- Quần jeans co giãn → lấy đúng size, mặc vài lần sẽ vừa""", "tags": ["customer", "faq", "size", "hướng-dẫn"]},

        # ===== STAFF-FACING (tag: staff) =====
        {"title": "Hướng dẫn onboarding nhân viên mới", "content": f"""# Onboarding nhân viên mới — {org_name}

## Ngày đầu tiên
- Nhận máy tính, tài khoản đăng nhập và mật khẩu từ quản lý
- Làm quen với quy chế công ty và nội quy văn phòng
- Giới thiệu với team và người phụ trách trực tiếp

## Tuần đầu tiên
- Đọc tài liệu hướng dẫn công việc (SOP) và chính sách nhân sự
- Tham gia training: quy trình bán hàng, chăm sóc khách hàng, xử lý đơn hàng
- Làm quen với hệ thống chat, CRM và công cụ nội bộ
- Quan sát đồng nghiệp xử lý chat/đơn hàng ít nhất 2 buổi

## Tháng đầu tiên
- Bắt đầu xử lý chat với sự giám sát
- Hoàn thành bài test kiến thức sản phẩm
- Đánh giá sau 30 ngày bởi quản lý trực tiếp

## Lưu ý
- Mọi thắc mắc có thể hỏi trợ lý AI nội bộ hoặc quản lý
- Deadline nộp bảng chấm công: cuối mỗi tuần""", "tags": ["staff", "policy", "onboarding"]},

        {"title": "Quy định ca làm và chấm công", "content": f"""# Quy định ca làm và chấm công — {org_name}

## Ca làm việc
- Ca hành chính: 8h-17h (nghỉ trưa 12h-13h)
- Ca sáng: 7h-15h
- Ca chiều: 14h-22h
- Ca linh hoạt: theo lịch được duyệt trên hệ thống

## Chấm công
- Chấm công vào/ra bằng hệ thống (app hoặc web)
- Đi muộn > 15 phút: tính nửa ngày nghỉ
- Quên chấm: báo quản lý trong ngày, bổ sung cuối tuần
- Nghỉ phép/ốm: gửi đơn qua hệ thống trước ít nhất 1 ngày

## Đổi ca
- Đăng ký đổi ca trước hạn (deadline xem trên hệ thống)
- Cần có người đồng ý đổi ca
- Quản lý phê duyệt cuối cùng

## Tăng ca
- Cần được duyệt trước bởi quản lý
- Tính lương 150% ngày thường, 200% ngày lễ
- Không tự ý tăng ca khi chưa được phê duyệt""", "tags": ["staff", "policy", "operations"]},

        {"title": "Quy trình xử lý đơn hàng", "content": f"""# Quy trình xử lý đơn hàng — {org_name}

## Tiếp nhận đơn
- Kiểm tra đơn mới trên hệ thống mỗi 30 phút trong giờ làm việc
- Xác nhận đơn với khách trong vòng 2 giờ
- Nội dung xác nhận: sản phẩm, số lượng, size/màu, địa chỉ, tổng tiền

## Xử lý đơn
1. Kiểm tra tồn kho
2. Nếu hết hàng: liên hệ khách đề xuất sản phẩm thay thế hoặc hủy
3. Nếu còn hàng: đóng gói và giao cho vận chuyển
4. Cập nhật mã vận đơn trên hệ thống
5. Gửi mã vận đơn cho khách qua SMS hoặc email

## Xử lý khiếu nại
- Phản hồi khách trong vòng 2 giờ (giờ hành chính)
- Ghi nhận: mã đơn, lý do, hình ảnh (nếu có)
- Nếu vượt thẩm quyền: chuyển quản lý ngay

## Escalation
- Hoàn tiền > 500.000đ: cần duyệt quản lý
- Khách yêu cầu gặp quản lý: chuyển ngay
- Khiếu nại lần 2 trở lên: chuyển quản lý""", "tags": ["staff", "policy", "operations"]},

        {"title": "Chính sách nhân sự và phúc lợi", "content": f"""# Chính sách nhân sự — {org_name}

## Thử việc và hợp đồng
- Thử việc: 2 tháng, lương 85% chính thức
- Hợp đồng chính thức: HĐLĐ theo Bộ luật Lao động
- Đóng BHXH, BHYT, BHTN theo quy định

## Nghỉ phép
- 12 ngày phép năm (sau 12 tháng làm việc)
- Nghỉ ốm: theo giấy khám bệnh, hưởng BHXH
- Nghỉ việc riêng: tối đa 3 ngày có lương/năm (kết hôn, tang, con cưới)
- Đăng ký nghỉ qua hệ thống, cần duyệt quản lý

## Lương và thưởng
- Trả lương 1 lần/tháng vào ngày 5
- Thưởng tháng 13 (nếu làm đủ 12 tháng)
- Thưởng KPI hàng quý theo hiệu suất
- Review lương: 1 lần/năm

## Phúc lợi
- Bảo hiểm BHXH, BHYT đầy đủ
- Du lịch công ty 1 lần/năm
- Team building hàng quý
- Sinh nhật: quà tặng + nửa ngày nghỉ""", "tags": ["staff", "policy", "onboarding"]},

        {"title": "Quy trình xử lý khiếu nại khách hàng", "content": f"""# Quy trình xử lý khiếu nại — {org_name}

## Nguyên tắc chung
- Luôn xin lỗi trước, giải quyết sau
- Lắng nghe hết ý kiến khách trước khi phản hồi
- Không đổ lỗi cho khách hoặc bộ phận khác
- Ghi nhận đầy đủ vào hệ thống

## Quy trình
1. **Tiếp nhận**: Ghi nhận mã đơn, tên khách, nội dung khiếu nại
2. **Phân loại**:
   - Sản phẩm lỗi → đổi trả
   - Giao sai/thiếu → giao bổ sung
   - Chậm giao → liên hệ vận chuyển + xin lỗi khách
   - Thái độ nhân viên → chuyển quản lý
3. **Xử lý**: Trong vòng 24 giờ
4. **Phản hồi khách**: Thông báo kết quả xử lý
5. **Follow-up**: Sau 3 ngày, hỏi khách đã hài lòng chưa

## Mức thẩm quyền
- Nhân viên: đổi/trả sản phẩm, hoàn tiền ≤ 500.000đ
- Quản lý: hoàn tiền > 500.000đ, bồi thường
- Giám đốc: các trường hợp đặc biệt""", "tags": ["staff", "policy", "operations"]},

        {"title": "Hướng dẫn sử dụng hệ thống nội bộ", "content": f"""# Hướng dẫn sử dụng hệ thống — {org_name}

## Đăng nhập
- URL: truy cập link nội bộ được cung cấp
- Tài khoản: email công ty
- Mật khẩu: nhận từ quản lý, đổi sau lần đăng nhập đầu tiên

## Các chức năng chính
### Chat với khách hàng
- Vào mục "Hội thoại" để xem và trả lời tin nhắn
- Dùng câu trả lời mẫu (gõ /) để phản hồi nhanh
- Giao hội thoại cho đồng nghiệp khi cần

### Quản lý đơn hàng
- Xem đơn mới trong "Đơn hàng"
- Cập nhật trạng thái đơn: xác nhận → đóng gói → giao vận chuyển
- Nhập mã vận đơn sau khi giao cho shipper

### Trợ lý AI nội bộ
- Hỏi thông tin lịch làm, chính sách, quy trình
- Tra cứu đơn hàng, sản phẩm
- Đăng ký ca, đổi ca, xin nghỉ phép

### Chấm công
- Chấm công vào/ra mỗi ngày
- Xem lịch sử chấm công trong "Chấm công"
- Gửi đơn nghỉ phép trong "Đơn nghỉ phép"

## Lưu ý bảo mật
- Không chia sẻ tài khoản cho người khác
- Đăng xuất khi rời máy tính
- Đổi mật khẩu định kỳ 3 tháng/lần""", "tags": ["staff", "policy", "operations"]},

        {"title": "Quy tắc giao tiếp với khách hàng", "content": f"""# Quy tắc giao tiếp — {org_name}

## Nguyên tắc chung
- Luôn xưng "Em" với khách, gọi khách là "Anh/Chị"
- Trả lời trong vòng 5 phút (giờ hành chính)
- Dùng emoji phù hợp để thân thiện (😊 🙏 ✅)
- Không dùng viết tắt quá nhiều

## Khi chào hỏi
"Xin chào anh/chị! Em là [tên] tại {org_name}. Em có thể hỗ trợ gì cho anh/chị ạ?"

## Khi tư vấn sản phẩm
- Hỏi nhu cầu sử dụng của khách
- Giới thiệu 2-3 sản phẩm phù hợp
- Nêu rõ giá, chất liệu, khuyến mãi (nếu có)
- Gợi ý combo/phụ kiện đi kèm

## Khi khách phàn nàn
- "Em rất xin lỗi vì sự bất tiện này ạ"
- Ghi nhận vấn đề và đề xuất giải pháp
- Nếu không giải quyết được: "Em xin chuyển anh/chị đến quản lý để được hỗ trợ tốt nhất ạ"

## Khi kết thúc
"Cảm ơn anh/chị đã liên hệ. Nếu cần hỗ trợ thêm, anh/chị cứ nhắn tin cho em nhé ạ! 😊"

## Tuyệt đối không
- Không tranh cãi với khách
- Không hứa những gì không chắc chắn
- Không cung cấp thông tin cá nhân của nhân viên/khách khác""", "tags": ["staff", "policy", "operations"]},

        {"title": "Chính sách bảo mật nội bộ", "content": f"""# Chính sách bảo mật nội bộ — {org_name}

## Trách nhiệm nhân viên
- Bảo mật thông tin khách hàng (tên, SĐT, địa chỉ, lịch sử mua)
- Không sao chép, chuyển dữ liệu ra ngoài hệ thống
- Báo cáo ngay nếu phát hiện vi phạm bảo mật

## Quy định sử dụng hệ thống
- Chỉ truy cập dữ liệu cần thiết cho công việc
- Không cài đặt phần mềm không được phép
- Sử dụng mật khẩu mạnh (tối thiểu 8 ký tự, có chữ hoa/thường/số)
- Đổi mật khẩu mỗi 90 ngày

## Xử lý vi phạm
- Vi phạm lần 1: nhắc nhở bằng văn bản
- Vi phạm lần 2: kỷ luật, trừ thưởng
- Vi phạm nghiêm trọng: sa thải và xử lý pháp lý (nếu có)

## Khi nghỉ việc
- Bàn giao tất cả tài khoản và dữ liệu
- Xóa dữ liệu công ty khỏi thiết bị cá nhân
- Cam kết bảo mật thông tin sau khi nghỉ việc (theo thỏa thuận NDA)""", "tags": ["staff", "policy", "bảo-mật"]},

        # ===== LEGAL/ADMIN (tag: legal) =====
        {"title": "Nghị định 52/2013 về Thương mại điện tử", "content": """# Nghị định 52/2013/NĐ-CP — Thương mại điện tử

## Tổng quan
Nghị định số 52/2013/NĐ-CP ngày 16/5/2013 của Chính phủ về thương mại điện tử, quy định các hoạt động thương mại điện tử trên website.

## Nghĩa vụ của người bán
- Đăng ký website TMĐT với Bộ Công Thương (online.gov.vn)
- Công khai thông tin: tên, địa chỉ, số điện thoại, email, mã số thuế
- Công khai chính sách: đổi trả, bảo hành, vận chuyển, thanh toán, bảo mật
- Cung cấp hóa đơn/chứng từ theo quy định

## Quyền của người mua
- Được cung cấp đầy đủ thông tin sản phẩm
- Được đổi trả theo chính sách đã công bố
- Được bảo vệ thông tin cá nhân
- Được khiếu nại và yêu cầu bồi thường

## Mức phạt vi phạm
- Không đăng ký website: 10-20 triệu đồng
- Không công khai thông tin: 5-10 triệu đồng
- Vi phạm bảo mật thông tin: 10-30 triệu đồng""", "tags": ["legal", "TMDT", "nghị-định"]},

        {"title": "Luật Bảo vệ quyền lợi người tiêu dùng", "content": """# Luật Bảo vệ quyền lợi người tiêu dùng

## Quyền cơ bản của người tiêu dùng
- Được cung cấp thông tin chính xác về sản phẩm/dịch vụ
- Được lựa chọn sản phẩm và nhà cung cấp
- Được bồi thường khi sản phẩm không đúng cam kết
- Được khiếu nại, tố cáo hành vi vi phạm

## Trách nhiệm của doanh nghiệp
- Cung cấp thông tin trung thực, chính xác
- Bảo hành sản phẩm theo cam kết
- Giải quyết khiếu nại trong thời hạn quy định
- Bồi thường thiệt hại do sản phẩm lỗi

## Giải quyết tranh chấp
1. Thương lượng trực tiếp
2. Hòa giải qua cơ quan bảo vệ người tiêu dùng
3. Trọng tài thương mại
4. Tòa án

## Thời hạn giải quyết khiếu nại
- Doanh nghiệp: tối đa 7 ngày kể từ ngày nhận khiếu nại
- Cơ quan bảo vệ NTD: tối đa 30 ngày""", "tags": ["legal", "người-tiêu-dùng"]},

        {"title": "Quy định về hóa đơn điện tử", "content": """# Hóa đơn điện tử — Quy định hiện hành

## Nghị định 123/2020/NĐ-CP
Từ 01/07/2022, tất cả doanh nghiệp phải sử dụng hóa đơn điện tử.

## Yêu cầu
- Đăng ký sử dụng hóa đơn điện tử qua cơ quan thuế
- Sử dụng phần mềm hóa đơn điện tử được cơ quan thuế chấp thuận
- Xuất hóa đơn cho mọi giao dịch bán hàng

## Thông tin bắt buộc trên hóa đơn
- Tên, địa chỉ, MST người bán
- Tên, địa chỉ, MST người mua (nếu có)
- Tên hàng hóa/dịch vụ, đơn vị tính, số lượng, đơn giá
- Thành tiền, thuế GTGT, tổng thanh toán
- Chữ ký số của người bán

## Xử phạt
- Không xuất hóa đơn: 4-8 triệu đồng
- Xuất hóa đơn sai: 3-5 triệu đồng
- Sử dụng hóa đơn bất hợp pháp: phạt gấp 1-3 lần số thuế gian lận""", "tags": ["legal", "hóa-đơn", "thuế"]},

        {"title": "Thuế GTGT cho bán hàng online", "content": """# Thuế GTGT cho bán hàng online

## Ai phải nộp?
- Hộ kinh doanh có doanh thu > 100 triệu đồng/năm
- Doanh nghiệp (mọi mức doanh thu)

## Thuế suất
- Hàng hóa thông thường: 10%
- Một số mặt hàng thiết yếu: 5% (nông sản, sách, thuốc...)
- Xuất khẩu: 0%

## Kê khai và nộp thuế
- Hộ kinh doanh: nộp theo quý hoặc khoán tháng
- Doanh nghiệp: kê khai theo tháng/quý tùy doanh thu
- Hạn nộp: ngày 20 tháng sau (kê khai tháng) hoặc ngày 30 tháng đầu quý sau

## Lưu ý cho bán online
- Bán qua sàn TMĐT: sàn có thể khấu trừ thuế tại nguồn
- Bán qua website riêng: tự kê khai và nộp thuế
- Livestream bán hàng: tính thuế như bán hàng thông thường""", "tags": ["legal", "thuế", "GTGT"]},

        {"title": "Quy định BHXH, BHYT cho nhân viên", "content": """# BHXH, BHYT, BHTN cho nhân viên

## Đối tượng
- Tất cả nhân viên có HĐLĐ từ 1 tháng trở lên

## Tỷ lệ đóng (2024)
| Loại | Doanh nghiệp | Nhân viên | Tổng |
|------|-------------|-----------|------|
| BHXH | 17.5% | 8% | 25.5% |
| BHYT | 3% | 1.5% | 4.5% |
| BHTN | 1% | 1% | 2% |
| **Tổng** | **21.5%** | **10.5%** | **32%** |

## Mức lương đóng
- Cơ sở: mức lương + phụ cấp thường xuyên
- Tối thiểu: mức lương tối thiểu vùng
- Tối đa: 20 lần mức lương cơ sở (BHXH), 20 lần mức lương tối thiểu vùng (BHTN)

## Quyền lợi nhân viên
- BHXH: ốm đau, thai sản, tai nạn lao động, hưu trí, tử tuất
- BHYT: khám chữa bệnh, được hoàn trả chi phí y tế
- BHTN: trợ cấp thất nghiệp khi mất việc

## Hạn nộp
- Nộp theo tháng, hạn cuối: ngày cuối cùng của tháng""", "tags": ["legal", "BHXH", "nhân-sự"]},
    ]
    return [{"organization_id": org_id, **d} for d in docs]


async def seed_org_data(session, org: Organization, is_default: bool = False):
    """Seed all data for a single organization"""
    org_id = org.id
    org_name = org.name
    org_slug = org.slug
    
    # Check and create prompts — idempotent by (type, trigger_intent) for intent_exact
    # and by (type, is_default=True) for system default
    prompts = get_default_prompts(org_id, org_name)

    # Fetch existing (type, trigger_intent) pairs
    existing_result = await session.execute(
        select(PromptTemplate.type, PromptTemplate.trigger_intent, PromptTemplate.is_default).where(
            PromptTemplate.organization_id == org_id,
            PromptTemplate.is_active == True,
        )
    )
    existing_rows = existing_result.fetchall()
    existing_intent_keys = {(r[0], r[1]) for r in existing_rows if r[1] is not None}
    has_system_default = any(r[0] == "system" and r[2] for r in existing_rows)

    added_prompts = 0
    for prompt in prompts:
        if prompt.is_default and prompt.type == "system":
            if has_system_default:
                continue  # already have system default
        elif prompt.trigger_intent:
            key = (prompt.type, prompt.trigger_intent)
            if key in existing_intent_keys:
                continue  # already have this intent prompt
        session.add(prompt)
        added_prompts += 1

    if added_prompts > 0:
        print(f"  ✅ Created {added_prompts} new prompts for {org_name} (skipped {len(prompts) - added_prompts} existing)")
    
    # Check and create canned responses
    result = await session.execute(
        select(CannedResponse).where(
            CannedResponse.organization_id == org_id
        ).limit(1)
    )
    if not result.scalar_one_or_none():
        canned_responses = get_default_canned_responses(org_id)
        for canned in canned_responses:
            session.add(canned)
        print(f"  ✅ Created {len(canned_responses)} canned responses for {org_name}")
    
    # Check and create staff (skip for default org as it uses example.com emails)
    result = await session.execute(
        select(User).where(
            User.organization_id == org_id,
            User.role == UserRole.STAFF
        ).limit(1)
    )
    if not result.scalar_one_or_none():
        if is_default:
            staff_members = [
                User(
                    organization_id=org_id,
                    email="staff1@example.com",
                    password_hash=pwd_context.hash("Staff123!"),
                    full_name="Nguyễn Thị B",
                    role=UserRole.STAFF,
                    is_active=True,
                ),
                User(
                    organization_id=org_id,
                    email="staff2@example.com",
                    password_hash=pwd_context.hash("Staff123!"),
                    full_name="Trần Văn C",
                    role=UserRole.STAFF,
                    is_active=True,
                ),
                User(
                    organization_id=org_id,
                    email="staff3@example.com",
                    password_hash=pwd_context.hash("Staff123!"),
                    full_name="Lê Thị D",
                    role=UserRole.STAFF,
                    is_active=True,
                ),
            ]
        else:
            staff_members = get_default_staff(org_id, org_slug)
        
        for staff in staff_members:
            session.add(staff)
        print(f"  ✅ Created {len(staff_members)} staff members for {org_name}")
    
    # Check and create documents
    result = await session.execute(
        select(KBDocument).where(
            KBDocument.organization_id == org_id
        ).limit(1)
    )
    if not result.scalar_one_or_none():
        doc_data_list = get_default_documents(org_id, org_name)
        
        # Create KBDocument entries directly
        for doc_data in doc_data_list:
            doc = KBDocument(**doc_data)
            session.add(doc)
        
        print(f"  ✅ Created {len(doc_data_list)} documents for {org_name}")

    # Check and create staff KB documents (for staff chat RAG: tags staff, policy, onboarding, operations)
    staff_doc_result = await session.execute(
        select(KBDocument.id).where(
            KBDocument.organization_id == org_id,
            KBDocument.tags.contains(["staff"]),
        ).limit(1)
    )
    if not staff_doc_result.scalar_one_or_none():
        staff_doc_list = get_default_staff_documents(org_id, org_name)
        for doc_data in staff_doc_list:
            doc = KBDocument(**doc_data)
            session.add(doc)
        print(f"  ✅ Created {len(staff_doc_list)} staff KB documents for {org_name}")



    # Seed demo products (only for default org)
    if is_default:
        result = await session.execute(
            select(Product).where(Product.organization_id == org_id).limit(1)
        )
        if not result.scalar_one_or_none():
            products = get_demo_products(org_id)
            for p in products:
                session.add(p)
            await session.flush()
            print(f"  ✅ Created {len(products)} demo products for {org_name}")

        # Seed demo customers
        result = await session.execute(
            select(Customer).where(Customer.organization_id == org_id).limit(1)
        )
        if not result.scalar_one_or_none():
            customers = get_demo_customers(org_id)
            for c in customers:
                session.add(c)
            await session.flush()
            print(f"  ✅ Created {len(customers)} demo customers for {org_name}")

            # Seed demo orders (needs customer IDs)
            result = await session.execute(
                select(Order).where(Order.organization_id == org_id).limit(1)
            )
            if not result.scalar_one_or_none():
                orders = get_demo_orders(org_id, customers)
                for o in orders:
                    session.add(o)
                print(f"  ✅ Created {len(orders)} demo orders for {org_name}")

    # Seed comprehensive KB documents (replace basic docs for default org)
    if is_default:
        result = await session.execute(
            select(KBDocument).where(
                KBDocument.organization_id == org_id,
                KBDocument.tags.contains(["customer"]),
            ).limit(1)
        )
        if not result.scalar_one_or_none():
            comprehensive_docs = get_comprehensive_kb_documents(org_id, org_name)
            for doc_data in comprehensive_docs:
                doc = KBDocument(**doc_data)
                session.add(doc)
            print(f"  ✅ Created {len(comprehensive_docs)} comprehensive KB documents for {org_name}")


async def seed_data():
    """Seed initial data"""
    async with AsyncSessionLocal() as session:
        # =============================================
        # Create Default Organization
        # =============================================
        result = await session.execute(
            select(Organization).where(Organization.slug == "demo-org")
        )
        org = result.scalar_one_or_none()
        
        if not org:
            result = await session.execute(
                select(Organization).where(Organization.id == DEFAULT_ORG_ID)
            )
            org = result.scalar_one_or_none()
        
        if not org:
            org = Organization(
                id=DEFAULT_ORG_ID,
                name="Demo Organization",
                slug="demo-org",
                settings={
                    "timezone": "Asia/Ho_Chi_Minh",
                    "language": "vi",
                }
            )
            session.add(org)
            await session.flush()
            print(f"✅ Created organization: {org.name} (ID: {org.id})")
        else:
            print(f"✅ Using existing organization: {org.name} (ID: {org.id})")
        
        # Create admin user for default org
        result = await session.execute(
            select(User).where(User.email == settings.ADMIN_EMAIL)
        )
        admin = result.scalar_one_or_none()
        
        if not admin:
            admin = User(
                organization_id=org.id,
                email=settings.ADMIN_EMAIL,
                password_hash=pwd_context.hash(settings.ADMIN_PASSWORD),
                full_name="Admin User",
                role=UserRole.ADMIN,
                is_active=True,
            )
            session.add(admin)
            print(f"✅ Created admin user: {admin.email}")
        
        # Seed data for default organization
        print(f"\n📦 Seeding data for: {org.name}")
        await seed_org_data(session, org, is_default=True)
        
        # =============================================
        # Create Sample Organizations for Multi-tenant Testing
        # =============================================
        sample_orgs_data = [
            {
                "name": "Shop Thời Trang ABC",
                "slug": "shop-thoi-trang-abc",
                "settings": {
                    "timezone": "Asia/Ho_Chi_Minh",
                    "language": "vi",
                    "widget": {
                        "welcome_message": "Chào mừng đến với Shop Thời Trang ABC! 👗",
                        "placeholder_text": "Nhập tin nhắn hoặc / để xem lệnh...",
                    }
                }
            },
            {
                "name": "Shop Điện Tử XYZ",
                "slug": "shop-dien-tu-xyz",
                "settings": {
                    "timezone": "Asia/Ho_Chi_Minh",
                    "language": "vi",
                    "widget": {
                        "welcome_message": "Xin chào! Chúng tôi chuyên cung cấp thiết bị điện tử 📱💻",
                        "placeholder_text": "Hỏi về sản phẩm điện tử...",
                    }
                }
            },
            {
                "name": "Shop Mỹ Phẩm Beauty",
                "slug": "shop-my-pham-beauty",
                "settings": {
                    "timezone": "Asia/Ho_Chi_Minh",
                    "language": "vi",
                    "widget": {
                        "welcome_message": "Chào bạn! Beauty Shop - Làm đẹp mỗi ngày 💄✨",
                        "placeholder_text": "Tư vấn mỹ phẩm...",
                    }
                }
            }
        ]
        
        for org_data in sample_orgs_data:
            # Check if org already exists
            result = await session.execute(
                select(Organization).where(Organization.slug == org_data["slug"])
            )
            sample_org = result.scalar_one_or_none()
            
            if not sample_org:
                sample_org = Organization(
                    name=org_data["name"],
                    slug=org_data["slug"],
                    settings=org_data["settings"]
                )
                session.add(sample_org)
                await session.flush()
                print(f"\n✅ Created organization: {org_data['name']} (slug: {org_data['slug']})")
            else:
                print(f"\n✅ Using existing organization: {sample_org.name}")
            
            # Seed data for this organization
            print(f"📦 Seeding data for: {sample_org.name}")
            await seed_org_data(session, sample_org)
        
        await session.commit()
        print("\n" + "="*50)
        print("✅ Seed data completed!")
        print("="*50)
        print("\n📝 Login credentials:")
        print(f"  Admin: {settings.ADMIN_EMAIL} / {settings.ADMIN_PASSWORD}")
        print(f"  Staff accounts: staff1@example.com, staff2@example.com / Staff123!")

    # Auto-generate embeddings for KB documents
    await _auto_generate_embeddings()


async def _auto_generate_embeddings():
    """Tự động tạo embedding cho các KB documents chưa có embedding."""
    try:
        from app.models.knowledge_base import KBDocument
        from app.services.embedding import _coerce_embedding_vector
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(KBDocument).where(KBDocument.embedding.is_(None))
            )
            docs_without_embedding = list(result.scalars().all())
            if not docs_without_embedding:
                print("✅ Tất cả KB documents đã có embedding")
                return
            print(f"\n🔄 Đang tạo embedding cho {len(docs_without_embedding)} documents...")
            try:
                from sentence_transformers import SentenceTransformer
                model = SentenceTransformer("all-MiniLM-L6-v2")
                for doc in docs_without_embedding:
                    text = f"{doc.title}\n{doc.content}" if doc.content else doc.title
                    embedding = _coerce_embedding_vector(model.encode(text).tolist())
                    doc.embedding = embedding
                await session.commit()
                print(f"✅ Đã tạo embedding cho {len(docs_without_embedding)} documents")
            except ImportError:
                print("⚠️ sentence-transformers chưa cài. Bỏ qua tạo embedding tự động.")
            except Exception as e:
                print(f"⚠️ Lỗi tạo embedding: {e}")
                print("   Có thể tạo embedding sau qua API: POST /api/v1/documents/sync-embeddings")
    except Exception as e:
        print(f"⚠️ Lỗi auto-embed: {e}")


if __name__ == "__main__":
    print("🌱 Đang khởi tạo dữ liệu mẫu...")
    asyncio.run(seed_data())
