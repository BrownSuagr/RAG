"""Retrieval strategy selection (LLM-assisted when advanced flags enabled)."""
from langchain_core.prompts import PromptTemplate

from integrations.llm_client import chat_complete
from shared.config import config
from shared.logger import logger


class StrategySelector:
    def __init__(self):
        self.strategy_prompt_template = self._get_strategy_prompt()

    def _get_strategy_prompt(self):
        return PromptTemplate(
            template="""
            你是一个智能助手，负责分析用户查询 {query}，并从以下四种检索增强策略中选择一个最适合的策略，直接返回策略名称，不需要解释过程。

            以下是几种检索增强策略及其适用场景：

            1.  **直接检索：**
                * 描述：对用户查询直接进行检索，不进行任何增强处理。
                * 适用场景：适用于查询意图明确，需要从知识库中检索**特定信息**的问题。
            2.  **假设问题检索（HyDE）：**
                * 描述：使用 LLM 生成一个假设的答案，然后基于假设答案进行检索。
            3.  **子查询检索：**
                * 描述：将复杂的用户查询拆分为多个简单的子查询，分别检索并合并结果。
            4.  **回溯问题检索：**
                * 描述：将复杂的用户查询转化为更基础、更易于检索的问题，然后进行检索。

            根据用户查询 {query}，直接返回最适合的策略名称，例如 "直接检索"。不要输出任何分析过程或其他内容。
            """,
            input_variables=["query"],
        )

    def select_strategy(self, query: str) -> str:
        prompt = self.strategy_prompt_template.format(query=query)
        try:
            strategy = chat_complete(
                prompt,
                system="你是一个有用的助手，能够根据用户输入严格执行并返回可靠的结果。",
                temperature=0.1,
            )
        except Exception as e:
            logger.error("Strategy LLM call failed: %s", e)
            strategy = "直接检索"
        strategy = (strategy or "直接检索").strip()
        logger.info("为查询 '%s' 选择的检索策略：%s", query, strategy)
        return strategy