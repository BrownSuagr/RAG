"""Integrated FAQ + RAG (CLI and API)."""
from __future__ import annotations

import time
import uuid
import warnings

import pymysql
from openai import OpenAI

from domain.faq import BM25Search, MySQLClient, RedisClient
from domain.rag import RAGSystem, VectorStore
from shared.config import config
from shared.logger import logger

warnings.filterwarnings("ignore")


class IntegratedQASystem:
    def __init__(self):
        self.logger = logger
        self.config = config
        self.mysql_client = MySQLClient()
        self.redis_client = RedisClient()
        self.bm25_search = BM25Search(self.redis_client, self.mysql_client)
        self.client = OpenAI(api_key=self.config.LLM_API_KEY, base_url=self.config.LLM_BASE_URL)
        self.vector_store = VectorStore()
        self.rag_system = RAGSystem(self.vector_store, self.call_llm)
        self.init_conversation_table()

    def init_conversation_table(self):
        try:
            self.mysql_client.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(36) NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    INDEX idx_session_id (session_id)
                )
                """
            )
            self.mysql_client.connection.commit()
            self.logger.info("对话历史表初始化成功")
        except pymysql.MySQLError as e:
            self.logger.error("初始化对话历史表失败: %s", e)
            raise

    def call_llm(self, prompt):
        try:
            completion = self.client.chat.completions.create(
                model=self.config.LLM_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个有用的助手。"},
                    {"role": "user", "content": prompt},
                ],
                timeout=30,
                stream=True,
            )
            for chunk in completion:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            self.logger.error("LLM调用失败: %s", e)
            yield f"错误：LLM调用失败 - {e}"

    def _fetch_recent_history(self, session_id):
        try:
            self.mysql_client.cursor.execute(
                """
                SELECT question, answer
                FROM conversations
                WHERE session_id = %s
                ORDER BY timestamp DESC
                LIMIT %s
                """,
                (session_id, 5),
            )
            history = [{"question": row[0], "answer": row[1]} for row in self.mysql_client.cursor.fetchall()]
            return history[::-1]
        except pymysql.MySQLError as e:
            self.logger.error("获取对话历史失败: %s", e)
            return []

    def get_session_history(self, session_id: str):
        return self._fetch_recent_history(session_id)

    def update_session_history(self, session_id: str, question: str, answer: str):
        try:
            self.mysql_client.cursor.execute(
                """
                INSERT INTO conversations (session_id, question, answer, timestamp)
                VALUES (%s, %s, %s, NOW())
                """,
                (session_id, question, answer),
            )
            history = self._fetch_recent_history(session_id)
            self.mysql_client.cursor.execute(
                """
                DELETE FROM conversations
                WHERE session_id = %s
                  AND id NOT IN (
                    SELECT id FROM (
                      SELECT id FROM conversations
                      WHERE session_id = %s
                      ORDER BY timestamp DESC
                      LIMIT %s
                    ) AS sub
                  )
                """,
                (session_id, session_id, 5),
            )
            self.mysql_client.connection.commit()
            return history
        except pymysql.MySQLError as e:
            self.logger.error("更新会话历史失败: %s", e)
            self.mysql_client.connection.rollback()
            raise

    def clear_session_history(self, session_id: str) -> bool:
        try:
            self.mysql_client.cursor.execute(
                "DELETE FROM conversations WHERE session_id = %s",
                (session_id,),
            )
            self.mysql_client.connection.commit()
            return True
        except pymysql.MySQLError as e:
            self.logger.error("清除会话历史失败: %s", e)
            self.mysql_client.connection.rollback()
            return False

    def query(self, query, source_filter=None, session_id=None):
        start_time = time.time()
        self.logger.info("处理查询: '%s' (会话ID: %s)", query, session_id)
        history = self.get_session_history(session_id) if session_id else []
        answer, need_rag = self.bm25_search.search(query, threshold=0.85)

        if answer:
            if session_id:
                self.update_session_history(session_id, query, answer)
            self.logger.info("查询处理耗时 %.2f秒", time.time() - start_time)
            yield answer, True
        elif need_rag:
            collected_answer = ""
            for token in self.rag_system.generate_answer(
                query, source_filter=source_filter, history=history
            ):
                collected_answer += token
                yield token, False
            if session_id:
                self.update_session_history(session_id, query, collected_answer)
            self.logger.info("查询处理耗时 %.2f秒", time.time() - start_time)
            yield "", True
        else:
            self.logger.info("查询处理耗时 %.2f秒", time.time() - start_time)
            yield "未找到答案", True


def main():
    qa_system = IntegratedQASystem()
    session_id = str(uuid.uuid4())
    print("\n欢迎使用集成问答系统！")
    print(f"会话ID: {session_id}")
    print(f"支持的学科类别：{qa_system.config.VALID_SOURCES}")
    print("输入查询进行问答，输入 'exit' 退出。")
    try:
        while True:
            query = input("\n输入查询: ").strip()
            if query.lower() == "exit":
                break
            source_filter = input(
                f"请输入学科类别 ({'/'.join(qa_system.config.VALID_SOURCES)}) (直接回车默认不过滤): "
            ).strip()
            if source_filter and source_filter not in qa_system.config.VALID_SOURCES:
                source_filter = None
            print("\n答案: ", end="", flush=True)
            for token, is_complete in qa_system.query(
                query, source_filter=source_filter or None, session_id=session_id
            ):
                if token:
                    print(token, end="", flush=True)
                if is_complete:
                    print()
                    break
    finally:
        qa_system.mysql_client.close()


if __name__ == "__main__":
    main()

__all__ = ["IntegratedQASystem", "main"]