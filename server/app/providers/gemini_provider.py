"""
Google Gemini Provider — calls the real Gemini API.

🧠 TEACHING NOTE — Gemini vs OpenAI API differences:

OpenAI uses a "chat completions" format with message roles.
Gemini uses a simpler "generate_content" approach:
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content("Hello!")

Key differences:
- Gemini's free tier is very generous (15 RPM for flash models)
- Token counting is in response.usage_metadata
- Gemini uses "candidates" instead of "choices"

We use generate_content_async() for FastAPI's async compatibility.
"""

import time
import google.generativeai as genai
from app.providers.base import LLMProvider, LLMResult
from app.config import settings


class GeminiProvider(LLMProvider):
    """
    Real Google Gemini provider.
    
    Uses gemini-2.0-flash by default — very fast, free tier available,
    great for evaluation demos.
    """
    
    def __init__(self, model_id: str = "gemini-2.0-flash"):
        self._model_id = model_id
        genai.configure(api_key=settings.gemini_api_key)
        self._model = genai.GenerativeModel(self._model_id)
    
    async def generate(self, prompt: str, config: dict = None) -> LLMResult:
        """
        Call Gemini's generate_content API.
        
        Note: google-generativeai's async support uses 
        generate_content_async() — the async variant of generate_content().
        """
        config = config or {}
        temperature = config.get("temperature", 0.7)
        max_tokens = config.get("max_tokens", 512)
        
        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        
        start_time = time.perf_counter()
        
        response = await self._model.generate_content_async(
            prompt,
            generation_config=generation_config,
        )
        
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        
        # Extract text — Gemini returns candidates
        text = response.text  # shorthand for candidates[0].content.parts[0].text
        
        # Token count from usage metadata
        token_count = 0
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            token_count = (
                getattr(response.usage_metadata, 'total_token_count', 0) or
                getattr(response.usage_metadata, 'candidates_token_count', 0)
            )
        
        return LLMResult(
            text=text,
            model=self._model_id,
            token_count=token_count,
            latency_ms=elapsed_ms,
        )
    
    def get_name(self) -> str:
        names = {
            "gemini-2.0-flash": "Gemini 2.0 Flash",
            "gemini-1.5-flash": "Gemini 1.5 Flash",
            "gemini-1.5-pro": "Gemini 1.5 Pro",
        }
        return names.get(self._model_id, f"Gemini {self._model_id}")
    
    def get_model_id(self) -> str:
        return self._model_id
