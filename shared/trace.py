"""Per-request routing trace: records which branch served a query.

Every log line emitted while a trace is active carries its trace id, and each
finished trace appends one JSON line to ``route.log`` so routing can be followed
with ``tail -f``.

Routes:
    greeting    - 问候语短路, 未查任何存储
    faq_redis   - FAQ 命中 Redis 答案缓存
    faq_mysql   - FAQ 经 BM25 命中 MySQL 问答库
    llm_direct  - 分类为通用知识, 直接调用外部大模型
    rag_milvus  - Milvus 检索到文档, 携带上下文调用大模型
    rag_empty   - Milvus 未检索到文档, 无上下文调用大模型
    no_answer   - 无任何分支给出答案
"""
from __future__ import annotations

import contextvars
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Optional

ROUTE_LABELS = {
    "greeting": "问候语短路",
    "faq_redis": "FAQ·Redis缓存",
    "faq_mysql": "FAQ·MySQL(BM25)",
    "llm_direct": "外部大模型(直答)",
    "rag_milvus": "RAG·Milvus+大模型",
    "rag_empty": "RAG·Milvus无结果→大模型",
    "no_answer": "无答案",
}

_current: contextvars.ContextVar[Optional["RouteTrace"]] = contextvars.ContextVar("rag_trace", default=None)


class RouteTrace:
    def __init__(self, query: str, session_id: Optional[str], channel: str):
        self.trace_id = uuid.uuid4().hex[:8]
        self.query = query
        self.session_id = session_id or "-"
        self.channel = channel
        self.route: Optional[str] = None
        self.steps: list[dict[str, Any]] = []
        self.started = time.perf_counter()
        self.closed = False


class TraceIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        trace = _current.get()
        record.trace_id = trace.trace_id if trace else "-"
        return True


def _app_logger() -> logging.Logger:
    from shared.logger import logger

    return logger


def _route_logger() -> logging.Logger:
    from shared.logger import route_logger

    return route_logger


def start(query: str, session_id: Optional[str] = None, channel: str = "ws") -> RouteTrace:
    trace = RouteTrace(query, session_id, channel)
    _current.set(trace)
    _app_logger().info(
        "ROUTE ▶ 收到查询 [%s] session=%s query=%r", channel, trace.session_id, query
    )
    return trace


def current() -> Optional[RouteTrace]:
    return _current.get()


def step(name: str, message: str, route: Optional[str] = None, **detail: Any) -> None:
    """Record one routing decision; ``route`` marks the branch that will answer."""
    trace = _current.get()
    if trace is not None and not trace.closed:
        trace.steps.append({"step": name, **detail})
        if route:
            trace.route = route
    _app_logger().info("ROUTE ├ %s", message)


def discard(reason: str) -> None:
    """Close the trace without writing route.log (request handed to another channel)."""
    trace = _current.get()
    if trace is None or trace.closed:
        return
    trace.closed = True
    _app_logger().info("ROUTE ┄ %s", reason)


def finish(route: Optional[str] = None, **detail: Any) -> None:
    trace = _current.get()
    if trace is None or trace.closed:
        return
    trace.closed = True
    final_route = route or trace.route or "no_answer"
    elapsed_ms = int((time.perf_counter() - trace.started) * 1000)
    _app_logger().info(
        "ROUTE ■ 分支=%s 耗时=%dms", ROUTE_LABELS.get(final_route, final_route), elapsed_ms
    )
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "trace": trace.trace_id,
        "session": trace.session_id,
        "channel": trace.channel,
        "query": trace.query,
        "route": final_route,
        "route_label": ROUTE_LABELS.get(final_route, final_route),
        "elapsed_ms": elapsed_ms,
        "steps": trace.steps,
        **detail,
    }
    _route_logger().info(json.dumps(record, ensure_ascii=False, default=str))
