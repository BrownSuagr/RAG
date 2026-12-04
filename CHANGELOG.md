# Changelog

## 2.5.0-m3-dev

- Added `integrations/` (LLM, classifier API, rerank API, OCR API/local).
- `QueryClassifierFacade`; retrieval strategy gated by config flags.
- `web/` React + Vite chat UI; Docker multi-stage `rag-web` build.
- OCR loaders use `integrations.ocr_client`.
- `domain/faq` implementation; `mysql_qa` re-exports for compatibility.
- `integrations/embedding_provider` + dense-only Milvus when `embedding.mode=api`.
- `scripts/seed_faq.py` and `deploy.sh --seed`.
- Config via `.env` / `.env.production`; remove legacy `static/`, `old_main.py`, `new_main.py`, duplicate RAG entry.