# Personal Quant — RAG over market sector data

A retrieval-augmented LLM that answers sector-level macro questions
("How are tech ETFs reacting to last week's CPI print?") grounded in
weekly closes, EDGAR filings, and FRED macro releases.

## Architecture

```
yfinance / EDGAR / FRED  →  ingestion.py  →  MarketDoc[]
                                                |
                                                v
                                         embed (Ollama)
                                                |
                                                v
                                         ChromaDB (on disk)
                                                ^
                                                |
                                  retriever.retrieve(query, k)
                                                |
                                                v
                                  Phase 1 LLM (Llama 3 8B)
```

## Why this fits the Edge AI Node

- Runs entirely offline once the index is built.
- Reuses Phase 1's Ollama backend — no separate LLM stack.
- Embedding model (`nomic-embed-text`, ~270 MB) coexists with Llama 3 8B in 16 GB RAM.

## Roadmap

1. Wire `ingestion.ingest_yfinance_closes` for the 11 SPDR sector ETFs.
2. Index 1 year of weekly aggregates → expect ~600 vectors.
3. Compose top-k=4 RAG prompt; benchmark vs no-retrieval baseline.
4. Add EDGAR 10-Q filings (limit to S&P 100 to keep index small).
5. Schedule weekly refresh via systemd timer.
