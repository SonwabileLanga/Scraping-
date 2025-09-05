#!/usr/bin/env python3
"""
Debug version of the WCED PDF scraper with detailed output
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
import json
from datetime import datetime
import sys

class DebugWCEDPDFScraper:
    def __init__(self, base_url="https://wcedeportal.co.za/past-papers", download_dir="debug_downloads"):
        self.base_url = base_url
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Setup logging
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.download_dir / 'debug.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)

    def get_page_content(self, url):
        """Fetch page content with detailed debugging"""
        self.logger.info(f"Fetching: {url}")
        try:
            response = self.session.get(url, timeout=30)
            self.logger.info(f"Response status: {response.status_code}")
            self.logger.info(f"Content-Type: {response.headers.get('content-type', 'Unknown')}")
            self.logger.info(f"Content length: {len(response.content)} bytes")
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch {url}: {e}")
            return None

    def analyze_page_structure(self, soup, url):
        """Analyze page structure for debugging"""
        self.logger.info(f"Analyzing page structure for: {url}")
        
        # Count different types of elements
        links = soup.find_all('a', href=True)
        self.logger.info(f"Found {len(links)} links")
        
        # Look for common patterns
        forms = soup.find_all('form')
        self.logger.info(f"Found {len(forms)} forms")
        
        scripts = soup.find_all('script')
        self.logger.info(f"Found {len(scripts)} scripts")
        
        # Look for specific patterns that might contain PDFs
        pdf_patterns = [
            r'\.pdf',
            r'pdf',
            r'download',
            r'paper',
            r'exam'
        ]
        
        for pattern in pdf_patterns:
            matches = soup.find_all(text=re.compile(pattern, re.IGNORECASE))
            if matches:
                self.logger.info(f"Found {len(matches)} text matches for pattern '{pattern}'")
                for match in matches[:3]:  # Show first 3 matches
                    self.logger.debug(f"  Match: {match.strip()[:100]}...")

    def find_all_links(self, soup, base_url):
        """Find all links with detailed analysis"""
        all_links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)
            full_url = urljoin(base_url, href)
            
            link_info = {
                'url': full_url,
                'text': text,
                'href': href,
                'is_pdf': href.lower().endswith('.pdf'),
                'contains_pdf': 'pdf' in href.lower() or 'pdf' in text.lower(),
                'contains_paper': 'paper' in text.lower() or 'paper' in href.lower(),
                'contains_exam': 'exam' in text.lower() or 'exam' in href.lower()
            }
            
            all_links.append(link_info)
            
            if link_info['is_pdf'] or link_info['contains_pdf']:
                self.logger.info(f"PDF-related link found: {text} -> {href}")
        
        return all_links

    def find_pdf_links_comprehensive(self, soup, base_url):
        """Comprehensive PDF link finding with detailed logging"""
        pdf_links = []
        
        self.logger.info("Searching for PDF links using multiple methods...")
        
        # Method 1: Direct href attributes
        direct_links = soup.find_all('a', href=True)
        self.logger.info(f"Checking {len(direct_links)} direct links...")
        
        for link in direct_links:
            href = link['href']
            if href.lower().endswith('.pdf'):
                full_url = urljoin(base_url, href)
                pdf_links.append(full_url)
                self.logger.info(f"Found direct PDF link: {href} -> {full_url}")
        
        # Method 2: onclick attributes
        onclick_elements = soup.find_all(['a', 'div', 'span', 'button'], attrs={'onclick': True})
        self.logger.info(f"Checking {len(onclick_elements)} elements with onclick...")
        
        for element in onclick_elements:
            onclick = element.get('onclick', '')
            pdf_matches = re.findall(r'["\']([^"\']*\.pdf[^"\']*)["\']', onclick, re.IGNORECASE)
            for match in pdf_matches:
                full_url = urljoin(base_url, match)
                pdf_links.append(full_url)
                self.logger.info(f"Found onclick PDF link: {match} -> {full_url}")
        
        # Method 3: data attributes
        data_attrs = ['data-href', 'data-url', 'data-link', 'data-file', 'data-src']
        for attr in data_attrs:
            elements = soup.find_all(attrs={attr: True})
            self.logger.info(f"Checking {len(elements)} elements with {attr}...")
            
            for element in elements:
                href = element.get(attr)
                if href and href.lower().endswith('.pdf'):
                    full_url = urljoin(base_url, href)
                    pdf_links.append(full_url)
                    self.logger.info(f"Found {attr} PDF link: {href} -> {full_url}")
        
        # Method 4: Text content search
        text_content = soup.get_text()
        pdf_matches = re.findall(r'https?://[^\s<>"\']+\.pdf', text_content, re.IGNORECASE)
        self.logger.info(f"Found {len(pdf_matches)} PDF URLs in text content")
        for match in pdf_matches:
            pdf_links.append(match)
            self.logger.info(f"Found text PDF link: {match}")
        
        # Method 5: Relative PDF paths
        relative_pdf_matches = re.findall(r'["\']([^"\']*\.pdf)["\']', text_content, re.IGNORECASE)
        self.logger.info(f"Found {len(relative_pdf_matches)} relative PDF paths in text")
        for match in relative_pdf_matches:
            if not match.startswith('http'):
                full_url = urljoin(base_url, match)
                pdf_links.append(full_url)
                self.logger.info(f"Found relative PDF link: {match} -> {full_url}")
        
        # Remove duplicates
        unique_pdf_links = list(set(pdf_links))
        self.logger.info(f"Total unique PDF links found: {len(unique_pdf_links)}")
        
        return unique_pdf_links

    def debug_scrape(self, url):
        """Debug scraping of a single page"""
        self.logger.info(f"Debug scraping: {url}")
        
        response = self.get_page_content(url)
        if not response:
            return [], []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Analyze page structure
        self.analyze_page_structure(soup, url)
        
        # Find all links
        all_links = self.find_all_links(soup, url)
        
        # Find PDF links
        pdf_links = self.find_pdf_links_comprehensive(soup, url)
        
        # Save page content for inspection
        page_file = self.download_dir / f"page_content_{len(os.listdir(self.download_dir))}.html"
        with open(page_file, 'w', encoding='utf-8') as f:
            f.write(response.text)
        self.logger.info(f"Saved page content to: {page_file}")
        
        # Save link analysis
        links_file = self.download_dir / f"links_analysis_{len(os.listdir(self.download_dir))}.json"
        with open(links_file, 'w', encoding='utf-8') as f:
            json.dump(all_links, f, indent=2, ensure_ascii=False)
        self.logger.info(f"Saved links analysis to: {links_file}")
        
        return pdf_links, all_links

def main():
    scraper = DebugWCEDPDFScraper()
    
    print("WCED ePortal Debug Scraper")
    print("=" * 40)
    
    # Debug the main page
    pdf_links, all_links = scraper.debug_scrape(scraper.base_url)
    
    print(f"\nDebug Results:")
    print(f"PDF links found: {len(pdf_links)}")
    print(f"Total links found: {len(all_links)}")
    
    if pdf_links:
        print("\nPDF Links:")
        for link in pdf_links:
            print(f"  - {link}")
    else:
        print("\nNo PDF links found. Check the debug files for more information.")
        print("Look for files in the debug_downloads directory.")

if __name__ == "__main__":
    main()
