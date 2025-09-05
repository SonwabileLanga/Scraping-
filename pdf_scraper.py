#!/usr/bin/env python3
"""
WCED ePortal Past Papers PDF Scraper
Downloads all PDF files from https://wcedeportal.co.za/past-papers
"""

import requests
from bs4 import BeautifulSoup
import os
import time
import urllib.parse
from urllib.parse import urljoin, urlparse
import re
from pathlib import Path
import logging

class WCEDPDFScraper:
    def __init__(self, base_url="https://wcedeportal.co.za/past-papers", download_dir="downloaded_pdfs"):
        self.base_url = base_url
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.downloaded_urls = set()
        self.failed_downloads = []
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('scraper.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def get_page_content(self, url):
        """Fetch page content with error handling"""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch {url}: {e}")
            return None

    def find_pdf_links(self, soup, base_url):
        """Find all PDF links on the page"""
        pdf_links = []
        
        # Look for direct PDF links
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.lower().endswith('.pdf'):
                full_url = urljoin(base_url, href)
                pdf_links.append(full_url)
        
        # Look for PDF links in various attributes
        for element in soup.find_all(['a', 'div', 'span'], attrs={'onclick': True}):
            onclick = element.get('onclick', '')
            pdf_matches = re.findall(r'["\']([^"\']*\.pdf[^"\']*)["\']', onclick, re.IGNORECASE)
            for match in pdf_matches:
                full_url = urljoin(base_url, match)
                pdf_links.append(full_url)
        
        # Look for PDF links in data attributes
        for element in soup.find_all(attrs={'data-href': True}):
            href = element.get('data-href')
            if href and href.lower().endswith('.pdf'):
                full_url = urljoin(base_url, href)
                pdf_links.append(full_url)
        
        return list(set(pdf_links))  # Remove duplicates

    def find_subject_pages(self, soup, base_url):
        """Find links to subject-specific pages that might contain more PDFs"""
        subject_links = []
        
        # Look for common patterns that might lead to subject pages
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True).lower()
            
            # Look for subject-related links
            subject_keywords = ['grade', 'subject', 'paper', 'exam', 'mathematics', 'english', 
                              'science', 'history', 'geography', 'economics', 'accounting']
            
            if any(keyword in text for keyword in subject_keywords):
                full_url = urljoin(base_url, href)
                if full_url not in subject_links:
                    subject_links.append(full_url)
        
        return subject_links

    def download_pdf(self, url, filename=None):
        """Download a PDF file"""
        if url in self.downloaded_urls:
            self.logger.info(f"Already downloaded: {url}")
            return True
        
        try:
            response = self.session.get(url, timeout=60, stream=True)
            response.raise_for_status()
            
            # Check if it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type and not url.lower().endswith('.pdf'):
                self.logger.warning(f"URL doesn't appear to be a PDF: {url}")
                return False
            
            # Generate filename if not provided
            if not filename:
                parsed_url = urlparse(url)
                filename = os.path.basename(parsed_url.path)
                if not filename or not filename.endswith('.pdf'):
                    filename = f"document_{len(self.downloaded_urls) + 1}.pdf"
            
            # Clean filename
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
            filepath = self.download_dir / filename
            
            # Download the file
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            self.downloaded_urls.add(url)
            self.logger.info(f"Downloaded: {filename} ({len(response.content)} bytes)")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to download {url}: {e}")
            self.failed_downloads.append(url)
            return False

    def scrape_page(self, url):
        """Scrape a single page for PDFs"""
        self.logger.info(f"Scraping page: {url}")
        
        response = self.get_page_content(url)
        if not response:
            return [], []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find PDF links on this page
        pdf_links = self.find_pdf_links(soup, url)
        
        # Find subject pages to explore further
        subject_links = self.find_subject_pages(soup, url)
        
        return pdf_links, subject_links

    def scrape_all(self, max_depth=3):
        """Main scraping function"""
        self.logger.info("Starting WCED ePortal PDF scraping...")
        
        urls_to_visit = [self.base_url]
        visited_urls = set()
        all_pdf_links = set()
        
        depth = 0
        while urls_to_visit and depth < max_depth:
            current_urls = urls_to_visit.copy()
            urls_to_visit.clear()
            
            for url in current_urls:
                if url in visited_urls:
                    continue
                
                visited_urls.add(url)
                pdf_links, subject_links = self.scrape_page(url)
                
                # Add PDF links to our collection
                all_pdf_links.update(pdf_links)
                
                # Add subject links for next iteration
                for subject_url in subject_links:
                    if subject_url not in visited_urls:
                        urls_to_visit.append(subject_url)
                
                # Be respectful to the server
                time.sleep(1)
            
            depth += 1
            self.logger.info(f"Depth {depth}: Found {len(all_pdf_links)} PDFs so far")
        
        # Download all found PDFs
        self.logger.info(f"Found {len(all_pdf_links)} PDF files. Starting downloads...")
        
        for i, pdf_url in enumerate(all_pdf_links, 1):
            self.logger.info(f"Downloading {i}/{len(all_pdf_links)}: {pdf_url}")
            self.download_pdf(pdf_url)
            time.sleep(0.5)  # Be respectful to the server
        
        # Summary
        self.logger.info(f"Scraping complete!")
        self.logger.info(f"Successfully downloaded: {len(self.downloaded_urls)} PDFs")
        self.logger.info(f"Failed downloads: {len(self.failed_downloads)}")
        self.logger.info(f"Downloaded files saved to: {self.download_dir.absolute()}")
        
        if self.failed_downloads:
            self.logger.info("Failed downloads:")
            for url in self.failed_downloads:
                self.logger.info(f"  - {url}")

def main():
    scraper = WCEDPDFScraper()
    scraper.scrape_all()

if __name__ == "__main__":
    main()
