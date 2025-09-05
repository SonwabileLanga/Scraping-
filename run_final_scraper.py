#!/usr/bin/env python3
"""
Run the final WCED PDF scraper with user-friendly interface
"""

import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from final_pdf_scraper import FinalWCEDPDFScraper

def main():
    print("WCED ePortal Past Papers PDF Scraper")
    print("=" * 50)
    print("This scraper will download all PDF files from the WCED ePortal past papers website.")
    print("The PDFs are hosted on Google Drive and will be downloaded to your local machine.")
    print()
    
    # Ask user for preferences
    download_dir = input("Enter download directory (default: wced_pdfs): ").strip()
    if not download_dir:
        download_dir = "wced_pdfs"
    
    max_depth = input("Enter maximum crawl depth (default: 2): ").strip()
    try:
        max_depth = int(max_depth) if max_depth else 2
    except ValueError:
        max_depth = 2
    
    max_pages = input("Enter maximum pages to process (default: 50): ").strip()
    try:
        max_pages = int(max_pages) if max_pages else 50
    except ValueError:
        max_pages = 50
    
    print(f"\nStarting scraper with:")
    print(f"  Download directory: {download_dir}")
    print(f"  Max depth: {max_depth}")
    print(f"  Max pages: {max_pages}")
    print()
    
    # Create and run scraper
    scraper = FinalWCEDPDFScraper(download_dir=download_dir)
    scraper.scrape_all(max_depth=max_depth, max_pages=max_pages)
    
    print("\nScraping completed!")
    print(f"Check the '{download_dir}' directory for downloaded PDFs.")
    print(f"Check the '{download_dir}/logs' directory for detailed logs.")

if __name__ == "__main__":
    main()
