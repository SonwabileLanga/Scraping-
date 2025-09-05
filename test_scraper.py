#!/usr/bin/env python3
"""
Test script for the WCED PDF scraper
"""

import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from enhanced_pdf_scraper import EnhancedWCEDPDFScraper

def test_scraper():
    """Test the scraper with minimal settings"""
    print("Testing WCED PDF Scraper...")
    print("=" * 40)
    
    # Create test scraper with limited scope
    scraper = EnhancedWCEDPDFScraper(
        base_url="https://wcedeportal.co.za/past-papers",
        download_dir="test_downloads"
    )
    
    # Test with very limited scope
    print("Running test with limited scope...")
    scraper.scrape_all(max_depth=1, max_pages=5)
    
    print(f"\nTest completed!")
    print(f"Downloaded PDFs: {len(scraper.downloaded_urls)}")
    print(f"Failed downloads: {len(scraper.failed_downloads)}")
    print(f"Total PDFs found: {len(scraper.all_pdf_links)}")

if __name__ == "__main__":
    test_scraper()
