"""Fetcher API endpoints for URL preview and data fetching."""

from typing import Any, Dict, Optional, List, Set
import httpx
import time
import asyncio
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, HttpUrl
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from enum import Enum
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from ...core.database import get_db
from ...models.fetcher import (
    FetchType, FetchStatus, FetchURL, FetchHistory, 
    FetchQueue, URLPattern
)
from ...fetcher.url_extractor import URLExtractor

router = APIRouter()
logger = logging.getLogger(__name__)


class FetchMethod(str, Enum):
    """Fetch method to use."""
    SIMPLE = "simple"
    ADVANCED = "advanced"
    AUTO = "auto"


class FetchRequest(BaseModel):
    """Request model for URL fetching."""
    url: str = Field(..., description="URL to fetch")
    headers: Optional[Dict[str, str]] = Field(default=None, description="Optional headers")
    timeout: Optional[int] = Field(default=30, description="Request timeout in seconds")
    force_refresh: Optional[bool] = Field(default=False, description="Force refresh, ignoring cache")
    method: FetchMethod = Field(default=FetchMethod.AUTO, description="Fetch method to use")
    parent_url: Optional[str] = Field(default=None, description="Parent URL if this was extracted")
    depth: Optional[int] = Field(default=0, description="Depth from original URL")


class FetchResult(BaseModel):
    """Response model for URL fetching."""
    url: str
    success: bool
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    content_length: Optional[int] = None
    from_cache: bool = False
    elapsed_ms: Optional[float] = None
    text: Optional[str] = None
    headers: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ExtractedURL(BaseModel):
    """Model for extracted URL with fetch type."""
    url: str
    fetch_type: str
    source: str
    text: Optional[str] = None
    
class FetchWithExtractResponse(BaseModel):
    """Response model for fetch with URL extraction."""
    url: str
    fetch_type: str
    status_code: Optional[int]
    content_type: Optional[str]
    from_cache: bool
    relative_urls: List[ExtractedURL]
    absolute_urls: List[ExtractedURL]
    same_domain_urls: List[ExtractedURL]
    external_urls: List[ExtractedURL]
    total_links: int
    content_preview: Optional[str]


async def _fetch_with_basic_method(url: str, headers: Optional[Dict[str, str]], timeout: int, 
                                   force_refresh: bool = False) -> tuple[str, int, Dict[str, str], bool]:
    """Fetch using basic HTTP client with caching."""
    from nfl_analyzer.utils.advanced_fetch import basic_fetch
    from nfl_analyzer.utils.cache_service import get_cache_service
    
    # Check if content is in cache first
    from_cache = False
    if not force_refresh:
        cache = get_cache_service()
        cached = await cache.get(url, method="basic", headers=headers)
        if cached:
            from_cache = True
    
    try:
        # Use the basic_fetch function which includes caching
        content = await basic_fetch(url, headers=headers, use_cache=True, force_refresh=force_refresh)
        # Since basic_fetch now only returns content, we need to get status/headers differently
        # For now, return default values
        return content, 200, {"content-type": "text/html"}, from_cache
    except Exception as e:
        # If basic fetch fails, try without cache
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=True,
            verify=True
        ) as client:
            # Add default headers
            if not headers:
                headers = {}
            if "User-Agent" not in headers:
                headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text, response.status_code, dict(response.headers), False


async def _fetch_with_advanced_method(url: str, timeout: int, force_refresh: bool = False) -> tuple[str, int, Dict[str, str], bool]:
    """Fetch using advanced Playwright method with caching."""
    try:
        from nfl_analyzer.utils.advanced_fetch import AdvancedFetcher
        from nfl_analyzer.utils.cache_service import get_cache_service
        
        # Check if content is in cache first
        from_cache = False
        if not force_refresh:
            cache = get_cache_service()
            cached = await cache.get(url, method="advanced")
            if cached:
                from_cache = True
        
        # Convert timeout from seconds to milliseconds
        timeout_ms = timeout * 1000
        
        # Determine optimal wait strategy based on the site
        wait_until = 'domcontentloaded'  # Default
        wait_selector = None
        
        # Pro Football Reference has continuous background requests
        if 'pro-football-reference.com' in url.lower():
            wait_until = 'domcontentloaded'
            # Wait for specific table selector on games pages
            if '/games' in url:
                wait_selector = 'table#games'
        # ESPN might benefit from waiting for network idle
        elif 'espn.com' in url.lower():
            wait_until = 'load'  # Use 'load' for ESPN instead of 'networkidle'
            timeout_ms = min(timeout_ms, 15000)  # Cap at 15 seconds for ESPN
        
        # Fetch the content with caching
        async with AdvancedFetcher() as fetcher:
            content, status_code, headers = await fetcher.fetch(
                url, 
                wait_selector=wait_selector,
                wait_timeout=timeout_ms,
                use_cache=True,
                force_refresh=force_refresh,
                wait_until=wait_until
            )
        
        return content, status_code, headers, from_cache
        
    except ImportError as e:
        logger.error(f"Advanced fetch module not available: {e}")
        raise HTTPException(
            status_code=500,
            detail="Advanced fetch method not available. Please ensure playwright is installed: uv pip install playwright fake-useragent playwright-stealth"
        )
    except RuntimeError as e:
        logger.error(f"Runtime error in advanced fetch: {e}")
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.post("/single")
async def fetch_single_url(
    request: Dict[str, str],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Fetch a single URL immediately without adding to queue."""
    
    url = request.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    # Determine fetch type
    patterns_result = await db.execute(
        select(URLPattern).where(URLPattern.is_active == True)
    )
    patterns = patterns_result.scalars().all()
    extractor = URLExtractor(patterns)
    
    fetch_type = extractor.determine_fetch_type(url)
    
    try:
        # Fetch the URL
        if fetch_type == FetchType.ADVANCED:
            text, status_code, response_headers, from_cache = await _fetch_with_advanced_method(
                url, 30, False  # 30 second timeout, no cache
            )
        else:
            text, status_code, response_headers, from_cache = await _fetch_with_basic_method(
                url, None, 30, False
            )
        
        # Update URL status in database if it exists
        url_result = await db.execute(
            select(FetchURL).where(FetchURL.url == url)
        )
        fetch_url = url_result.scalar_one_or_none()
        
        if fetch_url:
            fetch_url.status = FetchStatus.COMPLETED
            fetch_url.last_fetched = datetime.utcnow()
            fetch_url.retry_count = 0
            fetch_url.error_message = None
            await db.commit()
        
        return {
            "success": True,
            "url": url,
            "status_code": status_code,
            "fetch_type": fetch_type.value if hasattr(fetch_type, 'value') else str(fetch_type),
            "content_length": len(text),
            "from_cache": from_cache
        }
        
    except Exception as e:
        # Update URL status to failed if it exists
        if fetch_url:
            fetch_url.status = FetchStatus.FAILED
            fetch_url.error_message = str(e)
            await db.commit()
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch URL: {str(e)}"
        )


@router.post("/fetch-and-extract", response_model=FetchWithExtractResponse)
async def fetch_and_extract_urls(
    request: FetchRequest,
    db: AsyncSession = Depends(get_db)
) -> FetchWithExtractResponse:
    """
    Fetch a URL and extract all links from the page.
    
    Returns the fetched content with extracted URLs categorized with fetch types.
    """
    start_time = time.time()
    
    # Get URL patterns for fetch type determination
    patterns_result = await db.execute(
        select(URLPattern).where(URLPattern.is_active == True)
    )
    patterns = patterns_result.scalars().all()
    extractor = URLExtractor(patterns)
    
    # Determine fetch type for this URL
    fetch_type = (
        request.method if request.method != FetchMethod.AUTO 
        else extractor.determine_fetch_type(request.url)
    )
    
    try:
        # Choose fetch method based on determined type
        if fetch_type == FetchType.ADVANCED:
            text, status_code, response_headers, from_cache = await _fetch_with_advanced_method(
                request.url, request.timeout, request.force_refresh
            )
        else:
            text, status_code, response_headers, from_cache = await _fetch_with_basic_method(
                request.url, request.headers, request.timeout, request.force_refresh
            )
        
        elapsed_ms = (time.time() - start_time) * 1000
            
        # Parse the content to extract URLs with fetch types
        relative_urls: List[ExtractedURL] = []
        absolute_urls: List[ExtractedURL] = []
        same_domain_urls: List[ExtractedURL] = []
        external_urls: List[ExtractedURL] = []
        
        # Additional sets for simple src URLs
        src_relative_urls = set()
        src_absolute_urls = set()
        src_same_domain_urls = set()
        src_external_urls = set()
        
        content_type = response_headers.get("content-type", "")
            
        if "html" in content_type:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(text, 'html.parser')
            
            # Extract URLs with fetch type propagation
            extracted = extractor.extract_urls(
                text, 
                request.url,
                parent_fetch_type=fetch_type,
                max_urls=500
            )
            
            parsed_base = urlparse(request.url)
            base_url = request.url
            base_domain = f"{parsed_base.scheme}://{parsed_base.netloc}"
            
            for url_info in extracted:
                url = url_info['url']
                url_fetch_type = url_info['fetch_type']
                source = url_info.get('source', 'unknown')
                text_content = url_info.get('text', '')
                
                extracted_obj = ExtractedURL(
                    url=url,
                    fetch_type=url_fetch_type.value if hasattr(url_fetch_type, 'value') else str(url_fetch_type),
                    source=source,
                    text=text_content
                )
                
                parsed_url = urlparse(url)
                
                # Categorize URLs
                if parsed_url.scheme and parsed_url.netloc:
                    absolute_urls.append(extracted_obj)
                    if parsed_url.netloc == parsed_base.netloc:
                        same_domain_urls.append(extracted_obj)
                    else:
                        external_urls.append(extracted_obj)
                else:
                    relative_urls.append(extracted_obj)
                    # Also add to same_domain since relatives are same domain
                    same_domain_urls.append(extracted_obj)
            
            # Also find src attributes for images, scripts, etc.
            for tag in soup.find_all(['img', 'script', 'iframe']):
                src = tag.get('src')
                if not src:
                    continue
                    
                if src.startswith('http://') or src.startswith('https://'):
                    src_absolute_urls.add(src)
                    parsed_src = urlparse(src)
                    if parsed_src.netloc == parsed_base.netloc:
                        src_same_domain_urls.add(src)
                    else:
                        src_external_urls.add(src)
                elif src.startswith('//'):
                    full_url = f"{parsed_base.scheme}:{src}"
                    src_absolute_urls.add(full_url)
                    parsed_src = urlparse(full_url)
                    if parsed_src.netloc == parsed_base.netloc:
                        src_same_domain_urls.add(full_url)
                    else:
                        src_external_urls.add(full_url)
                elif not src.startswith('data:'):
                    # Relative URL (skip data URIs)
                    src_relative_urls.add(src)
                    if src.startswith('/'):
                        full_url = base_domain + src
                    else:
                        from urllib.parse import urljoin
                        full_url = urljoin(base_url, src)
                    src_same_domain_urls.add(full_url)
            
        return FetchWithExtractResponse(
            url=request.url,
            fetch_type=fetch_type.value if hasattr(fetch_type, 'value') else str(fetch_type),
            status_code=status_code,
            content_type=content_type,
            from_cache=from_cache,
            relative_urls=sorted(relative_urls, key=lambda x: x.url),
            absolute_urls=sorted(absolute_urls, key=lambda x: x.url),
            same_domain_urls=sorted(same_domain_urls, key=lambda x: x.url),
            external_urls=sorted(external_urls, key=lambda x: x.url),
            total_links=len(relative_urls) + len(absolute_urls),
            content_preview=text[:500] if text else None
        )
            
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"HTTP error occurred: {e.response.status_code}"
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Request error occurred: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch and extract URLs: {str(e)}"
        )


@router.post("/preview", response_model=FetchResult)
async def preview_url(request: FetchRequest) -> FetchResult:
    """
    Preview a URL by fetching its content and metadata.
    
    Args:
        request: FetchRequest containing the URL to preview
        
    Returns:
        FetchResult with the fetched content and metadata
    """
    start_time = time.time()
    
    try:
        # Choose fetch method
        if request.method == FetchMethod.ADVANCED:
            text, status_code, response_headers, from_cache = await _fetch_with_advanced_method(
                request.url, request.timeout, request.force_refresh
            )
            success = True
            error = None
        else:
            try:
                text, status_code, response_headers, from_cache = await _fetch_with_basic_method(
                    request.url, request.headers, request.timeout, request.force_refresh
                )
                success = status_code < 400
                error = None if status_code < 400 else f"HTTP {status_code}"
            except httpx.HTTPStatusError as e:
                text = None
                status_code = e.response.status_code
                response_headers = dict(e.response.headers)
                from_cache = False
                success = False
                error = f"HTTP {status_code}"
        
        elapsed_ms = (time.time() - start_time) * 1000
        
        # Get content type and length
        content_type = response_headers.get("content-type", "")
        content_length = response_headers.get("content-length")
        
        # Parse links from headers if present
        link_header = response_headers.get("link", "")
        if link_header:
            response_headers["links"] = _parse_link_header(link_header)
        
        return FetchResult(
            url=str(request.url),
            success=success,
            status_code=status_code,
            content_type=content_type,
            content_length=int(content_length) if content_length else None,
            from_cache=from_cache,
            elapsed_ms=elapsed_ms,
            text=text,
            headers=response_headers,
            error=error
        )
            
    except httpx.TimeoutException:
        elapsed_ms = (time.time() - start_time) * 1000
        return FetchResult(
            url=str(request.url),
            success=False,
            elapsed_ms=elapsed_ms,
            error="Request timeout"
        )
    except httpx.RequestError as e:
        elapsed_ms = (time.time() - start_time) * 1000
        return FetchResult(
            url=str(request.url),
            success=False,
            elapsed_ms=elapsed_ms,
            error=str(e)
        )
    except Exception as e:
        elapsed_ms = (time.time() - start_time) * 1000
        return FetchResult(
            url=str(request.url),
            success=False,
            elapsed_ms=elapsed_ms,
            error=f"Unexpected error: {str(e)}"
        )


def _parse_link_header(link_header: str) -> list:
    """
    Parse the Link header to extract URLs and their rel attributes.
    
    Args:
        link_header: The Link header value
        
    Returns:
        List of parsed link objects
    """
    links = []
    if not link_header:
        return links
        
    # Simple parsing - can be enhanced for full RFC 5988 compliance
    parts = link_header.split(",")
    for part in parts:
        if "<" in part and ">" in part:
            url = part[part.index("<") + 1:part.index(">")]
            rel = ""
            if 'rel="' in part:
                rel_start = part.index('rel="') + 5
                rel_end = part.index('"', rel_start)
                rel = part[rel_start:rel_end]
            links.append({"url": url, "rel": rel})
            
    return links


@router.post("/fetch", response_model=FetchResult)
async def fetch_url(request: FetchRequest) -> FetchResult:
    """
    Fetch a URL with full content retrieval.
    
    This is similar to preview but may include additional processing
    or caching in the future.
    
    Args:
        request: FetchRequest containing the URL to fetch
        
    Returns:
        FetchResult with the fetched content
    """
    # For now, just delegate to preview
    # In the future, this could implement caching, queuing, etc.
    return await preview_url(request)


@router.get("/status")
async def fetcher_status() -> Dict[str, Any]:
    """
    Get the status of the fetcher service.
    
    Returns:
        Status information about the fetcher
    """
    from nfl_analyzer.utils.cache_service import get_cache_service
    
    cache = get_cache_service()
    cache_stats = cache.get_stats()
    
    return {
        "status": "operational",
        "features": {
            "preview": True,
            "fetch": True,
            "caching": True,
            "rate_limiting": False,  # To be implemented
        },
        "cache": cache_stats
    }


@router.get("/cache/stats")
async def get_cache_stats() -> Dict[str, Any]:
    """
    Get cache statistics.
    
    Returns:
        Cache statistics including size, entries, etc.
    """
    from nfl_analyzer.utils.cache_service import get_cache_service
    
    cache = get_cache_service()
    return cache.get_stats()


@router.delete("/cache")
async def clear_cache(older_than: Optional[int] = None) -> Dict[str, Any]:
    """
    Clear cache entries.
    
    Args:
        older_than: Clear entries older than this many seconds (None = clear all)
        
    Returns:
        Number of entries cleared
    """
    from nfl_analyzer.utils.cache_service import get_cache_service
    
    cache = get_cache_service()
    cleared = await cache.clear(older_than)
    
    return {
        "cleared": cleared,
        "message": f"Cleared {cleared} cache entries"
    }