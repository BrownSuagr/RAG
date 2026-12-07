"""BM25 FAQ search (threshold default 0.85)."""
import numpy as np
from rank_bm25 import BM25Okapi

from domain.faq.cache.redis_client import RedisClient
from domain.faq.db.mysql_client import MySQLClient
from domain.faq.utils.preprocess import preprocess_text
from shared import trace as route_trace
from shared.logger import logger


class BM25Search:
    def __init__(self, redis_client: RedisClient, mysql_client: MySQLClient):
        self.logger = logger
        self.redis_client = redis_client
        self.mysql_client = mysql_client
        self.bm25 = None
        self.questions = None
        self.original_questions = None
        self._load_data()

    def _load_data(self):
        original_key = "qa_original_questions"
        tokenized_key = "qa_tokenized_questions"

        self.original_questions = self.redis_client.get_data(original_key)
        tokenized_questions = self.redis_client.get_data(tokenized_key)

        if not self.original_questions or not tokenized_questions:
            rows = self.mysql_client.fetch_questions()
            if not rows:
                self.logger.warning("未从MySQL加载到任何问题数据")
                return
            self.original_questions = [r[0] for r in rows]
            tokenized_questions = [preprocess_text(q) for q in self.original_questions]
            self.redis_client.set_data(original_key, self.original_questions)
            self.redis_client.set_data(tokenized_key, tokenized_questions)

        self.questions = tokenized_questions
        self.bm25 = BM25Okapi(self.questions)
        self.logger.info("BM25模型 初始化成功")

    def _softmax(self, scores):
        exp_scores = np.exp(scores - np.max(scores))
        return exp_scores / np.sum(exp_scores)

    def search(self, query, threshold=0.85):
        if not query or not isinstance(query, str):
            self.logger.error("无效查询: 查询为空或者非字符串类型")
            return None, True

        cached_answer = self.redis_client.get_answer(query)
        if cached_answer:
            route_trace.step("faq", "FAQ 命中 Redis 答案缓存", route="faq_redis", hit="redis")
            return cached_answer, False

        if self.bm25 is None or not self.original_questions:
            route_trace.step("faq", "FAQ 库为空(MySQL 未加载问答数据), 跳过 BM25 → 进入 RAG", hit=None)
            return None, True

        try:
            query_tokens = preprocess_text(query)
            scores = self.bm25.get_scores(query_tokens)
            softmax_score = self._softmax(scores)
            best_idx = softmax_score.argmax()
            best_score = softmax_score[best_idx]

            if best_score >= threshold:
                original_question = self.original_questions[best_idx]
                answer = self.mysql_client.fetch_answer(original_question)
                if answer:
                    self.redis_client.set_data(f"answer:{query}", answer)
                    route_trace.step(
                        "faq",
                        f"FAQ 命中 MySQL (BM25 相似度 {best_score:.3f} ≥ {threshold}), 匹配问题: {original_question!r}",
                        route="faq_mysql",
                        hit="mysql",
                        score=round(float(best_score), 3),
                        matched_question=original_question,
                    )
                    return answer, False

            route_trace.step(
                "faq",
                f"FAQ 未命中 (BM25 最高相似度 {best_score:.3f} < {threshold}) → 进入 RAG",
                hit=None,
                score=round(float(best_score), 3),
            )
            return None, True
        except Exception as e:
            self.logger.error("数据库查询异常: %s", e)
            route_trace.step("faq", f"FAQ 检索异常 → 进入 RAG: {e}", hit=None, error=str(e))
            return None, True