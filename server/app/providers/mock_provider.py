"""
Mock LLM Provider — generates fake but realistic responses.

🧠 TEACHING NOTE — Why Mock?

1. COST: Real LLM API calls cost money. GPT-4 is ~$0.03/1K input tokens.
   During development, you'd burn through your budget fast.

2. SPEED: Mock responses are instant. Real APIs take 1-10 seconds.
   This lets us build and test the full pipeline without waiting.

3. DETERMINISM: You can't unit test random LLM outputs easily.
   Mocks give predictable responses for testing.

4. RATE LIMITS: OpenAI, Anthropic all have rate limits.
   Mocks never throttle you.

In production, you'd swap MockProvider for OpenAIProvider —
but because they share the same interface (LLMProvider), 
NOTHING else in the codebase needs to change.

🧠 AI CONCEPT — What Makes These Responses "Mock"?

Real LLM responses are generated token-by-token using probability 
distributions over a vocabulary of ~50,000 tokens. The model picks 
the most likely next token, influenced by 'temperature':
- temperature=0: Always pick the highest probability token (deterministic)
- temperature=1: Sample proportionally (creative, varied)  
- temperature=2: Nearly random (chaotic, often incoherent)

Our mock just picks from pre-written responses. But we simulate:
- Different response styles (to mimic different models)
- Token counting (approximate, using the ~0.75 words/token rule)
- Latency (random delay to simulate real API calls)
"""

import asyncio
import random
import time
from app.providers.base import LLMProvider, LLMResult


# Pre-written responses that mimic different model "personalities"
# In reality, each model has distinct patterns:
# - GPT-4: Tends to be thorough, structured, uses headers
# - Claude: Tends to be conversational, nuanced, adds caveats
# - Gemini: Tends to be concise, factual, list-oriented

MOCK_RESPONSES = {
    "mock-gpt4": {
        "style": "detailed and structured",
        "responses": [
            "Based on my analysis, here's a comprehensive breakdown:\n\n"
            "**Key Points:**\n"
            "1. The core concept revolves around {topic} — a fundamental aspect that many overlook.\n"
            "2. When we examine this more closely, we find that the underlying mechanism works through "
            "a series of interconnected processes.\n"
            "3. The practical applications are extensive, ranging from everyday use cases to specialized "
            "industrial applications.\n\n"
            "**Important Considerations:**\n"
            "- Performance can vary significantly based on the specific parameters you choose.\n"
            "- It's crucial to consider the trade-offs between accuracy and computational cost.\n"
            "- Testing with diverse inputs is strongly recommended before deploying to production.\n\n"
            "In summary, while the concept might seem straightforward, the nuances in implementation "
            "require careful attention to detail and thorough testing.",

            "Let me break this down into digestible parts:\n\n"
            "**Understanding the Fundamentals:**\n"
            "The foundation of {topic} lies in how we process and transform information. Think of it "
            "as a pipeline where each stage adds value to the raw input.\n\n"
            "**Step-by-Step Approach:**\n"
            "1. First, we need to establish the baseline parameters and ensure our data is properly formatted.\n"
            "2. Next, we apply the transformation logic, which handles the bulk of the processing.\n"
            "3. Finally, we validate the output against our expected criteria.\n\n"
            "**Common Pitfalls:**\n"
            "- Ignoring edge cases that arise from unexpected input formats\n"
            "- Over-optimizing for the common case at the expense of robustness\n"
            "- Failing to account for scaling requirements early in the design phase\n\n"
            "I'd recommend starting with a minimal implementation and iterating based on real-world feedback.",

            "This is a great question that touches on several important areas.\n\n"
            "**The Short Answer:**\n"
            "At its core, {topic} is about efficiently managing resources and ensuring consistent outcomes "
            "across different operating conditions.\n\n"
            "**The Longer Explanation:**\n"
            "When we dive deeper, we discover that there are multiple approaches to solving this problem, "
            "each with its own set of advantages and constraints. The most widely adopted approach uses "
            "a combination of established design patterns and modern optimization techniques.\n\n"
            "**Practical Recommendations:**\n"
            "1. Start by defining clear success metrics — what does 'good' look like?\n"
            "2. Build incrementally, validating at each step\n"
            "3. Document your assumptions and revisit them as you learn more\n"
            "4. Consider the maintenance burden of complex solutions vs. simpler alternatives\n\n"
            "Would you like me to elaborate on any specific aspect?",
        ],
    },
    "mock-claude": {
        "style": "conversational and nuanced",
        "responses": [
            "That's a really interesting question! Let me share my thoughts.\n\n"
            "I think the most important thing to understand about {topic} is that it's not as "
            "black-and-white as it might initially appear. There are genuine trade-offs to consider, "
            "and the 'right' answer often depends heavily on your specific context.\n\n"
            "Here's how I'd think about it:\n\n"
            "The conventional wisdom suggests a straightforward approach, but I'd actually push back "
            "on that a bit. In my analysis, the more nuanced view takes into account factors like "
            "scalability, maintainability, and the cognitive overhead for your team.\n\n"
            "A few things worth noting:\n"
            "- The simplest solution is often the best starting point — you can always add complexity later\n"
            "- Be wary of premature optimization; it's genuinely one of the most common pitfalls\n"
            "- Consider your team's expertise and the learning curve of any new approach\n\n"
            "I should mention that there are some limitations to what I've described — this approach "
            "works well for most cases but may need adaptation for very high-throughput scenarios.",

            "This is something I find genuinely fascinating to think about.\n\n"
            "Let me start with the key insight: {topic} fundamentally comes down to how we balance "
            "competing priorities. On one hand, we want precision and reliability. On the other, we "
            "need speed and flexibility.\n\n"
            "Here's my honest assessment:\n\n"
            "The solution that works best in practice isn't always the most elegant one technically. "
            "I've seen teams invest heavily in sophisticated approaches only to find that a simpler "
            "alternative would have served them equally well — and been much easier to maintain.\n\n"
            "That said, there are situations where the complexity genuinely pays off:\n"
            "- When you're operating at significant scale\n"
            "- When the cost of errors is very high\n"
            "- When you need to iterate rapidly on the underlying approach\n\n"
            "I want to be transparent about uncertainty here — there isn't a single 'right' answer, "
            "and anyone who claims otherwise is probably oversimplifying. The best approach is to "
            "start with clear requirements, prototype quickly, and let data guide your decisions.",

            "Great question — and I think there's more depth here than meets the eye.\n\n"
            "First, let me clarify what {topic} actually involves, because I've noticed there's "
            "often confusion about this:\n\n"
            "At its foundation, we're talking about a system that takes inputs, applies a series of "
            "transformations, and produces outputs that (ideally!) meet our quality criteria. Simple "
            "enough in theory, but the devil is absolutely in the details.\n\n"
            "What I'd recommend:\n\n"
            "1. **Start with the end in mind** — define what success looks like before you start building\n"
            "2. **Build for observability** — you'll need to debug this eventually, make it easy\n"
            "3. **Plan for failure** — what happens when things go wrong? (They will.)\n"
            "4. **Iterate based on evidence** — don't over-design upfront\n\n"
            "One thing I want to flag: this area is evolving rapidly, so whatever approach you choose, "
            "build in flexibility to adapt as best practices continue to develop.",
        ],
    },
    "mock-gemini": {
        "style": "concise and factual",
        "responses": [
            "Here's a clear overview of {topic}:\n\n"
            "**Definition:** A systematic approach to processing and analyzing information to achieve "
            "consistent, reliable outcomes.\n\n"
            "**Core Components:**\n"
            "• Input processing and validation\n"
            "• Transformation pipeline\n"
            "• Output quality assurance\n"
            "• Monitoring and feedback loops\n\n"
            "**Key Metrics:**\n"
            "• Accuracy: Typically 85-95% depending on complexity\n"
            "• Latency: 100-5000ms per operation\n"
            "• Throughput: Varies by infrastructure\n\n"
            "**Best Practices:**\n"
            "• Use structured data formats for consistency\n"
            "• Implement comprehensive logging\n"
            "• Set up automated quality checks\n"
            "• Monitor performance metrics continuously",

            "Summary of {topic}:\n\n"
            "1. **What it is:** A methodology for handling complex information processing tasks.\n\n"
            "2. **How it works:**\n"
            "   • Step 1: Receive and normalize input\n"
            "   • Step 2: Apply processing logic\n"
            "   • Step 3: Validate output\n"
            "   • Step 4: Return results with metadata\n\n"
            "3. **Common tools:** Various open-source and commercial solutions exist. Selection "
            "depends on scale, budget, and team expertise.\n\n"
            "4. **Performance considerations:**\n"
            "   • Memory usage scales linearly with input size\n"
            "   • Processing time depends on complexity\n"
            "   • Caching can improve repeated queries by 10x\n\n"
            "For further details, consult the relevant documentation.",
        ],
    },
}


class MockProvider(LLMProvider):
    """
    Mock LLM provider that returns pre-written responses.
    
    Simulates real LLM behavior:
    - Different response styles per "model"
    - Approximate token counting
    - Simulated latency (200-800ms random delay)
    """
    
    def __init__(self, model_id: str = "mock-gpt4"):
        """
        Args:
            model_id: One of "mock-gpt4", "mock-claude", "mock-gemini"
        """
        if model_id not in MOCK_RESPONSES:
            raise ValueError(
                f"Unknown mock model: {model_id}. "
                f"Available: {list(MOCK_RESPONSES.keys())}"
            )
        self._model_id = model_id
        self._model_data = MOCK_RESPONSES[model_id]
    
    async def generate(self, prompt: str, config: dict = None) -> LLMResult:
        """
        Generate a mock response.
        
        We simulate latency with asyncio.sleep() — this is a non-blocking
        delay that lets other requests proceed while we "wait".
        
        In Express terms: this is like using setTimeout() inside an 
        async route handler — the event loop handles other requests 
        while this one waits.
        """
        config = config or {"temperature": 0.7, "max_tokens": 512}
        
        # Simulate network latency (200-800ms)
        latency = random.randint(200, 800)
        await asyncio.sleep(latency / 1000)
        
        start_time = time.perf_counter()
        
        # Pick a random response and fill in the topic from the prompt
        # Extract a "topic" from the prompt (first 5 words)
        topic = " ".join(prompt.split()[:5]) + "..."
        template = random.choice(self._model_data["responses"])
        response_text = template.format(topic=topic)
        
        # Approximate token count: ~1 token per 0.75 words
        # This is a rough estimate — real tokenizers (like tiktoken) 
        # break text into subword units
        word_count = len(response_text.split())
        token_count = int(word_count / 0.75)
        
        elapsed_ms = int((time.perf_counter() - start_time) * 1000) + latency
        
        return LLMResult(
            text=response_text,
            model=self._model_id,
            token_count=token_count,
            latency_ms=elapsed_ms,
        )
    
    def get_name(self) -> str:
        names = {
            "mock-gpt4": "Mock GPT-4",
            "mock-claude": "Mock Claude",
            "mock-gemini": "Mock Gemini",
        }
        return names.get(self._model_id, self._model_id)
    
    def get_model_id(self) -> str:
        return self._model_id
