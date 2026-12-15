"""Conversation Service - Manage chat conversations"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
from datetime import datetime, date
import uuid
from zoneinfo import ZoneInfo

from app.models import Conversation, Message, Customer, User
from app.models.conversation import ConversationStatus
from app.models.message import MessageSender
from app.models.user import UserRole
from app.models.holiday import Holiday


class ConversationService:
    """Manage conversations"""
    
    @staticmethod
    async def create_conversation(
        db: AsyncSession,
        organization_id: uuid.UUID,
        guest_id: Optional[str] = None,
        customer_email: Optional[str] = None,
        customer_name: Optional[str] = None,
        channel: str = "widget",
        customer_id: Optional[uuid.UUID] = None,
    ) -> Conversation:
        """
        Create new conversation
        
        Args:
            db: Database session
            organization_id: Organization ID
            guest_id: Anonymous guest identifier (for public chat)
            customer_email: Customer email (optional)
            customer_name: Customer name (optional)
            channel: Channel (widget, api, n8n)
        
        Returns:
            Created Conversation
        """
        # Find or create customer if email provided
        if customer_id is None and customer_email:
            customer = await ConversationService._get_or_create_customer(
                db=db,
                organization_id=organization_id,
                email=customer_email,
                name=customer_name,
            )
            customer_id = customer.id
        
        # Create conversation
        conversation = Conversation(
            organization_id=organization_id,
            customer_id=customer_id,
            guest_id=guest_id,
            status=ConversationStatus.AI_HANDLING,
            channel=channel,
        )
        
        db.add(conversation)
        await db.flush()
        return conversation
    
    @staticmethod
    async def get_latest_guest_conversation_or_reopen(
        db: AsyncSession,
        organization_id: uuid.UUID,
        guest_id: str,
    ) -> tuple[Optional[Conversation], bool]:
        """
        Latest conversation for org + guest (any status).
        If status is RESOLVED/CLOSED, reopen to AI_HANDLING so the guest can continue
        the same thread without being blocked.
        Returns (conversation, True) if a terminal conversation was reopened, else (conv, False).
        """
        result = await db.execute(
            select(Conversation)
            .where(
                Conversation.organization_id == organization_id,
                Conversation.guest_id == guest_id,
            )
            .order_by(Conversation.created_at.desc())
            .limit(1)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            return None, False
        if conv.status not in (ConversationStatus.RESOLVED, ConversationStatus.CLOSED):
            return conv, False
        conv.status = ConversationStatus.AI_HANDLING
        conv.resolved_at = None
        conv.needs_human_review = False
        conv.handoff_reason = None
        conv.handoff_at = None
        conv.assigned_staff_id = None
        await db.flush()
        return conv, True
    
    @staticmethod
    async def add_message(
        db: AsyncSession,
        conversation_id: uuid.UUID,
        sender: MessageSender,
        content: str,
        metadata: Optional[dict] = None,
        confidence: Optional[float] = None,
        model_used: Optional[str] = None,
        tokens_input: Optional[int] = None,
        tokens_output: Optional[int] = None,
        external_message_id: Optional[str] = None,
        raw_payload: Optional[dict] = None,
    ) -> Message:
        """Add message to conversation"""
        message = Message(
            conversation_id=conversation_id,
            sender=sender,
            content=content,
            extra_data=metadata or {},
            confidence=confidence,
            model_used=model_used,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            external_message_id=external_message_id,
            raw_payload=raw_payload,
        )
        
        db.add(message)
        
        # Update conversation metrics
        conversation = await db.get(Conversation, conversation_id)
        if conversation:
            if sender == MessageSender.AI:
                conversation.ai_messages_count += 1
                if confidence is not None:
                    # Update average confidence
                    if conversation.ai_confidence_avg is None:
                        conversation.ai_confidence_avg = confidence
                    else:
                        total = conversation.ai_confidence_avg * (conversation.ai_messages_count - 1)
                        conversation.ai_confidence_avg = (total + confidence) / conversation.ai_messages_count
            elif sender == MessageSender.STAFF:
                conversation.staff_messages_count += 1
        
        await db.flush()
        return message
    
    @staticmethod
    async def get_conversation_messages(
        db: AsyncSession,
        conversation_id: uuid.UUID,
    ) -> List[Message]:
        """Get all messages in a conversation"""
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def assign_staff(
        db: AsyncSession,
        conversation_id: uuid.UUID,
        staff_id: uuid.UUID,
    ) -> Conversation:
        """Assign conversation to staff"""
        conversation = await db.get(Conversation, conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")
        
        conversation.assigned_staff_id = staff_id
        conversation.status = ConversationStatus.STAFF_HANDLING
        
        await db.flush()
        return conversation
    
    @staticmethod
    async def get_available_staff(
        db: AsyncSession,
        organization_id: uuid.UUID,
        timezone: str = "Asia/Ho_Chi_Minh",
    ) -> Optional[User]:
        """
        Get least busy STAFF member who is:
        - role = STAFF (not admin)
        - is_active = True
        - is_online = True (connected via WebSocket)
        - Currently on shift (based on staff_schedules)
        - Not a holiday today
        
        Uses round-robin by active conversation count.
        
        Returns:
            Staff User or None
        """
        # Check if today is a holiday
        today = date.today()
        holiday_result = await db.execute(
            select(Holiday).where(
                Holiday.organization_id == organization_id,
                Holiday.date == today,
                Holiday.is_active == True,
            )
        )
        if holiday_result.scalar_one_or_none():
            # Today is a holiday - no staff available
            print(f"[Assignment] Today ({today}) is a holiday - no staff assignment")
            return None
        
        # Get current time for shift check
        try:
            tz = ZoneInfo(timezone)
        except Exception:
            tz = ZoneInfo("UTC")
        
        now = datetime.now(tz)
        current_day = (now.weekday() + 1) % 7  # Convert Monday=0 to Sunday=0
        current_time = now.time()
        
        # Get all eligible staff: STAFF role + active + online
        result = await db.execute(
            select(User).where(
                User.organization_id == organization_id,
                User.role == UserRole.STAFF,  # ONLY staff, not admin
                User.is_active == True,
                User.is_online == True,  # Must be online (WebSocket connected)
            )
        )
        staff_members = list(result.scalars().all())
        
        if not staff_members:
            print(f"[Assignment] No online staff found for org {organization_id}")
            return None
        
        # Filter by shift schedule
        from app.models.staff_schedule import StaffSchedule
        
        on_shift_staff = []
        for staff in staff_members:
            schedule_result = await db.execute(
                select(StaffSchedule).where(
                    and_(
                        StaffSchedule.user_id == staff.id,
                        StaffSchedule.day_of_week == current_day,
                        StaffSchedule.is_active == True,
                    )
                )
            )
            schedules = list(schedule_result.scalars().all())
            
            # Check if current time is within any schedule
            for schedule in schedules:
                if schedule.start_time <= current_time <= schedule.end_time:
                    on_shift_staff.append(staff)
                    break
        
        # If no staff on shift, use all online staff as fallback
        if not on_shift_staff:
            print(f"[Assignment] No staff on shift at {current_time}, using all online staff")
            on_shift_staff = staff_members
        
        # Count active conversations per staff (round-robin by load)
        staff_loads = []
        for staff in on_shift_staff:
            count_result = await db.execute(
                select(func.count(Conversation.id))
                .where(
                    Conversation.assigned_staff_id == staff.id,
                    Conversation.status == ConversationStatus.STAFF_HANDLING
                )
            )
            count = count_result.scalar() or 0
            staff_loads.append((staff, count))
        
        # Sort by load (ascending) and return least busy
        staff_loads.sort(key=lambda x: x[1])
        selected_staff = staff_loads[0][0]
        
        print(f"[Assignment] Selected staff: {selected_staff.email} (load: {staff_loads[0][1]})")
        return selected_staff
    
    @staticmethod
    async def escalate_to_staff(
        db: AsyncSession,
        conversation_id: uuid.UUID,
    ) -> Optional[User]:
        """
        Escalate conversation to staff (STAFF role only)
        
        Logic:
        - Finds available staff via get_available_staff (role=STAFF, online, on shift)
        - If no staff available, returns None (conversation stays with AI)
        - Never assigns to admin
        
        Returns:
            Assigned staff User, or None if no staff found
        """
        conversation = await db.get(Conversation, conversation_id)
        if not conversation:
            return None
        
        # Find available staff (role=STAFF, online, on shift)
        staff = await ConversationService.get_available_staff(
            db=db,
            organization_id=conversation.organization_id
        )
        
        # If no available staff, do NOT fallback to admin
        # Conversation stays in current status (AI continues)
        if not staff:
            print(f"[Escalation] No staff available for conversation {conversation_id}")
            return None
        
        if staff:
            conversation.assigned_staff_id = staff.id
            conversation.status = ConversationStatus.STAFF_HANDLING
            await db.flush()
            return staff
        
        return None
    
    @staticmethod
    async def resolve_conversation(
        db: AsyncSession,
        conversation_id: uuid.UUID,
    ):
        """Mark conversation as resolved"""
        conversation = await db.get(Conversation, conversation_id)
        if conversation:
            conversation.status = ConversationStatus.RESOLVED
            conversation.resolved_at = datetime.utcnow()
            await db.flush()
    
    @staticmethod
    async def _get_or_create_customer(
        db: AsyncSession,
        organization_id: uuid.UUID,
        email: str,
        name: Optional[str] = None,
    ) -> Customer:
        """Get existing customer or create new"""
        result = await db.execute(
            select(Customer).where(
                Customer.organization_id == organization_id,
                Customer.email == email,
            )
        )
        customer = result.scalar_one_or_none()
        
        if customer:
            # Update last contact
            customer.last_contact = datetime.utcnow()
            return customer
        
        # Create new customer
        customer = Customer(
            organization_id=organization_id,
            email=email,
            name=name,
        )
        db.add(customer)
        await db.flush()
        return customer
