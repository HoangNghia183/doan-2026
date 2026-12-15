from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid

from app.db.database import Base


class PromptTemplate(Base):
    """Prompt template model - manages AI prompt templates with variables"""
    
    __tablename__ = "prompt_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Template info
    name = Column(String(255), nullable=False)
    type = Column(String(50), default="system", nullable=False)  # system | assistant
    template = Column(Text, nullable=False)
    
    # Category for grouping prompts (greeting, product_query, order_tracking, contact_collection, general)
    category = Column(String(100), default="general", nullable=False, index=True)
    
    # Intent behavior flags - determines what resources are needed when this prompt matches
    needs_products = Column(Boolean, default=True, nullable=False)  # Should RAG search products?
    needs_knowledge_base = Column(Boolean, default=False, nullable=False)  # Should search KB?
    
    # Available variables (e.g., ["count_product", "organization_name", "relevant_products"])
    variables = Column(JSON, default=[])
    
    # Embedding for semantic search (dimensions vary by provider)
    embedding = Column(Vector(), nullable=True)  # Dynamic dimensions
    
    # Trigger rule for selection priority
    # trigger_mode: 'intent_exact' = matched by intent/category, 'semantic' = embedding fallback
    trigger_mode = Column(String(50), default="semantic", nullable=False)
    # trigger_intent: intent slug that activates this template (e.g. 'greeting', 'product_query')
    trigger_intent = Column(String(100), nullable=True, index=True)
    # priority: lower = higher priority; used to break ties when multiple rules match
    priority = Column(Integer, default=100, nullable=False)

    # Status
    is_default = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="prompt_templates")
    
    def __repr__(self):
        return f"<PromptTemplate {self.name}>"

