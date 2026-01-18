import webbrowser
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any
import urllib.parse

class BrowserTool:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    async def open_url(self, url: str) -> str:
        """Open a URL in the default web browser"""
        try:
            # Ensure URL has protocol
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            webbrowser.open(url)
            return f"Opened URL: {url}"
        except Exception as e:
            error_msg = f"Failed to open URL {url}: {e}"
            print(error_msg)
            return error_msg

    async def search_web(self, query: str) -> str:
        """Open a web search in the default browser"""
        try:
            # Use DuckDuckGo for privacy-focused search
            search_url = f"https://duckduckgo.com/?q={urllib.parse.quote(query)}"
            await self.open_url(search_url)
            return f"Opened web search for '{query}' in default browser."
        except Exception as e:
            error_msg = f"Failed to search web for {query}: {e}"
            print(error_msg)
            return error_msg

    async def scrape_webpage(self, url: str) -> Dict[str, Any]:
        """Basic web scraping (optional, for simple use cases)"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract basic information
            title = soup.title.string if soup.title else "No title"
            text_content = soup.get_text(separator=' ', strip=True)

            # Limit text content to prevent overload
            if len(text_content) > 2000:
                text_content = text_content[:2000] + "..."

            return {
                'url': url,
                'title': title,
                'content': text_content,
                'status': 'success'
            }
        except Exception as e:
            return {
                'url': url,
                'error': str(e),
                'status': 'failed'
            }

    async def get_page_links(self, url: str) -> List[str]:
        """Extract links from a webpage"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')
            links = []

            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.startswith('http'):
                    links.append(href)
                elif href.startswith('/'):
                    # Relative link
                    base_url = '/'.join(url.split('/')[:3])
                    links.append(base_url + href)

            return links[:20]  # Limit to 20 links
        except Exception as e:
            print(f"Failed to get links from {url}: {e}")
            return []

    async def open_multiple_urls(self, urls: List[str]) -> Dict[str, bool]:
        """Open multiple URLs"""
        results = {}
        for url in urls:
            results[url] = await self.open_url(url)
        return results
