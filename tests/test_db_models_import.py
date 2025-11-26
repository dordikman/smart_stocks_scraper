import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fin_rag_agent.db.models import Base, StockORM, ArticleORM

def test_db_models_import():
    """Ensure models are importable and metadata is populated."""
    assert "stocks" in Base.metadata.tables
    assert "articles" in Base.metadata.tables
    assert "daily_prices" in Base.metadata.tables

def test_models_structure():
    """Basic sanity check on model fields."""
    assert hasattr(StockORM, "ticker")
    assert hasattr(ArticleORM, "stock_id")

