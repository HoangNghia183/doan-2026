import uuid

from sqlalchemy import Column, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, UUID

from app.db.database import Base


class FAQSuggestion(Base):
    __tablename__ = "faq_suggestions"
    __table_args__ = (UniqueConstraint("organization_id", "fingerprint", name="uq_faq_suggestion_org_fingerprint"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    question = Column(Text, nullable=False)
    suggested_answer = Column(Text, nullable=False)
    frequency = Column(Integer, nullable=False)
    cluster_questions = Column(ARRAY(Text), nullable=False)
    status = Column(String(16), nullable=False, default="pending")
