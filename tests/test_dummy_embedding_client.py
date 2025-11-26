import pytest
from fin_rag_agent.rag.embeddings import EmbeddingClient

def test_dummy_embedding_client():
    """
    Test that dummy embeddings are stable and deterministic.
    """
    client = EmbeddingClient(model=None, api_key=None)
    
    text1 = "Hello world"
    text2 = "Hello world"
    text3 = "Different text"
    
    emb1 = client.embed_text(text1)
    emb2 = client.embed_text(text2)
    emb3 = client.embed_text(text3)
    
    # Check dimension
    assert len(emb1) == 1536
    
    # Check determinism
    assert emb1 == emb2
    
    # Check variance
    assert emb1 != emb3

