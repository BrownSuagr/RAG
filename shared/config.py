"""Application configuration (v2.5+). Load .env / .env.production; env overrides config.ini."""
from __future__ import annotations

import ast
import configparser
import os


def _project_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _running_in_container() -> bool:
    if os.path.isfile("/.dockerenv"):
        return True
    if os.getenv("KUBERNETES_SERVICE_HOST"):
        return True
    return False


def _load_dotenv_files() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    root = _project_root()
    load_dotenv(os.path.join(root, ".env"), override=False)
    # Production file overrides local .env on bare metal; in Docker, Compose/K8s env wins.
    prod = os.path.join(root, ".env.production")
    if os.path.isfile(prod):
        load_dotenv(prod, override=not _running_in_container())


_load_dotenv_files()


def _parse_sources(raw: str) -> list:
    raw = raw.strip()
    try:
        value = ast.literal_eval(raw)
        if isinstance(value, list):
            return [str(x) for x in value]
    except (SyntaxError, ValueError):
        pass
    return [s.strip() for s in raw.split(",") if s.strip()]


def _env_int(name: str, fallback: int) -> int:
    raw = os.getenv(name, "").strip()
    if raw:
        return int(raw)
    return fallback


class Config:
    def __init__(self, config_file: str | None = None):
        self.PROJECT_ROOT = _project_root()
        self.config = configparser.ConfigParser(interpolation=configparser.ExtendedInterpolation())

        if config_file is None:
            config_file = os.path.join(self.PROJECT_ROOT, "config.ini")
        if os.path.isfile(config_file):
            self.config.read(config_file, encoding="utf-8")

        profile = os.getenv("RAG_PROFILE", "").strip()
        if profile:
            profile_path = os.path.join(self.PROJECT_ROOT, "config", "profiles", f"{profile}.ini")
            if os.path.isfile(profile_path):
                self.config.read(profile_path, encoding="utf-8")

        self.LOG_DIR = os.getenv("RAG_LOGS_DIR", os.path.join(self.PROJECT_ROOT, "data", "logs"))
        self.FAQ_DATA_DIR = os.getenv(
            "RAG_FAQ_DATA_DIR",
            self.config.get("data", "faq_data_dir", fallback=os.path.join(self.PROJECT_ROOT, "data", "faq")),
        )
        self.KNOWLEDGE_DATA_DIR = os.getenv(
            "RAG_KNOWLEDGE_DATA_DIR",
            self.config.get(
                "app",
                "knowledge_data_dir",
                fallback=os.path.join(self.PROJECT_ROOT, "domain", "knowledge", "data"),
            ),
        )

        models_cache = os.getenv("MODELS_CACHE_DIR", "")
        if not models_cache:
            models_cache = self.config.get(
                "models", "cache_dir", fallback=os.path.join(self.PROJECT_ROOT, "var", "models")
            )
        self.MODELS_CACHE_DIR = models_cache
        self.MODELS_DIR = self.MODELS_CACHE_DIR

        self.LEGACY_MODELS_DIR = os.getenv("LEGACY_MODELS_DIR", "").strip()
        self.DOCUMENT_LOADERS_DIR = os.path.join(self.PROJECT_ROOT, "domain", "rag", "loaders")
        self.DATA_DIR = self.KNOWLEDGE_DATA_DIR

        self.APP_NAME = os.getenv("APP_NAME", self.config.get("app", "app_name", fallback="Integrated RAG Platform"))

        self.MYSQL_HOST = os.getenv("MYSQL_HOST", self.config.get("mysql", "host", fallback="localhost"))
        self.MYSQL_USER = os.getenv("MYSQL_USER", self.config.get("mysql", "user", fallback="root"))
        self.MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", self.config.get("mysql", "password", fallback="123456"))
        self.MYSQL_DATABASE = os.getenv(
            "MYSQL_DATABASE", self.config.get("mysql", "database", fallback="subjects_kg")
        )

        self.REDIS_HOST = os.getenv("REDIS_HOST", self.config.get("redis", "host", fallback="localhost"))
        self.REDIS_PORT = int(os.getenv("REDIS_PORT", self.config.get("redis", "port", fallback="6379")))
        self.REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", self.config.get("redis", "password", fallback="1234"))
        self.REDIS_DB = int(os.getenv("REDIS_DB", self.config.get("redis", "db", fallback="0")))

        self.MILVUS_HOST = os.getenv("MILVUS_HOST", self.config.get("milvus", "host", fallback="localhost"))
        self.MILVUS_PORT = os.getenv("MILVUS_PORT", self.config.get("milvus", "port", fallback="19530"))
        self.MILVUS_DATABASE_NAME = os.getenv(
            "MILVUS_DATABASE_NAME", self.config.get("milvus", "database_name", fallback="rag")
        )
        self.MILVUS_COLLECTION_NAME = os.getenv(
            "MILVUS_COLLECTION_NAME", self.config.get("milvus", "collection_name", fallback="rag_kb_v1")
        )

        self.LLM_MODEL = os.getenv("LLM_MODEL", self.config.get("llm", "model", fallback="deepseek-chat"))
        self.LLM_BASE_URL = os.getenv(
            "LLM_BASE_URL",
            self.config.get(
                "llm",
                "base_url",
                fallback=self.config.get("llm", "dashscope_base_url", fallback="https://api.deepseek.com"),
            ),
        )
        self.LLM_API_KEY = os.getenv(
            "LLM_API_KEY",
            os.getenv(
                "DEEPSEEK_API_KEY",
                os.getenv(
                    "DASHSCOPE_API_KEY",
                    self.config.get(
                        "llm", "api_key", fallback=self.config.get("llm", "dashscope_api_key", fallback="")
                    ),
                ),
            ),
        )
        self.DASHSCOPE_API_KEY = self.LLM_API_KEY
        self.DASHSCOPE_BASE_URL = self.LLM_BASE_URL

        self.PARENT_CHUNK_SIZE = _env_int(
            "PARENT_CHUNK_SIZE", self.config.getint("retrieval", "parent_chunk_size", fallback=1200)
        )
        self.CHILD_CHUNK_SIZE = _env_int(
            "CHILD_CHUNK_SIZE", self.config.getint("retrieval", "child_chunk_size", fallback=300)
        )
        self.CHUNK_OVERLAP = _env_int(
            "CHUNK_OVERLAP", self.config.getint("retrieval", "chunk_overlap", fallback=50)
        )
        self.RETRIEVAL_K = _env_int("RETRIEVAL_K", self.config.getint("retrieval", "retrieval_k", fallback=5))
        self.CANDIDATE_M = _env_int("CANDIDATE_M", self.config.getint("retrieval", "candidate_m", fallback=2))

        vs_env = os.getenv("VALID_SOURCES", "").strip()
        if vs_env:
            self.VALID_SOURCES = _parse_sources(vs_env)
        else:
            self.VALID_SOURCES = _parse_sources(
                self.config.get("app", "valid_sources", fallback='["biology", "finance", "law", "general"]')
            )

        self.AUTO_CREATE_SOURCE_DIRS = self.config.getboolean("app", "auto_create_source_dirs", fallback=True)
        self.CUSTOMER_SERVICE_PHONE = os.getenv(
            "CUSTOMER_SERVICE_PHONE",
            self.config.get("app", "customer_service_phone", fallback="4000000000"),
        )

        self.DEFAULT_RETRIEVAL_STRATEGY = os.getenv(
            "DEFAULT_RETRIEVAL_STRATEGY",
            self.config.get("app", "default_retrieval_strategy", fallback="direct"),
        )
        self.ENABLE_HYDE = self.config.getboolean("app", "enable_hyde", fallback=False)
        self.ENABLE_SUBQUERY = self.config.getboolean("app", "enable_subquery", fallback=False)
        self.ENABLE_BACKTRACKING = self.config.getboolean("app", "enable_backtracking", fallback=False)

        self.CLASSIFIER_MODE = os.getenv("CLASSIFIER_MODE", self.config.get("classifier", "mode", fallback="api"))

        self.EMBEDDING_MODE = os.getenv(
            "EMBEDDING_MODE", self.config.get("embedding", "mode", fallback="local")
        )
        self.EMBEDDING_API_BASE_URL = os.getenv(
            "EMBEDDING_API_BASE_URL",
            self.config.get("embedding", "api_base_url", fallback=""),
        )
        self.EMBEDDING_API_KEY = os.getenv(
            "EMBEDDING_API_KEY", self.config.get("embedding", "api_key", fallback="")
        )
        self.EMBEDDING_API_MODEL = os.getenv(
            "EMBEDDING_API_MODEL", self.config.get("embedding", "api_model", fallback="bge-m3")
        )
        self.EMBEDDING_LOCAL_SERVICE_URL = os.getenv(
            "EMBEDDING_LOCAL_SERVICE_URL",
            self.config.get("embedding", "local_service_url", fallback=""),
        )
        self.EMBEDDING_DENSE_DIM = int(
            os.getenv(
                "EMBEDDING_DENSE_DIM",
                self.config.get("embedding", "dense_dim", fallback=1024),
            )
        )
        self.EMBEDDING_SUPPORTS_SPARSE = self.config.getboolean(
            "embedding", "supports_sparse", fallback=True
        )

        self.RERANK_MODE = os.getenv("RERANK_MODE", self.config.get("rerank", "mode", fallback="local"))
        self.RERANK_API_BASE_URL = os.getenv(
            "RERANK_API_BASE_URL", self.config.get("rerank", "api_base_url", fallback="")
        )
        self.RERANK_API_KEY = os.getenv(
            "RERANK_API_KEY", self.config.get("rerank", "api_key", fallback="")
        )
        self.RERANK_API_MODEL = os.getenv(
            "RERANK_API_MODEL", self.config.get("rerank", "api_model", fallback="bge-reranker-large")
        )
        self.RERANK_CANDIDATES_TOP_N = _env_int(
            "RERANK_CANDIDATES_TOP_N", self.config.getint("rerank", "candidates_top_n", fallback=20)
        )

        self.OCR_MODE = os.getenv("OCR_MODE", self.config.get("ocr", "mode", fallback="local"))
        self.OCR_API_BASE_URL = os.getenv(
            "OCR_API_BASE_URL", self.config.get("ocr", "api_base_url", fallback="")
        )
        self.OCR_API_KEY = os.getenv("OCR_API_KEY", self.config.get("ocr", "api_key", fallback=""))
        self.OCR_API_MODEL = os.getenv(
            "OCR_API_MODEL", self.config.get("ocr", "api_model", fallback="")
        )

        self.LOG_FILE = os.path.join(self.LOG_DIR, "app.log")


config = Config()