"""
Evaluations Router — handles human feedback/annotation submission.

🧠 TEACHING NOTE — Why This Router Matters:

This is the most IMPORTANT router from an AI perspective.
Everything else is infrastructure — this router collects the 
ACTUAL DATA that would be used to train reward models.

When ZSTATE's JD says "preference data collection" — THIS IS IT.
Every evaluation submitted through this router creates:
1. Preference pairs (rankings) → used for RLHF / DPO training
2. Quality scores (ratings) → used for model quality monitoring
3. Dimension scores → used for multi-objective optimization
4. Free-text feedback → used for qualitative analysis

In production at companies like Anthropic or Scale AI:
- Thousands of annotators submit evaluations through UIs like ours
- Quality control systems filter out low-quality annotations
- The cleaned data feeds into reward model training pipelines
"""

from fastapi import APIRouter, HTTPException
from bson import ObjectId

from app.database import get_database
from app.models.schemas import (
    EvaluationCreate,
    EvaluationResponse,
    EvaluationInDB,
)

router = APIRouter(prefix="/api/evaluations", tags=["evaluations"])


@router.post("/", response_model=dict, status_code=201)
async def create_evaluation(eval_data: EvaluationCreate):
    """
    Submit a human evaluation for a set of LLM responses.
    
    🧠 AI CONCEPT — What happens with this data:
    
    The rankings create PREFERENCE PAIRS:
    If ranking = [A:rank1, B:rank2, C:rank3], we derive:
        - A > B (A is preferred over B)
        - A > C (A is preferred over C)
        - B > C (B is preferred over C)
    
    These pairs are the EXACT format used for:
    - DPO (Direct Preference Optimization) — newer, simpler RLHF alternative
    - RLHF Reward Model training — the classic approach
    - Best-of-N sampling — generate N responses, pick the one the reward model likes best
    """
    db = get_database()
    
    # Verify the prompt exists
    try:
        prompt = await db["prompts"].find_one({"_id": ObjectId(eval_data.prompt_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid prompt ID format")
    
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Verify all referenced response IDs exist
    for score in eval_data.scores:
        try:
            response = await db["responses"].find_one({"_id": ObjectId(score.response_id)})
            if not response:
                raise HTTPException(
                    status_code=404,
                    detail=f"Response {score.response_id} not found"
                )
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid response ID format: {score.response_id}"
            )
    
    # Save the evaluation
    eval_doc = EvaluationInDB(
        prompt_id=eval_data.prompt_id,
        evaluator_id=eval_data.evaluator_id,
        rankings=[r.model_dump() for r in eval_data.rankings],
        scores=[s.model_dump() for s in eval_data.scores],
        feedback=eval_data.feedback,
    )
    
    result = await db["evaluations"].insert_one(eval_doc.model_dump())
    
    return {
        "id": str(result.inserted_id),
        "prompt_id": eval_data.prompt_id,
        "evaluator_id": eval_data.evaluator_id,
        "rankings": [r.model_dump() for r in eval_data.rankings],
        "scores": [s.model_dump() for s in eval_data.scores],
        "feedback": eval_data.feedback,
        "message": "Evaluation saved successfully",
    }


@router.get("/")
async def list_evaluations(
    prompt_id: str = None,
    evaluator_id: str = None,
    skip: int = 0,
    limit: int = 50,
):
    """
    List evaluations with optional filters.
    
    Query params:
        ?prompt_id=xxx → evaluations for a specific prompt
        ?evaluator_id=xxx → evaluations by a specific person
    
    This is useful for:
    - Showing evaluation history on the dashboard
    - Computing per-prompt metrics
    - Analyzing annotator patterns (do they have biases?)
    """
    db = get_database()
    
    # Build filter query (like Mongoose's .find({ field: value }))
    query = {}
    if prompt_id:
        query["prompt_id"] = prompt_id
    if evaluator_id:
        query["evaluator_id"] = evaluator_id
    
    cursor = db["evaluations"].find(query).sort("created_at", -1).skip(skip).limit(limit)
    
    evaluations = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        evaluations.append(doc)
    
    total = await db["evaluations"].count_documents(query)
    
    return {
        "evaluations": evaluations,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/export/preferences")
async def export_preference_pairs():
    """
    Export evaluation data as preference pairs for RLHF training.
    
    🧠 AI CONCEPT — Preference Pair Format:
    
    RLHF/DPO training expects data in this format:
    {
        "prompt": "The original question",
        "chosen": "The response the human preferred",
        "rejected": "The response the human did NOT prefer"
    }
    
    This endpoint transforms our ranking data into this format.
    
    In an interview, you can say:
    "Our system doesn't just collect feedback — it can export 
    preference pairs in the format required by DPO and RLHF 
    training pipelines. This bridges the gap between annotation 
    and model improvement."
    """
    db = get_database()
    
    pairs = []
    
    # Get all evaluations that have rankings
    cursor = db["evaluations"].find({"rankings": {"$exists": True, "$ne": []}})
    
    async for eval_doc in cursor:
        rankings = eval_doc.get("rankings", [])
        if len(rankings) < 2:
            continue
        
        # Sort by rank (1 = best)
        sorted_rankings = sorted(rankings, key=lambda r: r["rank"])
        
        # Get the prompt text
        try:
            prompt_doc = await db["prompts"].find_one(
                {"_id": ObjectId(eval_doc["prompt_id"])}
            )
        except Exception:
            continue
        
        if not prompt_doc:
            continue
        
        # Create preference pairs from rankings
        # If ranks are [A=1, B=2, C=3], we create pairs:
        # (A chosen, B rejected), (A chosen, C rejected), (B chosen, C rejected)
        for i in range(len(sorted_rankings)):
            for j in range(i + 1, len(sorted_rankings)):
                chosen_id = sorted_rankings[i]["response_id"]
                rejected_id = sorted_rankings[j]["response_id"]
                
                try:
                    chosen_doc = await db["responses"].find_one(
                        {"_id": ObjectId(chosen_id)}
                    )
                    rejected_doc = await db["responses"].find_one(
                        {"_id": ObjectId(rejected_id)}
                    )
                except Exception:
                    continue
                
                if chosen_doc and rejected_doc:
                    pairs.append({
                        "prompt": prompt_doc["text"],
                        "chosen": chosen_doc["response_text"],
                        "chosen_model": chosen_doc["model_name"],
                        "rejected": rejected_doc["response_text"],
                        "rejected_model": rejected_doc["model_name"],
                        "evaluator_id": eval_doc.get("evaluator_id", "anonymous"),
                    })
    
    return {
        "total_pairs": len(pairs),
        "format": "DPO/RLHF preference pairs",
        "pairs": pairs,
    }
