"""
MongoDB connection manager.

Provides a singleton MongoClient that is reused across the application.
"""

from loguru import logger
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

from src.settings import settings


class MongoDatabaseConnector:
    """Singleton MongoDB client. Returns the same MongoClient instance on every instantiation."""

    _instance: MongoClient | None = None

    def __new__(cls, *args, **kwargs) -> MongoClient:
        if cls._instance is None:
            try:
                cls._instance = MongoClient(settings.DATABASE_HOST)
            except ConnectionFailure as e:
                logger.error(f"Could not connect to MongoDB: {e!s}")
                raise

        logger.info(f"Connected to MongoDB at: {settings.DATABASE_HOST}")
        return cls._instance


connection = MongoDatabaseConnector()
