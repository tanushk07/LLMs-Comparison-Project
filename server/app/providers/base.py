"""
Abstract base class for LLM providers.

🧠 TEACHING NOTE — The Adapter Pattern:

Imagine you have 3 different LLM APIs:
- OpenAI: openai.chat.completions.create(model="gpt-4", messages=[...])
- Claude: anthropic.messages.create(model="claude-3", messages=[...])
- Gemini: genai.GenerativeModel("gemini-pro").generate_content(...)

Each one has a COMPLETELY different API. If your business logic
directly called these, adding a new model would mean changing
code everywhere.

Instead, we define a COMMON INTERFACE (this base class) that says:
"Every LLM provider must have a generate() method that takes a 
prompt string and returns a standard response."

Then each provider ADAPTS its specific API to match this interface.

In an interview, say:
"I used the Strategy/Adapter pattern to decouple LLM-specific APIs
from business logic. Adding a new model is a single file that 
implements the LLMProvider interface — zero changes to existing code."

This is the Open/Closed Principle (SOLID) in action.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResult:
    """
    Standard response from ANY LLM provider.
    
    No matter which LLM we call, we always get back this same shape.
    This is like defining a TypeScript interface:
    
        interface LLMResult {
            text: string;
            model: string;
            token_count: number;
            latency_ms: number;
        }
    """
    text: str           # The generated response content
    model: str          # Which model produced this (e.g., "gpt-4")
    token_count: int    # How many tokens were used
    latency_ms: int     # How long it took in milliseconds


class LLMProvider(ABC):
    """
    Abstract base class — every LLM provider must implement these methods.
    
    ABC = Abstract Base Class. It's like an interface in TypeScript:
    you CAN'T instantiate this directly, you MUST create a subclass
    that implements all @abstractmethod methods.
    
    If someone forgets to implement generate(), Python will throw
    a TypeError at instantiation time — fail fast, fail loud.
    """
    
    @abstractmethod
    async def generate(self, prompt: str, config: dict = None) -> LLMResult:
        """
        Generate a response from this LLM.
        
        Args:
            prompt: The user's input text
            config: Optional settings like temperature, max_tokens
            
        Returns:
            LLMResult with the response text and metadata
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Return the human-readable name of this provider (e.g., 'OpenAI GPT-4')."""
        pass
    
    @abstractmethod
    def get_model_id(self) -> str:
        """Return the model identifier used in API calls (e.g., 'gpt-4')."""
        pass
