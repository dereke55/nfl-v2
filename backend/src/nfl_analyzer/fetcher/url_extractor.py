"""URL extraction with fetch type propagation."""

import re
from typing import List, Dict, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse, parse_qs
from bs4 import BeautifulSoup
import fnmatch

from ..models.fetcher import FetchType, URLPattern


class URLExtractor:
    """Extract URLs from HTML content with fetch type propagation."""
    
    def __init__(self, patterns: Optional[List[URLPattern]] = None):
        """Initialize with URL patterns for fetch type determination."""
        self.patterns = sorted(
            patterns or [], 
            key=lambda p: p.priority, 
            reverse=True
        ) if patterns else []
        
        # Common file extensions to skip
        self.skip_extensions = {
            '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg',
            '.pdf', '.doc', '.docx', '.xls', '.xlsx',
            '.zip', '.tar', '.gz', '.rar',
            '.mp4', '.avi', '.mov', '.mp3', '.wav',
            '.css', '.js', '.ico', '.woff', '.woff2', '.ttf'
        }
        
        # URL patterns that indicate data endpoints
        self.data_patterns = [
            r'/api/',
            r'/data/',
            r'/stats/',
            r'/scores/',
            r'/teams/',
            r'/players/',
            r'/games/',
            r'/schedule/',
        ]
    
    def determine_fetch_type(self, url: str, parent_fetch_type: Optional[FetchType] = None) -> FetchType:
        """Determine the fetch type for a URL based on patterns."""
        
        # Check if URL matches any configured patterns
        for pattern in self.patterns:
            if not pattern.is_active:
                continue
                
            # Check domain match first if specified
            if pattern.domain:
                parsed = urlparse(url)
                if parsed.netloc != pattern.domain:
                    continue
            
            # Check pattern match
            if fnmatch.fnmatch(url, pattern.pattern) or re.match(pattern.pattern, url):
                return pattern.fetch_type
        
        # If no pattern matched, inherit from parent or default
        if parent_fetch_type and parent_fetch_type != FetchType.AUTO:
            # Inherit parent's fetch type for same-domain URLs
            parent_domain = urlparse(parent_fetch_type).netloc if isinstance(parent_fetch_type, str) else None
            current_domain = urlparse(url).netloc
            if parent_domain == current_domain:
                return parent_fetch_type
        
        # Check if it's likely an API endpoint (use simple fetch)
        for data_pattern in self.data_patterns:
            if data_pattern in url.lower():
                return FetchType.SIMPLE
        
        # Check file extension
        parsed = urlparse(url)
        path = parsed.path.lower()
        if path.endswith('.json') or path.endswith('.xml'):
            return FetchType.SIMPLE
        
        # Default to AUTO (let the system decide at fetch time)
        return FetchType.AUTO
    
    def extract_urls(
        self, 
        html_content: str, 
        base_url: str,
        parent_fetch_type: Optional[FetchType] = None,
        max_urls: int = 1000
    ) -> List[Dict[str, any]]:
        """
        Extract URLs from HTML content with fetch type assignment.
        
        Returns:
            List of dicts with url, fetch_type, and metadata
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        extracted_urls = []
        seen_urls = set()
        
        # Extract from <a> tags
        for link in soup.find_all('a', href=True):
            url = self._normalize_url(link['href'], base_url)
            if url and url not in seen_urls and self._should_extract(url):
                seen_urls.add(url)
                extracted_urls.append({
                    'url': url,
                    'fetch_type': self.determine_fetch_type(url, parent_fetch_type),
                    'source': 'a_tag',
                    'text': link.get_text(strip=True)[:200],
                    'rel': link.get('rel', [])
                })
                
                if len(extracted_urls) >= max_urls:
                    break
        
        # Extract from <link> tags (might have API endpoints)
        for link in soup.find_all('link', href=True):
            if len(extracted_urls) >= max_urls:
                break
                
            url = self._normalize_url(link['href'], base_url)
            if url and url not in seen_urls and self._should_extract(url):
                seen_urls.add(url)
                rel = link.get('rel', [])
                # API links often use 'alternate' or 'api' rel
                fetch_type = FetchType.SIMPLE if 'api' in str(rel).lower() else self.determine_fetch_type(url, parent_fetch_type)
                
                extracted_urls.append({
                    'url': url,
                    'fetch_type': fetch_type,
                    'source': 'link_tag',
                    'rel': rel,
                    'type': link.get('type', '')
                })
        
        # Extract from data attributes (common in SPAs)
        for elem in soup.find_all(attrs={'data-url': True}):
            if len(extracted_urls) >= max_urls:
                break
                
            url = self._normalize_url(elem['data-url'], base_url)
            if url and url not in seen_urls and self._should_extract(url):
                seen_urls.add(url)
                # Data URLs often need advanced fetching in SPAs
                extracted_urls.append({
                    'url': url,
                    'fetch_type': self.determine_fetch_type(url, parent_fetch_type),
                    'source': 'data_attribute',
                    'tag': elem.name
                })
        
        # Extract from scripts (look for API endpoints)
        for script in soup.find_all('script'):
            if len(extracted_urls) >= max_urls:
                break
                
            if script.string:
                # Look for URL patterns in JavaScript
                api_urls = self._extract_urls_from_js(script.string, base_url)
                for url in api_urls:
                    if url not in seen_urls and self._should_extract(url):
                        seen_urls.add(url)
                        # JavaScript URLs often need special handling
                        fetch_type = self.determine_fetch_type(url, parent_fetch_type)
                        if '/api/' in url or '.json' in url:
                            fetch_type = FetchType.SIMPLE
                        
                        extracted_urls.append({
                            'url': url,
                            'fetch_type': fetch_type,
                            'source': 'javascript',
                            'context': 'inline_script'
                        })
                        
                        if len(extracted_urls) >= max_urls:
                            break
        
        return extracted_urls
    
    def _normalize_url(self, url: str, base_url: str) -> Optional[str]:
        """Normalize and validate a URL."""
        if not url or url.startswith('#') or url.startswith('javascript:'):
            return None
        
        # Handle protocol-relative URLs
        if url.startswith('//'):
            parsed_base = urlparse(base_url)
            url = f"{parsed_base.scheme}:{url}"
        
        # Make absolute URL
        absolute_url = urljoin(base_url, url)
        
        # Remove fragment
        parsed = urlparse(absolute_url)
        if parsed.fragment:
            absolute_url = absolute_url.split('#')[0]
        
        # Validate URL
        if not parsed.scheme or not parsed.netloc:
            return None
        
        if parsed.scheme not in ('http', 'https'):
            return None
        
        return absolute_url
    
    def _should_extract(self, url: str) -> bool:
        """Check if URL should be extracted."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Skip files with non-content extensions
        for ext in self.skip_extensions:
            if path.endswith(ext):
                return False
        
        # Skip common non-content paths
        skip_paths = [
            '/logout', '/signin', '/login', '/register',
            '/terms', '/privacy', '/cookies', '/legal'
        ]
        for skip_path in skip_paths:
            if skip_path in path:
                return False
        
        return True
    
    def _extract_urls_from_js(self, js_content: str, base_url: str) -> List[str]:
        """Extract URLs from JavaScript content."""
        urls = []
        
        # Common patterns for URLs in JavaScript
        patterns = [
            r'["\']https?://[^"\']+["\']',  # Full URLs in quotes
            r'["\']\/api\/[^"\']+["\']',     # API paths
            r'["\']\/data\/[^"\']+["\']',    # Data paths
            r'fetch\(["\']([^"\']+)["\']',   # Fetch calls
            r'\.get\(["\']([^"\']+)["\']',   # jQuery/axios get
            r'\.post\(["\']([^"\']+)["\']',  # jQuery/axios post
            r'url:\s*["\']([^"\']+)["\']',   # URL in config objects
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, js_content)
            for match in matches:
                # Clean up the match
                if isinstance(match, str):
                    url = match.strip('\'"')
                    normalized = self._normalize_url(url, base_url)
                    if normalized:
                        urls.append(normalized)
        
        return urls


class FetchTypeManager:
    """Manage fetch type rules and patterns."""
    
    def __init__(self):
        self.domain_rules = {}
        self.path_rules = []
        self.default_type = FetchType.AUTO
    
    def add_domain_rule(self, domain: str, fetch_type: FetchType):
        """Add a domain-level fetch type rule."""
        self.domain_rules[domain] = fetch_type
    
    def add_path_rule(self, pattern: str, fetch_type: FetchType, priority: int = 0):
        """Add a path pattern rule."""
        self.path_rules.append({
            'pattern': pattern,
            'fetch_type': fetch_type,
            'priority': priority
        })
        # Keep sorted by priority
        self.path_rules.sort(key=lambda r: r['priority'], reverse=True)
    
    def get_fetch_type(self, url: str) -> FetchType:
        """Get the fetch type for a URL based on rules."""
        parsed = urlparse(url)
        
        # Check domain rules first
        if parsed.netloc in self.domain_rules:
            return self.domain_rules[parsed.netloc]
        
        # Check path rules
        for rule in self.path_rules:
            if fnmatch.fnmatch(url, rule['pattern']) or re.match(rule['pattern'], url):
                return rule['fetch_type']
        
        return self.default_type