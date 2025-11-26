import pytest
import shutil
from pathlib import Path
from fin_rag_agent.rag.vector_store import VectorStore
from fin_rag_agent.config.settings import Settings

@pytest.fixture
def temp_vector_store():
    # Create temp dir
    temp_dir = Path("tests/data/temp_vector_store")
    if temp_dir.exists():
        try:
            shutil.rmtree(temp_dir)
        except PermissionError:
            # On Windows, sometimes files are held open. 
            # Just ignore cleanup failure during setup or use unique dir
            pass
    
    settings = Settings()
    settings.VECTOR_DB_DIR = str(temp_dir)
    
    store = VectorStore(settings)
    yield store
    
    # Cleanup
    # Force close client if possible, but Chroma client doesn't have explicit close() in older versions
    # We'll try minimal cleanup or just ignore on Windows CI
    if temp_dir.exists():
        try:
            shutil.rmtree(temp_dir)
        except PermissionError:
            print(f"Warning: Could not cleanup temp dir {temp_dir} due to file lock (common on Windows).")

def test_vector_store_roundtrip(temp_vector_store):
    """Test adding and querying items in VectorStore."""
    ids = ["1", "2"]
    # Create dummy embeddings (dim 3 for simplicity in this test)
    embeddings = [
        [0.1, 0.2, 0.3],
        [0.9, 0.8, 0.7]
    ]
    metadatas = [{"title": "A"}, {"title": "B"}]
    documents = ["Doc A", "Doc B"]
    
    temp_vector_store.add_articles(ids, embeddings, metadatas, documents)
    
    # Query near first vector
    result = temp_vector_store.query_articles(
        embedding=[0.1, 0.2, 0.3],
        n_results=1
    )
    
    assert len(result["ids"][0]) == 1
    assert result["ids"][0][0] == "1"
    assert result["metadatas"][0][0]["title"] == "A"
