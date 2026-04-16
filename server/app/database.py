"""
Database connection module — connects to MongoDB using Motor (async driver).

🧠 TEACHING NOTE:
In Express + Mongoose, you'd do:
    mongoose.connect(process.env.MONGO_URI)
    const User = mongoose.model('User', userSchema)

In FastAPI + Motor, it's similar but async-native:
    client = AsyncIOMotorClient(MONGO_URI)
    db = client["my_database"]
    collection = db["users"]

KEY DIFFERENCE: Motor doesn't have "models" like Mongoose.
Instead, we use Pydantic for validation and Motor for raw MongoDB operations.
Think of it as: Pydantic = schema validation, Motor = database driver.

WHY ASYNC?
Express handles concurrency via its event loop (single-threaded, non-blocking).
FastAPI does the same but with Python's `async/await` — Motor is the async
version of PyMongo, just like how you'd use async Mongoose operations.
"""

from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings


# ── Database Connection ──────────────────────────────────────────────
# These are module-level variables. They start as None and get initialized
# when the app starts up (see main.py's lifespan event).
# 
# This pattern is equivalent to:
#   let db;
#   mongoose.connect(uri).then(() => { db = mongoose.connection.db })

client: AsyncIOMotorClient | None = None
db = None


async def connect_to_mongo():
    """
    Called once when the FastAPI app starts.
    Opens a connection pool to MongoDB Atlas.
    
    Motor uses connection pooling by default (like Mongoose),
    so we create ONE client and reuse it for all requests.
    """
    global client, db
    
    print("[*] Connecting to MongoDB...")
    
    # Use certifi for safe CA roots across OSs
    import certifi
    client = AsyncIOMotorClient(
        settings.mongodb_uri,
        tlsCAFile=certifi.where()
    )
    
    db = client[settings.database_name]
    
    # Verify the connection works (ping the server)
    try:
        await client.admin.command("ping")
        print(f"[OK] Connected to MongoDB - database: '{settings.database_name}'")
    except Exception as e:
        print(f"[ERROR] MongoDB connection failed: {e}")
        raise

async def close_mongo_connection():
    """
    Called when the FastAPI app shuts down.
    Closes the connection pool gracefully.
    """
    global client
    
    if client:
        client.close()
        print("[*] MongoDB connection closed.")

def get_database():
    """
    Returns the database instance.
    """
    return db
