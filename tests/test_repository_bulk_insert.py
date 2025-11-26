import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fin_rag_agent.db.models import Base, ArticleORM, StockORM
from fin_rag_agent.db.repositories import bulk_insert_articles_from_scraped_items
from fin_rag_agent.scrapers.base_scraper import ScrapedItem

# Use in-memory SQLite for testing repositories
TEST_DB_URL = "sqlite:///:memory:"

@pytest.fixture(scope="function")
def db_session():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_bulk_insert_articles(db_session):
    """Test inserting scraped items into the DB."""
    
    items = [
        ScrapedItem(
            source="test_src",
            type="news",
            title="Article 1",
            url="http://example.com/1",
            published_at=datetime.now(),
            tickers=["AAPL"]
        ),
        ScrapedItem(
            source="test_src",
            type="news",
            title="Article 2",
            url="http://example.com/2",
            tickers=["GOOGL"]
        )
    ]
    
    count = bulk_insert_articles_from_scraped_items(db_session, items)
    assert count == 2
    
    # Verify Articles
    articles = db_session.query(ArticleORM).all()
    assert len(articles) == 2
    
    # Verify Stocks were created
    stocks = db_session.query(StockORM).all()
    assert len(stocks) == 2
    tickers = {s.ticker for s in stocks}
    assert "AAPL" in tickers
    assert "GOOGL" in tickers

