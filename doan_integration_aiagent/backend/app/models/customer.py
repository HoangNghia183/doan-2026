from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class Customer(Base):
    """Customer model - tracks end customers across conversations"""
    
    __tablename__ = "customers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # External reference from e-commerce system
    external_id = Column(String(255), nullable=True, index=True)
    
    # Customer info
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    
    # Metadata from external system
    extra_data = Column(JSON, default={})
    
    # Timestamps
    first_contact = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_contact = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="customers")
    conversations = relationship("Conversation", back_populates="customer", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="customer", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Customer {self.name or self.email or self.id}>"


class Order(Base):
    """Order model - customer order history synced from external e-commerce system"""
    
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # 1. External reference (unique per organization)
    external_order_id = Column(String(255), nullable=False, index=True)
    
    # 2. Customer info (Stored directly on order for exact lookup)
    customer_phone = Column(String(50), nullable=True, index=True)
    customer_name = Column(String(255), nullable=True)
    customer_email = Column(String(255), nullable=True, index=True)
    
    # 3. Financials
    total_amount = Column(String(50), nullable=True)
    subtotal = Column(String(50), nullable=True)
    discount_amount = Column(String(50), nullable=True)
    shipping_fee = Column(String(50), nullable=True)
    currency = Column(String(10), nullable=True, default="VND")
    payment_status = Column(String(50), nullable=True)
    
    # 4. Status & Shipping
    status = Column(String(100), nullable=True, index=True)
    shipping_address = Column(String(1000), nullable=True)
    tracking_code = Column(String(255), nullable=True)
    tracking_url = Column(String(1000), nullable=True)
    carrier = Column(String(100), nullable=True)
    
    # 5. Order items and extended fields
    items = Column(JSON, default=list)
    extra_data = Column(JSON, default=dict)
    
    # 6. Timestamps
    order_date = Column(DateTime(timezone=True), nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    __table_args__ = (
        UniqueConstraint("organization_id", "external_order_id", name="uix_orders_org_external_id"),
    )
    
    # Relationships
    organization = relationship("Organization", back_populates="orders")
    customer = relationship("Customer", back_populates="orders")
    
    def __repr__(self):
        return f"<Order {self.external_order_id}>"
