import pytest
from unittest.mock import MagicMock, patch
from fin_rag_agent.mcp.tools import get_investment_insights
from fin_rag_agent.rag.rag_service import RAGResult

def test_mcp_get_investment_insights_stub():
    """
    Test get_investment_insights tool by mocking the RAGService.
    """
    
    mock_result = RAGResult(
        question="test question",
        articles=[
            {"id": 1, "title": "Test Article", "url": "http://test", "source": "test"}
        ],
        debug_metadata={}
    )
    
    with patch("fin_rag_agent.mcp.tools.RAGService") as MockService:
        # Setup mock instance
        instance = MockService.return_value
        instance.query.return_value = mock_result
        
        params = {"question": "test question"}
        response = get_investment_insights(params)
        
        assert response["question"] == "test question"
        assert len(response["articles"]) == 1
        assert response["articles"][0]["title"] == "Test Article"
        assert response["metadata"]["retrieved_count"] == 1

