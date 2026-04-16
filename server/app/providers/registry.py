"""
Provider Registry — factory that creates LLM provider instances.

🧠 TEACHING NOTE — The Factory Pattern:

Instead of littering your code with:
    if model == "gpt-4":
        provider = OpenAIProvider()
    elif model == "claude":
        provider = ClaudeProvider()
    ...

We centralize this in ONE place. Any part of the app just calls:
    provider = get_provider("gpt-4o-mini")
    result = await provider.generate("my prompt")

The registry now dynamically registers providers based on which
API keys are available. No key? Provider isn't registered.
This prevents runtime crashes from missing credentials.
"""

from app.config import settings
from app.providers.base import LLMProvider
from app.providers.mock_provider import MockProvider


# Registry: maps model_id -> provider class and config
_PROVIDER_REGISTRY: dict[str, dict] = {}


def _build_registry():
    """
    Build the provider registry based on available API keys.
    
    This is called once at module load time. It checks which API keys
    are configured and only registers providers that will actually work.
    
    In interview: "The registry dynamically adapts to available credentials,
    so the system degrades gracefully — if an API key is missing, that 
    provider simply isn't offered, rather than crashing at runtime."
    """
    global _PROVIDER_REGISTRY
    _PROVIDER_REGISTRY = {}

    # ── Real OpenAI Provider ─────────────────────────────────────
    if settings.openai_api_key:
        from app.providers.openai_provider import OpenAIProvider
        _PROVIDER_REGISTRY["gpt-4o-mini"] = {
            "class": OpenAIProvider,
            "args": {"model_id": "gpt-4o-mini"},
            "description": "OpenAI GPT-4o Mini (fast, cost-effective)",
        }

    # ── Real Gemini Provider ─────────────────────────────────────
    if settings.gemini_api_key:
        from app.providers.gemini_provider import GeminiProvider
        _PROVIDER_REGISTRY["gemini-2.0-flash"] = {
            "class": GeminiProvider,
            "args": {"model_id": "gemini-2.0-flash"},
            "description": "Google Gemini 2.0 Flash (fast, free tier)",
        }

    # ── Mock Models (always available — no API key needed) ───────
    _PROVIDER_REGISTRY["mock-gpt4"] = {
        "class": MockProvider,
        "args": {"model_id": "mock-gpt4"},
        "description": "Mock GPT-4 (simulated conversational responses)",
    }
    
    _PROVIDER_REGISTRY["mock-claude"] = {
        "class": MockProvider,
        "args": {"model_id": "mock-claude"},
        "description": "Mock Claude (simulated conversational responses)",
    }
    
    _PROVIDER_REGISTRY["mock-gemini"] = {
        "class": MockProvider,
        "args": {"model_id": "mock-gemini"},
        "description": "Mock Gemini (simulated conversational responses)",
    }


# Build on import
_build_registry()


def get_provider(model_id: str) -> LLMProvider:
    """
    Create and return a provider instance for the given model ID.
    
    Raises:
        ValueError if model_id is not registered.
    """
    if model_id not in _PROVIDER_REGISTRY:
        available = list(_PROVIDER_REGISTRY.keys())
        raise ValueError(
            f"Unknown model: '{model_id}'. Available models: {available}"
        )
    
    entry = _PROVIDER_REGISTRY[model_id]
    return entry["class"](**entry["args"])


def list_available_models() -> list[dict]:
    """
    Return list of available models with metadata.
    Used by the frontend to populate the model selector dropdown.
    """
    models = []
    for model_id, entry in _PROVIDER_REGISTRY.items():
        provider = entry["class"](**entry["args"])
        models.append({
            "id": model_id,
            "name": provider.get_name(),
            "description": entry["description"],
        })
    return models
