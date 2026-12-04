"""Embedding backends: local BGE-M3 (hybrid) or API dense-only."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from integrations.embedding_client import embed_texts_api
from shared.config import config
from shared.logger import logger

rag_qa_path = os.path.join(config.PROJECT_ROOT, "rag_qa")


def resolve_embedding_mode() -> str:
    mode = (config.EMBEDDING_MODE or "local").lower()
    if mode == "auto":
        if config.EMBEDDING_API_KEY and config.EMBEDDING_API_BASE_URL:
            return "api"
        return "local"
    return mode


class EmbeddingBackend:
    supports_sparse: bool = False

    def encode(self, texts: List[str]) -> Dict[str, Any]:
        raise NotImplementedError

    @property
    def dense_dim(self) -> int:
        raise NotImplementedError


class LocalHybridBGE(EmbeddingBackend):
    supports_sparse = True

    def __init__(self) -> None:
        import torch.cuda
        from milvus_model.hybrid import BGEM3EmbeddingFunction

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        m3_path = os.path.join(config.MODELS_CACHE_DIR, "bge-m3")
        if not os.path.isdir(m3_path):
            m3_path = os.path.join(rag_qa_path, "models", "bge-m3")
        logger.info("Loading local BGE-M3 from %s (device=%s)", m3_path, self.device)
        self._fn = BGEM3EmbeddingFunction(
            model_name_or_path=m3_path,
            use_fp16=(self.device == "cuda"),
            device=self.device,
        )
        self._dense_dim = int(self._fn.dim["dense"])

    @property
    def dense_dim(self) -> int:
        return self._dense_dim

    def encode(self, texts: List[str]) -> Dict[str, Any]:
        return self._fn(texts)


class ApiDenseEmbedding(EmbeddingBackend):
    supports_sparse = False

    def __init__(self) -> None:
        self._dense_dim = int(config.EMBEDDING_DENSE_DIM or 1024)

    @property
    def dense_dim(self) -> int:
        return self._dense_dim

    def encode(self, texts: List[str]) -> Dict[str, Any]:
        vectors = embed_texts_api(texts)
        if vectors and len(vectors[0]) != self._dense_dim:
            self._dense_dim = len(vectors[0])
        return {"dense": vectors, "sparse": None}


def create_embedding_backend() -> EmbeddingBackend:
    mode = resolve_embedding_mode()
    if mode == "api":
        logger.info("Using embedding API (dense-only)")
        return ApiDenseEmbedding()
    logger.info("Using local BGE-M3 embedding (hybrid sparse+dense)")
    return LocalHybridBGE()


def sparse_vector_from_row(embeddings: Dict[str, Any], index: int) -> Dict[int, float]:
    sparse = embeddings.get("sparse")
    if sparse is None:
        return {}
    row = sparse[[index]]
    out: Dict[int, float] = {}
    for idx, value in zip(row.indices, row.data):
        out[int(idx)] = float(value)
    return out