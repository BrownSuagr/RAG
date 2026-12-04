"""Knowledge ingestion: discover category directories and process into chunks."""
import os
from typing import Iterable, List, Optional

from shared.config import config
from shared.logger import logger
from domain.rag.pipeline.document_processor import process_documents


def source_name_from_directory(directory_path: str) -> str:
    name = os.path.basename(os.path.normpath(directory_path))
    if name.endswith("_data"):
        return name[: -len("_data")]
    return name


def list_source_directories(knowledge_root: str | None = None) -> List[str]:
    root = knowledge_root or config.KNOWLEDGE_DATA_DIR
    if not os.path.isdir(root):
        return []
    dirs: List[str] = []
    for entry in sorted(os.listdir(root)):
        if entry.startswith("."):
            continue
        path = os.path.join(root, entry)
        if os.path.isdir(path):
            dirs.append(path)
    return dirs


def resolve_sources_to_process(
    knowledge_root: str | None = None,
    sources: Optional[Iterable[str]] = None,
) -> List[str]:
    root = knowledge_root or config.KNOWLEDGE_DATA_DIR
    configured = list(sources) if sources is not None else list(config.VALID_SOURCES)
    paths: List[str] = []
    for source in configured:
        direct = os.path.join(root, source)
        legacy = os.path.join(root, f"{source}_data")
        if os.path.isdir(direct):
            paths.append(direct)
        elif os.path.isdir(legacy):
            paths.append(legacy)
            logger.warning("Using legacy directory name %s (prefer %s)", legacy, direct)
        else:
            logger.warning("Knowledge directory missing for source '%s': %s", source, direct)
    if not paths and not configured:
        paths = list_source_directories(root)
    return paths


def ensure_knowledge_source_dirs() -> None:
    if not config.AUTO_CREATE_SOURCE_DIRS:
        return
    os.makedirs(config.KNOWLEDGE_DATA_DIR, exist_ok=True)
    for source in config.VALID_SOURCES:
        os.makedirs(os.path.join(config.KNOWLEDGE_DATA_DIR, source), exist_ok=True)


def ingest_all_sources(
    vector_store,
    knowledge_root: str | None = None,
    sources: Optional[Iterable[str]] = None,
) -> int:
    """Load and index all configured (or discovered) source directories."""
    total = 0
    for dir_path in resolve_sources_to_process(knowledge_root, sources):
        logger.info("Indexing knowledge directory: %s", dir_path)
        chunks = process_documents(
            dir_path,
            config.PARENT_CHUNK_SIZE,
            config.CHILD_CHUNK_SIZE,
            config.CHUNK_OVERLAP,
        )
        if chunks:
            vector_store.add_documents(chunks)
            total += len(chunks)
            logger.info("Indexed %s chunks from %s", len(chunks), dir_path)
    return total