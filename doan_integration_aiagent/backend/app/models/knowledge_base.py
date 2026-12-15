from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSON, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid

from app.db.database import Base


class KBDocument(Base):
    """Knowledge Base Document model - FAQ, documents, web pages with tags"""
    
    __tablename__ = "kb_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Document info
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)  # Rich text HTML content
    
    # Tags (e.g., ["faq", "policy", "return", "warranty"])
    tags = Column(ARRAY(String), default=[], nullable=False)
    
    # Source
    source_url = Column(String(500), nullable=True)
    file_path = Column(String(500), nullable=True)
    
    # Vector embedding for RAG (768 dimensions)
    embedding = Column(Vector(), nullable=True)  # Dynamic dimensions
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Metadata
    extra_data = Column(JSON, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="kb_documents")
    
    def __repr__(self):
        return f"<KBDocument {self.title}>"

