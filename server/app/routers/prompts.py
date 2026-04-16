"""
Prompts Router — handles prompt submission and retrieval.

🧠 TEACHING NOTE — FastAPI Routers vs Express Routers:

Express:
    const router = express.Router();
    router.post('/prompts', async (req, res) => { ... });
    app.use('/api', router);

FastAPI:
    router = APIRouter(prefix="/api/prompts")
    @router.post("/")
    async def create_prompt(data: PromptCreate): ...
    app.include_router(router)

Key difference: FastAPI automatically validates request bodies
using Pydantic models. If the client sends bad data, they get
a 422 error with details — no manual validation needed!

In Express, you'd write: if (!req.body.text) return res.status(400)...
In FastAPI, the model definition IS the validation.
"""

import asyncio
from fastapi import APIRouter, HTTPException
from bson import ObjectId

from app.database import get_database
from app.models.schemas import (
    PromptCreate,
    PromptResponse,
    PromptInDB,
    LLMResponseInDB,
    LLMResponseOut,
)
from app.providers.registry import get_provider, list_available_models


router = APIRouter(prefix="/api/prompts", tags=["prompts"])


@router.post("/", response_model=dict, status_code=201)
async def create_prompt(prompt_data: PromptCreate):
    """
    Submit a prompt and generate responses from selected LLMs.
    
    This is the MAIN flow of the app:
    1. Save the prompt to MongoDB
    2. Call all selected LLMs in PARALLEL
    3. Save each response to MongoDB
    4. Return everything to the frontend
    
    🧠 PARALLEL EXECUTION:
    We use asyncio.gather() to call all LLMs simultaneously.
    This is like Promise.all() in JavaScript:
        const results = await Promise.all([
            openai.generate(prompt),
            claude.generate(prompt),
        ])
    
    Without parallel execution, querying 3 models that each take
    1 second would take 3 seconds total. With parallel: ~1 second.
    """
    db = get_database()
    
    # 1. Save the prompt to MongoDB
    prompt_doc = PromptInDB(
        text=prompt_data.text,
        models=prompt_data.models,
        config=prompt_data.config,
    )
    result = await db["prompts"].insert_one(prompt_doc.model_dump())
    prompt_id = str(result.inserted_id)
    
    # 2. Call all selected LLMs in parallel
    async def call_llm(model_id: str):
        """Call a single LLM and handle errors gracefully."""
        try:
            provider = get_provider(model_id)
            llm_result = await provider.generate(
                prompt=prompt_data.text,
                config=prompt_data.config,
            )
            return {
                "model_id": model_id,
                "result": llm_result,
                "error": None,
            }
        except Exception as e:
            # If one LLM fails, we don't want to fail the entire request
            # This is important in production: one flaky API shouldn't 
            # block the others
            return {
                "model_id": model_id,
                "result": None,
                "error": str(e),
            }
    
    # asyncio.gather = Promise.all() — runs all LLM calls concurrently
    llm_results = await asyncio.gather(
        *[call_llm(model_id) for model_id in prompt_data.models]
    )
    
    # 3. Save responses to MongoDB
    responses_out = []
    for llm_data in llm_results:
        if llm_data["error"]:
            # Still record failed attempts (important for debugging)
            response_doc = LLMResponseInDB(
                prompt_id=prompt_id,
                model_name=llm_data["model_id"],
                response_text=f"[ERROR] {llm_data['error']}",
                token_count=0,
                latency_ms=0,
            )
        else:
            result_obj = llm_data["result"]
            response_doc = LLMResponseInDB(
                prompt_id=prompt_id,
                model_name=result_obj.model,
                response_text=result_obj.text,
                token_count=result_obj.token_count,
                latency_ms=result_obj.latency_ms,
            )
        
        res = await db["responses"].insert_one(response_doc.model_dump())
        
        responses_out.append(
            LLMResponseOut(
                id=str(res.inserted_id),
                prompt_id=prompt_id,
                model_name=response_doc.model_name,
                response_text=response_doc.response_text,
                token_count=response_doc.token_count,
                latency_ms=response_doc.latency_ms,
                created_at=response_doc.created_at,
            ).model_dump(mode="json")
        )
    
    # 4. Return the prompt + all responses
    return {
        "prompt_id": prompt_id,
        "text": prompt_data.text,
        "models": prompt_data.models,
        "responses": responses_out,
    }


@router.get("/", response_model=list)
async def list_prompts(skip: int = 0, limit: int = 20):
    """
    List all prompts, newest first.
    
    Query params 'skip' and 'limit' work like MongoDB's .skip().limit()
    This is basic pagination — in Express you'd do:
        Prompt.find().sort({createdAt: -1}).skip(skip).limit(limit)
    """
    db = get_database()
    
    cursor = db["prompts"].find().sort("created_at", -1).skip(skip).limit(limit)
    prompts = []
    
    async for doc in cursor:
        # Count responses for this prompt
        response_count = await db["responses"].count_documents(
            {"prompt_id": str(doc["_id"])}
        )
        prompts.append(
            PromptResponse(
                id=str(doc["_id"]),
                text=doc["text"],
                models=doc["models"],
                config=doc["config"],
                created_at=doc["created_at"],
                response_count=response_count,
            ).model_dump(mode="json")
        )
    
    return prompts


@router.get("/{prompt_id}")
async def get_prompt_with_responses(prompt_id: str):
    """
    Get a single prompt with all its LLM responses.
    
    This is what the frontend calls when displaying the 
    side-by-side comparison view.
    """
    db = get_database()
    
    # Fetch the prompt
    try:
        prompt_doc = await db["prompts"].find_one({"_id": ObjectId(prompt_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid prompt ID format")
    
    if not prompt_doc:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Fetch all responses for this prompt
    cursor = db["responses"].find({"prompt_id": prompt_id})
    responses = []
    async for doc in cursor:
        responses.append(
            LLMResponseOut(
                id=str(doc["_id"]),
                prompt_id=doc["prompt_id"],
                model_name=doc["model_name"],
                response_text=doc["response_text"],
                token_count=doc["token_count"],
                latency_ms=doc["latency_ms"],
                created_at=doc["created_at"],
            ).model_dump(mode="json")
        )
    
    # Fetch evaluations for this prompt
    eval_cursor = db["evaluations"].find({"prompt_id": prompt_id})
    evaluations = []
    async for doc in eval_cursor:
        doc["_id"] = str(doc["_id"])
        evaluations.append(doc)
    
    return {
        "prompt": PromptResponse(
            id=str(prompt_doc["_id"]),
            text=prompt_doc["text"],
            models=prompt_doc["models"],
            config=prompt_doc["config"],
            created_at=prompt_doc["created_at"],
            response_count=len(responses),
        ).model_dump(mode="json"),
        "responses": responses,
        "evaluations": evaluations,
    }


@router.get("/models/available")
async def get_available_models():
    """
    Return the list of available LLM models.
    The frontend uses this to populate the model selector checkboxes.
    """
    return {"models": list_available_models()}
