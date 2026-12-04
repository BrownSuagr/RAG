"""Compatibility shim — prefer `domain.faq`."""
from domain.faq import BM25Search, MySQLClient, RedisClient

__all__ = ["BM25Search", "MySQLClient", "RedisClient"]