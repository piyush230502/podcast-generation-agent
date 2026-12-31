"""Checkpointer module supporting MongoDB (sync & async) with fallback to MemorySaver."""

import logging
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

from config.settings import settings

logger = logging.getLogger(__name__)


# Returns a MongoDB state saver if configured, otherwise uses in-memory storage
def get_checkpointer(mongodb_uri: str | None = None) -> BaseCheckpointSaver:
    """Instantiate and return a checkpointer.
    
    Uses MongoDBSaver if mongodb_uri or settings.mongodb_uri is available.
    Otherwise gracefully falls back to MemorySaver.
    """
    uri = mongodb_uri or settings.mongodb_uri

    if uri:
        try:
            from langgraph.checkpoint.mongodb import MongoDBSaver
            from pymongo import MongoClient

            logger.info("Connecting to MongoDB checkpointer at %s (database: %s)", uri.split("@")[-1], settings.mongodb_db_name)
            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            client.admin.command("ping")
            saver = MongoDBSaver(
                client=client,
                db_name=settings.mongodb_db_name,
                checkpoint_collection_name=settings.mongodb_collection_name,
            )
            logger.info("Successfully connected to MongoDB checkpointer.")
            return saver
        except Exception as exc:
            logger.warning(
                "Failed to initialize MongoDB checkpointer (%s). Falling back to MemorySaver.",
                exc,
            )

    logger.info("Using in-memory checkpointer (MemorySaver).")
    return MemorySaver()


# Returns an async MongoDB state saver if configured, otherwise uses in-memory storage
def get_async_checkpointer(mongodb_uri: str | None = None) -> BaseCheckpointSaver:
    """Return an async-compatible checkpointer (MemorySaver or AsyncMongoDBSaver)."""
    uri = mongodb_uri or settings.mongodb_uri

    if uri:
        try:
            from langgraph.checkpoint.mongodb.aio import AsyncMongoDBSaver
            from pymongo import AsyncMongoClient

            logger.info("Connecting to Async MongoDB checkpointer at %s", uri.split("@")[-1])
            client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
            saver = AsyncMongoDBSaver(
                client=client,
                db_name=settings.mongodb_db_name,
                checkpoint_collection_name=settings.mongodb_collection_name,
            )
            return saver
        except Exception as exc:
            logger.warning("Async MongoDB checkpointer failed (%s). Falling back to MemorySaver.", exc)

    return MemorySaver()
