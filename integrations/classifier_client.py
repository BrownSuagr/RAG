"""Query intent: 通用知识 vs 专业咨询 (API or local BERT)."""
import os

from integrations.llm_client import chat_complete
from domain.rag.pipeline.query_classifier import QueryClassifier
from shared.config import config
from shared.logger import logger

_CLASSIFY_PROMPT = """将用户问题分为两类，只输出其中一个标签，不要解释：
- 通用知识：常识、闲聊、与组织内部知识库无关
- 专业咨询：需要查组织知识库/文档才能准确回答

用户问题：{query}
标签："""


class QueryClassifierFacade:
    def __init__(self, local_model_path: str):
        self.mode = config.CLASSIFIER_MODE
        self._local: QueryClassifier | None = None
        self._local_path = local_model_path

    def _get_local(self) -> QueryClassifier:
        if self._local is None:
            self._local = QueryClassifier(self._local_path)
        return self._local

    def predict_category(self, query: str) -> str:
        if self.mode == "api":
            try:
                raw = chat_complete(
                    _CLASSIFY_PROMPT.format(query=query),
                    system="你只输出：通用知识 或 专业咨询",
                    temperature=0.0,
                )
                if "专业" in raw:
                    return "专业咨询"
                if "通用" in raw:
                    return "通用知识"
                logger.warning("Classifier API ambiguous result: %s", raw)
            except Exception as e:
                logger.error("Classifier API failed: %s", e)
            return "专业咨询"

        if self.mode == "local":
            if os.path.isdir(self._local_path):
                return self._get_local().predict_category(query)
            logger.error("Local classifier path missing: %s", self._local_path)
            return "专业咨询"

        return "专业咨询"