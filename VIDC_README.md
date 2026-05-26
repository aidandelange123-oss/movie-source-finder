# Vidc - Advanced Proxy for VidSrc

## Overview

**Vidc** is an advanced proxy layer designed to make VidSrc scraping always succeed. It implements multiple sophisticated strategies to overcome common obstacles like rate limiting, IP blocking, domain unavailability, and request failures.

## Features

### Core Strategies

1. **Multiple Domain Fallback**
   - Automatically tries 8+ VidSrc domains
   - Intelligently tracks working vs failed domains
   - Prioritizes previously successful domains

2. **User-Agent Rotation**
   - 7+ realistic browser User-Agent strings
   - Random rotation on each request
   - Supports Chrome, Firefox, Safari, and Edge

3. **Referer Spoofing**
   - Spoofs referer headers from legitimate sources
   - Mixes target domain and external referers (Google, Bing, Reddit, etc.)
   - Makes requests appear more natural

4. **Request Delay & Backoff**
   - Exponential backoff with jitter
   - Configurable base and maximum delays
   - Prevents rate limiting

5. **Header Randomization**
   - Modern browser-like headers
   - Optional Sec-Fetch headers
   - Proper Accept-Encoding and language settings

6. **Intelligent Retry Logic**
   - Up to 5 retry attempts per request
   - Different strategy on each retry
   - Handles timeouts, connection errors, and HTTP errors

7. **Session Reuse**
   - Maintains cookies and connection pools
   - Improves performance and success rates

## Installation

The Vidc proxy is included in the VidSrc Scraper package. Just ensure you have the required dependencies:

```bash
pip install requests
```

## Usage

### Basic Usage

```python
from vidc_proxy import VidcProxy, ProxyConfig

# Create proxy with default configuration
config = ProxyConfig()
proxy = VidcProxy(config)

# Make a request
response = proxy.get('https://vidsrc.to/embed/movie/550')

if response:
    print(f"Success! Status: {response.status_code}")
    print(f"Content: {response.text[:200]}...")
else:
    print("Request failed after all retries")
```

### Advanced Configuration

```python
from vidc_proxy import VidcProxy, ProxyConfig

# Custom configuration
config = ProxyConfig(
    max_retries=5,              # Number of retry attempts
    timeout=15.0,               # Request timeout in seconds
    base_delay=0.5,             # Base delay between requests
    max_delay=3.0,              # Maximum delay cap
    enable_user_agent_rotation=True,
    enable_referer_spoofing=True,
    enable_request_delay=True,
    enable_headers_randomization=True,
    debug_mode=False            # Enable for detailed logging
)

proxy = VidcProxy(config)
```

### Integration with VidSrc Scraper

The Vidc proxy is automatically integrated into the VidSrc scraper:

```python
from vidsrc_scraper import VidSrcScraper

# Use with Vidc proxy enabled (default)
scraper = VidSrcScraper(use_vidc_proxy=True)

# Get movie streams
streams = scraper.get_movie_streams("550")  # Fight Club
for stream in streams:
    print(f"Type: {stream['type']}, URL: {stream['url']}")

# Get TV show streams
tv_streams = scraper.get_tv_streams("1399", 1, 1)  # Game of Thrones S01E01
```

### Disable Vidc Proxy

If you want to use the basic scraper without the advanced proxy:

```python
from vidsrc_scraper import VidSrcScraper

# Disable Vidc proxy
scraper = VidSrcScraper(use_vidc_proxy=False)
```

## API Reference

### ProxyConfig

Configuration dataclass for the Vidc proxy:

- `max_retries` (int): Maximum number of retry attempts (default: 5)
- `timeout` (float): Request timeout in seconds (default: 15.0)
- `base_delay` (float): Base delay between requests (default: 1.0)
- `max_delay` (float): Maximum delay cap (default: 5.0)
- `enable_user_agent_rotation` (bool): Enable UA rotation (default: True)
- `enable_referer_spoofing` (bool): Enable referer spoofing (default: True)
- `enable_request_delay` (bool): Enable request delays (default: True)
- `enable_session_reuse` (bool): Enable session reuse (default: True)
- `enable_headers_randomization` (bool): Enable header randomization (default: True)
- `debug_mode` (bool): Enable debug logging (default: False)

### VidcProxy Methods

- `get(url, **kwargs)`: Make a GET request
- `post(url, **kwargs)`: Make a POST request
- `request(url, method='GET', **kwargs)`: Make a custom request
- `get_stats()`: Get proxy statistics
- `reset()`: Reset proxy state

### Statistics

```python
stats = proxy.get_stats()
print(stats)
# Output:
# {
#     'total_requests': 10,
#     'successful_requests': 9,
#     'failed_requests': 1,
#     'success_rate': 90.0,
#     'working_domains': ['https://vidsrc.to'],
#     'failed_domains': ['https://vidsrc.xyz'],
#     'current_domain_index': 0
# }
```

## Supported Domains

Vidc supports these VidSrc domains:
- vidsrc.to
- vidsrc.stream
- vidsrc.xyz
- embedsu.ru
- vidsrc.pro
- multiembed.mov
- vidsrc.vip
- vidsrc.me

## How It Ensures Success

1. **Redundancy**: Multiple domains mean if one fails, others are tried
2. **Stealth**: Realistic headers and rotation avoid detection
3. **Patience**: Delays and backoff prevent rate limiting
4. **Persistence**: Multiple retries with different strategies
5. **Learning**: Tracks which domains work and prioritizes them
6. **Adaptability**: Changes strategy based on response codes

## Debug Mode

Enable debug mode to see detailed logs:

```python
config = ProxyConfig(debug_mode=True)
proxy = VidcProxy(config)

# Now you'll see logs like:
# [Vidc] Initialized with config: ...
# [Vidc] Trying domain: https://vidsrc.to
# [Vidc] Attempt 1/5: GET https://vidsrc.to/embed/movie/550
# [Vidc] Success! Domain: https://vidsrc.to, Status: 200
```

## Troubleshooting

### All requests failing?
- Check your internet connection
- Try increasing `max_retries` and `timeout`
- Enable `debug_mode` to see what's happening
- The VidSrc service might be temporarily down

### Getting 403 Forbidden?
- The proxy automatically retries with different User-Agents
- Increase delays between requests
- Some regions may have blocked access

### Slow performance?
- Reduce `max_retries` if you want faster failures
- Decrease `base_delay` and `max_delay`
- Disable some features if not needed

## License

MIT License - Same as the main VidSrc Scraper project

## Disclaimer

This tool is for educational purposes only. Use responsibly and respect the terms of service of any websites you access.
