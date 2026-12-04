# Backward compatibility: use shared.logger (v2.5+)
from shared.logger import logger, setup_logger

__all__ = ["logger", "setup_logger"]