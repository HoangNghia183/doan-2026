from sqlalchemy import Column, String, Text, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class TaxEvent(Base):
    """Tax Calendar Event - deadline thuế và nghĩa vụ tài chính định kỳ"""

    __tablename__ = "tax_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Deadline date
    due_date = Column(Date, nullable=False, index=True)

    # Recurrence
    is_recurring = Column(Boolean, default=False, nullable=False)
    # e.g. "monthly:20" = ngày 20 hàng tháng, "yearly:03-31" = 31/3 hàng năm
    recurrence_rule = Column(String(100), nullable=True)

    # Status
    is_completed = Column(Boolean, default=False, nullable=False)

    # Category tag
    category = Column(String(50), nullable=True)  # "vat", "cit", "social_insurance", "annual"

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    organization = relationship("Organization")

    def __repr__(self):
        return f"<TaxEvent {self.title} due={self.due_date}>"
