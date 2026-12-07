"""FastAPI entry: FAQ + RAG integrated QA (v2.5+)."""
import asyncio
import json
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.websockets import WebSocketDisconnect

from apps.api.bootstrap import on_startup
from apps.cli.integrated import IntegratedQASystem
from shared import trace as route_trace
from shared.config import config
from shared.logger import logger
from shared.version import get_version


def _greeting_patterns():
    name = config.APP_NAME
    return [
        {"pattern": r"^(你好|您好|hi|hello)", "response": f"你好！我是{name}智能助手，很高兴为您服务！"},
        {"pattern": r"^(你是谁|您是谁|你叫什么|你的名字|who are you)", "response": f"我是{name}，您的知识库问答助手。"},
        {"pattern": r"^(在吗|在不在|有人吗)", "response": f"我在！我是{name}，随时为您解答问题。"},
        {"pattern": r"^(干嘛呢|你在干嘛|做什么)", "response": f"我正在待命，随时准备根据知识库回答您的问题。"},
    ]


@asynccontextmanager
async def lifespan(app: FastAPI):
    on_startup()
    yield


app = FastAPI(
    title=f"{config.APP_NAME} API",
    description="Integrated FAQ (BM25) and RAG knowledge QA",
    version=get_version(),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

qa_system = IntegratedQASystem()


class QueryRequest(BaseModel):
    query: str
    source_filter: Optional[str] = None
    session_id: Optional[str] = None


class QueryResponse(BaseModel):
    answer: str
    is_streaming: bool
    session_id: str
    processing_time: float


@app.get("/")
async def read_root():
    return JSONResponse(
        {
            "message": "RAG API is running. Use rag-web for UI or see /docs.",
            "docs": "/docs",
            "health": "/health",
            "version": get_version(),
        }
    )


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": get_version(), "app": config.APP_NAME}


@app.get("/api/sources")
async def get_sources():
    return {"sources": qa_system.config.VALID_SOURCES}


@app.post("/api/create_session")
async def create_session():
    return {"session_id": str(uuid.uuid4())}


@app.get("/api/history/{session_id}")
async def get_history(session_id: str, limit: int = Query(200, ge=1, le=1000)):
    try:
        history = qa_system.get_full_history(session_id, limit=limit)
        return {"session_id": session_id, "history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史记录失败: {str(e)}") from e


@app.delete("/api/history/{session_id}")
async def clear_history(session_id: str):
    success = qa_system.clear_session_history(session_id)
    if success:
        return {"status": "success", "message": "历史记录已清除"}
    raise HTTPException(status_code=500, detail="清除历史记录失败")


def _save_turn(session_id: str, question: str, answer: str) -> None:
    try:
        qa_system.update_session_history(session_id, question, answer)
    except Exception as e:
        logger.error("保存对话历史失败: %s", e)


def check_greeting(query: str) -> Optional[str]:
    query_text = query.strip()
    for pattern_info in _greeting_patterns():
        if re.match(pattern_info["pattern"], query_text, re.IGNORECASE):
            return pattern_info["response"]
    return None


@app.post("/api/query")
async def query(request: QueryRequest):
    start_time = time.time()
    session_id = request.session_id or str(uuid.uuid4())
    route_trace.start(request.query, session_id, channel="rest")
    greeting_response = check_greeting(request.query)
    if greeting_response:
        _save_turn(session_id, request.query, greeting_response)
        route_trace.finish("greeting")
        return {
            "answer": greeting_response,
            "is_streaming": False,
            "session_id": session_id,
            "processing_time": time.time() - start_time,
        }
    answer, need_rag = qa_system.bm25_search.search(request.query, threshold=0.85)
    if need_rag:
        route_trace.discard("REST 预检未命中 FAQ → 交由 WebSocket 流式通道处理 (将生成新的 trace)")
        return {
            "answer": "请使用WebSocket接口获取流式响应",
            "is_streaming": True,
            "session_id": session_id,
            "processing_time": time.time() - start_time,
        }
    _save_turn(session_id, request.query, answer)
    route_trace.finish(answer_chars=len(answer or ""))
    return {
        "answer": answer,
        "is_streaming": False,
        "session_id": session_id,
        "processing_time": time.time() - start_time,
    }


@app.websocket("/api/stream")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            request_data = json.loads(data)
            query = request_data.get("query")
            source_filter = request_data.get("source_filter")
            session_id = request_data.get("session_id", str(uuid.uuid4()))
            start_time = time.time()
            if websocket.client_state == websocket.client_state.CONNECTED:
                await websocket.send_json({"type": "start", "session_id": session_id})
            greeting_response = check_greeting(query)
            if greeting_response:
                route_trace.start(query, session_id, channel="ws")
                _save_turn(session_id, query, greeting_response)
                route_trace.finish("greeting")
                if websocket.client_state == websocket.client_state.CONNECTED:
                    await websocket.send_json({
                        "type": "token",
                        "token": greeting_response,
                        "session_id": session_id,
                    })
                    await websocket.send_json({
                        "type": "end",
                        "session_id": session_id,
                        "is_complete": True,
                        "processing_time": time.time() - start_time,
                    })
                break
            collected_answer = ""
            for token, is_complete in qa_system.query(query, source_filter=source_filter, session_id=session_id):
                collected_answer += token
                if is_complete and not collected_answer:
                    if websocket.client_state == websocket.client_state.CONNECTED:
                        await websocket.send_json({
                            "type": "end",
                            "session_id": session_id,
                            "is_complete": True,
                            "processing_time": time.time() - start_time,
                        })
                    break
                if token and websocket.client_state == websocket.client_state.CONNECTED:
                    await websocket.send_json({
                        "type": "token",
                        "token": token,
                        "session_id": session_id,
                    })
                if is_complete:
                    if websocket.client_state == websocket.client_state.CONNECTED:
                        await websocket.send_json({
                            "type": "end",
                            "session_id": session_id,
                            "is_complete": True,
                            "processing_time": time.time() - start_time,
                        })
                    break
                await asyncio.sleep(0.01)
    except WebSocketDisconnect as e:
        logger.info("WebSocket disconnected: code=%s, reason=%s", e.code, e.reason)
    except Exception as e:
        logger.exception("WebSocket error: %s", e)
        if websocket.client_state == websocket.client_state.CONNECTED:
            await websocket.send_json({"type": "error", "error": str(e)})
    finally:
        try:
            if websocket.client_state == websocket.client_state.CONNECTED:
                await websocket.close()
        except Exception as e:
            logger.warning("Error closing WebSocket: %s", e)


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("apps.api.main:app", host=host, port=port, reload=False)