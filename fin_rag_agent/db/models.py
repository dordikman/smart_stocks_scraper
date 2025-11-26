from __future__ import annotations

from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Date, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, Mapped, mapped_column

from .session import Base

# --- ORM MODELS ---

class StockORM(Base):
    __tablename__ = "stocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    sector: Mapped[Optional[str]] = mapped_column(String(255))
    country: Mapped[Optional[str]] = mapped_column(String(255))

    prices: Mapped[List["DailyPriceORM"]] = relationship("DailyPriceORM", back_populates="stock")
    articles: Mapped[List["ArticleORM"]] = relationship("ArticleORM", back_populates="stock")


class DailyPriceORM(Base):
    __tablename__ = "daily_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True)
    open: Mapped[Optional[float]] = mapped_column(Float)
    close: Mapped[Optional[float]] = mapped_column(Float)
    high: Mapped[Optional[float]] = mapped_column(Float)
    low: Mapped[Optional[float]] = mapped_column(Float)
    volume: Mapped[Optional[float]] = mapped_column(Float)

    stock: Mapped["StockORM"] = relationship("StockORM", back_populates="prices")


class ArticleORM(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    stock_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stocks.id"))
    source: Mapped[str] = mapped_column(String(255), index=True)
    title: Mapped[Optional[str]] = mapped_column(String(512))
    url: Mapped[Optional[str]] = mapped_column(String(2048))
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    full_text: Mapped[Optional[str]] = mapped_column(Text)

    stock: Mapped[Optional["StockORM"]] = relationship("StockORM", back_populates="articles")

# --- PYDANTIC MODELS ---
# Kept for API/MCP data exchange compatibility

class Stock(BaseModel):
    """
    Represents a stock/company entity.
    """
    ticker: str = Field(..., description="The unique ticker symbol (e.g. AAPL)")
    name: str = Field(..., description="The full company name")
    sector: Optional[str] = Field(None, description="The business sector")
    country: Optional[str] = Field(None, description="Country of domicile")
    
    class Config:
        from_attributes = True

class DailyPrice(BaseModel):
    """
    Represents daily market data for a stock.
    """
    ticker: str
    date: datetime
    open_price: float
    close_price: float
    high_price: float
    low_price: float
    volume: int
    
    class Config:
        from_attributes = True

class Article(BaseModel):
    """
    Represents a news article or investment insight.
    """
    title: str
    url: str
    published_at: datetime
    summary: Optional[str] = None
    full_text: Optional[str] = None
    source: str
    related_tickers: list[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True
