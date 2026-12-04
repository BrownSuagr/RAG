import os
import sys

module_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(module_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from shared.config import Config
from shared.logger import logger

__all__ = ["Config", "logger"]