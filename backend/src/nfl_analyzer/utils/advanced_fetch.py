"""Advanced web fetching module using Playwright for sites that block basic requests."""

import asyncio
import random
from typing import Optional, Dict, Any, Tuple
from fake_useragent import UserAgent
from playwright.async_api import async_playwright, Page, Browser
try:
    from playwright_stealth import stealth_async
except ImportError:
    # If stealth is not available, create a dummy
    async def stealth_async(page):
        pass
import logging
from .cache_service import get_cache_service

logger = logging.getLogger(__name__)


class AdvancedFetcher:
    """Advanced web fetcher using Playwright with stealth mode."""
    
    def __init__(self):
        self.ua = UserAgent()
        self.browser: Optional[Browser] = None
        self.context = None
        
    async def __aenter__(self):
        await self.initialize()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()
        
    async def initialize(self):
        """Initialize the browser instance."""
        if self.browser:
            return
            
        try:
            playwright = await async_playwright().start()
            
            # Use random user agent
            user_agent = self.ua.random
            
            # Launch browser with stealth settings
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                    '--disable-site-isolation-trials',
                    f'--user-agent={user_agent}'
                ]
            )
            
            # Create context with additional settings
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent=user_agent,
                locale='en-US',
                timezone_id='America/New_York',
                permissions=['geolocation'],
                geolocation={'latitude': 40.7128, 'longitude': -74.0060},
                color_scheme='light',
                extra_http_headers={
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Cache-Control': 'max-age=0'
                }
            )
        except Exception as e:
            logger.error(f"Failed to initialize Playwright browser: {e}")
            logger.error("Please install Chromium browser: uv run playwright install chromium")
            raise RuntimeError(
                "Playwright browser not available. Please install with: "
                "uv run playwright install chromium"
            )
        
    async def cleanup(self):
        """Clean up browser resources."""
        if self.context:
            await self.context.close()
            self.context = None
        if self.browser:
            await self.browser.close()
            self.browser = None
            
    async def fetch(self, url: str, wait_selector: Optional[str] = None, 
                   wait_timeout: int = 30000, use_cache: bool = True,
                   force_refresh: bool = False, wait_until: str = 'domcontentloaded') -> Tuple[str, int, Dict[str, str]]:
        """
        Fetch a webpage using Playwright with stealth mode.
        
        Args:
            url: The URL to fetch
            wait_selector: Optional CSS selector to wait for before returning
            wait_timeout: Timeout in milliseconds for waiting
            use_cache: Whether to use cache (default True)
            force_refresh: Force refresh, ignoring cache (default False)
            wait_until: Wait strategy ('load', 'domcontentloaded', 'networkidle', 'commit')
            
        Returns:
            Tuple of (HTML content, status code, response headers)
        """
        # Check cache first if enabled and not forcing refresh
        if use_cache and not force_refresh:
            cache = get_cache_service()
            cached = await cache.get(url, method="advanced")
            if cached:
                content, metadata = cached
                logger.info(f"Using cached content for {url}")
                return content, metadata.get('status_code', 200), metadata.get('response_headers', {})
        
        if not self.browser:
            await self.initialize()
            
        page = None
        try:
            # Create new page
            page = await self.context.new_page()
            
            # Apply stealth modifications
            await stealth_async(page)
            
            # Random delay to appear more human
            await asyncio.sleep(random.uniform(0.5, 2.0))
            
            # Navigate to the page
            # Use configurable wait strategy - some sites work better with different strategies
            # Pro Football Reference has ongoing analytics/tracking requests that never finish with 'networkidle'
            response = await page.goto(
                url,
                wait_until=wait_until,
                timeout=wait_timeout
            )
            
            if not response or response.status >= 400:
                logger.warning(f"Failed to fetch {url}: Status {response.status if response else 'No response'}")
                
            # Wait for specific selector if provided
            if wait_selector:
                try:
                    await page.wait_for_selector(wait_selector, timeout=wait_timeout)
                except Exception as e:
                    logger.warning(f"Selector {wait_selector} not found: {e}")
                    
            # Additional wait to ensure page is fully loaded
            await asyncio.sleep(random.uniform(1.0, 3.0))
            
            # Get the page content
            content = await page.content()
            
            # Prepare response data
            status_code = response.status if response else 200
            response_headers = dict(response.headers) if response else {"content-type": "text/html"}
            
            # Save to cache if enabled
            if use_cache:
                cache = get_cache_service()
                await cache.set(
                    url=url,
                    content=content,
                    method="advanced",
                    status_code=status_code,
                    response_headers=response_headers
                )
            
            return content, status_code, response_headers
            
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            raise
        finally:
            if page:
                await page.close()


async def advanced_fetch(url: str, wait_selector: Optional[str] = None,
                        use_cache: bool = True, force_refresh: bool = False) -> str:
    """
    Convenience function to fetch a URL using advanced method.
    
    Args:
        url: The URL to fetch
        wait_selector: Optional CSS selector to wait for
        use_cache: Whether to use cache
        force_refresh: Force refresh, ignoring cache
        
    Returns:
        The HTML content of the page
    """
    # Determine optimal wait strategy based on the site
    wait_until = 'domcontentloaded'  # Default
    
    # Pro Football Reference has continuous background requests
    if 'pro-football-reference.com' in url.lower():
        wait_until = 'domcontentloaded'
        # Also wait for specific table selector if not provided
        if not wait_selector:
            wait_selector = 'table#games'  # Common table on PFR pages
    
    # ESPN might benefit from waiting for network idle
    elif 'espn.com' in url.lower():
        wait_until = 'networkidle'
    
    async with AdvancedFetcher() as fetcher:
        content, _, _ = await fetcher.fetch(
            url, 
            wait_selector, 
            use_cache=use_cache, 
            force_refresh=force_refresh,
            wait_until=wait_until
        )
        return content


# Basic fetch function for comparison
async def basic_fetch(url: str, headers: Optional[Dict[str, str]] = None,
                     use_cache: bool = True, force_refresh: bool = False) -> str:
    """
    Basic fetch using standard HTTP client with caching.
    
    Args:
        url: The URL to fetch
        headers: Optional headers to include
        use_cache: Whether to use cache
        force_refresh: Force refresh, ignoring cache
        
    Returns:
        The text content of the response
    """
    import aiohttp
    
    # Check cache first if enabled and not forcing refresh
    if use_cache and not force_refresh:
        cache = get_cache_service()
        cached = await cache.get(url, method="basic", headers=headers)
        if cached:
            content, metadata = cached
            logger.info(f"Using cached content for {url} (basic method)")
            return content
    
    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    if headers:
        default_headers.update(headers)
        
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=default_headers) as response:
            response.raise_for_status()
            content = await response.text()
            
            # Save to cache if enabled
            if use_cache:
                cache = get_cache_service()
                await cache.set(
                    url=url,
                    content=content,
                    method="basic",
                    headers=headers,
                    status_code=response.status,
                    response_headers=dict(response.headers)
                )
            
            return content