import os
from functools import lru_cache

from fastapi import Request

from app.embedding.embedding_client import EmbeddingClient
from app.logging_config import get_logger
from app.repositories.entry_repository import EntryRepository
from app.repositories.in_memory_entry_repository import InMemoryEntryRepository
from app.repositories.vector_repository import VectorRepository
from app.services.entry_service import EntryService

logger = get_logger(__name__)


@lru_cache
def _repository() -> EntryRepository:
    logger.debug("REPOSITORY_TYPE=%s ENTRIES_TABLE_NAME=%s", os.getenv("REPOSITORY_TYPE"), os.getenv("ENTRIES_TABLE_NAME"))
    if os.getenv("REPOSITORY_TYPE") == "dynamodb":
        logger.info("Using DynamoDBEntryRepository")
        from app.repositories.dynamodb_entry_repository import DynamoDBEntryRepository
        return DynamoDBEntryRepository(os.environ["ENTRIES_TABLE_NAME"])
    logger.info("Using InMemoryEntryRepository")
    return InMemoryEntryRepository()


@lru_cache
def _embedding_client() -> EmbeddingClient:
    if os.getenv("EMBEDDING_TYPE") == "openai":
        from app.embedding.openai_embedding_client import OpenAIEmbeddingClient
        return OpenAIEmbeddingClient()
    from app.embedding.in_memory_embedding_client import InMemoryEmbeddingClient
    return InMemoryEmbeddingClient()


@lru_cache
def _vector_repository() -> VectorRepository:
    if os.getenv("VECTOR_REPOSITORY_TYPE") == "pinecone":
        from app.repositories.pinecone_vector_repository import PineconeVectorRepository
        return PineconeVectorRepository()
    from app.repositories.in_memory_vector_repository import InMemoryVectorRepository
    return InMemoryVectorRepository()


def get_entry_service() -> EntryService:
    return EntryService(_repository())


def get_current_user_id(request: Request) -> str:
    event = request.scope.get("aws.event", {})
    try:
        return event["requestContext"]["authorizer"]["claims"]["sub"]
    except (KeyError, TypeError):
        return os.getenv("DEV_USER_ID", "dev-user")
