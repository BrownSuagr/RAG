import os

from domain.knowledge.ingest import ensure_knowledge_source_dirs
from shared.config import config


def on_startup() -> None:
    os.makedirs(config.LOG_DIR, exist_ok=True)
    os.makedirs(config.MODELS_CACHE_DIR, exist_ok=True)
    os.makedirs(config.FAQ_DATA_DIR, exist_ok=True)
    ensure_knowledge_source_dirs()