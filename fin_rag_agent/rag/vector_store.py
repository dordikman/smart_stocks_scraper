from __future__ import annotations

from typing import Sequence, Optional, Dict, Any
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from fin_rag_agent.config.settings import Settings
from fin_rag_agent.utils import get_logger

logger = get_logger(__name__)

class VectorStore:
    """
    Thin wrapper around ChromaDB for storing and querying document embeddings.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.persist_dir = Path(settings.VECTOR_DB_DIR)
        
        # Ensure directory exists
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Initializing ChromaDB at {self.persist_dir}")
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        
        # Get or create the collection
        self.collection = self.client.get_or_create_collection(name="articles")

    def add_articles(
        self,
        ids: Sequence[str],
        embeddings: Sequence[list[float]],
        metadatas: Sequence[dict],
        documents: Sequence[str],
    ) -> None:
        """
        Upsert articles into the vector store.
        """
        if not ids:
            return

        try:
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=documents
            )
            logger.debug(f"Upserted {len(ids)} items to vector store.")
        except Exception as e:
            logger.error(f"Failed to upsert items to vector store: {e}")
            raise e

    def query_articles(
        self,
        embedding: list[float],
        n_results: int,
        where: Optional[Dict[str, Any]] = None,
    ) -> dict:
        """
        Query the vector store for similar articles.
        """
        try:
            return self.collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where=where
            )
        except Exception as e:
            logger.error(f"Vector store query failed: {e}")
            # Return empty structure
            return {"ids": [[]], "metadatas": [[]], "documents": [[]], "distances": [[]]}

