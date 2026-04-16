"""
OpenAI Provider — calls the real OpenAI GPT API.

🧠 TEACHING NOTE — How the OpenAI API works:

The OpenAI API uses a "chat completions" format:
    client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Hello!"}]
    )

Key concepts:
- "messages" is a list of conversation turns (system, user, assistant)
- "model" selects which GPT variant to use
- The response contains choices[0].message.content (the text)
- usage.total_tokens tells you the cost

We use the ASYNC client (AsyncOpenAI) because FastAPI is async.
This is like using the promise-based axios vs callback-based http in Node.
"""

import time
from openai import AsyncOpenAI
from app.providers.base import LLMProvider, LLMResult
from app.config import settings


class OpenAIProvider(LLMProvider):
    """
    Real OpenAI GPT provider.
    
    Uses gpt-4o-mini by default — fast, cheap ($0.15/1M input tokens),
    and good enough for evaluation demos. You can swap to gpt-4o or 
    gpt-4-turbo for better quality at higher cost.
    """
    
    def __init__(self, model_id: str = "gpt-4o-mini"):
        self._model_id = model_id
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
    
    async def generate(self, prompt: str, config: dict = None) -> LLMResult:
        """
        Call OpenAI's chat completions API.
        
        The async client handles retries and rate limits automatically.
        We measure latency ourselves for our metrics.
        """
        config = config or {}
        temperature = config.get("temperature", 0.7)
        max_tokens = config.get("max_tokens", 512)
        
        start_time = time.perf_counter()
        
        response = await self._client.chat.completions.create(
            model=self._model_id,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        
        # Extract the response text and token usage
        text = response.choices[0].message.content
        token_count = response.usage.total_tokens if response.usage else 0
        
        return LLMResult(
            text=text,
            model=self._model_id,
            token_count=token_count,
            latency_ms=elapsed_ms,
        )
    
    def get_name(self) -> str:
        names = {
            "gpt-4o-mini": "GPT-4o Mini",
            "gpt-4o": "GPT-4o",
            "gpt-4-turbo": "GPT-4 Turbo",
            "gpt-3.5-turbo": "GPT-3.5 Turbo",
        }
        return names.get(self._model_id, f"OpenAI {self._model_id}")
    
    def get_model_id(self) -> str:
        return self._model_id
