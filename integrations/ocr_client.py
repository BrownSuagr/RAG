"""OCR: multimodal API or local RapidOCR."""
import base64
from pathlib import Path
from typing import List, Tuple, Union

import numpy as np
from openai import OpenAI

from shared.config import config
from shared.logger import logger

_OCR_PROMPT = "请仅输出图片中的文字正文，不要解释。保留段落换行。"


def ocr_image(image: Union[np.ndarray, bytes, str, Path]) -> str:
    mode = config.OCR_MODE
    if mode == "api":
        try:
            return _ocr_api(image)
        except Exception as e:
            logger.warning("OCR API failed (%s), fallback to local RapidOCR", e)
    return _ocr_local_text(image)


def ocr_rapid_result(image: Union[np.ndarray, str, Path]) -> Tuple[List, str]:
    """Same return shape as RapidOCR for existing loaders."""
    if config.OCR_MODE == "api":
        try:
            text = _ocr_api(image)
            if text:
                lines = [[None, t, None] for t in text.split("\n") if t.strip()]
                return lines, ""
        except Exception as e:
            logger.warning("OCR API failed (%s), fallback to local RapidOCR", e)
    ocr = _get_local_engine()
    return ocr(image if not isinstance(image, Path) else str(image))


def _get_local_engine():
    from rag_qa.edu_document_loaders.edu_ocr import get_ocr

    return get_ocr(use_cuda=False)


def _ocr_local_text(image) -> str:
    result, _ = ocr_rapid_result(image)
    if not result:
        return ""
    parts = []
    for line in result:
        if len(line) >= 2 and line[1]:
            parts.append(str(line[1]))
    return "\n".join(parts)


def _ocr_api(image) -> str:
    if isinstance(image, np.ndarray):
        try:
            import cv2
        except ImportError as e:
            raise RuntimeError("opencv-python required for OCR API on ndarray images") from e
        ok, buf = cv2.imencode(".png", image)
        if not ok:
            raise RuntimeError("Failed to encode image for OCR API")
        raw = buf.tobytes()
    elif isinstance(image, (str, Path)):
        raw = Path(image).read_bytes()
    else:
        raw = bytes(image)

    b64 = base64.b64encode(raw).decode("ascii")
    data_url = f"data:image/png;base64,{b64}"

    base_url = config.OCR_API_BASE_URL or config.LLM_BASE_URL
    api_key = config.OCR_API_KEY or config.LLM_API_KEY
    model = config.OCR_API_MODEL or config.LLM_MODEL
    if not api_key:
        raise ValueError("OCR API key not configured")

    client = OpenAI(api_key=api_key, base_url=base_url)
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _OCR_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        temperature=0.0,
    )
    return (completion.choices[0].message.content or "").strip()