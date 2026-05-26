# VidSrc Stream Scraper

A Python tool to scrape video stream URLs from VidSrc based on TMDB IDs. Supports both movies and TV shows.

## Features

- **Movie Support**: Scrape stream URLs for movies using TMDB ID
- **TV Show Support**: Scrape stream URLs for TV show episodes using TMDB ID, season, and episode numbers
- **Multiple Domain Fallback**: Automatically tries multiple VidSrc domains if one fails
- **Quality Detection**: Attempts to detect video quality from URLs (4K, 1080p, 720p, etc.)
- **Multiple Extraction Patterns**: Uses various regex patterns to find stream URLs in different formats
- **Interactive CLI**: Easy-to-use command-line interface

## Requirements

- Python 3.6+
- `requests` library

Install dependencies:
```bash
pip install requests
```

## Usage

Run the script:
```bash
python vidsrc_scraper.py
```

### Options

1. **Scrape Movie**: Enter a TMDB movie ID to get available streams
2. **Scrape TV Show**: Enter TMDB TV show ID, season number, and episode number
3. **Exit**: Close the application

### Example

```
============================================================
VidSrc Stream Scraper
Supports Movies and TV Shows via TMDB ID
============================================================

Options:
1. Scrape Movie
2. Scrape TV Show
3. Exit

Enter your choice (1-3): 1
Enter TMDB Movie ID: 550

Searching for movie streams (TMDB ID: 550)...
Trying URL: https://vidsrc.to/embed/movie/550

============================================================
Streams for: Movie (TMDB: 550)
Found 3 stream(s):

[1] Type: IFRAME
    Quality: unknown
    Media: movie
    URL: https://vidsrc.to/stream/abc123...

[2] Type: DIRECT
    Quality: 1080p
    Media: movie
    URL: https://example.com/stream.m3u8

[3] Type: JSON
    Quality: 720p
    Media: movie
    URL: https://cdn.example.com/video.mp4

============================================================
```

## Programmatic Usage

You can also use the scraper as a module in your own code:

```python
from vidsrc_scraper import VidSrcScraper

scraper = VidSrcScraper()

# Get movie streams
movie_streams = scraper.get_movie_streams("550")  # Fight Club
for stream in movie_streams:
    print(f"Type: {stream['type']}, URL: {stream['url']}")

# Get TV show streams
tv_streams = scraper.get_tv_streams("1399", 1, 1)  # Game of Thrones S01E01
for stream in tv_streams:
    print(f"Type: {stream['type']}, URL: {stream['url']}")
```

## API Reference

### `VidSrcScraper` Class

#### Methods

- **`get_movie_streams(tmdb_id: str) -> list`**
  - Fetches stream URLs for a movie
  - Returns a list of stream dictionaries

- **`get_tv_streams(tmdb_id: str, season: int, episode: int) -> list`**
  - Fetches stream URLs for a TV show episode
  - Returns a list of stream dictionaries

- **`display_streams(streams: list, title: str = "")`**
  - Displays streams in a formatted way

#### Stream Dictionary Format

Each stream dictionary contains:
- `type`: Source type ('iframe', 'direct', 'data', 'found', 'json')
- `url`: The stream URL
- `media_type`: 'movie' or 'tv'
- `quality`: Detected quality ('4K', '1080p', '720p', '480p', 'HLS', 'MP4', 'unknown')

## Supported Domains

The scraper tries multiple VidSrc-related domains:
- vidsrc.to
- vidsrc.stream
- vidsrc.xyz
- embedsu.ru
- vidsrc.pro
- multiembed.mov

## Notes

- Some domains may be blocked or unavailable in certain regions
- Network connectivity is required
- Stream availability depends on the VidSrc service
- This tool is for educational purposes only

## License

MIT License
