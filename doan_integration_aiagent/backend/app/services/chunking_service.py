"""Chunking Service - Split documents into manageable chunks for embedding"""
from typing import List, Dict, Optional
import re


class TextChunk:
    """Represents a chunk of text with metadata"""
    
    def __init__(
        self,
        content: str,
        metadata: Optional[Dict] = None,
        chunk_index: int = 0,
    ):
        self.content = content
        self.metadata = metadata or {}
        self.chunk_index = chunk_index
    
    def __repr__(self):
        return f"<TextChunk #{self.chunk_index}: {len(self.content)} chars>"


class ChunkingService:
    """Service for splitting text into chunks"""
    
    @staticmethod
    def chunk_by_fixed_size(
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200,
        metadata: Optional[Dict] = None,
    ) -> List[TextChunk]:
        """
        Split text into fixed-size chunks with overlap
        
        Args:
            text: Text to chunk
            chunk_size: Maximum characters per chunk
            overlap: Number of overlapping characters between chunks
            metadata: Metadata to attach to each chunk
            
        Returns:
            List of TextChunk objects
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            # Calculate end position
            end = start + chunk_size
            
            # If this isn't the last chunk, try to break at a sentence or word
            if end < len(text):
                # Look for sentence end within the last 20% of the chunk
                search_start = end - int(chunk_size * 0.2)
                sentence_end = max(
                    text.rfind('. ', search_start, end),
                    text.rfind('! ', search_start, end),
                    text.rfind('? ', search_start, end),
                )
                
                if sentence_end != -1:
                    end = sentence_end + 1
                else:
                    # Fall back to word boundary
                    word_end = text.rfind(' ', search_start, end)
                    if word_end != -1:
                        end = word_end
            
            # Extract chunk
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunk_metadata = metadata.copy() if metadata else {}
                chunk_metadata.update({
                    "chunk_index": chunk_index,
                    "start_char": start,
                    "end_char": end,
                })
                
                chunks.append(TextChunk(
                    content=chunk_text,
                    metadata=chunk_metadata,
                    chunk_index=chunk_index,
                ))
                chunk_index += 1
            
            # Move to next chunk with overlap
            start = end - overlap if end - overlap > start else end
        
        return chunks
    
    @staticmethod
    def chunk_by_sentences(
        text: str,
        sentences_per_chunk: int = 5,
        metadata: Optional[Dict] = None,
    ) -> List[TextChunk]:
        """
        Split text into chunks by sentences
        
        Args:
            text: Text to chunk
            sentences_per_chunk: Number of sentences per chunk
            metadata: Metadata to attach to each chunk
            
        Returns:
            List of TextChunk objects
        """
        if not text:
            return []
        
        # Simple sentence splitting (can be improved with NLTK)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        chunk_index = 0
        
        for i in range(0, len(sentences), sentences_per_chunk):
            chunk_sentences = sentences[i:i + sentences_per_chunk]
            chunk_text = ' '.join(chunk_sentences).strip()
            
            if chunk_text:
                chunk_metadata = metadata.copy() if metadata else {}
                chunk_metadata.update({
                    "chunk_index": chunk_index,
                    "sentence_start": i,
                    "sentence_end": i + len(chunk_sentences),
                })
                
                chunks.append(TextChunk(
                    content=chunk_text,
                    metadata=chunk_metadata,
                    chunk_index=chunk_index,
                ))
                chunk_index += 1
        
        return chunks
    
    @staticmethod
    def chunk_by_paragraphs(
        text: str,
        paragraphs_per_chunk: int = 3,
        metadata: Optional[Dict] = None,
    ) -> List[TextChunk]:
        """
        Split text into chunks by paragraphs
        
        Args:
            text: Text to chunk
            paragraphs_per_chunk: Number of paragraphs per chunk
            metadata: Metadata to attach to each chunk
            
        Returns:
            List of TextChunk objects
        """
        if not text:
            return []
        
        # Split by double newlines
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        chunk_index = 0
        
        for i in range(0, len(paragraphs), paragraphs_per_chunk):
            chunk_paragraphs = paragraphs[i:i + paragraphs_per_chunk]
            chunk_text = '\n\n'.join(chunk_paragraphs).strip()
            
            if chunk_text:
                chunk_metadata = metadata.copy() if metadata else {}
                chunk_metadata.update({
                    "chunk_index": chunk_index,
                    "paragraph_start": i,
                    "paragraph_end": i + len(chunk_paragraphs),
                })
                
                chunks.append(TextChunk(
                    content=chunk_text,
                    metadata=chunk_metadata,
                    chunk_index=chunk_index,
                ))
                chunk_index += 1
        
        return chunks
    
    @staticmethod
    def chunk_by_pages(
        pages: List[str],
        metadata: Optional[Dict] = None,
    ) -> List[TextChunk]:
        """
        Create chunks from page-based content (e.g., from PDF)
        
        Args:
            pages: List of page texts
            metadata: Metadata to attach to each chunk
            
        Returns:
            List of TextChunk objects
        """
        chunks = []
        
        for i, page_text in enumerate(pages):
            if page_text.strip():
                chunk_metadata = metadata.copy() if metadata else {}
                chunk_metadata.update({
                    "chunk_index": i,
                    "page_number": i + 1,
                })
                
                chunks.append(TextChunk(
                    content=page_text.strip(),
                    metadata=chunk_metadata,
                    chunk_index=i,
                ))
        
        return chunks
    
    @staticmethod
    def smart_chunk(
        text: str,
        pages: Optional[List[str]] = None,
        max_chunk_size: int = 1000,
        metadata: Optional[Dict] = None,
    ) -> List[TextChunk]:
        """
        Smart chunking that chooses the best strategy
        
        Args:
            text: Full text content
            pages: Optional page-based content
            max_chunk_size: Maximum chunk size in characters
            metadata: Metadata to attach to chunks
            
        Returns:
            List of TextChunk objects
        """
        # If we have pages and they're reasonable size, use page-based chunking
        if pages:
            avg_page_size = sum(len(p) for p in pages) / len(pages)
            if avg_page_size <= max_chunk_size * 1.5:
                return ChunkingService.chunk_by_pages(pages, metadata)
        
        # Check if text has clear paragraph structure
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if len(paragraphs) > 3:
            avg_para_size = sum(len(p) for p in paragraphs) / len(paragraphs)
            if avg_para_size <= max_chunk_size:
                # Calculate paragraphs per chunk
                paragraphs_per_chunk = max(1, int(max_chunk_size / avg_para_size))
                return ChunkingService.chunk_by_paragraphs(
                    text,
                    paragraphs_per_chunk,
                    metadata,
                )
        
        # Fall back to fixed-size chunking
        return ChunkingService.chunk_by_fixed_size(
            text,
            chunk_size=max_chunk_size,
            overlap=200,
            metadata=metadata,
        )


# Create singleton instance
chunking_service = ChunkingService()
