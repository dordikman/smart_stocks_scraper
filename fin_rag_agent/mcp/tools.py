from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, func, desc
from pydantic import BaseModel, Field

from fin_rag_agent.utils import get_logger
from fin_rag_agent.db.session import SessionLocal
from fin_rag_agent.db.models import StockORM, ArticleORM, DailyPriceORM
from fin_rag_agent.rag.rag_service import RAGService

logger = get_logger("mcp_tools")

# --- SCHEMAS ---

class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters_schema: Dict[str, Any]

class GetStrongStocksParams(BaseModel):
    sector: Optional[str] = None
    limit: int = 10
    lookback_days: int = 30

class GetInvestmentInsightsParams(BaseModel):
    question: str
    tickers: Optional[List[str]] = None
    sector: Optional[str] = None
    limit: Optional[int] = None

class CompareStocksParams(BaseModel):
    tickers: List[str]
    lookback_days: int = 30

# --- HANDLERS ---

def ping() -> Dict[str, Any]:
    """
    Simple health check.
    """
    return {
        "status": "ok",
        "message": "fin_rag_agent MCP server is running",
        "timestamp": datetime.utcnow().isoformat()
    }

def get_strong_stocks(params: dict) -> Dict[str, Any]:
    """
    Provide a list of "strong" stocks based on recent article mentions.
    """
    # Validate params
    try:
        p = GetStrongStocksParams(**params)
    except Exception as e:
        return {"error": f"Invalid parameters: {e}"}

    logger.info(f"Executing get_strong_stocks with params: {p}")

    with SessionLocal() as db:
        # Calculate cutoff date
        cutoff = datetime.utcnow() - timedelta(days=p.lookback_days)
        
        # Query: Count articles per stock since cutoff
        # We join Article -> Stock
        stmt = (
            select(
                StockORM.ticker,
                StockORM.name,
                StockORM.sector,
                func.count(ArticleORM.id).label("mention_count")
            )
            .join(ArticleORM, ArticleORM.stock_id == StockORM.id)
            .where(ArticleORM.published_at >= cutoff)
            .group_by(StockORM.id)
            .order_by(desc("mention_count"))
        )

        if p.sector:
            stmt = stmt.where(StockORM.sector == p.sector)
        
        stmt = stmt.limit(p.limit)
        
        results = db.execute(stmt).all()
        
        items = []
        for r in results:
            items.append({
                "ticker": r.ticker,
                "name": r.name,
                "sector": r.sector,
                "article_mentions": r.mention_count,
                "lookback_days": p.lookback_days
            })
            
        return {
            "items": items,
            "metadata": {
                "sector_filter": p.sector,
                "lookback_days": p.lookback_days,
                "count": len(items)
            },
            "disclaimer": "This information is for educational purposes only and does not constitute financial advice."
        }

def get_investment_insights(params: dict) -> Dict[str, Any]:
    """
    Use the RAG layer to fetch context + articles relevant to an investment question.
    """
    try:
        p = GetInvestmentInsightsParams(**params)
    except Exception as e:
        return {"error": f"Invalid parameters: {e}"}
        
    logger.info(f"Executing get_investment_insights: {p.question}")
    
    # Initialize RAG Service (will use default settings)
    rag = RAGService()
    
    # Query RAG
    result = rag.query(
        question=p.question,
        tickers=p.tickers,
        sector=p.sector,
        limit=p.limit
    )
    
    return {
        "question": result.question,
        "articles": result.articles,
        "metadata": {
            "tickers_filter": p.tickers,
            "sector_filter": p.sector,
            "retrieved_count": len(result.articles)
        },
        "disclaimer": "This information is for educational purposes only and is not financial advice."
    }

def compare_stocks(params: dict) -> Dict[str, Any]:
    """
    Provide a basic comparison of multiple tickers using data available in the DB.
    """
    try:
        p = CompareStocksParams(**params)
    except Exception as e:
        return {"error": f"Invalid parameters: {e}"}
    
    if not p.tickers:
        return {"error": "No tickers provided for comparison."}
        
    logger.info(f"Executing compare_stocks for: {p.tickers}")
    
    items = []
    cutoff = datetime.utcnow().date() - timedelta(days=p.lookback_days)
    
    with SessionLocal() as db:
        for ticker in p.tickers:
            # 1. Get Stock Info
            stock = db.execute(select(StockORM).where(StockORM.ticker == ticker)).scalar_one_or_none()
            if not stock:
                items.append({
                    "ticker": ticker,
                    "error": "Ticker not found in database"
                })
                continue
            
            # 2. Get Metrics (Price & Volume)
            # Simple logic: get avg volume and price change (last close - first open / first open)
            prices_stmt = (
                select(DailyPriceORM)
                .where(DailyPriceORM.stock_id == stock.id)
                .where(DailyPriceORM.date >= cutoff)
                .order_by(DailyPriceORM.date.asc())
            )
            prices = db.execute(prices_stmt).scalars().all()
            
            price_change_pct = None
            avg_volume = None
            
            if prices:
                first = prices[0]
                last = prices[-1]
                if first.open and last.close and first.open > 0:
                    price_change_pct = ((last.close - first.open) / first.open) * 100
                
                total_vol = sum(p.volume for p in prices if p.volume is not None)
                avg_volume = total_vol / len(prices) if len(prices) > 0 else 0
            
            # 3. Get Article Counts
            article_count_stmt = (
                select(func.count(ArticleORM.id))
                .where(ArticleORM.stock_id == stock.id)
                .where(ArticleORM.published_at >= datetime.combine(cutoff, datetime.min.time()))
            )
            article_count = db.execute(article_count_stmt).scalar() or 0
            
            items.append({
                "ticker": stock.ticker,
                "name": stock.name,
                "sector": stock.sector,
                "price_change_pct": round(price_change_pct, 2) if price_change_pct is not None else None,
                "avg_volume": int(avg_volume) if avg_volume is not None else None,
                "article_mentions": article_count
            })
            
    return {
        "items": items,
        "lookback_days": p.lookback_days,
        "disclaimer": "This information is for educational purposes only and is not financial advice."
    }

# --- REGISTRY ---

TOOLS_REGISTRY = {
    "ping": {
        "handler": ping,
        "description": "Health check to verify MCP server connectivity.",
        "schema": {}
    },
    "get_strong_stocks": {
        "handler": get_strong_stocks,
        "description": "List strong stocks based on recent news/article signals.",
        "schema": GetStrongStocksParams.model_json_schema()
    },
    "get_investment_insights": {
        "handler": get_investment_insights,
        "description": "Semantic search for investment insights using RAG.",
        "schema": GetInvestmentInsightsParams.model_json_schema()
    },
    "compare_stocks": {
        "handler": compare_stocks,
        "description": "Compare multiple stocks using stored prices and news metrics.",
        "schema": CompareStocksParams.model_json_schema()
    }
}

