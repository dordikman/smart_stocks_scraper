from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, List, Optional
from datetime import datetime

from pydantic import BaseModel

class ScrapedItem(BaseModel):
    """
    Normalized representation of a single scraped content item.

    This model is intentionally generic. Later phases may extend or
    specialize it for different content types (articles, prices, etc.).
    """
    source: str
    type: str  # e.g. "article", "news", "analysis"
    tickers: Optional[List[str]] = None
    published_at: Optional[datetime] = None
    title: Optional[str] = None
    summary: Optional[str] = None
    full_text: Optional[str] = None
    url: Optional[str] = None
    raw: Optional[dict[str, Any]] = None  # optional raw payload

class BaseScraper(ABC):
    """
    Base class for all scrapers.

    Each concrete scraper should:
    - implement `source_name` property
    - implement `async fetch()`, which returns a list[ScrapedItem]
    """

    @property
    @abstractmethod
    def source_name(self) -> str:
        """
        The unique name of the scraper source.
        """
        pass

    @abstractmethod
    async def fetch(self) -> List[ScrapedItem]:
        """
        Perform the scraping for this source and return normalized items.
        """
        pass
