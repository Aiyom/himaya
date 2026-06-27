import httpx
import structlog

from app.core.config import get_settings

logger = structlog.get_logger()


async def generate_text(prompt: str, max_tokens: int = 2048, temperature: float = 0.3) -> str | None:
    """Call vLLM-hosted Jais model. Returns generated text or None on failure."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=settings.VLLM_TIMEOUT) as client:
            resp = await client.post(
                f"{settings.VLLM_BASE_URL}/completions",
                json={
                    "model": settings.VLLM_MODEL,
                    "prompt": prompt,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "stop": ["<|endoftext|>"],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["text"].strip()
    except Exception as e:
        logger.warning("llm_generation_failed", error=str(e))
        return None


async def generate_chat(messages: list[dict], max_tokens: int = 2048, temperature: float = 0.3) -> str | None:
    """Call vLLM chat completions endpoint. Returns assistant message or None."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=settings.VLLM_TIMEOUT) as client:
            resp = await client.post(
                f"{settings.VLLM_BASE_URL}/chat/completions",
                json={
                    "model": settings.VLLM_MODEL,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.warning("llm_chat_failed", error=str(e))
        return None
