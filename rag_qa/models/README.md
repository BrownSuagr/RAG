# Model weights (not in Git)

Large checkpoints are **not committed**. Download after clone:

```bash
python scripts/download_models.py --cache var/models
# production
./deploy/deploy.sh --pull-models
```

Cache layout (examples):

- `bge-m3/` — embedding (current hybrid Milvus pipeline)
- `bge-reranker-large/` — reranker
- `bert_query_classifier/` — only if `classifier.mode=local`

See `config/models.manifest.json`.