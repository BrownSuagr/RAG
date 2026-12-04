"""Chinese text preprocessing for BM25."""
import jieba

from shared.logger import logger


def preprocess_text(text):
    logger.info("开始预处理文本")
    try:
        return jieba.lcut(text.lower())
    except AttributeError as e:
        logger.error("文本预处理失败: %s", e)
        return []