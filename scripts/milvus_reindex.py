#!/usr/bin/env python3
"""Index knowledge files from domain/knowledge/data/<source>/ into Milvus."""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from domain.knowledge.ingest import ensure_knowledge_source_dirs, ingest_all_sources
from shared.config import config
from shared.logger import logger
from domain.rag.pipeline.vector_store import VectorStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Reindex knowledge directories into Milvus")
    parser.add_argument("--all-sources", action="store_true", help="Index all configured sources")
    parser.add_argument("--source", action="append", dest="sources", help="Single source name (repeatable)")
    parser.add_argument("--knowledge-root", default=None, help="Override knowledge data root")
    parser.add_argument("--list", action="store_true", help="Only list documents already vectorized in Milvus")
    args = parser.parse_args()

    vector_store = VectorStore(
        collection_name=config.MILVUS_COLLECTION_NAME,
        host=config.MILVUS_HOST,
        port=config.MILVUS_PORT,
        database=config.MILVUS_DATABASE_NAME,
    )
    if args.list:
        vector_store.log_inventory()
        return 0

    ensure_knowledge_source_dirs()
    root = args.knowledge_root or config.KNOWLEDGE_DATA_DIR
    logger.info("Knowledge root: %s", root)

    sources = None
    if args.sources:
        sources = args.sources
    elif not args.all_sources:
        sources = config.VALID_SOURCES

    total = ingest_all_sources(vector_store, knowledge_root=root, sources=sources)
    logger.info("Reindex complete: %s chunks", total)
    vector_store.log_inventory()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())