# Migration to v2.5.1

## Configuration (D2 + D3)

1. Update `.env` / `.env.production` from [`.env.example`](../.env.example):
   - `MILVUS_DATABASE_NAME=rag`
   - `MILVUS_COLLECTION_NAME=rag_kb_v1`
   - `VALID_SOURCES=biology,finance,law,general`
2. Stop using `edurag_final`, `itcast`, and `ai,java,test,ops,bigdata` unless you intentionally keep a legacy stack.

## Knowledge files

```bash
# Copy repo samples into runtime mount paths
cp -r samples/knowledge/general/* data/knowledge/general/
```

Create empty category dirs: `biology`, `finance`, `law` as needed (`./deploy/deploy.sh --init-data-dirs`).

## Milvus

1. Optional backup of old collection `edurag_final`.
2. Full reindex:

```bash
python scripts/milvus_reindex.py --all-sources
```

## FAQ

- Import sample: `python scripts/seed_faq.py --csv samples/faq/JP学科知识问答.csv`
- After category changes, flush Redis keys `qa_*` and `answer:*` if BM25 behaves oddly.

## Removed paths

- `mysql_qa/` — use `domain.faq` only.
- `rag_qa/main.py` — use `scripts/milvus_reindex.py`, `apps.cli.integrated`, or API.
- `rag_qa/data/ai_data` — samples under `samples/knowledge/general/`.