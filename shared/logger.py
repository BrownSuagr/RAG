import logging
import os

from shared.config import config


def setup_logger(log_file: str | None = None) -> logging.Logger:
    if log_file is None:
        log_file = config.LOG_FILE
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    name = os.getenv("LOG_LOGGER_NAME", config.APP_NAME)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger


logger = setup_logger()