# Migration to v2.5.0

1. Copy `config/config.ini.example` → `config.ini` and merge your secrets.  
2. Move knowledge files to `data/knowledge/<category>/` (folder name = `valid_sources` entry).  
3. Remove tracked model weights: keep `rag_qa/models` empty; run `python scripts/download_models.py`.  
4. Milvus collection rename `edurag_final` → `rag_kb_v1` or reindex into new collection.  
5. Start API with `uvicorn apps.api.main:app` (or `app:app` shim).  
6. Production: `./deploy/deploy.sh --init-data-dirs --pull-models all`