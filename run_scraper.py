#!/usr/bin/env python3
"""
Simple script to run the WCED PDF scraper
"""

import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from enhanced_pdf_scraper import EnhancedWCEDPDFScraper

def main():
    print("WCED ePortal Past Papers PDF Scraper")
    print("=" * 50)
    
    # Ask user for preferences
    download_dir = input("Enter download directory (default: downloaded_pdfs): ").strip()
    if not download_dir:
        download_dir = "downloaded_pdfs"
    
    max_depth = input("Enter maximum crawl depth (default: 3): ").strip()
    try:
        max_depth = int(max_depth) if max_depth else 3
    except ValueError:
        max_depth = 3
    
    max_pages = input("Enter maximum pages to process (default: 100): ").strip()
    try:
        max_pages = int(max_pages) if max_pages else 100
    except ValueError:
        max_pages = 100
    
    print(f"\nStarting scraper with:")
    print(f"  Download directory: {download_dir}")
    print(f"  Max depth: {max_depth}")
    print(f"  Max pages: {max_pages}")
    print()
    
    # Create and run scraper
    scraper = EnhancedWCEDPDFScraper(download_dir=download_dir)
    scraper.scrape_all(max_depth=max_depth, max_pages=max_pages)

if __name__ == "__main__":
    main()
