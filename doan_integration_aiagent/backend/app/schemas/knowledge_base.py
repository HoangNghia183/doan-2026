from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


# Document Schemas
class DocumentCreate(BaseModel):
    """Create a new document"""
    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)
    source_url: Optional[str] = None


class DocumentUpdate(BaseModel):
    """Update an existing document"""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    content: Optional[str] = None
    tags: Optional[List[str]] = None
    is_active: Optional[bool] = None


class DocumentResponse(BaseModel):
    """Document response"""
    id: UUID
    organization_id: UUID
    title: str
    content: str
    tags: List[str]
    source_url: Optional[str] = None
    file_path: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """List of documents with pagination"""
    items: List[DocumentResponse]
    total: int
    tags: List[str] = []  # Available tags for filtering


# FAQ Schema
class FAQCreate(BaseModel):
    """Create a FAQ entry"""
    question: str = Field(..., min_length=1, max_length=500)
    answer: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)


# Web Crawl Schemas
class WebCrawlRequest(BaseModel):
    """Request to crawl a website"""
    url: str = Field(..., description="URL to scrape")
    tags: List[str] = Field(default_factory=list)


class WebCrawlResponse(BaseModel):
    """Response from web crawl"""
    success: bool
    title: str
    content: str
    url: str


# Upload Schema
class UploadResponse(BaseModel):
    """Response from file upload"""
    success: bool
    message: str
    document: Optional[DocumentResponse] = None


# Tags Schema
class TagsResponse(BaseModel):
    """List of available tags"""
    tags: List[str]
    recent: List[str] = []  # 5 most recently used tags


# Sync Schema
class SyncEmbeddingsResponse(BaseModel):
    """Response from sync embeddings"""
    success: bool
    documents_updated: int


class EmbedMissingEmbeddingsResponse(BaseModel):
    """Response from embedding only missing documents"""
    success: bool
    documents_updated: int
    documents_missing_before: int


# ---------------------------------------------------------------------------
# Backward-compatible schemas for /api/v1/knowledge-base router
# ---------------------------------------------------------------------------

class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: str = Field(default="general", min_length=1, max_length=50)


class KnowledgeBaseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None


class KBDocumentResponse(BaseModel):
    id: UUID
    knowledge_base_id: UUID
    title: str
    content: str
    source_url: Optional[str] = None
    file_path: Optional[str] = None
    metadata: Dict = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class KnowledgeBaseResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    type: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    document_count: int = 0

    class Config:
        from_attributes = True


class KnowledgeBaseDetailResponse(KnowledgeBaseResponse):
    documents: List[KBDocumentResponse] = Field(default_factory=list)


class WebsiteScrapeRequest(BaseModel):
    url: str = Field(..., min_length=1)
    chunk_size: int = Field(default=1000, ge=200, le=4000)


class FAQCreateRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    answer: str = Field(..., min_length=1)


class DocumentUploadResponse(BaseModel):
    success: bool
    message: str
    documents: List[KBDocumentResponse] = Field(default_factory=list)
