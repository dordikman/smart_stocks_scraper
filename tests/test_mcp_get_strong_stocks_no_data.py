import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fin_rag_agent.db.models import Base
from fin_rag_agent.mcp.tools import get_strong_stocks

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

def test_mcp_get_strong_stocks_no_data(db_session):
    """
    Test get_strong_stocks returns empty list when no data exists.
    We patch SessionLocal to return our test session.
    """
    
    with patch("fin_rag_agent.mcp.tools.SessionLocal", return_value=db_session):
        params = {"limit": 5, "lookback_days": 10}
        result = get_strong_stocks(params)
        
        assert "items" in result
        assert isinstance(result["items"], list)
        assert len(result["items"]) == 0
        assert "metadata" in result
        assert result["metadata"]["count"] == 0

