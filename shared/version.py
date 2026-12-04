"""Read release version from VERSION at project root."""
from pathlib import Path

_VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"


def get_version() -> str:
    if not _VERSION_FILE.is_file():
        return "0.0.0"
    return _VERSION_FILE.read_text(encoding="utf-8").strip()