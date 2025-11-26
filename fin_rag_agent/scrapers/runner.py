import asyncio
from typing import List, Optional

from fin_rag_agent.utils import get_logger
from .base_scraper import BaseScraper, ScrapedItem
from .finance_news_scraper import DemoFinanceNewsScraper
from .yahoo_finance_rss import YahooFinanceRSSScraper

logger = get_logger("scraper_runner")

def get_default_scrapers() -> List[BaseScraper]:
    return [
        DemoFinanceNewsScraper(),
        YahooFinanceRSSScraper(tickers=["MSFT"]),
    ]

async def run_all_scrapers(scrapers: Optional[List[BaseScraper]] = None) -> List[ScrapedItem]:
    """
    Runs all registered scrapers concurrently and collects their results.
    
    Args:
        scrapers: Optional list of scrapers to run. If None, uses default registry.
    """
    if scrapers is None:
        scrapers = get_default_scrapers()
    
    logger.info(f"Starting scrape run for {len(scrapers)} scrapers...")

    results = await asyncio.gather(
        *[scraper.fetch() for scraper in scrapers],
        return_exceptions=True
    )

    all_items: List[ScrapedItem] = []
    
    for scraper, result in zip(scrapers, results):
        if isinstance(result, Exception):
            logger.error(f"Scraper {scraper.source_name} failed with error: {result}")
        else:
            logger.info(f"Scraper {scraper.source_name} returned {len(result)} items")
            all_items.extend(result)
            
    logger.info(f"Total scraped items: {len(all_items)}")
    return all_items

def run_all_scrapers_sync(scrapers: Optional[List[BaseScraper]] = None) -> List[ScrapedItem]:
    """
    Convenience synchronous wrapper for environments that don't use asyncio directly.
    """
    return asyncio.run(run_all_scrapers(scrapers))
