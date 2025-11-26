from typing import Sequence, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from .models import StockORM, ArticleORM
from fin_rag_agent.scrapers.base_scraper import ScrapedItem
from fin_rag_agent.utils import get_logger

logger = get_logger("db_repositories")

def get_or_create_stock_by_ticker(db: Session, ticker: str) -> StockORM:
    """
    Retrieves a StockORM by ticker, or creates a new one if it doesn't exist.
    """
    stmt = select(StockORM).where(StockORM.ticker == ticker)
    stock = db.execute(stmt).scalar_one_or_none()
    
    if stock:
        return stock
    
    # Create new stock placeholder
    stock = StockORM(
        ticker=ticker,
        name=ticker,  # Placeholder until we fetch real metadata
    )
    db.add(stock)
    db.flush()  # Flush to get an ID if needed, but commit happens outside
    return stock

def bulk_insert_articles_from_scraped_items(
    db: Session,
    items: Sequence[ScrapedItem],
) -> int:
    """
    Map scraped items to ArticleORM rows and insert them.

    Returns the number of articles inserted.
    """
    inserted_count = 0
    
    for item in items:
        # Skip if URL is missing (basic validation)
        if not item.url:
            continue
            
        # For now, naive check to prevent exact duplicate URL inserts in this batch
        # A real system needs better upsert logic (e.g. ON CONFLICT DO NOTHING)
        # This is "Phase 3" simple:
        stmt = select(ArticleORM).where(ArticleORM.url == item.url)
        existing = db.execute(stmt).scalar_one_or_none()
        if existing:
            continue

        # Resolve stock association if tickers are present
        stock_orm = None
        if item.tickers and len(item.tickers) > 0:
            # Just pick the first one for primary association for now
            primary_ticker = item.tickers[0]
            stock_orm = get_or_create_stock_by_ticker(db, primary_ticker)
        
        article = ArticleORM(
            source=item.source,
            title=item.title,
            url=item.url,
            published_at=item.published_at,
            summary=item.summary,
            full_text=item.full_text,
            stock=stock_orm
        )
        
        db.add(article)
        inserted_count += 1
        
    try:
        db.commit()
        logger.info(f"Committed {inserted_count} new articles to DB.")
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to commit articles to DB: {e}")
        raise e
        
    return inserted_count

