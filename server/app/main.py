"""
Main FastAPI application — the entry point.

🧠 TEACHING NOTE — FastAPI vs Express app setup:

Express:
    const app = express();
    app.use(cors());
    app.use(express.json());
    app.use('/api', routes);
    app.listen(3000);

FastAPI equivalent:
    app = FastAPI()
    app.add_middleware(CORSMiddleware, ...)
    app.include_router(prompts.router)
    uvicorn.run(app, port=8000)

Key differences:
1. FastAPI parses JSON automatically (no express.json() needed)
2. CORS is a middleware you add explicitly
3. Startup/shutdown events use a "lifespan" context manager
4. FastAPI generates API docs automatically at /docs (Swagger)
   and /redoc — this is a massive productivity win!
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection
from app.routers import prompts, evaluations, metrics


# ── Lifespan Events ──────────────────────────────────────────────
# This is like Express's app.listen() callback + process.on('SIGTERM')
# It runs code when the server starts and stops.

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage startup and shutdown events.
    
    'yield' splits this into two phases:
    - Before yield: runs on STARTUP (connect to DB)
    - After yield: runs on SHUTDOWN (close DB connection)
    
    In Express, you'd do:
        mongoose.connect(uri).then(() => {
            app.listen(3000, () => console.log("Ready!"));
        });
        process.on('SIGTERM', () => mongoose.disconnect());
    """
    # STARTUP
    await connect_to_mongo()
    print("[OK] LLM Evaluation Dashboard API is ready!")
    print("[INFO] API docs available at: http://localhost:8000/docs")
    
    yield  # App runs here, handling requests
    
    # SHUTDOWN
    await close_mongo_connection()
    print("[INFO] Server shut down gracefully.")


# ── Create FastAPI App ───────────────────────────────────────────
app = FastAPI(
    title="LLM Evaluation Dashboard API",
    description=(
        "API for comparing LLM outputs, collecting human evaluations, "
        "and computing quality metrics. Built as a preference data "
        "collection tool for RLHF/DPO training pipelines."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS Middleware ──────────────────────────────────────────────
# Without this, the React frontend (localhost:5173) can't call 
# the API (localhost:8000) — browser blocks cross-origin requests.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],        # Allow GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],        # Allow all headers
)

# ── Register Routers ─────────────────────────────────────────────
# Like app.use('/api/prompts', promptsRouter) in Express
app.include_router(prompts.router)
app.include_router(evaluations.router)
app.include_router(metrics.router)


# ── Health Check ─────────────────────────────────────────────────
@app.get("/", tags=["health"])
async def health_check():
    """
    Simple health check endpoint.
    In production, you'd also check DB connectivity here.
    """
    return {
        "status": "healthy",
        "service": "llm-eval-dashboard-api",
        "version": "1.0.0",
    }


# ── Run with: uvicorn app.main:app --reload ─────────────────────
# The --reload flag is like nodemon — auto-restarts on file changes.
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,  # Auto-reload on code changes (like nodemon)
    )
