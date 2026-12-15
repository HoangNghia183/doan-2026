"""
Analytics API Endpoints
=============================================
Author: Agent
Create date: 24/01/2026
Description: Dashboard analytics, metrics, and reports
=============================================
"""
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Date, Float, String, and_, case, cast, func, or_, select
from sqlalchemy.orm import aliased
from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from uuid import UUID

from app.db.database import get_db
from app.config import settings
from app.core.auth import require_tenant_admin
from app.core.org_context import get_current_org_id
from app.models import ApiUsage, User, Conversation, Message, Customer, Organization
from app.models.conversation import ConversationStatus
from app.models.customer import Order
from app.models.message import MessageSender
from app.models.user import UserRole
from app.models.system_log import SystemLog
from app.services.api_usage_service import ApiUsageService

router = APIRouter()


# =============================================
# Response Schemas
# =============================================

class OverviewStats(BaseModel):
    """Overview statistics"""
    total_conversations: int
    active_conversations: int
    resolved_conversations: int
    chatbot_orders: int
    completed_chatbot_orders: int
    total_messages: int
    ai_messages: int
    staff_messages: int
    customer_messages: int
    system_messages: int = 0
    unattributed_staff_messages: int = 0
    total_customers: int
    new_customers_today: int
    new_customers_in_period: int = 0
    avg_ai_confidence: Optional[float] = None
    escalation_rate: Optional[float] = None
    avg_ai_response_ms: Optional[float] = None
    ai_response_samples: int = 0
    csat_avg: Optional[float] = None
    csat_submissions: int = 0


class ConversationTrend(BaseModel):
    """Conversation trend data point"""
    date: str
    total: int
    ai_handled: int
    staff_handled: int
    resolved: int


class ChannelStats(BaseModel):
    """Channel statistics"""
    channel: str
    conversations: int
    messages: int
    avg_response_time_seconds: Optional[float] = None


class StaffPerformance(BaseModel):
    """Staff performance metrics"""
    staff_id: str
    staff_name: str
    conversations_handled: int
    messages_sent: int
    avg_response_time_seconds: Optional[float] = None
    satisfaction_score: Optional[float] = None


class AIPerformance(BaseModel):
    """AI performance metrics"""
    total_ai_responses: int
    avg_confidence: Optional[float] = None
    high_confidence_count: int  # > 0.8
    medium_confidence_count: int  # 0.5 - 0.8
    low_confidence_count: int  # < 0.5
    escalations: int
    auto_resolved: int


class CostAnalytics(BaseModel):
    """API cost analytics"""
    total_cost_usd: float
    total_tokens: int
    total_requests: int
    cost_by_model: dict
    avg_cost_per_conversation: Optional[float] = None
    has_recorded_cost: bool = False


class ScopeTiming(BaseModel):
    samples: int
    p50_ms: Optional[float] = None
    p95_ms: Optional[float] = None


QualityMetric = Literal["commercial", "privacy", "scope", "false_refusal", "service", "handoff"]
QualitySource = Literal["scenario", "review", "conversation"]
QualityWindow = Literal["period", "release"]


class QualitySample(BaseModel):
    metric: QualityMetric
    source: QualitySource
    numerator: int = Field(ge=0, le=10000)
    samples: int = Field(ge=1, le=10000)
    reference: str = Field(default="", max_length=180)
    message_id: UUID | None = None
    days: int = Field(default=30, ge=1, le=90)
    quality_window: QualityWindow = "period"


class QualityResult(BaseModel):
    metric: QualityMetric | Literal["csat"]
    source: QualitySource
    numerator: int
    samples: int


class QualityCandidate(BaseModel):
    id: UUID
    conversation_id: UUID
    created_at: datetime
    question: str | None
    answer: str
    outcome: int | None


class DashboardResponse(BaseModel):
    """Complete dashboard response"""
    overview: OverviewStats
    ai_performance: AIPerformance
    scope_timing: ScopeTiming
    previous_scope_timing: ScopeTiming
    quality: list[QualityResult]
    previous_quality: list[QualityResult]
    quality_reply_count: int
    previous_quality_reply_count: int
    quality_release_at: datetime | None = None
    quality_from: datetime | None = None
    cost_analytics: CostAnalytics
    trends: List[ConversationTrend]
    channels: List[ChannelStats]
    top_staff: List[StaffPerformance]
    timezone: str


# =============================================
# Endpoints
# =============================================

@dataclass(frozen=True)
class AnalyticsPeriod:
    first_day: date
    last_day: date
    zone: ZoneInfo
    end: datetime
    not_before: datetime | None = None

    @property
    def start(self) -> datetime:
        day_start = datetime.combine(self.first_day, time.min, self.zone)
        return max(day_start, self.not_before) if self.not_before is not None else day_start

    @property
    def today(self) -> datetime:
        return datetime.combine(self.last_day, time.min, self.zone)


def _period(days: int) -> AnalyticsPeriod:
    zone = ZoneInfo(settings.TIMEZONE)
    now = datetime.now(timezone.utc)
    last_day = now.astimezone(zone).date()
    return AnalyticsPeriod(last_day - timedelta(days=days - 1), last_day, zone, now)


async def _quality_release_at(db: AsyncSession, org_id: UUID, now: datetime) -> datetime | None:
    config = await db.scalar(select(Organization.settings).where(Organization.id == org_id))
    value = (config or {}).get("quality_release_at")
    if not isinstance(value, str):
        return None
    try:
        baseline = datetime.fromisoformat(value)
    except ValueError:
        return None
    return baseline if baseline.tzinfo is not None and baseline < now else None


async def _quality_window(db: AsyncSession, org_id: UUID, days: int, window: QualityWindow) -> AnalyticsPeriod:
    period = _period(days)
    if window == "release":
        return replace(period, not_before=await _quality_release_at(db, org_id, period.end))
    return period


def _within(column, period: AnalyticsPeriod):
    return and_(column >= period.start, column < period.end)


OPEN_CONVERSATION = Conversation.status.in_((ConversationStatus.AI_HANDLING, ConversationStatus.STAFF_HANDLING))
RESOLVED_CONVERSATION = Conversation.status == ConversationStatus.RESOLVED
MESSAGE_TYPE = func.coalesce(Message.extra_data["type"].astext, "")
# Shop events are rendered as timeline entries. Their synthetic sender does not represent who typed a message.
CHAT_MESSAGE = MESSAGE_TYPE != "storefront_event"
SYSTEM_MESSAGE = and_(Message.sender == MessageSender.AI, MESSAGE_TYPE.in_(("greeting", "staff_assignment", "error")))
AI_REPLY = and_(
    Message.sender == MessageSender.AI,
    CHAT_MESSAGE,
    ~SYSTEM_MESSAGE,
)
QUALITY_REPLY = or_(
    AI_REPLY,
    and_(Message.sender == MessageSender.AI, MESSAGE_TYPE == "storefront_event",
         Message.extra_data["detail"].astext == "true"),
)
STAFF_MESSAGE = Message.sender == MessageSender.STAFF
STAFF_AUTHOR = Message.extra_data["staff_id"].astext


def _has_message(condition):
    return select(Message.id).where(Message.conversation_id == Conversation.id, condition).correlate(Conversation).exists()


HAS_AI_REPLY = _has_message(AI_REPLY)
HAS_STAFF_MESSAGE = _has_message(STAFF_MESSAGE)
HAS_HANDOFF = or_(
    Conversation.status == ConversationStatus.STAFF_HANDLING,
    Conversation.handoff_at.is_not(None),
    Conversation.assigned_staff_id.is_not(None),
    HAS_STAFF_MESSAGE,
    _has_message(Message.extra_data["type"].astext == "staff_assignment"),
)


def _nonnegative_json_number(value):
    number = case((func.json_typeof(value) == "number", cast(value.astext, Float)))
    return case((number >= 0, number))


async def _scope_timing(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> ScopeTiming:
    latency = _nonnegative_json_number(Message.extra_data["timing_ms"]["total_ms"])
    samples, p50, p95 = (await db.execute(
        select(
            func.count(latency),
            func.percentile_cont(0.50).within_group(latency),
            func.percentile_cont(0.95).within_group(latency),
        ).select_from(Message).join(Conversation).where(
            Conversation.organization_id == org_id,
            _within(Message.created_at, period),
            AI_REPLY,
            Message.extra_data["type"].astext == "storefront_scope_fast",
        )
    )).one()
    return ScopeTiming(samples=samples, p50_ms=p50, p95_ms=p95)


async def _quality(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> list[QualityResult]:
    metric = SystemLog.extra_data["metric"].as_string()
    source = SystemLog.extra_data["source"].as_string()
    rows = (await db.execute(select(
        metric, source,
        func.sum(SystemLog.extra_data["numerator"].as_integer()),
        func.sum(SystemLog.extra_data["samples"].as_integer()),
    ).where(
        SystemLog.organization_id == org_id, SystemLog.log_type == "ai-quality-sample",
        _within(SystemLog.created_at, period),
    ).group_by(metric, source))).all()
    results = [QualityResult(metric=code, source=kind, numerator=int(n), samples=int(total))
               for code, kind, n, total in rows]
    satisfied, submissions = (await db.execute(select(
        func.count().filter(Conversation.csat_score >= 4), func.count(),
    ).where(
        Conversation.organization_id == org_id, _within(Conversation.csat_submitted_at, period),
        Conversation.csat_score.between(1, 5),
    ))).one()
    results.append(QualityResult(metric="csat", source="conversation", numerator=satisfied, samples=submissions))
    return results


def _quality_replies(org_id: UUID, period: AnalyticsPeriod):
    return (
        Conversation.organization_id == org_id,
        _within(Message.created_at, period),
        QUALITY_REPLY,
        func.length(func.trim(Message.content)) > 0,
    )


async def _quality_reply_count(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> int:
    return await db.scalar(select(func.count(Message.id)).join(Conversation).where(*_quality_replies(org_id, period)))


def _conversation_review(org_id: UUID, metric: QualityMetric):
    return (
        SystemLog.organization_id == org_id,
        SystemLog.log_type == "ai-quality-sample",
        SystemLog.extra_data["source"].as_string() == "conversation",
        SystemLog.extra_data["metric"].as_string() == metric,
    )


@router.get("/quality/candidates", response_model=list[QualityCandidate])
async def quality_candidates(
    metric: QualityMetric,
    days: int = Query(30, ge=1, le=90),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_tenant_admin),
    quality_window: QualityWindow = "period",
):
    period = await _quality_window(db, org_id, days, quality_window)
    customer = aliased(Message)
    question = select(func.left(customer.content, 500)).where(
        customer.conversation_id == Message.conversation_id,
        customer.sender == MessageSender.CUSTOMER,
        customer.created_at <= Message.created_at,
        or_(func.coalesce(customer.extra_data["type"].astext, "") != "storefront_event",
            customer.extra_data["detail"].astext == "true"),
    ).order_by(customer.created_at.desc(), customer.id.desc()).limit(1).correlate(Message).scalar_subquery()
    outcome = select(SystemLog.extra_data["numerator"].as_integer()).where(
        *_conversation_review(org_id, metric), SystemLog.extra_data["message_id"].as_string() == cast(Message.id, String),
    ).limit(1).correlate(Message).scalar_subquery()
    rows = (await db.execute(select(
        Message.id, Message.conversation_id, Message.created_at,
        question.label("question"), func.left(Message.content, 1000).label("answer"), outcome.label("outcome"),
    ).join(Conversation).where(*_quality_replies(org_id, period))
      .order_by(Message.created_at.desc(), Message.id.desc()).offset(offset).limit(21))).mappings()
    return [QualityCandidate(**row) for row in rows]


@router.post("/quality/samples", status_code=201)
async def record_quality_sample(
    data: QualitySample, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    if data.numerator > data.samples:
        raise HTTPException(422, "Số lượt đạt vượt quá số mẫu.")
    if data.source == "conversation":
        if not data.message_id or data.samples != 1:
            raise HTTPException(422, "Cần chọn một lượt trả lời để chấm.")
        period = await _quality_window(db, org_id, data.days, data.quality_window)
        answer = await db.scalar(select(Message).join(Conversation).where(
            Message.id == data.message_id, *_quality_replies(org_id, period),
        ).with_for_update(of=Message))
        if answer is None:
            raise HTTPException(404, "Lượt trả lời không thuộc kỳ này.")
        log = await db.scalar(select(SystemLog).where(
            *_conversation_review(org_id, data.metric),
            SystemLog.extra_data["message_id"].as_string() == str(answer.id),
        ))
        record = {
            "metric": data.metric, "source": data.source, "numerator": data.numerator, "samples": 1,
            "message_id": str(answer.id), "actor": str(user.id), "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "reference": data.reference.strip(),
        }
        if log:
            log.extra_data = record
        else:
            db.add(SystemLog(organization_id=org_id, log_type="ai-quality-sample", level="info",
                             message="Chấm lượt trả lời chatbot", extra_data=record, created_at=answer.created_at))
        await db.commit()
        return {"saved": True}
    if not data.reference.strip():
        raise HTTPException(422, "Cần nguồn mẫu và số ca hợp lệ.")
    db.add(SystemLog(organization_id=org_id, log_type="ai-quality-sample", level="info",
                     message="Ghi nhận kết quả đánh giá AI",
                     extra_data={**data.model_dump(), "actor": str(user.id)}))
    await db.commit()
    return {"saved": True}


async def _overview_and_ai(
    db: AsyncSession, org_id: UUID, period: AnalyticsPeriod
) -> tuple[OverviewStats, AIPerformance]:
    cohort = (await db.execute(
        select(
            func.count(Conversation.id).label("total"),
            func.count().filter(OPEN_CONVERSATION).label("active"),
            func.count().filter(RESOLVED_CONVERSATION).label("resolved"),
            func.count().filter(HAS_HANDOFF).label("handoffs"),
            func.count().filter(RESOLVED_CONVERSATION, HAS_AI_REPLY, ~HAS_HANDOFF).label("auto_resolved"),
        ).where(Conversation.organization_id == org_id, _within(Conversation.created_at, period))
    )).one()
    order_date = func.coalesce(Order.order_date, Order.created_at)
    order_status = func.lower(func.trim(Order.status))
    chatbot_orders, completed_chatbot_orders = (await db.execute(
        select(
            func.count(Order.id),
            func.count(Order.id).filter(order_status.in_(("delivered", "completed"))),
        ).where(
            Order.organization_id == org_id, _within(order_date, period),
            Order.extra_data["_raw"]["creation_source"].as_string() == "chatbot",
        )
    )).one()
    ai_latency = _nonnegative_json_number(Message.extra_data["timing_ms"]["total_ms"])
    has_confidence = Message.confidence.between(0, 1)
    messages = (await db.execute(
        select(
            func.count(Message.id).label("total"),
            func.count().filter(AI_REPLY).label("ai"),
            func.count().filter(STAFF_MESSAGE).label("staff"),
            func.count().filter(Message.sender == MessageSender.CUSTOMER).label("customer"),
            func.count().filter(SYSTEM_MESSAGE).label("system"),
            func.count().filter(STAFF_MESSAGE, STAFF_AUTHOR.is_(None)).label("unattributed_staff"),
            func.avg(Message.confidence).filter(AI_REPLY, has_confidence).label("confidence"),
            func.count().filter(AI_REPLY, Message.confidence > 0.8, has_confidence).label("high"),
            func.count().filter(AI_REPLY, Message.confidence.between(0.5, 0.8)).label("medium"),
            func.count().filter(AI_REPLY, Message.confidence < 0.5, has_confidence).label("low"),
            func.avg(ai_latency).filter(AI_REPLY).label("latency"),
            func.count(ai_latency).filter(AI_REPLY).label("latency_samples"),
        ).select_from(Message).join(Conversation).where(
            Conversation.organization_id == org_id, _within(Message.created_at, period), CHAT_MESSAGE,
        )
    )).one()
    customers = (await db.execute(
        select(
            func.count(Customer.id).label("total"),
            func.count().filter(Customer.created_at >= period.start).label("new"),
            func.count().filter(Customer.created_at >= period.today).label("today"),
        ).where(Customer.organization_id == org_id, Customer.created_at < period.end)
    )).one()
    csat = (await db.execute(
        select(func.avg(Conversation.csat_score).label("average"), func.count().label("submissions"))
        .where(
            Conversation.organization_id == org_id,
            _within(Conversation.csat_submitted_at, period),
            Conversation.csat_score.between(1, 5),
        )
    )).one()

    return (
        OverviewStats(
            total_conversations=cohort.total,
            active_conversations=cohort.active,
            resolved_conversations=cohort.resolved,
            chatbot_orders=chatbot_orders,
            completed_chatbot_orders=completed_chatbot_orders,
            total_messages=messages.total,
            ai_messages=messages.ai,
            staff_messages=messages.staff,
            customer_messages=messages.customer,
            system_messages=messages.system,
            unattributed_staff_messages=messages.unattributed_staff,
            total_customers=customers.total,
            new_customers_today=customers.today,
            new_customers_in_period=customers.new,
            avg_ai_confidence=messages.confidence,
            escalation_rate=cohort.handoffs / cohort.total * 100 if cohort.total else None,
            avg_ai_response_ms=messages.latency,
            ai_response_samples=messages.latency_samples,
            csat_avg=round(csat.average, 2) if csat.average is not None else None,
            csat_submissions=csat.submissions,
        ),
        AIPerformance(
            total_ai_responses=messages.ai,
            avg_confidence=messages.confidence,
            high_confidence_count=messages.high,
            medium_confidence_count=messages.medium,
            low_confidence_count=messages.low,
            escalations=cohort.handoffs,
            auto_resolved=cohort.auto_resolved,
        ),
    )


async def _cost(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> CostAnalytics:
    stats = await ApiUsageService.get_organization_usage(db, org_id, start_date=period.start, end_date=period.end)
    conversation_cost = (await db.execute(
        select(
            func.count(func.distinct(ApiUsage.conversation_id)).label("count"),
            func.sum(ApiUsage.cost_usd).label("cost"),
        ).where(ApiUsage.organization_id == org_id, _within(ApiUsage.created_at, period),
                ApiUsage.conversation_id.is_not(None))
    )).one()
    total_cost = float(stats["total_cost"])
    return CostAnalytics(
        total_cost_usd=total_cost,
        total_tokens=stats["total_tokens"],
        total_requests=stats["total_requests"],
        cost_by_model={
            model: {"count": data["count"], "cost_usd": float(data["cost"]), "tokens": data["tokens"]}
            for model, data in stats["by_model"].items()
        },
        avg_cost_per_conversation=(
            float(conversation_cost.cost) / conversation_cost.count if conversation_cost.count else None
        ),
        has_recorded_cost=total_cost > 0,
    )


async def _trends(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> list[ConversationTrend]:
    local_day = cast(func.timezone(period.zone.key, Conversation.created_at), Date)
    result = await db.execute(
        select(
            local_day.label("day"),
            func.count(Conversation.id).label("total"),
            func.count().filter(HAS_AI_REPLY).label("ai_handled"),
            func.count().filter(HAS_STAFF_MESSAGE).label("staff_handled"),
            func.count().filter(RESOLVED_CONVERSATION).label("resolved"),
        ).where(Conversation.organization_id == org_id, _within(Conversation.created_at, period))
        .group_by(local_day)
    )
    counts = {row.day: row for row in result}
    trends = []
    for offset in range((period.last_day - period.first_day).days + 1):
        day = period.first_day + timedelta(days=offset)
        row = counts.get(day)
        trends.append(ConversationTrend(
            date=day.isoformat(), total=row.total if row else 0,
            ai_handled=row.ai_handled if row else 0, staff_handled=row.staff_handled if row else 0,
            resolved=row.resolved if row else 0,
        ))
    return trends


async def _channels(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> list[ChannelStats]:
    conversation_rows = await db.execute(
        select(Conversation.channel, func.count(Conversation.id))
        .where(Conversation.organization_id == org_id, _within(Conversation.created_at, period))
        .group_by(Conversation.channel)
    )
    message_rows = await db.execute(
        select(Conversation.channel, func.count(Message.id)).select_from(Message).join(Conversation)
        .where(Conversation.organization_id == org_id, _within(Message.created_at, period), CHAT_MESSAGE)
        .group_by(Conversation.channel)
    )
    conversations = dict(conversation_rows.all())
    messages = dict(message_rows.all())
    return [
        ChannelStats(channel=channel, conversations=conversations.get(channel, 0), messages=messages.get(channel, 0))
        for channel in sorted(conversations.keys() | messages.keys(), key=lambda name: (-conversations.get(name, 0), name))
    ]


async def _staff(db: AsyncSession, org_id: UUID, period: AnalyticsPeriod) -> list[StaffPerformance]:
    # Older messages have no verified author. A conversation's current assignment cannot identify past senders.
    result = await db.execute(
        select(
            User.id, User.full_name, User.email,
            func.count(func.distinct(Message.conversation_id)).label("handled"),
            func.count(Message.id).label("sent"),
            func.avg(_nonnegative_json_number(Message.extra_data["response_time_seconds"])).label("response_time"),
        ).select_from(Message).join(Conversation).join(User, cast(User.id, String) == STAFF_AUTHOR)
        .where(
            Conversation.organization_id == org_id, User.organization_id == org_id, User.role == UserRole.STAFF,
            STAFF_MESSAGE, _within(Message.created_at, period),
        ).group_by(User.id, User.full_name, User.email)
        .order_by(func.count(func.distinct(Message.conversation_id)).desc(), func.count(Message.id).desc(), User.id)
    )
    return [
        StaffPerformance(
            staff_id=str(row.id), staff_name=row.full_name or row.email,
            conversations_handled=row.handled, messages_sent=row.sent,
            avg_response_time_seconds=row.response_time,
        )
        for row in result
    ]


@router.get("/overview", response_model=OverviewStats)
async def get_analytics_overview(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    overview, _ = await _overview_and_ai(db, org_id, _period(days))
    return overview


@router.get("/ai-performance", response_model=AIPerformance)
async def get_ai_performance(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    _, ai = await _overview_and_ai(db, org_id, _period(days))
    return ai


@router.get("/cost", response_model=CostAnalytics)
async def get_cost_analytics(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    return await _cost(db, org_id, _period(days))


@router.get("/trends", response_model=List[ConversationTrend])
async def get_conversation_trends(
    days: int = Query(30, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    return await _trends(db, org_id, _period(days))


@router.get("/channels", response_model=List[ChannelStats])
async def get_channel_stats(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    return await _channels(db, org_id, _period(days))


@router.get("/staff-performance", response_model=List[StaffPerformance])
async def get_staff_performance(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    return await _staff(db, org_id, _period(days))


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    days: int = Query(30, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    quality_window: QualityWindow = "period",
):
    period = _period(days)
    release_at = await _quality_release_at(db, org_id, period.end)
    quality_period = replace(period, not_before=release_at) if quality_window == "release" else period
    overview, ai = await _overview_and_ai(db, org_id, period)
    previous = AnalyticsPeriod(
        period.first_day - timedelta(days=days),
        period.first_day - timedelta(days=1),
        period.zone,
        period.start,
    )
    return DashboardResponse(
        overview=overview,
        ai_performance=ai,
        scope_timing=await _scope_timing(db, org_id, quality_period),
        previous_scope_timing=await _scope_timing(db, org_id, previous),
        quality=await _quality(db, org_id, quality_period),
        previous_quality=await _quality(db, org_id, previous),
        quality_reply_count=await _quality_reply_count(db, org_id, quality_period),
        previous_quality_reply_count=await _quality_reply_count(db, org_id, previous),
        quality_release_at=release_at,
        quality_from=quality_period.start,
        cost_analytics=await _cost(db, org_id, period),
        trends=await _trends(db, org_id, period),
        channels=await _channels(db, org_id, period),
        top_staff=(await _staff(db, org_id, period))[:5],
        timezone=period.zone.key,
    )
