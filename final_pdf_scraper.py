#!/usr/bin/env python3
"""
Final WCED ePortal Past Papers PDF Scraper
Downloads all PDF files from https://wcedeportal.co.za/past-papers
Handles Google Drive links and provides comprehensive PDF downloading
"""

import requests
from bs4 import BeautifulSoup
import os
import time
import urllib.parse
from urllib.parse import urljoin, urlparse, parse_qs
import re
from pathlib import Path
import logging
import json
from datetime import datetime
import sys
from tqdm import tqdm

class FinalWCEDPDFScraper:
    def __init__(self, base_url="https://wcedeportal.co.za/past-papers", download_dir="wced_pdfs"):
        self.base_url = base_url
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        
        # Create subdirectories for organization
        self.logs_dir = self.download_dir / "logs"
        self.logs_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # State management
        self.state_file = self.download_dir / "scraper_state.json"
        self.downloaded_urls = set()
        self.failed_downloads = []
        self.visited_urls = set()
        self.all_pdf_links = set()
        
        # Load previous state if exists
        self.load_state()
        
        # Setup logging
        self.setup_logging()

    def setup_logging(self):
        """Setup comprehensive logging"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.logs_dir / f"scraper_{timestamp}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)

    def load_state(self):
        """Load previous scraping state"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    self.downloaded_urls = set(state.get('downloaded_urls', []))
                    self.failed_downloads = state.get('failed_downloads', [])
                    self.visited_urls = set(state.get('visited_urls', []))
                    self.all_pdf_links = set(state.get('all_pdf_links', []))
                self.logger.info(f"Loaded previous state: {len(self.downloaded_urls)} downloaded, {len(self.failed_downloads)} failed")
            except Exception as e:
                self.logger.warning(f"Could not load previous state: {e}")

    def save_state(self):
        """Save current scraping state"""
        state = {
            'downloaded_urls': list(self.downloaded_urls),
            'failed_downloads': self.failed_downloads,
            'visited_urls': list(self.visited_urls),
            'all_pdf_links': list(self.all_pdf_links),
            'last_updated': datetime.now().isoformat()
        }
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            self.logger.error(f"Could not save state: {e}")

    def get_page_content(self, url, retries=3):
        """Fetch page content with retry logic"""
        for attempt in range(retries):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                if attempt == retries - 1:
                    self.logger.error(f"Failed to fetch {url} after {retries} attempts: {e}")
                    return None
                else:
                    self.logger.warning(f"Attempt {attempt + 1} failed for {url}: {e}")
                    time.sleep(2 ** attempt)  # Exponential backoff
        return None

    def find_google_drive_links(self, soup, base_url):
        """Find Google Drive PDF links"""
        google_drive_links = []
        
        # Look for Google Drive links in href attributes
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)
            
            # Check if it's a Google Drive link
            if 'drive.google.com' in href and ('PDF' in text or 'pdf' in text.lower()):
                google_drive_links.append({
                    'url': href,
                    'text': text,
                    'is_direct_pdf': href.lower().endswith('.pdf')
                })
        
        return google_drive_links

    def find_pdf_links_comprehensive(self, soup, base_url):
        """Find all PDF links including Google Drive links"""
        pdf_links = []
        
        # Method 1: Direct PDF links
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.lower().endswith('.pdf'):
                full_url = urljoin(base_url, href)
                pdf_links.append(full_url)
        
        # Method 2: Google Drive links
        google_drive_links = self.find_google_drive_links(soup, base_url)
        for link_info in google_drive_links:
            pdf_links.append(link_info['url'])
        
        # Method 3: onclick attributes
        for element in soup.find_all(['a', 'div', 'span', 'button'], attrs={'onclick': True}):
            onclick = element.get('onclick', '')
            pdf_matches = re.findall(r'["\']([^"\']*\.pdf[^"\']*)["\']', onclick, re.IGNORECASE)
            for match in pdf_matches:
                full_url = urljoin(base_url, match)
                pdf_links.append(full_url)
        
        # Method 4: data attributes
        data_attrs = ['data-href', 'data-url', 'data-link', 'data-file', 'data-src']
        for attr in data_attrs:
            for element in soup.find_all(attrs={attr: True}):
                href = element.get(attr)
                if href and (href.lower().endswith('.pdf') or 'drive.google.com' in href):
                    full_url = urljoin(base_url, href)
                    pdf_links.append(full_url)
        
        return list(set(pdf_links))  # Remove duplicates

    def find_subject_pages(self, soup, base_url):
        """Find links to subject-specific pages"""
        subject_links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True).lower()
            
            # Look for subject-related links
            subject_keywords = [
                'grade', 'subject', 'paper', 'exam', 'mathematics', 'maths', 'english',
                'science', 'physics', 'chemistry', 'biology', 'history', 'geography',
                'economics', 'accounting', 'business', 'afrikaans', 'life sciences',
                'physical sciences', 'mathematical literacy', 'computer applications',
                'engineering graphics', 'design', 'visual arts', 'dramatic arts',
                'music', 'dance', 'tourism', 'hospitality', 'consumer studies'
            ]
            
            if any(keyword in text for keyword in subject_keywords):
                full_url = urljoin(base_url, href)
                if full_url not in subject_links and full_url != base_url:
                    subject_links.append(full_url)
        
        return subject_links

    def convert_google_drive_url(self, url):
        """Convert Google Drive sharing URL to direct download URL"""
        if 'drive.google.com' not in url:
            return url
        
        # Extract file ID from various Google Drive URL formats
        file_id = None
        
        # Format 1: https://drive.google.com/file/d/FILE_ID/view
        match = re.search(r'/file/d/([a-zA-Z0-9_-]+)', url)
        if match:
            file_id = match.group(1)
        
        # Format 2: https://drive.google.com/open?id=FILE_ID
        if not file_id:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            if 'id' in query_params:
                file_id = query_params['id'][0]
        
        # Format 3: https://drive.google.com/uc?export=download&id=FILE_ID
        if not file_id:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            if 'id' in query_params:
                file_id = query_params['id'][0]
        
        if file_id:
            # Convert to direct download URL
            return f"https://drive.google.com/uc?export=download&id={file_id}"
        
        return url

    def download_pdf(self, url, filename=None):
        """Download a PDF file with progress tracking"""
        if url in self.downloaded_urls:
            return True
        
        try:
            # Convert Google Drive URL if needed
            download_url = self.convert_google_drive_url(url)
            
            response = self.session.get(download_url, timeout=60, stream=True)
            response.raise_for_status()
            
            # Check if it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type and not url.lower().endswith('.pdf'):
                # For Google Drive, we need to check the actual content
                first_chunk = next(response.iter_content(chunk_size=1024), b'')
                if not first_chunk.startswith(b'%PDF'):
                    self.logger.warning(f"URL doesn't appear to be a PDF: {url}")
                    return False
                # Reset the response for actual download
                response = self.session.get(download_url, timeout=60, stream=True)
                response.raise_for_status()
            
            # Generate filename if not provided
            if not filename:
                parsed_url = urlparse(url)
                filename = os.path.basename(parsed_url.path)
                if not filename or not filename.endswith('.pdf'):
                    # Extract filename from Google Drive URL or use generic name
                    if 'drive.google.com' in url:
                        filename = f"wced_paper_{len(self.downloaded_urls) + 1}.pdf"
                    else:
                        filename = f"document_{len(self.downloaded_urls) + 1}.pdf"
            
            # Clean filename
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
            filepath = self.download_dir / filename
            
            # Download with progress bar
            total_size = int(response.headers.get('content-length', 0))
            with open(filepath, 'wb') as f:
                if total_size > 0:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=filename) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                else:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            
            self.downloaded_urls.add(url)
            self.logger.info(f"Downloaded: {filename} ({os.path.getsize(filepath)} bytes)")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to download {url}: {e}")
            self.failed_downloads.append(url)
            return False

    def scrape_page(self, url):
        """Scrape a single page for PDFs"""
        if url in self.visited_urls:
            return [], []
        
        self.visited_urls.add(url)
        self.logger.info(f"Scraping page: {url}")
        
        response = self.get_page_content(url)
        if not response:
            return [], []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find PDF links on this page
        pdf_links = self.find_pdf_links_comprehensive(soup, url)
        
        # Find subject pages to explore further
        subject_links = self.find_subject_pages(soup, url)
        
        return pdf_links, subject_links

    def scrape_all(self, max_depth=2, max_pages=50):
        """Main scraping function with limits"""
        self.logger.info("Starting final WCED ePortal PDF scraping...")
        
        urls_to_visit = [self.base_url]
        depth = 0
        pages_processed = 0
        
        while urls_to_visit and depth < max_depth and pages_processed < max_pages:
            current_urls = urls_to_visit.copy()
            urls_to_visit.clear()
            
            for url in current_urls:
                if pages_processed >= max_pages:
                    break
                
                pdf_links, subject_links = self.scrape_page(url)
                pages_processed += 1
                
                # Add PDF links to our collection
                self.all_pdf_links.update(pdf_links)
                
                # Add subject links for next iteration
                for subject_url in subject_links:
                    if subject_url not in self.visited_urls and len(urls_to_visit) < 20:
                        urls_to_visit.append(subject_url)
                
                # Save state periodically
                if pages_processed % 10 == 0:
                    self.save_state()
                
                # Be respectful to the server
                time.sleep(1)
            
            depth += 1
            self.logger.info(f"Depth {depth}: Found {len(self.all_pdf_links)} PDFs, processed {pages_processed} pages")
        
        # Download all found PDFs
        self.logger.info(f"Found {len(self.all_pdf_links)} PDF files. Starting downloads...")
        
        pdf_list = list(self.all_pdf_links)
        for i, pdf_url in enumerate(tqdm(pdf_list, desc="Downloading PDFs")):
            self.download_pdf(pdf_url)
            time.sleep(0.5)  # Be respectful to the server
            
            # Save state every 10 downloads
            if (i + 1) % 10 == 0:
                self.save_state()
        
        # Final summary
        self.logger.info(f"Scraping complete!")
        self.logger.info(f"Successfully downloaded: {len(self.downloaded_urls)} PDFs")
        self.logger.info(f"Failed downloads: {len(self.failed_downloads)}")
        self.logger.info(f"Downloaded files saved to: {self.download_dir.absolute()}")
        
        if self.failed_downloads:
            self.logger.info("Failed downloads:")
            for url in self.failed_downloads:
                self.logger.info(f"  - {url}")
        
        # Save final state
        self.save_state()

def main():
    scraper = FinalWCEDPDFScraper()
    scraper.scrape_all()

if __name__ == "__main__":
    main()
