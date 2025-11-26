import feedparser
import httpx
from typing import List, Optional
from datetime import datetime
from dateutil import parser as date_parser

from fin_rag_agent.utils import get_logger
from fin_rag_agent.scrapers.base_scraper import BaseScraper, ScrapedItem

logger = get_logger("yahoo_finance_rss_scraper")

class YahooFinanceRSSScraper(BaseScraper):
    """
    Scraper for Yahoo Finance RSS feeds.
    Currently fetches headlines for MSFT.
    """

    def __init__(self, tickers: Optional[List[str]] = None):
        self.tickers = tickers or ["MSFT"]
        # Updated to HTTPS to handle redirects automatically or avoid them
        self.base_url = "https://finance.yahoo.com/rss/headline"
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

    @property
    def source_name(self) -> str:
        return "yahoo_finance_rss"

    async def fetch(self) -> List[ScrapedItem]:
        """
        Fetches RSS feeds for configured tickers and parses them.
        """
        all_items = []
        
        headers = {"User-Agent": self.user_agent}

        # Enable following redirects
        async with httpx.AsyncClient(timeout=10.0, headers=headers, follow_redirects=True) as client:
            for ticker in self.tickers:
                url = f"{self.base_url}?s={ticker}"
                logger.info(f"Fetching Yahoo Finance RSS for {ticker}: {url}")
                
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    
                    # Parse RSS content
                    feed = feedparser.parse(response.text)
                    
                    if feed.bozo:
                        logger.warning(f"Feedparser reported error for {ticker}: {feed.bozo_exception}")
                        # continue processing what we have, or skip? feedparser often returns partial data.
                    
                    logger.info(f"Found {len(feed.entries)} entries for {ticker}")

                    for entry in feed.entries:
                        # Extract and normalize data
                        published_at = self._parse_date(entry.get("published"))
                        
                        item = ScrapedItem(
                            source=self.source_name,
                            type="news",
                            tickers=[ticker],
                            published_at=published_at,
                            title=entry.get("title"),
                            summary=entry.get("summary"),
                            url=entry.get("link"),
                            raw=dict(entry)
                        )
                        all_items.append(item)
                        
                except httpx.RequestError as e:
                    logger.error(f"Network error fetching RSS for {ticker}: {e}")
                except Exception as e:
                    logger.error(f"Error processing RSS for {ticker}: {e}")

        return all_items

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            return date_parser.parse(date_str)
        except Exception:
            # If dateutil fails, fallback or return None
            return None
