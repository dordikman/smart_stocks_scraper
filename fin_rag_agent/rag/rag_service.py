from __future__ import annotations
import time

from typing import Any, Sequence, Optional, List
from dataclasses import dataclass, field

from sqlalchemy.orm import Session
from sqlalchemy import select

from fin_rag_agent.config.settings import Settings, settings as global_settings
from fin_rag_agent.db.session import SessionLocal
from fin_rag_agent.db.models import ArticleORM
from fin_rag_agent.rag.embeddings import EmbeddingClient
from fin_rag_agent.rag.vector_store import VectorStore
from fin_rag_agent.utils.logging import get_logger

logger = get_logger(__name__)

@dataclass
class RAGResult:
    """
    Result of a RAG query for investment insights.
    """
    question: str
    articles: List[dict[str, Any]]
    debug_metadata: Optional[dict[str, Any]] = None


class RAGService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or global_settings
        
        self.embedding_client = EmbeddingClient(
            model=self.settings.EMBEDDING_MODEL,
            api_key=self.settings.EMBEDDING_API_KEY,
            api_base_url=self.settings.EMBEDDING_API_BASE_URL
        )
        
        self.vector_store = VectorStore(self.settings)

    def index_all_articles(self, *, batch_size: int = 1) -> int:
        """
        Load articles from the DB, compute embeddings, and upsert into the vector store.
        Returns the number of indexed articles.
        
        Lowered default batch_size to 1 to avoid strict free tier rate limits.
        """
        total_indexed = 0
        
        with SessionLocal() as db:
            # Naive iteration - for very large DBs, use pagination/cursor
            stmt = select(ArticleORM)
            result = db.execute(stmt)
            articles = result.scalars().all()
            
            if not articles:
                logger.info("No articles found in DB to index.")
                return 0

            logger.info(f"Found {len(articles)} articles. Starting indexing...")

            batch_ids = []
            batch_texts = []
            batch_metadatas = []

            for article in articles:
                # Construct document text (prefer summary, fall back to full_text)
                text_content = article.summary or article.full_text
                if not text_content or len(text_content.strip()) < 10:
                    continue

                # Prepare metadata
                ticker = article.stock.ticker if article.stock else None
                meta = {
                    "source": article.source,
                    "published_at": article.published_at.isoformat() if article.published_at else "",
                    "url": article.url or "",
                }
                # Chroma filter doesn't like None values, only store if exists
                if ticker:
                    meta["ticker"] = ticker

                batch_ids.append(str(article.id))
                batch_texts.append(text_content)
                batch_metadatas.append(meta)

                if len(batch_ids) >= batch_size:
                    self._process_batch(batch_ids, batch_texts, batch_metadatas)
                    total_indexed += len(batch_ids)
                    batch_ids = []
                    batch_texts = []
                    batch_metadatas = []
                    # Strict Rate limit protection: sleep 2s between single requests
                    time.sleep(2.0)

            # Process remaining
            if batch_ids:
                self._process_batch(batch_ids, batch_texts, batch_metadatas)
                total_indexed += len(batch_ids)

        logger.info(f"Indexing complete. Total articles indexed: {total_indexed}")
        return total_indexed

    def _process_batch(self, ids: list[str], texts: list[str], metadatas: list[dict]) -> None:
        """Helper to embed and upsert a batch."""
        embeddings = self.embedding_client.embed_many(texts)
        self.vector_store.add_articles(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=texts
        )

    def query(
        self,
        question: str,
        *,
        tickers: list[str] | None = None,
        sector: str | None = None,
        limit: int | None = None,
    ) -> RAGResult:
        """
        Perform a semantic RAG query over the articles collection.
        """
        limit = limit or self.settings.RAG_MAX_CONTEXT_ITEMS
        
        # 1. Embed question
        q_embedding = self.embedding_client.embed_text(question)
        
        # 2. Build filters
        where = {}
        if tickers:
            # Chroma currently supports basic ops. 
            # If multiple tickers, we might need $in operator or loop. 
            # For simplicity in this phase, assume single filter or just first ticker.
            # Or use $in if supported by installed chroma version (recent ones do).
            if len(tickers) == 1:
                where["ticker"] = tickers[0]
            else:
                 where["ticker"] = {"$in": tickers}

        # (Sector not currently stored in metadata in this impl, but could be added)
        
        # 3. Query Vector Store
        results = self.vector_store.query_articles(
            embedding=q_embedding,
            n_results=limit,
            where=where or None
        )
        
        # results structure: {'ids': [['1', '2']], 'metadatas': [[...]], ...}
        retrieved_ids = results.get("ids", [[]])[0]
        retrieved_metas = results.get("metadatas", [[]])[0]
        
        # 4. Hydrate from DB (optional, but good for consistent fresh data)
        # Since we have metadata, we can construct the response directly from it for speed,
        # but fetching from DB gives full context if needed.
        # For Phase 4, let's trust metadata + maybe minimal DB fetch if needed.
        # Actually, let's just return what we found in metadata + doc text to be fast.
        
        articles_out = []
        for rid, meta, doc in zip(retrieved_ids, retrieved_metas, results.get("documents", [[]])[0]):
            articles_out.append({
                "id": rid,
                "summary": doc,  # The vector store doc is effectively the summary/content
                "title": meta.get("title", "Unknown Title"), # We didn't store title in metadata, oops. Let's add it or fetch from DB.
                # Let's fetch from DB to get full clean object
                "source": meta.get("source"),
                "url": meta.get("url"),
                "published_at": meta.get("published_at"),
                "ticker": meta.get("ticker")
            })
        
        # If we want titles properly, we should probably fetch by IDs from DB.
        # Let's do a quick DB fetch to be robust.
        if retrieved_ids:
            with SessionLocal() as db:
                # Cast ids to int
                int_ids = [int(x) for x in retrieved_ids]
                stmt = select(ArticleORM).where(ArticleORM.id.in_(int_ids))
                db_articles = db.execute(stmt).scalars().all()
                
                # Map back to preserve rank order from vector search
                article_map = {str(a.id): a for a in db_articles}
                
                articles_out = []
                for rid in retrieved_ids:
                    if rid in article_map:
                        a = article_map[rid]
                        articles_out.append({
                            "id": a.id,
                            "title": a.title,
                            "source": a.source,
                            "published_at": a.published_at.isoformat() if a.published_at else None,
                            "url": a.url,
                            "summary": a.summary,
                            "ticker": a.stock.ticker if a.stock else None
                        })

        return RAGResult(
            question=question,
            articles=articles_out,
            debug_metadata={"raw_results": results}
        )
