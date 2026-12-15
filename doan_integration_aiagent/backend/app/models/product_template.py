"""Tenant-owned product forms and values that survive source synchronization."""

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.database import Base


class CatalogProductTemplate(Base):
    __tablename__ = "catalog_product_templates"

    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True)
    id = Column(UUID(as_uuid=True), primary_key=True)
    definition = Column(JSONB, nullable=False)
    revision = Column(Integer, nullable=False)


class CatalogProductAttributes(Base):
    __tablename__ = "catalog_product_attributes"

    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True)
    external_id = Column(String(255), primary_key=True)
    data = Column(JSONB, nullable=False)
    revision = Column(Integer, nullable=False)
