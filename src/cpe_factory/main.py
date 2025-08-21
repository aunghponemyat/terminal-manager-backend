from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from .api import create_app
from .config import Settings, get_settings
from .logging import configure_logger

settings: Settings = get_settings()

configure_logger(log_format=settings.LOG_FORMAT)

app: FastAPI = create_app()


async def get_db(db_uri: str) -> AsyncIOMotorDatabase:
    """Get asyncio database connection."""
    dbc: AsyncIOMotorClient = AsyncIOMotorClient(db_uri)

    try:
        await dbc.admin.command("ismaster")
        print("Connected to MongoDB server")
    except Exception as e:
        print("Failed to connect to MongoDB:", str(e))
    return dbc.get_database()


@app.on_event("startup")
async def startup_event():
    await get_db(
        f"mongodb://" f"{settings.db_host}:{settings.db_port}/" f"{settings.db_name}"
    )
