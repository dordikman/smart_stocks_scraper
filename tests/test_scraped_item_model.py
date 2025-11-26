import pytest
from datetime import datetime
from fin_rag_agent.scrapers.base_scraper import ScrapedItem

def test_scraped_item_model():
    """Test ScrapedItem validation and dumping."""
    item = ScrapedItem(
        source="test_source",
        type="article",
        published_at=datetime.now(),
        title="Test Article",
        url="http://example.com",
        tickers=["AAPL"]
    )
    
    assert item.source == "test_source"
    assert "AAPL" in item.tickers
    
    # Check json serialization
    json_str = item.model_dump_json()
    assert "test_source" in json_str
    assert "AAPL" in json_str

