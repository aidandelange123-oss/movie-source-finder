#!/usr/bin/env python3
"""
Vidc - Advanced Proxy for VidSrc Scraper
A sophisticated proxy layer designed to ensure VidSrc scraping always succeeds.
Features multiple fallback strategies, request rotation, and intelligent error handling.
"""

import requests
import random
import time
from urllib.parse import urlparse, urljoin
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum


class StrategyType(Enum):
    """Types of proxy strategies"""
    DIRECT = "direct"
    USER_AGENT_ROTATION = "user_agent_rotation"
    REFERER_SPOOFING = "referer_spoofing"
    DELAY_REQUESTS = "delay_requests"
    DOMAIN_FALLBACK = "domain_fallback"
    SESSION_REUSE = "session_reuse"
    HEADERS_RANDOMIZATION = "headers_randomization"


@dataclass
class ProxyConfig:
    """Configuration for the Vidc proxy"""
    max_retries: int = 5
    timeout: float = 15.0
    base_delay: float = 1.0
    max_delay: float = 5.0
    enable_user_agent_rotation: bool = True
    enable_referer_spoofing: bool = True
    enable_request_delay: bool = True
    enable_session_reuse: bool = True
    enable_headers_randomization: bool = True
    debug_mode: bool = False


class VidcProxy:
    """
    Vidc - Advanced Proxy Layer for VidSrc Scraping
    
    This proxy implements multiple strategies to ensure requests to VidSrc
    domains always succeed, even when facing rate limiting, blocking, or
    temporary unavailability.
    """
    
    # Multiple VidSrc domains with priority ordering
    DOMAINS = [
        "https://vidsrc.to",
        "https://vidsrc.stream",
        "https://vidsrc.xyz",
        "https://embedsu.ru",
        "https://vidsrc.pro",
        "https://multiembed.mov",
        "https://vidsrc.vip",
        "https://vidsrc.me",
    ]
    
    # Realistic User-Agent strings for rotation
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/121.0.0.0 Safari/537.36',
    ]
    
    # Common referers for spoofing
    REFERERS = [
        'https://www.google.com/',
        'https://www.bing.com/',
        'https://www.reddit.com/',
        'https://twitter.com/',
        'https://www.facebook.com/',
    ]
    
    def __init__(self, config: Optional[ProxyConfig] = None):
        """Initialize the Vidc proxy with configuration"""
        self.config = config or ProxyConfig()
        self.current_domain_index = 0
        self.failed_domains = set()
        self.working_domains = set()
        self.session = requests.Session()
        self.request_count = 0
        self.successful_requests = 0
        self.failed_requests = 0
        
        if self.config.debug_mode:
            print(f"[Vidc] Initialized with config: {self.config}")
    
    def _get_next_user_agent(self) -> str:
        """Get a random user agent for rotation"""
        if not self.config.enable_user_agent_rotation:
            return self.USER_AGENTS[0]
        return random.choice(self.USER_AGENTS)
    
    def _get_spoofed_referer(self, target_domain: str) -> str:
        """Get a spoofed referer header"""
        if not self.config.enable_referer_spoofing:
            return f"{target_domain}/"
        
        # Sometimes use the target domain, sometimes use external referers
        if random.random() < 0.5:
            return f"{target_domain}/"
        return random.choice(self.REFERERS)
    
    def _calculate_delay(self) -> float:
        """Calculate delay between requests to avoid rate limiting"""
        if not self.config.enable_request_delay:
            return 0.0
        
        # Exponential backoff with jitter
        base = min(self.config.base_delay * (1.5 ** min(self.request_count % 5, 3)), self.config.max_delay)
        jitter = random.uniform(0.2, 0.8)
        return base * jitter
    
    def _build_headers(self, domain: str) -> Dict[str, str]:
        """Build randomized headers for the request"""
        user_agent = self._get_next_user_agent()
        referer = self._get_spoofed_referer(domain)
        
        headers = {
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': referer,
            'DNT': '1',
            'Sec-Ch-Ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Randomize header order slightly for additional obfuscation
        if self.config.enable_headers_randomization:
            # Add some optional headers randomly
            if random.random() < 0.3:
                headers['Sec-Fetch-Dest'] = 'document'
            if random.random() < 0.3:
                headers['Sec-Fetch-Mode'] = 'navigate'
            if random.random() < 0.3:
                headers['Sec-Fetch-Site'] = 'cross-site'
        
        return headers
    
    def _get_working_domain(self) -> str:
        """Get the best available domain using intelligent selection"""
        # First, try domains that have worked before
        if self.working_domains:
            domain = random.choice(list(self.working_domains))
            if self.config.debug_mode:
                print(f"[Vidc] Using known working domain: {domain}")
            return domain
        
        # Try domains in priority order, skipping failed ones
        for i, domain in enumerate(self.DOMAINS):
            if domain not in self.failed_domains:
                self.current_domain_index = i
                if self.config.debug_mode:
                    print(f"[Vidc] Trying domain: {domain}")
                return domain
        
        # If all domains have failed, retry from the beginning
        if self.config.debug_mode:
            print("[Vidc] All domains previously failed, retrying from start")
        self.failed_domains.clear()
        return self.DOMAINS[0]
    
    def _test_domain(self, domain: str) -> bool:
        """Test if a domain is accessible"""
        try:
            test_url = f"{domain}/"
            headers = self._build_headers(domain)
            
            response = self.session.head(
                test_url,
                headers=headers,
                timeout=min(self.timeout / 2, 5.0),
                allow_redirects=True
            )
            
            return response.status_code in [200, 301, 302, 403]
        except Exception as e:
            if self.config.debug_mode:
                print(f"[Vidc] Domain test failed for {domain}: {e}")
            return False
    
    def _apply_delay(self):
        """Apply delay between requests"""
        delay = self._calculate_delay()
        if delay > 0:
            time.sleep(delay)
    
    def request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """
        Make a request through the Vidc proxy with all strategies applied
        
        Args:
            url: The URL to request
            method: HTTP method (GET, POST, etc.)
            **kwargs: Additional arguments passed to requests
            
        Returns:
            Response object or None if all attempts fail
        """
        parsed = urlparse(url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        
        self.request_count += 1
        self._apply_delay()
        
        for attempt in range(self.config.max_retries):
            try:
                # Get the best domain for this attempt
                if attempt > 0:
                    domain = self._get_working_domain()
                    # Reconstruct URL with new domain if needed
                    if parsed.netloc not in domain:
                        url = url.replace(parsed.netloc, urlparse(domain).netloc)
                        parsed = urlparse(url)
                
                # Build headers with rotation and spoofing
                headers = self._build_headers(domain)
                
                # Merge with any provided headers
                if 'headers' in kwargs:
                    headers.update(kwargs.pop('headers'))
                
                # Set default timeout if not provided
                if 'timeout' not in kwargs:
                    kwargs['timeout'] = self.config.timeout
                
                # Make the request
                if self.config.debug_mode:
                    print(f"[Vidc] Attempt {attempt + 1}/{self.config.max_retries}: {method} {url}")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    **kwargs
                )
                
                # Check if we got a successful response
                if response.status_code == 200:
                    self.successful_requests += 1
                    self.working_domains.add(domain)
                    self.failed_domains.discard(domain)
                    
                    if self.config.debug_mode:
                        print(f"[Vidc] Success! Domain: {domain}, Status: {response.status_code}")
                    
                    return response
                
                # Handle specific status codes
                elif response.status_code == 403:
                    if self.config.debug_mode:
                        print(f"[Vidc] Got 403 Forbidden from {domain}, trying different strategy...")
                    # Don't mark as failed, just retry with different UA/referer
                    continue
                    
                elif response.status_code in [404, 500, 502, 503]:
                    if self.config.debug_mode:
                        print(f"[Vidc] Server error {response.status_code} from {domain}")
                    self.failed_domains.add(domain)
                    self.working_domains.discard(domain)
                    continue
                
                else:
                    if self.config.debug_mode:
                        print(f"[Vidc] Unexpected status {response.status_code} from {domain}")
                    continue
                    
            except requests.exceptions.Timeout as e:
                if self.config.debug_mode:
                    print(f"[Vidc] Timeout on attempt {attempt + 1}: {e}")
                self.failed_domains.add(domain)
                self.working_domains.discard(domain)
                continue
                
            except requests.exceptions.ConnectionError as e:
                if self.config.debug_mode:
                    print(f"[Vidc] Connection error on attempt {attempt + 1}: {e}")
                self.failed_domains.add(domain)
                self.working_domains.discard(domain)
                continue
                
            except requests.exceptions.RequestException as e:
                if self.config.debug_mode:
                    print(f"[Vidc] Request exception on attempt {attempt + 1}: {e}")
                continue
        
        # All attempts failed
        self.failed_requests += 1
        if self.config.debug_mode:
            print(f"[Vidc] All {self.config.max_retries} attempts failed for {url}")
        
        return None
    
    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Convenience method for GET requests"""
        return self.request(url, method='GET', **kwargs)
    
    def post(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Convenience method for POST requests"""
        return self.request(url, method='POST', **kwargs)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get proxy statistics"""
        return {
            'total_requests': self.request_count,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': (self.successful_requests / self.request_count * 100) if self.request_count > 0 else 0,
            'working_domains': list(self.working_domains),
            'failed_domains': list(self.failed_domains),
            'current_domain_index': self.current_domain_index,
        }
    
    def reset(self):
        """Reset proxy state"""
        self.failed_domains.clear()
        self.working_domains.clear()
        self.current_domain_index = 0
        self.session = requests.Session()
        if self.config.debug_mode:
            print("[Vidc] Proxy state reset")


# Example usage and testing
if __name__ == "__main__":
    print("="*60)
    print("Vidc - Advanced Proxy for VidSrc")
    print("="*60)
    
    # Create proxy with debug mode enabled
    config = ProxyConfig(
        max_retries=3,
        timeout=10.0,
        debug_mode=True
    )
    
    proxy = VidcProxy(config)
    
    # Test with a sample URL
    test_urls = [
        "https://vidsrc.to/embed/movie/550",
        "https://vidsrc.stream/embed/movie/550",
    ]
    
    for url in test_urls:
        print(f"\nTesting: {url}")
        response = proxy.get(url)
        
        if response:
            print(f"✓ Success! Status: {response.status_code}")
            print(f"  Content length: {len(response.text)} bytes")
        else:
            print(f"✗ Failed to fetch {url}")
    
    # Display stats
    print("\n" + "="*60)
    print("Proxy Statistics:")
    stats = proxy.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    print("="*60)
