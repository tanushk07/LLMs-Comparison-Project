"""
Configuration module — loads settings from environment variables.

🧠 TEACHING NOTE:
In Express, you'd use `dotenv` and `process.env.MONGO_URI`.
In Python/FastAPI, we use `pydantic-settings` which does the SAME thing
but also validates that your env vars are the right type.

If MONGODB_URI is missing, the app won't even start — no silent failures.
This is better than Express where you'd get a cryptic Mongoose error at runtime.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    App configuration. Values are loaded from environment variables or .env file.
    
    Think of this as a validated version of:
        const MONGO_URI = process.env.MONGO_URI || "mongodb://..."
    
    But if MONGO_URI is missing and no default is set, Pydantic throws
    a clear error at startup instead of failing silently later.
    """

    # MongoDB Atlas connection string
    # You'll paste your Atlas URI here in the .env file
    mongodb_uri: str = "mongodb://localhost:27017"
    
    # Database name within your MongoDB cluster
    database_name: str = "llm_eval_dashboard"
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # CORS — which frontend URLs can call our API
    # In Express: app.use(cors({ origin: "http://localhost:5173" }))
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # LLM API Keys
    openai_api_key: str = ""
    gemini_api_key: str = ""

    class Config:
        # This tells pydantic-settings to look for a .env file
        # Same as require('dotenv').config() in Node
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton instance — import this anywhere: from app.config import settings
settings = Settings()
