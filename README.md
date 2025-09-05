# WCED ePortal Past Papers PDF Scraper

A Python web scraper designed to download all PDF files from the Western Cape Education Department's (WCED) ePortal past papers website.

## Features

- **Comprehensive PDF Detection**: Uses multiple methods to find PDF links on web pages
- **Recursive Crawling**: Automatically follows links to subject-specific pages
- **Progress Tracking**: Shows download progress with progress bars
- **Resume Capability**: Can resume interrupted downloads using saved state
- **Error Handling**: Robust error handling with retry logic
- **Logging**: Detailed logging of all operations
- **Rate Limiting**: Respectful crawling with delays between requests

## Installation

1. Install Python 3.7 or higher
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Quick Start
```bash
python run_scraper.py
```

### Advanced Usage
```python
from enhanced_pdf_scraper import EnhancedWCEDPDFScraper

# Create scraper instance
scraper = EnhancedWCEDPDFScraper(
    base_url="https://wcedeportal.co.za/past-papers",
    download_dir="my_pdfs"
)

# Run scraper with custom settings
scraper.scrape_all(max_depth=3, max_pages=100)
```

## Configuration Options

- `base_url`: The base URL to start scraping from
- `download_dir`: Directory to save downloaded PDFs
- `max_depth`: Maximum depth to crawl (default: 3)
- `max_pages`: Maximum number of pages to process (default: 100)

## File Structure

```
pastpaper/
├── pdf_scraper.py              # Basic scraper
├── enhanced_pdf_scraper.py     # Enhanced scraper with advanced features
├── run_scraper.py              # Simple runner script
├── requirements.txt            # Python dependencies
├── README.md                   # This file
└── downloaded_pdfs/            # Downloaded PDFs (created after running)
    ├── logs/                   # Log files
    └── scraper_state.json      # State file for resuming
```

## Features Explained

### PDF Detection Methods
1. **Direct Links**: Finds `<a>` tags with `.pdf` href attributes
2. **JavaScript Links**: Extracts PDF URLs from `onclick` attributes
3. **Data Attributes**: Checks `data-href`, `data-url`, etc.
4. **Text Content**: Searches for PDF URLs in page text
5. **Relative Paths**: Converts relative PDF paths to absolute URLs

### State Management
The scraper saves its progress in `scraper_state.json`, allowing you to:
- Resume interrupted downloads
- Avoid re-downloading existing files
- Track failed downloads for retry

### Logging
Comprehensive logging includes:
- Download progress
- Error messages
- Failed URLs
- Scraping statistics

## Legal and Ethical Considerations

- **Educational Use Only**: These materials are intended for educational purposes
- **Respectful Crawling**: The scraper includes delays to avoid overwhelming the server
- **Terms of Service**: Ensure compliance with WCED's terms of service
- **Copyright**: Respect copyright and attribution requirements

## Troubleshooting

### Common Issues

1. **Connection Errors**: Check your internet connection and try again
2. **Permission Errors**: Ensure you have write permissions to the download directory
3. **Memory Issues**: Reduce `max_pages` if you encounter memory problems
4. **Rate Limiting**: The scraper includes built-in delays, but you may need to increase them

### Logs
Check the `logs/` directory for detailed error information and progress tracking.

## Dependencies

- `requests`: HTTP library for web requests
- `beautifulsoup4`: HTML parsing
- `lxml`: XML/HTML parser
- `tqdm`: Progress bars
- `urllib3`: URL utilities

## License

This project is for educational purposes only. Please respect the WCED's terms of service and copyright policies.
