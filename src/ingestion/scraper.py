import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional

import httpx
from bs4 import BeautifulSoup
import dateparser
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)

class ScraperError(Exception):
    pass

class BaseScraper:
    def __init__(self, concurrency_limit: int = 10):
        self.semaphore = asyncio.Semaphore(concurrency_limit)
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(30.0), follow_redirects=True)

    async def close(self):
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError))
    )
    async def fetch(self, url: str, method: str = "GET", headers: Optional[Dict[str, str]] = None, **kwargs) -> httpx.Response:
        async with self.semaphore:
            logger.info(f"Fetching {url}")
            response = await self.client.request(method, url, headers=headers, **kwargs)
            response.raise_for_status()
            return response


class DirectoryScraper(BaseScraper):
    async def scrape_startups(self, base_url: str) -> List[Dict[str, Any]]:
        """Scrape structured data from large directories."""
        results = []
        # Placeholder implementation for pagination and parsing
        try:
            response = await self.fetch(base_url)
            soup = BeautifulSoup(response.text, "html.parser")
            # Implement specific directory extraction logic here
            results.append({"name": "Example Startup", "url": base_url, "scraped_at": datetime.now(timezone.utc).isoformat()})
        except Exception as e:
            logger.error(f"Failed to scrape directory {base_url}: {e}")
        return results

class ResearchScraper(BaseScraper):
    def __init__(self, github_token: Optional[str] = None, concurrency_limit: int = 5):
        super().__init__(concurrency_limit)
        self.github_token = github_token

    async def fetch_arxiv_papers(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Fetch papers from Arxiv API."""
        url = f"https://export.arxiv.org/api/query?search_query=all:{query}&start=0&max_results={max_results}"
        response = await self.fetch(url)
        soup = BeautifulSoup(response.text, "xml")
        
        papers = []
        for entry in soup.find_all("entry"):
            papers.append({
                "title": entry.title.text.strip(),
                "id": entry.id.text.strip(),
                "published": entry.published.text.strip(),
                "summary": entry.summary.text.strip(),
            })
        return papers

    async def fetch_github_stars(self, repo_url: str) -> Optional[int]:
        """Fetch live GitHub stars for a repository."""
        match = re.search(r"github\.com/([^/]+)/([^/]+)", repo_url)
        if not match:
            return None
        owner, repo = match.groups()
        repo = re.sub(r'\.git$', '', repo)
        
        url = f"https://api.github.com/repos/{owner}/{repo}"
        headers = {"Accept": "application/vnd.github.v3+json"}
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"
            
        try:
            response = await self.fetch(url, headers=headers)
            data = response.json()
            return data.get("stargazers_count")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            if e.response.status_code in [403, 429]:
                logger.warning(f"GitHub Rate Limit Hit for {repo_url}")
            raise

class SignalScraper(BaseScraper):
    def _is_within_24_hours(self, date_str: str) -> bool:
        """Strict date normalization to filter signals within the last 24 hours."""
        if not date_str:
            return False
            
        parsed_date = dateparser.parse(date_str, settings={'TIMEZONE': 'UTC', 'RETURN_AS_TIMEZONE_AWARE': True})
        if not parsed_date:
            return False
            
        now = datetime.now(timezone.utc)
        time_diff = now - parsed_date
        return timedelta(0) <= time_diff <= timedelta(hours=24)

    async def scrape_rss_feed(self, feed_url: str, source_name: str) -> List[Dict[str, Any]]:
        """Generic RSS feed scraper with 24-hour filtering."""
        signals = []
        try:
            response = await self.fetch(feed_url)
            soup = BeautifulSoup(response.content, "xml")
            items = soup.find_all("item") or soup.find_all("entry")
            
            for item in items:
                pub_date_tag = item.find("pubDate") or item.find("published") or item.find("updated")
                pub_date_str = pub_date_tag.text.strip() if pub_date_tag else ""
                
                if self._is_within_24_hours(pub_date_str):
                    title = item.find("title").text.strip() if item.find("title") else "No Title"
                    link_tag = item.find("link")
                    link = link_tag.text.strip() if link_tag else (link_tag.get("href") if link_tag and link_tag.name == "link" else "")
                    
                    signals.append({
                        "source": source_name,
                        "title": title,
                        "link": link,
                        "published_at": pub_date_str
                    })
        except Exception as e:
            logger.error(f"Error scraping feed {feed_url}: {e}")
            
        return signals

    async def scrape_news_sources(self) -> List[Dict[str, Any]]:
        """Scrape the 5 predefined AI news sources."""
        sources = [
            ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
            ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
            ("MIT Tech Review AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
            ("Arxiv AI", "https://export.arxiv.org/rss/cs.AI"), 
            ("HackerNews", "https://hnrss.org/newest?q=AI")
        ]
        
        tasks = [self.scrape_rss_feed(url, name) for name, url in sources]
        results = await asyncio.gather(*tasks)
        return [item for sublist in results for item in sublist]
        
    async def scrape_job_boards(self) -> List[Dict[str, Any]]:
        """Scrape the 5 predefined Job boards."""
        boards = [
            ("YC Jobs", "https://www.workatastartup.com/feed"), 
            ("Wellfound AI Jobs", "https://wellfound.com/jobs/ai/feed"), 
            ("HuggingFace Jobs", "https://huggingface.co/jobs/feed"),
            ("AI Jobs Board", "https://aijobsboard.com/feed"),
            ("LinkedIn AI Jobs", "https://www.linkedin.com/jobs/search/?keywords=AI&f_TPR=r86400&rss=1")
        ]
        
        tasks = [self.scrape_rss_feed(url, name) for name, url in boards]
        results = await asyncio.gather(*tasks)
        return [item for sublist in results for item in sublist]
