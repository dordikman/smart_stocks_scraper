import httpx
from typing import List
from datetime import datetime
from .base_scraper import BaseScraper, ScrapedItem
from fin_rag_agent.config import settings
from fin_rag_agent.utils import get_logger

logger = get_logger("finance_news_scraper")

class DemoFinanceNewsScraper(BaseScraper):
    """
    A concrete scraper that fetches finance news from a demo endpoint.
    """

    @property
    def source_name(self) -> str:
        return "demo_finance_news"

    async def fetch(self) -> List[ScrapedItem]:
        """
        Fetches data from the configured DEMO_FINANCE_NEWS_URL.
        """
        url = settings.DEMO_FINANCE_NEWS_URL
        if not url:
            logger.warning("DEMO_FINANCE_NEWS_URL is not set. Returning empty list.")
            return []

        logger.info(f"Fetching news from {url}")
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                # Assume data is a list of items or a dict with an 'items' key
                # For robustness, handle both or adjust based on expected demo format.
                # Here we assume it returns a list of dicts directly or under 'articles'
                if isinstance(data, dict):
                    items = data.get("articles", data.get("items", []))
                elif isinstance(data, list):
                    items = data
                else:
                    logger.warning(f"Unexpected data format from {url}: {type(data)}")
                    return []

                results = []
                for item in items:
                    # Simple normalization
                    # Expects fields like 'title', 'url', 'published_at', etc. in the source
                    scraped = ScrapedItem(
                        source=self.source_name,
                        type="news",
                        tickers=item.get("tickers", []),
                        published_at=self._parse_date(item.get("published_at")),
                        title=item.get("title"),
                        summary=item.get("summary"),
                        full_text=item.get("content") or item.get("full_text"),
                        url=item.get("url"),
                        raw=item
                    )
                    results.append(scraped)
                
                logger.info(f"Fetched {len(results)} items from {self.source_name}")
                return results

        except httpx.RequestError as e:
            logger.error(f"Request error while fetching from {url}: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in DemoFinanceNewsScraper: {e}")
            return []

    def _parse_date(self, date_str: str | None) -> datetime | None:
        if not date_str:
            return None
        try:
            # Try ISO format first
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except ValueError:
            # Fallback or just return None/now if critical
            return None

