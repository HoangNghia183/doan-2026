"""Product Category model - Hierarchical category with vector embedding for RAG."""
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid

from app.db.database import Base


class ProductCategory(Base):
    """
    Hierarchical product categories with vector embeddings.

    Supports multi-level categories (e.g. "Thời trang > Nam > Áo khoác")
    through parent_id self-referencing and full_path denormalization.
    """

    __tablename__ = "product_categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Source reference
    source_cat_id = Column(String(255), nullable=True)

    # Category info
    name = Column(String(500), nullable=False)
    full_path = Column(String(2000), nullable=True)  # "Làm đẹp > Son môi > Mascara"
    description = Column(Text, nullable=True)

    # Hierarchy
    parent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Vector embedding for category-level RAG search
    embedding = Column(Vector(), nullable=True)

    # Raw data from source
    raw_data = Column(JSON, nullable=True)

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
    parent = relationship("ProductCategory", remote_side=[id], backref="children")
    products = relationship("Product", back_populates="category")

    # Unique per org + source category ID
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "source_cat_id",
            name="uq_org_source_cat",
        ),
    )

    def __repr__(self):
        return f"<ProductCategory {self.full_path or self.name}>"
