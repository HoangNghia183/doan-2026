"""Document Parser Service - Extract text from various file formats"""
from typing import Dict, Optional, List
import io
import re
from pathlib import Path
import mimetypes

import pdfplumber
from docx import Document
from bs4 import BeautifulSoup
import aiofiles
try:
    import magic  # type: ignore
except Exception:  # pragma: no cover - depends on OS/system packages
    magic = None


class DocumentParseResult:
    """Result of document parsing"""
    
    def __init__(
        self,
        text: str,
        metadata: Optional[Dict] = None,
        pages: Optional[List[str]] = None,
    ):
        self.text = text
        self.metadata = metadata or {}
        self.pages = pages or []
    
    def __repr__(self):
        return f"<DocumentParseResult {len(self.text)} chars, {len(self.pages)} pages>"


class DocumentParser:
    """Parse documents from various formats"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove excessive newlines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text
    
    @staticmethod
    async def parse_pdf(file_path: str) -> DocumentParseResult:
        """
        Parse PDF file and extract text
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            DocumentParseResult with extracted text and metadata
        """
        try:
            pages_text = []
            metadata = {}
            
            with pdfplumber.open(file_path) as pdf:
                # Extract metadata
                if pdf.metadata:
                    metadata = {
                        "title": pdf.metadata.get("Title", ""),
                        "author": pdf.metadata.get("Author", ""),
                        "pages": len(pdf.pages),
                    }
                
                # Extract text from each page
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        pages_text.append(page_text)
            
            # Combine all pages
            full_text = "\n\n".join(pages_text)
            full_text = DocumentParser.clean_text(full_text)
            
            return DocumentParseResult(
                text=full_text,
                metadata=metadata,
                pages=pages_text,
            )
        
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
    
    @staticmethod
    async def parse_docx(file_path: str) -> DocumentParseResult:
        """
        Parse DOCX file and extract text
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            DocumentParseResult with extracted text and metadata
        """
        try:
            doc = Document(file_path)
            
            # Extract metadata
            metadata = {
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "paragraphs": len(doc.paragraphs),
            }
            
            # Extract text from paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        paragraphs.append(row_text)
            
            full_text = "\n\n".join(paragraphs)
            full_text = DocumentParser.clean_text(full_text)
            
            return DocumentParseResult(
                text=full_text,
                metadata=metadata,
                pages=paragraphs,
            )
        
        except Exception as e:
            raise ValueError(f"Failed to parse DOCX: {str(e)}")
    
    @staticmethod
    async def parse_txt(file_path: str) -> DocumentParseResult:
        """
        Parse TXT file
        
        Args:
            file_path: Path to TXT file
            
        Returns:
            DocumentParseResult with extracted text
        """
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = await f.read()
            
            text = DocumentParser.clean_text(text)
            
            # Split by double newlines for "pages"
            pages = [p.strip() for p in text.split('\n\n') if p.strip()]
            
            return DocumentParseResult(
                text=text,
                metadata={"format": "txt"},
                pages=pages,
            )
        
        except Exception as e:
            raise ValueError(f"Failed to parse TXT: {str(e)}")
    
    @staticmethod
    async def parse_html(content: str, url: Optional[str] = None) -> DocumentParseResult:
        """
        Parse HTML content and extract text
        
        Args:
            content: HTML content as string
            url: Optional source URL for metadata
            
        Returns:
            DocumentParseResult with extracted text and metadata
        """
        try:
            soup = BeautifulSoup(content, 'lxml')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "aside"]):
                script.decompose()
            
            # Extract metadata
            metadata = {"source_url": url or ""}
            
            title = soup.find('title')
            if title:
                metadata["title"] = title.get_text().strip()
            
            # Extract text from main content areas
            # Try to find main content first
            main_content = soup.find('main') or soup.find('article') or soup.find('body')
            
            if main_content:
                # Extract paragraphs and headings
                paragraphs = []
                for elem in main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li']):
                    text = elem.get_text().strip()
                    if text:
                        paragraphs.append(text)
                
                full_text = "\n\n".join(paragraphs)
            else:
                full_text = soup.get_text()
            
            full_text = DocumentParser.clean_text(full_text)
            
            return DocumentParseResult(
                text=full_text,
                metadata=metadata,
                pages=[full_text],
            )
        
        except Exception as e:
            raise ValueError(f"Failed to parse HTML: {str(e)}")
    
    @staticmethod
    async def parse_file(file_path: str) -> DocumentParseResult:
        """
        Auto-detect file type and parse accordingly
        
        Args:
            file_path: Path to file
            
        Returns:
            DocumentParseResult with extracted text
        """
        path = Path(file_path)
        
        # Try to detect file type by extension first
        ext = path.suffix.lower()
        
        if ext == '.pdf':
            return await DocumentParser.parse_pdf(file_path)
        elif ext in ['.docx', '.doc']:
            return await DocumentParser.parse_docx(file_path)
        elif ext in ['.txt', '.md']:
            return await DocumentParser.parse_txt(file_path)
        elif ext in ['.html', '.htm']:
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = await f.read()
            return await DocumentParser.parse_html(content)
        else:
            # Try libmagic detection first (if available), then fallback to mimetypes.
            file_type = None
            if magic is not None:
                try:
                    mime = magic.Magic(mime=True)
                    file_type = mime.from_file(file_path)
                except Exception:
                    file_type = None

            if not file_type:
                guessed, _ = mimetypes.guess_type(str(path))
                file_type = guessed or ""

            if 'pdf' in file_type:
                return await DocumentParser.parse_pdf(file_path)
            if 'word' in file_type or 'officedocument' in file_type:
                return await DocumentParser.parse_docx(file_path)
            if 'text' in file_type:
                return await DocumentParser.parse_txt(file_path)
            if 'html' in file_type:
                async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = await f.read()
                return await DocumentParser.parse_html(content)
            raise ValueError(f"Unable to detect file type for: {file_path}")
    
    async def parse(self, content_bytes: bytes, filename: str) -> Dict:
        """
        Parse document from bytes content
        
        Args:
            content_bytes: Raw file bytes
            filename: Original filename (used for type detection)
            
        Returns:
            Dict with 'title' and 'content' keys
        """
        import tempfile
        import os
        
        # Get file extension
        ext = Path(filename).suffix.lower()
        
        # Create temp file with proper extension
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(content_bytes)
            tmp_path = tmp.name
        
        try:
            # Use existing parse_file method
            result = await self.parse_file(tmp_path)
            
            # Get title from metadata or use filename
            title = result.metadata.get("title", "")
            if not title:
                title = Path(filename).stem
            
            return {
                "title": title,
                "content": result.text,
                "metadata": result.metadata,
            }
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


# Create singleton instance
document_parser = DocumentParser()
