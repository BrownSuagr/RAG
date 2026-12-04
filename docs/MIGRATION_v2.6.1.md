# Migration to v2.6.1

## Removed `base/` package

Use **`shared.config`** and **`shared.logger`** only:

```python
from shared.config import config
from shared.logger import logger
```

## LLM calls

Strategy selection and other non-stream paths use **`integrations.llm_client.chat_complete`**.  
Streaming answers remain via `IntegratedQASystem.call_llm` (OpenAI client in `apps/cli/integrated.py`).

## Optional editable install

```bash
pip install -e .
```

Scripts under `scripts/` still prepend project root to `sys.path` when run directly.