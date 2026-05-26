#!/usr/bin/env python3
"""
VidSrc Scraper - Scrape video streams from VidSrc based on TMDB ID
Supports both Movies and TV Shows
Now integrated with Vidc - Advanced Proxy Layer for maximum reliability
"""

import requests
import re
import json
from urllib.parse import urlparse, parse_qs

# Import the Vidc proxy for enhanced reliability
try:
    from vidc_proxy import VidcProxy, ProxyConfig
    VIDC_AVAILABLE = True
except ImportError:
    VIDC_AVAILABLE = False


class VidSrcScraper:
    """Scraper for VidSrc streaming links with Vidc proxy integration"""
    
    # Multiple VidSrc domains to try (some may be blocked or unavailable)
    DOMAINS = [
        "https://vidsrc.to",
        "https://vidsrc.stream",
        "https://vidsrc.xyz",
        "https://embedsu.ru",
        "https://vidsrc.pro",
        "https://multiembed.mov",
    ]
    
    def __init__(self, use_vidc_proxy: bool = True):
        """
        Initialize the scraper
        
        Args:
            use_vidc_proxy: If True, use the advanced Vidc proxy layer for maximum reliability
        """
        self.use_vidc_proxy = use_vidc_proxy and VIDC_AVAILABLE
        
        if self.use_vidc_proxy:
            # Use the advanced Vidc proxy
            config = ProxyConfig(
                max_retries=5,
                timeout=15.0,
                base_delay=0.5,
                max_delay=3.0,
                enable_user_agent_rotation=True,
                enable_referer_spoofing=True,
                enable_request_delay=True,
                debug_mode=False
            )
            self.proxy = VidcProxy(config)
            self.session = self.proxy.session
        else:
            # Fallback to basic requests session
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Referer': f'{self.DOMAINS[0]}/',
                'X-Requested-With': 'XMLHttpRequest',
            })
        
        self.base_url = None
    
    def _get_working_domain(self) -> str:
        """Find a working VidSrc domain"""
        if self.base_url:
            return self.base_url
        
        # If using Vidc proxy, let it handle domain selection
        if self.use_vidc_proxy:
            self.base_url = self.DOMAINS[0]  # Proxy will handle actual domain selection
            return self.base_url
        
        # Traditional fallback method without proxy
        for domain in self.DOMAINS:
            try:
                response = self.session.get(domain, timeout=5)
                if response.status_code == 200:
                    self.base_url = domain
                    return domain
            except requests.RequestException:
                continue
        
        # Default to first domain if none work (will attempt anyway)
        self.base_url = self.DOMAINS[0]
        return self.base_url
    
    def get_movie_streams(self, tmdb_id: str) -> list:
        """
        Get stream URLs for a movie by TMDB ID
        
        Args:
            tmdb_id: The Movie Database ID for the movie
            
        Returns:
            List of dictionaries containing stream information
        """
        base_url = self._get_working_domain()
        url = f"{base_url}/embed/movie/{tmdb_id}"
        print(f"Trying URL: {url}")
        streams = self._extract_streams(url, media_type="movie")
        
        # If no streams found, try other domains
        if not streams:
            for domain in self.DOMAINS:
                if domain != base_url:
                    url = f"{domain}/embed/movie/{tmdb_id}"
                    print(f"Trying alternate URL: {url}")
                    streams = self._extract_streams(url, media_type="movie")
                    if streams:
                        self.base_url = domain
                        break
        
        return streams
    
    def get_tv_streams(self, tmdb_id: str, season: int, episode: int) -> list:
        """
        Get stream URLs for a TV show episode by TMDB ID
        
        Args:
            tmdb_id: The Movie Database ID for the TV show
            season: Season number
            episode: Episode number
            
        Returns:
            List of dictionaries containing stream information
        """
        base_url = self._get_working_domain()
        url = f"{base_url}/embed/tv/{tmdb_id}/{season}/{episode}"
        print(f"Trying URL: {url}")
        streams = self._extract_streams(url, media_type="tv")
        
        # If no streams found, try other domains
        if not streams:
            for domain in self.DOMAINS:
                if domain != base_url:
                    url = f"{domain}/embed/tv/{tmdb_id}/{season}/{episode}"
                    print(f"Trying alternate URL: {url}")
                    streams = self._extract_streams(url, media_type="tv")
                    if streams:
                        self.base_url = domain
                        break
        
        return streams
    
    def _extract_streams(self, url: str, media_type: str) -> list:
        """
        Extract stream URLs from a VidSrc embed page
        
        Args:
            url: The embed page URL
            media_type: 'movie' or 'tv'
            
        Returns:
            List of stream dictionaries
        """
        streams = []
        base_url = self.base_url or self.DOMAINS[0]
        
        try:
            # Use Vidc proxy if available, otherwise use regular session
            if self.use_vidc_proxy and hasattr(self, 'proxy'):
                response = self.proxy.get(url, timeout=15)
                if response is None:
                    print(f"Vidc proxy failed to fetch {url}")
                    return []
            else:
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
            
            html = response.text
            
            # Pattern 1: Look for iframe sources
            iframe_pattern = r'<iframe[^>]*src=["\']([^"\']+vidsrc|[^"\']+stream[^"\']+)["\'][^>]*>'
            iframe_matches = re.findall(iframe_pattern, html, re.IGNORECASE)
            
            for src in iframe_matches:
                if not src.startswith('http'):
                    if src.startswith('//'):
                        src = 'https:' + src
                    else:
                        src = f"{base_url}{src}" if base_url else f"https:{src}"
                
                streams.append({
                    'type': 'iframe',
                    'url': src,
                    'media_type': media_type,
                    'quality': 'unknown'
                })
            
            # Pattern 2: Look for direct video sources in JavaScript
            video_pattern = r'(?:sources?|file|url)["\']?\s*[:=]\s*["\']([^"\']+\.m3u8|[^"\']+\.mp4|[^"\']+streaming)[^"\']*["\']'
            video_matches = re.findall(video_pattern, html, re.IGNORECASE)
            
            for video_url in video_matches:
                streams.append({
                    'type': 'direct',
                    'url': video_url,
                    'media_type': media_type,
                    'quality': self._detect_quality(video_url)
                })
            
            # Pattern 3: Look for data attributes with stream URLs
            data_pattern = r'data-(?:source|stream|video)["\']?\s*=\s*["\']([^"\']+)["\']'
            data_matches = re.findall(data_pattern, html, re.IGNORECASE)
            
            for data_url in data_matches:
                if data_url.startswith('http') and 'vidsrc' in data_url.lower():
                    streams.append({
                        'type': 'data',
                        'url': data_url,
                        'media_type': media_type,
                        'quality': 'unknown'
                    })
            
            # Pattern 4: Extract all URLs that might be streams
            url_pattern = r'https?://[^\s"\'<>]+(?:vidsrc|stream|video|m3u8|mp4)[^\s"\'<>]*'
            url_matches = re.findall(url_pattern, html, re.IGNORECASE)
            
            for found_url in url_matches:
                # Avoid duplicates
                if not any(s['url'] == found_url for s in streams):
                    streams.append({
                        'type': 'found',
                        'url': found_url,
                        'media_type': media_type,
                        'quality': self._detect_quality(found_url)
                    })
            
            # Pattern 5: Look for JSON/embed configuration with stream data
            json_pattern = r'"(?:source|file|url|stream)"\s*:\s*"([^"]+)"'
            json_matches = re.findall(json_pattern, html, re.IGNORECASE)
            
            for json_url in json_matches:
                if json_url.startswith('http') and not any(s['url'] == json_url for s in streams):
                    streams.append({
                        'type': 'json',
                        'url': json_url,
                        'media_type': media_type,
                        'quality': self._detect_quality(json_url)
                    })
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_streams = []
            for stream in streams:
                if stream['url'] not in seen_urls:
                    seen_urls.add(stream['url'])
                    unique_streams.append(stream)
            
            return unique_streams
            
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return []
        except Exception as e:
            print(f"Unexpected error fetching {url}: {e}")
            return []
    
    def _detect_quality(self, url: str) -> str:
        """Detect quality from URL"""
        url_lower = url.lower()
        if '4k' in url_lower or '2160' in url_lower:
            return '4K'
        elif '1080' in url_lower:
            return '1080p'
        elif '720' in url_lower:
            return '720p'
        elif '480' in url_lower:
            return '480p'
        elif '.m3u8' in url_lower:
            return 'HLS'
        elif '.mp4' in url_lower:
            return 'MP4'
        return 'unknown'
    
    def display_streams(self, streams: list, title: str = ""):
        """Display streams in a formatted way"""
        if not streams:
            print("No streams found.")
            return
        
        print(f"\n{'='*60}")
        if title:
            print(f"Streams for: {title}")
        print(f"Found {len(streams)} stream(s):\n")
        
        for i, stream in enumerate(streams, 1):
            print(f"[{i}] Type: {stream['type'].upper()}")
            print(f"    Quality: {stream['quality']}")
            print(f"    Media: {stream['media_type']}")
            print(f"    URL: {stream['url']}")
            print()
        
        print('='*60)


def main():
    """Main function to run the scraper"""
    scraper = VidSrcScraper()
    
    print("="*60)
    print("VidSrc Stream Scraper")
    print("Supports Movies and TV Shows via TMDB ID")
    print("="*60)
    
    while True:
        print("\nOptions:")
        print("1. Scrape Movie")
        print("2. Scrape TV Show")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == '1':
            tmdb_id = input("Enter TMDB Movie ID: ").strip()
            if tmdb_id:
                print(f"\nSearching for movie streams (TMDB ID: {tmdb_id})...")
                streams = scraper.get_movie_streams(tmdb_id)
                scraper.display_streams(streams, f"Movie (TMDB: {tmdb_id})")
        
        elif choice == '2':
            tmdb_id = input("Enter TMDB TV Show ID: ").strip()
            season = input("Enter Season Number: ").strip()
            episode = input("Enter Episode Number: ").strip()
            
            if tmdb_id and season and episode:
                print(f"\nSearching for TV streams (TMDB ID: {tmdb_id}, S{season}E{episode})...")
                streams = scraper.get_tv_streams(tmdb_id, int(season), int(episode))
                scraper.display_streams(streams, f"TV Show S{season}E{episode} (TMDB: {tmdb_id})")
        
        elif choice == '3':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()
