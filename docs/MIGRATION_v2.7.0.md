# Migration to v2.7.0

## Loader / splitter module names

| Old module | New module |
|------------|------------|
| `edu_docloader` | `doc_loader` |
| `edu_pdfloader` | `pdf_loader` |
| `edu_pptloader` | `ppt_loader` |
| `edu_imgloader` | `img_loader` |
| `edu_ocr` | `ocr` |
| `edu_chinese_recursive_text_splitter` | `chinese_recursive_splitter` |

Public imports stay the same:

```python
from domain.rag.loaders import OCRPDFLoader, OCRDOCLoader, ...
from domain.rag.splitters import ChineseRecursiveTextSplitter
```

## Knowledge directories

- Folder name **must** match `VALID_SOURCES` (`biology`, `finance`, `law`, `general`).
- **`{source}_data` legacy paths are no longer resolved** in `domain/knowledge/ingest.py`.
- Rename e.g. `ai_data` → `general` (or your configured source) under `data/knowledge/`.

## Config

- Removed `EDU_DOCUMENT_LOADERS_DIR`; use `DOCUMENT_LOADERS_DIR` / `domain/rag/loaders` only.