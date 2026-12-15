"""Website Scraper Service - Scrape and extract content from websites"""
from typing import Optional, List
import asyncio
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from app.services.document_parser import DocumentParser, DocumentParseResult


class WebsiteScraper:
    """Scrape content from websites"""
    
    @staticmethod
    async def scrape_url(
        url: str,
        timeout: int = 30,
        user_agent: str = "Mozilla/5.0 (compatible; ChatbotKnowledgeBase/1.0)",
    ) -> DocumentParseResult:
        """
        Scrape a single URL and extract text content
        
        Args:
            url: URL to scrape
            timeout: Request timeout in seconds
            user_agent: User agent string
            
        Returns:
            DocumentParseResult with extracted content
        """
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                headers = {"User-Agent": user_agent}
                response = await client.get(url, headers=headers, follow_redirects=True)
                response.raise_for_status()
                
                content = response.text
                
                # Parse HTML content
                result = await DocumentParser.parse_html(content, url=url)
                
                return result
        
        except httpx.HTTPStatusError as e:
            raise ValueError(f"HTTP error {e.response.status_code} for URL: {url}")
        except httpx.TimeoutException:
            raise ValueError(f"Timeout while scraping URL: {url}")
        except Exception as e:
            raise ValueError(f"Failed to scrape URL {url}: {str(e)}")
    
    @staticmethod
    async def scrape_multiple_urls(
        urls: List[str],
        max_concurrent: int = 5,
        timeout: int = 30,
    ) -> List[DocumentParseResult]:
        """
        Scrape multiple URLs concurrently
        
        Args:
            urls: List of URLs to scrape
            max_concurrent: Maximum concurrent requests
            timeout: Request timeout per URL
            
        Returns:
            List of DocumentParseResult objects
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_with_semaphore(url: str) -> Optional[DocumentParseResult]:
            async with semaphore:
                try:
                    return await WebsiteScraper.scrape_url(url, timeout=timeout)
                except Exception as e:
                    print(f"Error scraping {url}: {str(e)}")
                    return None
        
        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        
        # Filter out None results
        return [r for r in results if r is not None]
    
    @staticmethod
    def extract_links(html_content: str, base_url: str) -> List[str]:
        """
        Extract all links from HTML content
        
        Args:
            html_content: HTML content as string
            base_url: Base URL for resolving relative links
            
        Returns:
            List of absolute URLs
        """
        soup = BeautifulSoup(html_content, 'lxml')
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            absolute_url = urljoin(base_url, href)
            links.append(absolute_url)
        
        return links
    
    @staticmethod
    def is_same_domain(url1: str, url2: str) -> bool:
        """Check if two URLs belong to the same domain"""
        domain1 = urlparse(url1).netloc
        domain2 = urlparse(url2).netloc
        return domain1 == domain2


# Create singleton instance
website_scraper = WebsiteScraper()
