import pytest
from unittest.mock import MagicMock
from fin_rag_agent.scrapers.runner import run_all_scrapers_sync
from fin_rag_agent.scrapers.base_scraper import BaseScraper, ScrapedItem

class MockScraper(BaseScraper):
    @property
    def source_name(self):
        return "mock_scraper"
        
    async def fetch(self):
        return [
            ScrapedItem(source="mock_scraper", type="test", title="Mock Item 1"),
            ScrapedItem(source="mock_scraper", type="test", title="Mock Item 2"),
        ]

def test_runner_with_mock_scraper():
    """Test the runner using a mock scraper passed explicitly."""
    
    mock_scrapers = [MockScraper()]
    items = run_all_scrapers_sync(scrapers=mock_scrapers)
    
    assert len(items) == 2
    assert items[0].title == "Mock Item 1"
    assert items[0].source == "mock_scraper"
    assert items[1].title == "Mock Item 2"
