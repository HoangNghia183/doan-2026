"""Knowledge Base Service - Manage documents with tags"""
from typing import List, Optional
import uuid
from pathlib import Path
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.knowledge_base import KBDocument
from app.services.document_parser import document_parser
from app.services.website_scraper import website_scraper
from app.services.embedding import get_embedding_service

# Single embedding per document: cap text length to match model limits (pgvector stores one vector per row).
KB_EMBED_TEXT_MAX = 8000


def kb_text_for_embedding(title: str, content: str) -> str:
    """Prefer title + body; trim to KB_EMBED_TEXT_MAX chars for embedding."""
    title = (title or "").strip()
    body = (content or "").strip()
    if title and body:
        combined = f"{title}\n\n{body}"
    else:
        combined = body or title
    return combined[:KB_EMBED_TEXT_MAX] if combined else " "


class KnowledgeBaseService:
    """Service for managing knowledge base documents"""
    
    UPLOAD_DIR = Path("uploads/knowledge_base")
    
    def __init__(self):
        # Ensure upload directory exists
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    async def crawl_and_create_document(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        url: str,
        tags: List[str],
    ) -> KBDocument:
        """
        Crawl a website URL and create a document from the content
        
        Args:
            db: Database session
            organization_id: Organization ID
            url: URL to crawl
            tags: List of tags to apply
            
        Returns:
            Created KBDocument
        """
        # Crawl the website
        result = await website_scraper.scrape_url(url)
        
        if not result:
            raise ValueError(f"Failed to scrape URL: {url}")
        
        title = result.get("title", url)
        content = result.get("content", "")
        
        if not content:
            raise ValueError("No content found at URL")
        
        # Ensure 'website' tag is included
        all_tags = list(set(tags + ["website"]))
        
        # Create document
        doc = KBDocument(
            organization_id=organization_id,
            title=title,
            content=content,
            tags=all_tags,
            source_url=url,
        )
        
        # Generate embedding using API key from database
        embedding_service = await get_embedding_service(db, organization_id)
        embedding = await embedding_service.generate_embedding(kb_text_for_embedding(title, content))
        doc.embedding = embedding
        
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        
        return doc
    
    async def upload_and_create_document(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        file: UploadFile,
        tags: List[str],
    ) -> KBDocument:
        """
        Upload a file, extract content, and create a document
        
        Args:
            db: Database session
            organization_id: Organization ID
            file: Uploaded file
            tags: List of tags to apply
            
        Returns:
            Created KBDocument
        """
        # Read file content
        content_bytes = await file.read()
        filename = file.filename or "document"
        
        # Parse document content
        parse_result = await document_parser.parse(content_bytes, filename)
        
        if not parse_result.get("content"):
            raise ValueError(f"Failed to extract content from {filename}")
        
        title = parse_result.get("title", filename)
        content = parse_result.get("content", "")
        
        # Save file
        file_ext = Path(filename).suffix
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = self.UPLOAD_DIR / str(organization_id) / unique_filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, "wb") as f:
            f.write(content_bytes)
        
        # Create document
        doc = KBDocument(
            organization_id=organization_id,
            title=title,
            content=content,
            tags=tags,
            file_path=str(file_path),
        )
        
        # Generate embedding using API key from database
        embedding_service = await get_embedding_service(db, organization_id)
        embedding = await embedding_service.generate_embedding(kb_text_for_embedding(title, content))
        doc.embedding = embedding
        
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        
        return doc
    
    async def sync_all_embeddings(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> int:
        """
        Regenerate embeddings for all documents in the organization
        
        Returns:
            Number of documents updated
        """
        # Get embedding service once
        embedding_service = await get_embedding_service(db, organization_id)
        
        result = await db.execute(
            select(KBDocument).where(
                KBDocument.organization_id == organization_id,
                KBDocument.is_active == True,
            )
        )
        docs = result.scalars().all()
        
        count = 0
        for doc in docs:
            embedding = await embedding_service.generate_embedding(
                kb_text_for_embedding(doc.title or "", doc.content or "")
            )
            doc.embedding = embedding
            count += 1
        
        await db.commit()
        return count

    async def embed_missing_embeddings(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> tuple[int, int]:
        """
        Generate embeddings only for active documents that do not have embeddings yet.

        Returns:
            tuple[int, int]: (documents_updated, documents_missing_before)
        """
        result = await db.execute(
            select(KBDocument).where(
                KBDocument.organization_id == organization_id,
                KBDocument.is_active == True,
                KBDocument.embedding.is_(None),
            )
        )
        docs = result.scalars().all()
        missing_before = len(docs)
        if missing_before == 0:
            return 0, 0

        embedding_service = await get_embedding_service(db, organization_id)
        updated = 0
        for doc in docs:
            embedding = await embedding_service.generate_embedding(
                kb_text_for_embedding(doc.title or "", doc.content or "")
            )
            doc.embedding = embedding
            updated += 1

        await db.commit()
        return updated, missing_before


# Create singleton instance
knowledge_base_service = KnowledgeBaseService()
