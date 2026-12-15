# Import all models for Alembic auto-generation
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.models.product import Product, ProductVariant
from app.models.product_category import ProductCategory
from app.models.catalog_vector import CatalogVector

from app.models.customer import Customer, Order
from app.models.conversation import Conversation, ConversationStatus
from app.models.message import Message, MessageSender
from app.models.prompt import PromptTemplate
from app.models.api_usage import ApiKey, ApiUsage, AIProvider
from app.models.knowledge_base import KBDocument
from app.models.canned_response import CannedResponse
from app.models.faq_suggestion import FAQSuggestion
from app.models.business_hours import BusinessHours, AutoReply, AutoReplyType
from app.models.contact import Contact
from app.models.system_log import SystemLog, LogLevel, LogType
from app.models.staff_schedule import StaffSchedule, RegistrationStatus
from app.models.work_shift import WorkShift
from app.models.shift_swap import ShiftSwapRequest, SwapStatus
from app.models.holiday import Holiday
from app.models.staff_online_session import StaffOnlineSession
from app.models.tax_event import TaxEvent
from app.models.global_config import GlobalConfig
from app.models.leave_request import LeaveRequest, LeaveType, LeaveStatus
from app.models.attendance_log import AttendanceLog, AttendanceMethod
from app.models.channel_connection import ChannelConnection, ChannelType, ChannelConnectionStatus
from app.models.external_user_identity import ExternalUserIdentity
from app.models.identity_suggestion import IdentitySuggestion, IdentitySuggestionStatus

__all__ = [
    # Models
    "Organization",
    "User",
    "Product",
    "ProductVariant",
    "ProductCategory",
    "CatalogVector",
    "Customer",
    "Order",
    "Conversation",
    "Message",
    "PromptTemplate",
    "ApiKey",
    "ApiUsage",
    "KBDocument",
    "CannedResponse",
    "FAQSuggestion",
    "BusinessHours",
    "AutoReply",
    "Contact",
    "SystemLog",
    "StaffSchedule",
    "WorkShift",
    "ShiftSwapRequest",
    "Holiday",
    "StaffOnlineSession",
    "TaxEvent",
    "GlobalConfig",
    "LeaveRequest",
    "AttendanceLog",
    # Enums
    "UserRole",
    "ConversationStatus",
    "MessageSender",
    "AIProvider",
    "AutoReplyType",

    "LogLevel",
    "LogType",
    "SwapStatus",
    "RegistrationStatus",
    "LeaveType",
    "LeaveStatus",
    "AttendanceMethod",
    "ChannelConnection",
    "ChannelType",
    "ChannelConnectionStatus",
    "ExternalUserIdentity",
    "IdentitySuggestion",
    "IdentitySuggestionStatus",
]

from app.models.product_template import CatalogProductAttributes, CatalogProductTemplate
