"""Market data ingestion for the Personal Quant RAG pipeline.

Sources (start narrow, expand later):
    - Sector ETF closing prices via yfinance (XLK, XLF, XLE, XLV, …)
    - SEC EDGAR 10-K/10-Q filings (sector aggregates)
    - Federal Reserve macro releases (FRED)

Each document is normalised into a `MarketDoc` with metadata used at
retrieval time (sector, date, source).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class MarketDoc:
    doc_id: str
    sector: str
    source: str  # 'yfinance', 'edgar', 'fred', ...
    as_of: date
    text: str


def ingest_yfinance_closes(
    tickers: list[str], start: date, end: date
) -> list[MarketDoc]:
    """Stub — fetch daily closes and convert each row to a MarketDoc.

    Implementation note: keep one MarketDoc per (ticker, week) so the chunks
    are retrieval-friendly. Daily granularity creates too many vectors.
    """
    raise NotImplementedError("Wire yfinance + chunker before first run.")


def ingest_edgar_filings(cik_list: list[str]) -> list[MarketDoc]:
    """Stub — pull EDGAR 10-K/10-Q text via sec-edgar-downloader."""
    raise NotImplementedError
