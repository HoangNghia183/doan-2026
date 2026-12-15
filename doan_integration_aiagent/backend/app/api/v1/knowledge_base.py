"""Knowledge Base API Endpoints"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.auth import get_current_user, require_auth
from app.models import User
from app.schemas.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate,
    KnowledgeBaseResponse,
    KnowledgeBaseDetailResponse,
    KBDocumentResponse,
    WebsiteScrapeRequest,
    FAQCreateRequest,
    DocumentUploadResponse,
    SyncEmbeddingsResponse,
)
from app.services.knowledge_base_service import knowledge_base_service


router = APIRouter(prefix="/knowledge-base", tags=["Knowledge Base"])


@router.post("", response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    data: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Create a new knowledge base"""
    org_id = current_user.organization_id
    kb = await knowledge_base_service.create_knowledge_base(
        db=db,
        organization_id=org_id,
        name=data.name,
        kb_type=data.type,
    )
    
    return KnowledgeBaseResponse(
        id=kb.id,
        organization_id=kb.organization_id,
        name=kb.name,
        type=kb.type,
        is_active=kb.is_active,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
        document_count=0,
    )


@router.get("", response_model=List[KnowledgeBaseResponse])
async def list_knowledge_bases(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """List all knowledge bases"""
    org_id = current_user.organization_id
    kbs = await knowledge_base_service.get_knowledge_bases(
        db=db,
        organization_id=org_id,
    )
    
    return [
        KnowledgeBaseResponse(
            id=kb.id,
            organization_id=kb.organization_id,
            name=kb.name,
            type=kb.type,
            is_active=kb.is_active,
            created_at=kb.created_at,
            updated_at=kb.updated_at,
            document_count=len(kb.documents) if kb.documents else 0,
        )
        for kb in kbs
    ]


@router.get("/{kb_id}", response_model=KnowledgeBaseDetailResponse)
async def get_knowledge_base(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Get a single knowledge base with documents"""
    org_id = current_user.organization_id
    kb = await knowledge_base_service.get_knowledge_base(
        db=db,
        kb_id=kb_id,
        organization_id=org_id,
    )
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )
    
    return KnowledgeBaseDetailResponse(
        id=kb.id,
        organization_id=kb.organization_id,
        name=kb.name,
        type=kb.type,
        is_active=kb.is_active,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
        document_count=len(kb.documents) if kb.documents else 0,
        documents=[
            KBDocumentResponse(
                id=doc.id,
                knowledge_base_id=doc.knowledge_base_id,
                title=doc.title,
                content=doc.content,
                source_url=doc.source_url,
                file_path=doc.file_path,
                metadata=doc.extra_data or {},
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
            for doc in kb.documents
        ],
    )


@router.put("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: str,
    data: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Update a knowledge base"""
    org_id = current_user.organization_id
    kb = await knowledge_base_service.update_knowledge_base(
        db=db,
        kb_id=kb_id,
        organization_id=org_id,
        name=data.name,
        is_active=data.is_active,
    )
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )
    
    return KnowledgeBaseResponse(
        id=kb.id,
        organization_id=kb.organization_id,
        name=kb.name,
        type=kb.type,
        is_active=kb.is_active,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
    )


@router.delete("/{kb_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge_base(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete a knowledge base"""
    org_id = current_user.organization_id
    success = await knowledge_base_service.delete_knowledge_base(
        db=db,
        kb_id=kb_id,
        organization_id=org_id,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )


# Document Operations

@router.post("/{kb_id}/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
    chunk_size: int = 1000,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Upload a document to knowledge base"""
    org_id = current_user.organization_id
    # Validate file type
    allowed_extensions = {'.pdf', '.docx', '.doc', '.txt', '.md'}
    file_ext = '.' + file.filename.rsplit('.', 1)[-1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not supported. Allowed: {', '.join(allowed_extensions)}",
        )
    
    # Read file content
    file_content = await file.read()
    
    try:
        documents = await knowledge_base_service.upload_document(
            db=db,
            kb_id=kb_id,
            organization_id=org_id,
            file_content=file_content,
            filename=file.filename,
            chunk_size=chunk_size,
        )
        
        return DocumentUploadResponse(
            success=True,
            message=f"Document uploaded and processed into {len(documents)} chunks",
            documents=[
                KBDocumentResponse(
                    id=doc.id,
                    knowledge_base_id=doc.knowledge_base_id,
                    title=doc.title,
                    content=doc.content,
                    source_url=doc.source_url,
                    file_path=doc.file_path,
                    metadata=doc.extra_data or {},
                    created_at=doc.created_at,
                    updated_at=doc.updated_at,
                )
                for doc in documents
            ],
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/{kb_id}/documents/scrape", response_model=DocumentUploadResponse)
async def scrape_website(
    kb_id: str,
    data: WebsiteScrapeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Scrape a website URL and add to knowledge base"""
    org_id = current_user.organization_id
    try:
        documents = await knowledge_base_service.scrape_website(
            db=db,
            kb_id=kb_id,
            organization_id=org_id,
            url=data.url,
            chunk_size=data.chunk_size,
        )
        
        return DocumentUploadResponse(
            success=True,
            message=f"Website scraped and processed into {len(documents)} chunks",
            documents=[
                KBDocumentResponse(
                    id=doc.id,
                    knowledge_base_id=doc.knowledge_base_id,
                    title=doc.title,
                    content=doc.content,
                    source_url=doc.source_url,
                    file_path=doc.file_path,
                    metadata=doc.extra_data or {},
                    created_at=doc.created_at,
                    updated_at=doc.updated_at,
                )
                for doc in documents
            ],
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/{kb_id}/documents/faq", response_model=KBDocumentResponse, status_code=status.HTTP_201_CREATED)
async def add_faq(
    kb_id: str,
    data: FAQCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Add a FAQ entry to knowledge base"""
    org_id = current_user.organization_id
    try:
        document = await knowledge_base_service.add_faq(
            db=db,
            kb_id=kb_id,
            organization_id=org_id,
            question=data.question,
            answer=data.answer,
        )
        
        return KBDocumentResponse(
            id=document.id,
            knowledge_base_id=document.knowledge_base_id,
            title=document.title,
            content=document.content,
            source_url=document.source_url,
            file_path=document.file_path,
            metadata=document.extra_data or {},
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/{kb_id}/documents", response_model=List[KBDocumentResponse])
async def list_documents(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """List all documents in a knowledge base"""
    org_id = current_user.organization_id
    documents = await knowledge_base_service.get_documents(
        db=db,
        kb_id=kb_id,
        organization_id=org_id,
    )
    
    return [
        KBDocumentResponse(
            id=doc.id,
            knowledge_base_id=doc.knowledge_base_id,
            title=doc.title,
            content=doc.content,
            source_url=doc.source_url,
            file_path=doc.file_path,
            metadata=doc.extra_data or {},
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        )
        for doc in documents
    ]


@router.delete("/{kb_id}/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    kb_id: str,
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete a document from knowledge base"""
    org_id = current_user.organization_id
    success = await knowledge_base_service.delete_document(
        db=db,
        doc_id=doc_id,
        kb_id=kb_id,
        organization_id=org_id,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài liệu",
        )


@router.post("/{kb_id}/sync", response_model=SyncEmbeddingsResponse)
async def sync_embeddings(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Regenerate embeddings for all documents in knowledge base"""
    org_id = current_user.organization_id
    try:
        count = await knowledge_base_service.regenerate_embeddings(
            db=db,
            kb_id=kb_id,
            organization_id=org_id,
        )
        
        return SyncEmbeddingsResponse(
            success=True,
            documents_updated=count,
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

