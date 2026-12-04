"""OpenAI-compatible HTTP client factory (DeepSeek, gateways, etc.)."""
from openai import OpenAI

from shared.config import config


def make_client(
    api_key: str | None = None,
    base_url: str | None = None,
) -> OpenAI:
    key = api_key or config.LLM_API_KEY
    url = base_url or config.LLM_BASE_URL
    if not key:
        raise ValueError("LLM API key is not configured (LLM_API_KEY / DEEPSEEK_API_KEY)")
    return OpenAI(api_key=key, base_url=url)