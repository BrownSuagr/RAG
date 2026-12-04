# Changelog

## 2.8.1

- M4: Rebuilt `web/` chat UI — Manus-inspired full-height layout, bubbles, bottom composer, empty-state chips, about modal.
- Split frontend into `api/`, `hooks/useChat`, and `components/*` (replaces monolithic `App.jsx` + old minimal styles).

## 2.8.0

- Added `shared/model_paths.resolve_model_subdirectory`; all local model loads use it.
- `LEGACY_MODELS_DIR` no longer defaults to `rag_qa/models` — set explicitly if needed.
- Added `integrations.llm_client.chat_stream`; integrated CLI routes streaming through `llm_client`.
- `models.manifest.json` `platform_version` → 2.8.0.

## 2.7.0

- Renamed `domain/rag/loaders/edu_*` → `doc_loader`, `pdf_loader`, `ppt_loader`, `img_loader`, `ocr`.
- Renamed splitter to `chinese_recursive_splitter.py`.
- Dropped `*_data` directory alias in ingest; folder names must match `VALID_SOURCES`.
- Removed `EDU_DOCUMENT_LOADERS_DIR` and loader/splitter `review.py` dev files.

## 2.6.1

- Removed `base/` shim; use `shared` only.
- `StrategySelector` uses `integrations.llm_client.chat_complete` (no `call_dashscope`).
- Added root `pyproject.toml` for optional `pip install -e .`.

## 2.6.0

- RAG implementation moved from `rag_qa/` to **`domain/rag/`** (`pipeline/`, `loaders/`, `splitters/`).
- Removed `rag_qa` Python package (no re-export). See `docs/MIGRATION_v2.6.0.md`.
- Model cache: prefer `MODELS_CACHE_DIR`; optional `LEGACY_MODELS_DIR` for old `rag_qa/models` path.

## 2.5.1

- Removed `mysql_qa/`; FAQ lives in `domain/faq` only.
- Removed `rag_qa/main.py`; lab assets moved to `tools/rag-lab/`.
- Sample FAQ → `samples/faq/`; sample docs → `samples/knowledge/general/`.
- Default env: `MILVUS_COLLECTION_NAME=rag_kb_v1`, `VALID_SOURCES=biology,finance,law,general`.
- See `docs/MIGRATION_v2.5.1.md` for reindex and Redis FAQ cache steps.

## 2.5.0-m3-dev

- Added `integrations/` (LLM, classifier API, rerank API, OCR API/local).
- `QueryClassifierFacade`; retrieval strategy gated by config flags.
- `web/` React + Vite chat UI; Docker multi-stage `rag-web` build.
- OCR loaders use `integrations.ocr_client`.
- `domain/faq` implementation; `mysql_qa` re-exports for compatibility.
- `integrations/embedding_provider` + dense-only Milvus when `embedding.mode=api`.
- `scripts/seed_faq.py` and `deploy.sh --seed`.
- Config via `.env` / `.env.production`; remove legacy `static/`, `old_main.py`, `new_main.py`, duplicate RAG entry.