# Backward compatibility: use shared.config (v2.5+)
from shared.config import Config, config

__all__ = ["Config", "config"]