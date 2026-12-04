"""Document loaders (PDF/DOC/PPT/image with optional OCR)."""
import importlib

__all__ = []


def _try_import(module: str, names: list) -> None:
    try:
        mod = importlib.import_module(module)
    except ImportError:
        return
    g = globals()
    for name in names:
        if hasattr(mod, name):
            g[name] = getattr(mod, name)
            __all__.append(name)


_try_import("domain.rag.loaders.edu_docloader", ["OCRDOCLoader"])
_try_import("domain.rag.loaders.edu_pdfloader", ["OCRPDFLoader"])
_try_import("domain.rag.loaders.edu_pptloader", ["OCRPPTLoader"])
_try_import("domain.rag.loaders.edu_imgloader", ["OCRIMGLoader"])