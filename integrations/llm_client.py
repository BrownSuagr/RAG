"""LLM access (OpenAI-compatible API)."""
from collections.abc import Iterator

from integrations.openai_compat import make_client
from shared import trace as route_trace
from shared.config import config


def chat_complete(
    prompt: str,
    *,
    system: str = "You are a helpful assistant.",
    model: str | None = None,
    temperature: float = 0.1,
) -> str:
    """Non-streaming chat completion."""
    from shared.logger import logger

    client = make_client()
    model = model or config.LLM_MODEL
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
        )
    except Exception as e:
        logger.error("LLM chat_complete failed: %s", e)
        raise
    if not completion.choices:
        return ""
    return (completion.choices[0].message.content or "").strip()


def chat_stream(
    prompt: str,
    *,
    system: str = "你是一个有用的助手。",
    model: str | None = None,
    temperature: float = 0.1,
    timeout: float = 30,
) -> Iterator[str]:
    """Stream chat completion tokens."""
    from shared.logger import logger

    client = make_client()
    model = model or config.LLM_MODEL
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            timeout=timeout,
            stream=True,
        )
        for chunk in completion:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except Exception as e:
        logger.error("LLM chat_stream failed: %s", e)
        route_trace.step("llm_error", f"外部大模型 {model} 调用失败: {e}", model=model, error=str(e))
        yield f"错误：LLM调用失败 - {e}"