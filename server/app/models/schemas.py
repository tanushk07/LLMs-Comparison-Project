"""
Data models (Pydantic schemas) for the LLM Evaluation Dashboard.

🧠 TEACHING NOTE: Pydantic vs Mongoose

In Mongoose, you define a schema AND a model together:
    const promptSchema = new Schema({ text: String, ... })
    const Prompt = mongoose.model('Prompt', promptSchema)

In FastAPI, we split this into:
    1. Pydantic models → define the SHAPE of data (validation)
    2. Motor operations → handle database CRUD (no model layer)

We also split models by PURPOSE:
    - "Create" models → what the client SENDS us (request body)
    - "Response" models → what we SEND BACK (response body)  
    - "InDB" models → what's actually STORED in MongoDB

This separation is a best practice because:
    - Client shouldn't send `_id` or `created_at` (we generate those)
    - Response might exclude internal fields
    - DB might have extra fields the client never sees

🧠 AI CONCEPT — What you're modeling here:
    
    PROMPT → The question we send to LLMs
    RESPONSE → What each LLM returns (this is where tokens, latency matter)
    EVALUATION → A human's judgment of a response (this is RLHF data!)
    
    The evaluation collection is literally what companies like ZSTATE
    use to train reward models. Each row is:
    "For this prompt, a human preferred Response A over Response B"
    
    This preference data is the FUEL for RLHF training.
"""

from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Optional


# ═══════════════════════════════════════════════════════════════════
# PROMPT MODELS
# A prompt is the input text sent to LLMs for comparison.
# ═══════════════════════════════════════════════════════════════════

class PromptCreate(BaseModel):
    """
    What the client sends when submitting a new prompt.
    
    Equivalent Express/Mongoose:
        req.body = { text: "...", models: ["gpt-4", "claude"], config: {...} }
    """
    text: str = Field(
        ...,  # '...' means REQUIRED (like `required: true` in Mongoose)
        min_length=1,
        max_length=10000,
        description="The prompt text to send to LLMs"
    )
    models: list[str] = Field(
        default=["mock-gpt4", "mock-claude"],
        description="List of model identifiers to query"
    )
    config: dict = Field(
        default={"temperature": 0.7, "max_tokens": 512},
        description="Generation config (temperature, max_tokens, etc.)"
    )


class PromptResponse(BaseModel):
    """What we send back to the client after creating a prompt."""
    id: str = Field(..., description="MongoDB ObjectId as string")
    text: str
    models: list[str]
    config: dict
    created_at: datetime
    response_count: int = 0


class PromptInDB(BaseModel):
    """Internal representation stored in MongoDB."""
    text: str
    models: list[str]
    config: dict
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ═══════════════════════════════════════════════════════════════════
# RESPONSE MODELS
# A response is what an LLM returns for a given prompt.
# 
# 🧠 AI CONCEPT — Token Count & Latency:
#   token_count: How many tokens the LLM used. More tokens = more cost.
#       GPT-4 costs ~$0.03/1K input tokens, ~$0.06/1K output tokens.
#       Tracking this helps you understand cost per response.
#   
#   latency_ms: How long the LLM took to respond.
#       This matters for user experience and is a real evaluation metric.
#       A slightly worse answer that comes in 500ms might beat a 
#       perfect answer that takes 10 seconds.
# ═══════════════════════════════════════════════════════════════════

class LLMResponseCreate(BaseModel):
    """Created internally when we get a response from an LLM provider."""
    prompt_id: str = Field(..., description="Reference to the parent prompt")
    model_name: str = Field(..., description="Which LLM generated this (e.g., 'gpt-4')")
    response_text: str = Field(..., description="The actual LLM output")
    token_count: int = Field(default=0, description="Number of tokens used")
    latency_ms: int = Field(default=0, description="Response time in milliseconds")


class LLMResponseOut(BaseModel):
    """What we send back to the client."""
    id: str
    prompt_id: str
    model_name: str
    response_text: str
    token_count: int
    latency_ms: int
    created_at: datetime


class LLMResponseInDB(BaseModel):
    """Stored in MongoDB."""
    prompt_id: str
    model_name: str
    response_text: str
    token_count: int = 0
    latency_ms: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ═══════════════════════════════════════════════════════════════════
# EVALUATION MODELS
# An evaluation is a human's judgment of LLM responses.
# 
# 🧠 AI CONCEPT — This is RLHF Preference Data:
#   When a human rates Response A = 5 and Response B = 3,
#   we can derive: "Human PREFERRED Response A over Response B"
#   
#   This preference pair (chosen, rejected) is EXACTLY what's used
#   to train reward models in RLHF. Companies like Anthropic and 
#   OpenAI collect millions of these.
#
#   The `dimensions` field (accuracy, clarity, helpfulness) gives
#   FINE-GRAINED feedback — this is used in "Constitutional AI"
#   or multi-objective RLHF where you want the model to be good
#   at specific things, not just "generally preferred."
# ═══════════════════════════════════════════════════════════════════

class DimensionScore(BaseModel):
    """
    Score on a specific quality dimension.
    
    Real-world annotation rubrics often have 3-7 dimensions:
    - Accuracy: Is the information correct?
    - Clarity: Is it easy to understand?
    - Helpfulness: Does it actually answer the question?
    - Harmlessness: Does it avoid harmful content?
    """
    accuracy: int = Field(default=3, ge=1, le=5)
    clarity: int = Field(default=3, ge=1, le=5)
    helpfulness: int = Field(default=3, ge=1, le=5)


class ResponseRanking(BaseModel):
    """Ranking of a single response within a comparison."""
    response_id: str
    rank: int = Field(..., ge=1, description="1 = best, 2 = second best, etc.")


class ResponseScore(BaseModel):
    """Score for a single response."""
    response_id: str
    score: int = Field(..., ge=1, le=5, description="Overall score 1-5")
    dimensions: Optional[DimensionScore] = None


class EvaluationCreate(BaseModel):
    """
    What the client sends when submitting an evaluation.
    
    This captures both RANKING (preference ordering) and 
    SCORING (absolute quality rating).
    
    Why both? 
    - Rankings give us PREFERENCE PAIRS for RLHF
    - Scores give us ABSOLUTE QUALITY for analysis
    - Together, they're more informative than either alone
    """
    prompt_id: str = Field(..., description="Which prompt was evaluated")
    evaluator_id: str = Field(
        default="anonymous",
        description="Who submitted this evaluation"
    )
    rankings: list[ResponseRanking] = Field(
        default=[],
        description="Ordered ranking of responses (1=best)"
    )
    scores: list[ResponseScore] = Field(
        default=[],
        description="Individual scores per response"
    )
    feedback: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Free-text feedback explaining the evaluation"
    )


class EvaluationResponse(BaseModel):
    """What we send back to the client."""
    id: str
    prompt_id: str
    evaluator_id: str
    rankings: list[ResponseRanking]
    scores: list[ResponseScore]
    feedback: Optional[str]
    created_at: datetime


class EvaluationInDB(BaseModel):
    """Stored in MongoDB."""
    prompt_id: str
    evaluator_id: str
    rankings: list[ResponseRanking] = []
    scores: list[ResponseScore] = []
    feedback: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
