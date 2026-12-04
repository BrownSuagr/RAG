# Migration v2.8.0

## Summary

- **`shared/model_paths.resolve_model_subdirectory`**: single place to resolve weights under `MODELS_CACHE_DIR`, with optional one-release warning fallback via **`LEGACY_MODELS_DIR`**.
- **`LEGACY_MODELS_DIR`** default is **empty** (no automatic `rag_qa/models` path).
- **`integrations.llm_client.chat_stream`**: streaming LLM; **`IntegratedQASystem.call_llm`** uses it (no direct `OpenAI` client in CLI).
- **`config/models.manifest.json`**: `platform_version` → **2.8.0**.

## Actions

1. Ensure models live under **`MODELS_CACHE_DIR`** (e.g. `var/models/bge-m3`, …). Run `python scripts/download_models.py` if needed.
2. If weights are still only under **`rag_qa/models/`** on disk, either copy them to `MODELS_CACHE_DIR` **or** set in `.env`:
   ```env
   LEGACY_MODELS_DIR=D:\workplace\RAG\rag_qa\models
   ```
   (Use your actual path; remove this after copy.)
3. No Milvus reindex required for this release unless you change embedding paths or models.

## Rollback

Revert to tag `v2.7.0`; previous implicit `rag_qa/models` fallback returns via older `shared/config.py`.