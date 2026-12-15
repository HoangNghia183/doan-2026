from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID

from app.db.database import Base


class CatalogVector(Base):
    __tablename__ = "catalog_vectors"

    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True)
    version = Column(String(64), primary_key=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    input_hash = Column(String(64), nullable=False)
    dimensions = Column(Integer, nullable=False)
    embedding = Column(Vector(), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
