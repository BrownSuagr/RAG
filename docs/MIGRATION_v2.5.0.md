# Migration to v2.5.0

1. **Configuration:** copy [`.env.example`](../.env.example) → `.env` (local). For Docker copy [`.env.production.example`](../.env.production.example) → `.env.production`. Root `config.ini` is **deprecated**; `shared/config.py` loads `.env` then `.env.production` (override).
2. Move knowledge files to `data/knowledge/<category>/` (folder name = `VALID_SOURCES` entry).
3. Keep model weights out of Git; run `python scripts/download_models.py` (local cache may stay under `rag_qa/models/`).
4. Milvus: set `MILVUS_COLLECTION_NAME` in `.env`; reindex if schema/mode changes (`embedding.mode=api` is dense-only).
5. Start API: `uvicorn apps.api.main:app` (or `app:app`). UI: `rag-web` / `cd web && npm run dev`.
6. Production: `./deploy/deploy.sh --init-data-dirs --pull-models all`