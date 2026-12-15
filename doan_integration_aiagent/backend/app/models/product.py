from sqlalchemy import Column, String, Text, Boolean, ARRAY, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import uuid

from app.db.database import Base


class Product(Base):
    """Product model with vector embeddings for RAG"""
    
    __tablename__ = "products"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # External reference
    external_id = Column(String(255), nullable=False, index=True)
    
    # Product info
    name = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    thumbnail_url = Column(String(2000), nullable=True)
    brand = Column(String(500), nullable=True)
    images = Column(ARRAY(String), default=[])
    
    # Pricing & rating (promoted from EAV for fast query)
    base_price = Column(Numeric, nullable=True)
    average_rating = Column(Numeric, nullable=True)
    
    # Category (FK to product_categories)
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    
    # Vector embedding for RAG (768 dimensions for Gemini, 1536 for OpenAI)
    embedding = Column(Vector(), nullable=True)  # Dynamic dimensions
    
    # Metadata from external system
    extra_data = Column(JSON, default={})
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Sync tracking
    synced_at = Column(DateTime(timezone=True), nullable=True)
    source_removed_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="products")
    category = relationship("ProductCategory", back_populates="products")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Product {self.name}>"


class ProductVariant(Base):
    """Product variant model - for different SKUs, sizes, colors, etc."""
    
    __tablename__ = "product_variants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    
    sku = Column(String(255), nullable=True, index=True)
    price = Column(String(50), nullable=True)  # Store as string to handle different currencies
    stock = Column(String(50), nullable=True)  # Can be "10", "In Stock", "Out of Stock", etc.
    
    # Variant attributes (e.g., {"size": "L", "color": "Red"})
    attributes = Column(JSON, default={})
    
    # Vector embedding for variant-level RAG search
    embedding = Column(Vector(), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    product = relationship("Product", back_populates="variants")
    
    def __repr__(self):
        return f"<ProductVariant {self.sku}>"
