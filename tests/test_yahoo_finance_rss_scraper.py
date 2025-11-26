import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
from fin_rag_agent.scrapers.yahoo_finance_rss import YahooFinanceRSSScraper

@pytest.mark.asyncio
async def test_yahoo_finance_rss_fetch():
    """
    Test fetching and parsing of Yahoo Finance RSS feed.
    """
    # Use a simple dict for the entry, as feedparser entries act like dicts
    mock_entry = {
        "title": "Test News Title",
        "link": "http://finance.yahoo.com/news/test",
        "summary": "Test summary of the news.",
        "published": "Mon, 25 Nov 2025 12:00:00 GMT"
    }
    
    mock_feed = MagicMock()
    mock_feed.entries = [mock_entry]
    mock_feed.bozo = False

    # Patch httpx to avoid network call
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = mock_client_cls.return_value.__aenter__.return_value
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.text = "dummy xml"
        mock_client.get.return_value = mock_response

        # Patch feedparser to parse the dummy xml
        with patch("feedparser.parse", return_value=mock_feed) as mock_parse:
            scraper = YahooFinanceRSSScraper(tickers=["MSFT"])
            items = await scraper.fetch()

            # Verify feedparser was called
            mock_parse.assert_called_once_with("dummy xml")

            # Verify results
            assert len(items) == 1
            item = items[0]
            assert item.source == "yahoo_finance_rss"
            assert item.tickers == ["MSFT"]
            assert item.title == "Test News Title"
            assert item.url == "http://finance.yahoo.com/news/test"
            assert "Test summary" in item.summary
            
            # Verify date parsing
            assert item.published_at is not None
            assert item.published_at.year == 2025
