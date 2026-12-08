"""MySQL client for FAQ table (jpkb)."""
import pymysql
import pandas as pd

from shared.config import config
from shared.logger import logger


class MySQLClient:
    def __init__(self):
        self.logger = logger
        self.connection = None
        self.cursor = None
        try:
            self._connect()
        except pymysql.MySQLError as e:
            self.logger.error("MySQL 连接失败: %s", e)
            raise

    def _connect(self):
        self.connection = pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            charset="utf8mb4",
            connect_timeout=10,
            read_timeout=60,
            write_timeout=60,
            autocommit=False,
        )
        self.cursor = self.connection.cursor()
        self.logger.info("MySQL 连接成功")

    def ensure_connection(self):
        """Reconnect after MySQL wait_timeout (avoids 'server has gone away')."""
        if self.connection is None:
            self._connect()
            return
        try:
            self.connection.ping(reconnect=True)
        except pymysql.MySQLError as e:
            self.logger.warning("MySQL ping 失败，重新连接: %s", e)
            try:
                self.connection.close()
            except pymysql.MySQLError:
                pass
            self._connect()

    def create_table(self):
        self.ensure_connection()
        create_table_query = """
        CREATE TABLE IF NOT EXISTS jpkb (
            id INT AUTO_INCREMENT PRIMARY KEY,
            subject_name VARCHAR(20),
            question VARCHAR(1000),
            answer VARCHAR(1000))
        """
        try:
            self.cursor.execute(create_table_query)
            self.connection.commit()
            self.logger.info("表创建成功")
        except pymysql.MySQLError as e:
            self.logger.error("创建表失败: %s", e)
            raise

    def insert_data(self, csv_path):
        self.ensure_connection()
        try:
            data = pd.read_csv(csv_path)
            for _, row in data.iterrows():
                insert_query = "insert into jpkb(subject_name, question, answer) values(%s, %s, %s)"
                self.cursor.execute(
                    insert_query, (row["学科名称"], row["问题"], row["答案"])
                )
            self.connection.commit()
            self.logger.info("MySQL数据插入成功")
        except Exception as e:
            self.logger.error("数据插入失败: %s", e)
            self.connection.rollback()
            raise

    def fetch_questions(self):
        self.ensure_connection()
        try:
            self.cursor.execute("select question from jpkb")
            results = self.cursor.fetchall()
            self.logger.info("数据查询成功")
            return results
        except pymysql.MySQLError as e:
            self.logger.error("数据查询失败: %s", e)
            return []

    def fetch_answer(self, question):
        self.ensure_connection()
        try:
            self.cursor.execute("select answer from jpkb where question=%s", (question,))
            result = self.cursor.fetchone()
            return result[0] if result else None
        except pymysql.MySQLError as e:
            self.logger.error("答案获取失败: %s", e)
            return None

    def close(self):
        try:
            self.connection.close()
            self.logger.info("MySQL 连接已关闭")
        except pymysql.MySQLError as e:
            self.logger.error("关闭连接失败: %s", e)