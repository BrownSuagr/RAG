"""Redis cache for FAQ tokenized questions and answers."""
import json

import redis

from shared.config import config
from shared.logger import logger


class RedisClient:
    def __init__(self):
        self.logger = logger
        try:
            self.client = redis.StrictRedis(
                host=config.REDIS_HOST,
                port=config.REDIS_PORT,
                password=config.REDIS_PASSWORD,
                db=config.REDIS_DB,
                decode_responses=True,
            )
        except redis.RedisError as e:
            self.logger.error("Redis连接异常: %s", e)
            raise
        self.logger.info("Redis连接成功")

    def set_data(self, key, value):
        try:
            self.client.set(key, json.dumps(value, ensure_ascii=False))
            self.logger.info("Redis存储数据成功: %s", key)
        except redis.RedisError as e:
            self.logger.error("Redis存储数据失败: %s", e)

    def get_data(self, key):
        try:
            data = self.client.get(key)
            return json.loads(data) if data else None
        except redis.RedisError as e:
            self.logger.error("Redis获取数据失败: %s", e)
            return None

    def get_answer(self, query):
        try:
            answer = self.client.get(f"answer:{query}")
            if not answer:
                return None
            self.logger.info("从Redis中获取答案成功: %s", query)
            try:
                return json.loads(answer)
            except ValueError:
                return answer
        except redis.RedisError as e:
            self.logger.error("从Redis中获取答案失败: %s", e)
            return None