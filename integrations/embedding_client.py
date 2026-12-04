"""Embedding API client (local vector_store still uses BGEM3 until dense-only refactor)."""
from typing import List

from integrations.openai_compat import make_client
from shared.config import config


def embed_texts_api(texts: List[str]) -> List[List[float]]:
    client = make_client(api_key=config.EMBEDDING_API_KEY or None, base_url=config.EMBEDDING_API_BASE_URL or None)
    model = config.EMBEDDING_API_MODEL
    response = client.embeddings.create(model=model, input=texts)
    return [item.embedding for item in sorted(response.data, key=lambda x: x.index)]