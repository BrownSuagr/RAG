"""Knowledge ingestion: discover category directories and process into chunks."""
import os
from collections import Counter
from typing import Iterable, List, Optional

from shared.config import config
from shared.logger import logger
from domain.rag.pipeline.document_processor import process_documents


def source_name_from_directory(directory_path: str) -> str:
    name = os.path.basename(os.path.normpath(directory_path))
    if name.endswith("_data"):
        logger.warning(
            "Directory '%s' uses legacy *_data suffix; rename to match VALID_SOURCES (e.g. general)",
            name,
        )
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
        if os.path.isdir(direct):
            paths.append(direct)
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
        if not chunks:
            logger.warning("目录 %s 未产生任何文本块 (无支持的文件或文件内容为空)", dir_path)
            continue
        per_file = Counter(os.path.basename(c.metadata.get("file_path", "")) for c in chunks)
        vector_store.add_documents(chunks)
        total += len(chunks)
        source = source_name_from_directory(dir_path)
        for file_name, n in sorted(per_file.items()):
            logger.info("向量化入库 Milvus: [%s] %s — %d 块", source, file_name, n)
        logger.info("目录 %s 完成: %d 个文件, %d 块", dir_path, len(per_file), len(chunks))
    return total