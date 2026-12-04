"""Resolve local model directories under MODELS_CACHE_DIR."""
from __future__ import annotations

import os

from shared.config import config
from shared.logger import logger


def resolve_model_subdirectory(name: str) -> str:
    """Return path to model subfolder; prefers MODELS_CACHE_DIR, optional LEGACY_MODELS_DIR."""
    primary = os.path.join(config.MODELS_CACHE_DIR, name)
    if os.path.isdir(primary):
        return primary
    legacy_root = (config.LEGACY_MODELS_DIR or "").strip()
    if legacy_root:
        legacy = os.path.join(legacy_root, name)
        if os.path.isdir(legacy):
            logger.warning(
                "Model '%s' loaded from LEGACY_MODELS_DIR (%s); prefer MODELS_CACHE_DIR",
                name,
                legacy_root,
            )
            return legacy
    return primary