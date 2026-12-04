from integrations.openai_compat import make_client
from shared.config import config


def chat_complete(
    prompt: str,
    *,
    system: str = "You are a helpful assistant.",
    model: str | None = None,
    temperature: float = 0.1,
) -> str:
    client = make_client()
    model = model or config.LLM_MODEL
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
    )
    if not completion.choices:
        return ""
    return (completion.choices[0].message.content or "").strip()