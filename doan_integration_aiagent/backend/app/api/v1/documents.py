"""Documents API Endpoints"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.db.database import get_db
from app.models.knowledge_base import KBDocument
from app.core.org_context import get_current_org_id
from app.schemas.knowledge_base import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentListResponse,
    FAQCreate,
    WebCrawlRequest,
    WebCrawlResponse,
    UploadResponse,
    TagsResponse,
    SyncEmbeddingsResponse,
    EmbedMissingEmbeddingsResponse,
)
from app.services.knowledge_base_service import knowledge_base_service


router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    tags: Optional[List[str]] = Query(None, description="Filter by tags"),
    search: Optional[str] = Query(None, description="Search in title/content"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """List all documents with optional tag filter"""
    
    query = select(KBDocument).where(KBDocument.organization_id == org_id)
    
    # Filter by tags
    if tags:
        query = query.where(KBDocument.tags.overlap(tags))
    
    # Search
    if search:
        search_filter = f"%{search}%"
        query = query.where(
            (KBDocument.title.ilike(search_filter)) | 
            (KBDocument.content.ilike(search_filter))
        )
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get documents
    query = query.order_by(desc(KBDocument.updated_at)).offset(offset).limit(limit)
    result = await db.execute(query)
    docs = result.scalars().all()
    
    # Get all unique tags
    tags_query = select(func.unnest(KBDocument.tags)).where(
        KBDocument.organization_id == org_id
    ).distinct()
    tags_result = await db.execute(tags_query)
    all_tags = [row[0] for row in tags_result.fetchall()]
    
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(doc) for doc in docs],
        total=total,
        tags=all_tags,
    )


@router.get("/tags", response_model=TagsResponse)
async def get_tags(
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Get all available tags and 5 most recently used"""
    
    # Get all unique tags
    tags_query = select(func.unnest(KBDocument.tags)).where(
        KBDocument.organization_id == org_id
    ).distinct()
    tags_result = await db.execute(tags_query)
    all_tags = sorted([row[0] for row in tags_result.fetchall()])
    
    # Get 5 most recent documents and their tags
    recent_query = (
        select(KBDocument.tags)
        .where(KBDocument.organization_id == org_id)
        .order_by(desc(KBDocument.updated_at))
        .limit(5)
    )
    recent_result = await db.execute(recent_query)
    recent_tags_lists = [row[0] for row in recent_result.fetchall() if row[0]]
    
    # Flatten and get unique recent tags (preserve order)
    recent_tags = []
    seen = set()
    for tags_list in recent_tags_lists:
        for tag in tags_list:
            if tag not in seen:
                seen.add(tag)
                recent_tags.append(tag)
                if len(recent_tags) >= 5:
                    break
        if len(recent_tags) >= 5:
            break
    
    return TagsResponse(tags=all_tags, recent=recent_tags)


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_document(
    data: DocumentCreate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Create a new document"""
    
    doc = KBDocument(
        organization_id=org_id,
        title=data.title,
        content=data.content,
        tags=data.tags or [],
        source_url=data.source_url,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    return DocumentResponse.model_validate(doc)


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Get a single document"""
    
    result = await db.execute(
        select(KBDocument).where(
            KBDocument.id == doc_id,
            KBDocument.organization_id == org_id,
        )
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
    
    return DocumentResponse.model_validate(doc)


@router.put("/{doc_id}", response_model=DocumentResponse)
async def update_document(
    doc_id: str,
    data: DocumentUpdate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Update a document"""
    
    result = await db.execute(
        select(KBDocument).where(
            KBDocument.id == doc_id,
            KBDocument.organization_id == org_id,
        )
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
    
    # Update fields
    if data.title is not None:
        doc.title = data.title
    if data.content is not None:
        doc.content = data.content
    if data.tags is not None:
        doc.tags = data.tags
    if data.is_active is not None:
        doc.is_active = data.is_active
    
    await db.commit()
    await db.refresh(doc)
    
    return DocumentResponse.model_validate(doc)


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Delete a document"""
    
    result = await db.execute(
        select(KBDocument).where(
            KBDocument.id == doc_id,
            KBDocument.organization_id == org_id,
        )
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
    
    await db.delete(doc)
    await db.commit()


@router.post("/faq", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_faq(
    data: FAQCreate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Create a FAQ entry"""
    
    # Ensure 'faq' tag is included
    tags = list(set(data.tags + ["faq"]))
    
    doc = KBDocument(
        organization_id=org_id,
        title=data.question,
        content=data.answer,
        tags=tags,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    return DocumentResponse.model_validate(doc)


@router.post("/crawl", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def crawl_website(
    data: WebCrawlRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Crawl a website and create document from content"""
    
    try:
        document = await knowledge_base_service.crawl_and_create_document(
            db=db,
            organization_id=org_id,
            url=data.url,
            tags=data.tags,
        )
        return DocumentResponse.model_validate(document)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Upload a file and extract content"""
    
    # Parse tags
    tag_list = [t.strip() for t in tags.split(",")] if tags else []
    tag_list.append("document")  # Always include document tag
    tag_list = list(set(tag_list))
    
    try:
        document = await knowledge_base_service.upload_and_create_document(
            db=db,
            organization_id=org_id,
            file=file,
            tags=tag_list,
        )
        return UploadResponse(
            success=True,
            message=f"Document '{document.title}' created successfully",
            document=DocumentResponse.model_validate(document),
        )
    except ValueError as e:
        return UploadResponse(success=False, message=str(e))


@router.post("/sync-embeddings", response_model=SyncEmbeddingsResponse)
async def sync_embeddings(
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Regenerate embeddings for all documents"""
    
    count = await knowledge_base_service.sync_all_embeddings(
        db=db,
        organization_id=org_id,
    )
    
    return SyncEmbeddingsResponse(success=True, documents_updated=count)


@router.post("/embed-missing", response_model=EmbedMissingEmbeddingsResponse)
async def embed_missing_embeddings(
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
):
    """Generate embeddings only for active documents without embeddings"""

    updated, missing_before = await knowledge_base_service.embed_missing_embeddings(
        db=db,
        organization_id=org_id,
    )

    return EmbedMissingEmbeddingsResponse(
        success=True,
        documents_updated=updated,
        documents_missing_before=missing_before,
    )
