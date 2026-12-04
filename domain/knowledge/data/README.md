# Knowledge documents (by category)

Place files under **one folder per channel** (matches `valid_sources` and Milvus `source`):

```text
domain/knowledge/data/
├── biology/
├── finance/
└── law/
```

**Docker:** this path is a **volume mount** from the host (`data/knowledge`). Upload files on the host, then reindex:

```bash
./deploy/deploy.sh --reindex
# or
python scripts/milvus_reindex.py --all-sources
```

Supported types: `.pdf`, `.docx`, `.ppt`, `.pptx`, `.txt`, `.md`, `.jpg`, `.png` (see `document_processor.py`).