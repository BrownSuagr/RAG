# Migration to v2.6.0

## Import changes (no `rag_qa` package)

| Before | After |
|--------|--------|
| `from rag_qa import RAGSystem, VectorStore` | `from domain.rag import RAGSystem, VectorStore` |
| `from rag_qa.core.document_processor import process_documents` | `from domain.rag.pipeline.document_processor import process_documents` |
| `from rag_qa.core.vector_store import VectorStore` | `from domain.rag.pipeline.vector_store import VectorStore` |

## Model weights

- Use **`MODELS_CACHE_DIR`** (`var/models` or `data/models`).
- If weights remain under **`rag_qa/models/`** on disk, they still work via **`LEGACY_MODELS_DIR`** fallback until you copy them:

```powershell
Copy-Item -Recurse rag_qa\models\* var\models\ -Force
```

- Optional: set `LEGACY_MODELS_DIR=` empty after migration.

## Reindex

No schema change required for this migration alone; run reindex only if you changed collection or sources per v2.5.1.