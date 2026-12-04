"""Rerank via HTTP API (OpenAI-compatible gateways with /rerank) or skip when off."""
from typing import List, Tuple

import requests

from shared.config import config
from shared.logger import logger


def rerank_api(query: str, documents: List[str], top_n: int) -> List[Tuple[int, float]]:
    url = (config.RERANK_API_BASE_URL or "").rstrip("/")
    if not url:
        raise ValueError("RERANK_API_BASE_URL not set")
    endpoint = f"{url}/rerank" if not url.endswith("/rerank") else url
    headers = {"Authorization": f"Bearer {config.RERANK_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": config.RERANK_API_MODEL,
        "query": query,
        "documents": documents,
        "top_n": top_n,
        "return_documents": False,
    }
    resp = requests.post(endpoint, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    return [(int(r["index"]), float(r["relevance_score"])) for r in results]


def should_use_local_reranker() -> bool:
    return config.RERANK_MODE not in ("off", "api")