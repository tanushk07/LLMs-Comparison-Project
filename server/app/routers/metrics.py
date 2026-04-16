"""
Metrics Router — computes and serves evaluation analytics.

🧠 TEACHING NOTE — Why Metrics Matter:

Raw evaluations are useful, but AGGREGATED metrics tell the story:
- "GPT-4 has an average score of 4.2 across 200 evaluations"
- "Claude wins 65% of head-to-head comparisons"
- "Our annotators agree 78% of the time (substantial agreement)"

These metrics answer the question every AI company asks:
"Which model is actually better, and can we trust our data?"

🧠 AI CONCEPT — Annotator Agreement (Cohen's Kappa):

If 2 annotators both rate a response 5/5, they agree.
But agreement alone isn't enough — they might agree by CHANCE.
(If everyone rates everything 5, they "agree" but it's useless.)

Cohen's Kappa adjusts for chance:
    κ = (observed_agreement - chance_agreement) / (1 - chance_agreement)

Interpretation:
    κ < 0.20  → Slight agreement (basically random, data is unreliable)
    0.20-0.40 → Fair
    0.40-0.60 → Moderate
    0.60-0.80 → Substantial (good! data is trustworthy)
    0.80-1.00 → Near-perfect

In your interview: "We implemented inter-annotator agreement 
metrics using Cohen's Kappa to ensure data quality before it 
enters the training pipeline."
"""

from collections import defaultdict
from fastapi import APIRouter

from app.database import get_database

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/")
async def get_global_metrics():
    """
    Compute and return global evaluation metrics.
    
    This powers the main dashboard view:
    - Model leaderboard (who's winning?)
    - Score distributions
    - Dimension breakdowns
    - Overall stats
    """
    db = get_database()
    
    # ── Basic counts ─────────────────────────────────────────────
    total_prompts = await db["prompts"].count_documents({})
    total_responses = await db["responses"].count_documents({})
    total_evaluations = await db["evaluations"].count_documents({})
    
    if total_evaluations == 0:
        return {
            "total_prompts": total_prompts,
            "total_responses": total_responses,
            "total_evaluations": total_evaluations,
            "model_leaderboard": [],
            "dimension_breakdown": {},
            "annotator_agreement": {
                "cohens_kappa": None,
                "interpretation": "Not enough data",
            },
        }
    
    # ── Model Leaderboard ────────────────────────────────────────
    # Aggregate scores per model
    model_scores = defaultdict(list)       # model → [score1, score2, ...]
    model_wins = defaultdict(int)          # model → win count
    model_dimension_scores = defaultdict(lambda: defaultdict(list))  # model → dim → [scores]
    total_comparisons = 0
    
    # Process all evaluations
    cursor = db["evaluations"].find({})
    async for eval_doc in cursor:
        # Process scores
        for score_entry in eval_doc.get("scores", []):
            # Look up which model this response belongs to
            try:
                from bson import ObjectId
                response = await db["responses"].find_one(
                    {"_id": ObjectId(score_entry["response_id"])}
                )
                if response:
                    model_name = response["model_name"]
                    model_scores[model_name].append(score_entry["score"])
                    
                    # Process dimension scores if present
                    dims = score_entry.get("dimensions")
                    if dims:
                        for dim_name, dim_score in dims.items():
                            model_dimension_scores[model_name][dim_name].append(dim_score)
            except Exception:
                continue
        
        # Process rankings (for win rate)
        rankings = eval_doc.get("rankings", [])
        if rankings:
            # Find the rank-1 response (the winner)
            for ranking in rankings:
                if ranking["rank"] == 1:
                    try:
                        response = await db["responses"].find_one(
                            {"_id": ObjectId(ranking["response_id"])}
                        )
                        if response:
                            model_wins[response["model_name"]] += 1
                            total_comparisons += 1
                    except Exception:
                        continue
    
    # Build leaderboard
    all_models = set(list(model_scores.keys()) + list(model_wins.keys()))
    leaderboard = []
    for model in all_models:
        scores = model_scores.get(model, [])
        avg_score = sum(scores) / len(scores) if scores else 0
        win_count = model_wins.get(model, 0)
        win_rate = win_count / total_comparisons if total_comparisons > 0 else 0
        
        leaderboard.append({
            "model": model,
            "avg_score": round(avg_score, 2),
            "win_rate": round(win_rate, 3),
            "win_count": win_count,
            "total_evals": len(scores),
        })
    
    # Sort by average score (desc)
    leaderboard.sort(key=lambda x: x["avg_score"], reverse=True)
    
    # ── Dimension Breakdown ──────────────────────────────────────
    dimension_breakdown = {}
    for model, dims in model_dimension_scores.items():
        dimension_breakdown[model] = {}
        for dim_name, dim_scores in dims.items():
            dimension_breakdown[model][dim_name] = round(
                sum(dim_scores) / len(dim_scores), 2
            ) if dim_scores else 0
    
    # ── Annotator Agreement (Simplified Cohen's Kappa) ───────────
    kappa_result = await _compute_annotator_agreement(db)
    
    return {
        "total_prompts": total_prompts,
        "total_responses": total_responses,
        "total_evaluations": total_evaluations,
        "model_leaderboard": leaderboard,
        "dimension_breakdown": dimension_breakdown,
        "annotator_agreement": kappa_result,
    }


@router.get("/{prompt_id}")
async def get_prompt_metrics(prompt_id: str):
    """
    Get metrics for a specific prompt — how different models performed.
    Useful for drill-down from the dashboard.
    """
    db = get_database()
    
    # Get all evaluations for this prompt
    cursor = db["evaluations"].find({"prompt_id": prompt_id})
    
    model_scores = defaultdict(list)
    rankings_data = []
    
    async for eval_doc in cursor:
        for score_entry in eval_doc.get("scores", []):
            try:
                from bson import ObjectId
                response = await db["responses"].find_one(
                    {"_id": ObjectId(score_entry["response_id"])}
                )
                if response:
                    model_scores[response["model_name"]].append(score_entry["score"])
            except Exception:
                continue
        
        rankings = eval_doc.get("rankings", [])
        if rankings:
            rankings_data.append(rankings)
    
    # Compute per-model stats
    model_stats = {}
    for model, scores in model_scores.items():
        model_stats[model] = {
            "avg_score": round(sum(scores) / len(scores), 2) if scores else 0,
            "min_score": min(scores) if scores else 0,
            "max_score": max(scores) if scores else 0,
            "total_ratings": len(scores),
            "score_distribution": {
                str(i): scores.count(i) for i in range(1, 6)
            },
        }
    
    return {
        "prompt_id": prompt_id,
        "model_stats": model_stats,
        "total_evaluations": len(rankings_data),
    }


async def _compute_annotator_agreement(db) -> dict:
    """
    Compute a simplified inter-annotator agreement metric.
    
    🧠 FULL EXPLANATION:
    
    True Cohen's Kappa requires PAIRS of annotators rating the SAME items.
    For simplicity, we compute how often different annotators give the 
    SAME ranking order for the same prompt.
    
    In production, you'd use:
    - Krippendorff's Alpha (handles multiple annotators)
    - Fleiss' Kappa (multi-annotator extension of Cohen's)
    - Or specialized metrics from annotation quality libraries
    """
    from collections import Counter
    
    # Group evaluations by prompt_id
    prompt_evals = defaultdict(list)
    cursor = db["evaluations"].find({"rankings": {"$exists": True, "$ne": []}})
    
    async for eval_doc in cursor:
        prompt_evals[eval_doc["prompt_id"]].append(eval_doc)
    
    # Only consider prompts with 2+ evaluations
    agreements = 0
    comparisons = 0
    
    for prompt_id, evals in prompt_evals.items():
        if len(evals) < 2:
            continue
        
        # Compare each pair of evaluations for this prompt
        for i in range(len(evals)):
            for j in range(i + 1, len(evals)):
                rankings_i = sorted(evals[i].get("rankings", []), key=lambda r: r.get("response_id", ""))
                rankings_j = sorted(evals[j].get("rankings", []), key=lambda r: r.get("response_id", ""))
                
                if not rankings_i or not rankings_j:
                    continue
                
                # Check if ranking order matches
                order_i = [r.get("response_id") for r in sorted(rankings_i, key=lambda r: r.get("rank", 0))]
                order_j = [r.get("response_id") for r in sorted(rankings_j, key=lambda r: r.get("rank", 0))]
                
                comparisons += 1
                if order_i == order_j:
                    agreements += 1
    
    if comparisons == 0:
        return {
            "cohens_kappa": None,
            "observed_agreement": None,
            "interpretation": "Not enough paired evaluations (need 2+ annotators on same prompt)",
            "total_comparisons": 0,
        }
    
    observed_agreement = agreements / comparisons
    
    # Simplified kappa (assuming random chance = 1/n! for n items)
    # For 2 items: chance = 0.5, for 3 items: chance = 1/6
    chance_agreement = 0.5  # simplified assumption
    
    if chance_agreement >= 1.0:
        kappa = 1.0
    else:
        kappa = (observed_agreement - chance_agreement) / (1 - chance_agreement)
    
    # Interpret kappa
    if kappa < 0.20:
        interpretation = "Slight agreement (data quality concern)"
    elif kappa < 0.40:
        interpretation = "Fair agreement"
    elif kappa < 0.60:
        interpretation = "Moderate agreement"
    elif kappa < 0.80:
        interpretation = "Substantial agreement (good data quality)"
    else:
        interpretation = "Near-perfect agreement (excellent data quality)"
    
    return {
        "cohens_kappa": round(kappa, 3),
        "observed_agreement": round(observed_agreement, 3),
        "interpretation": interpretation,
        "total_comparisons": comparisons,
    }
