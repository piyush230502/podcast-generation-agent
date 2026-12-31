"""Wikipedia research retriever tool with sync & async execution and rate limiting."""

import asyncio
import logging
from langchain_community.retrievers import WikipediaRetriever
from langchain_core.documents import Document
from langchain_core.tools import StructuredTool

from utils.tools.rate_limiter import async_retry_with_backoff, retry_with_backoff

logger = logging.getLogger(__name__)


# Calls Wikipedia to fetch up to 2 matching articles and retries on failure
@retry_with_backoff(max_attempts=3, min_seconds=1.0, max_seconds=8.0)
def _call_wikipedia_retriever(query: str) -> list[Document]:
    retriever = WikipediaRetriever(top_k_results=2)
    return retriever.invoke(query)


# Runs the Wikipedia search in a background thread so async code is not blocked
async def _acall_wikipedia_retriever(query: str) -> list[Document]:
    return await asyncio.to_thread(_call_wikipedia_retriever, query)


# Searches Wikipedia synchronously and returns summaries or a safe message if empty
def search_wikipedia_sync(query: str) -> list[Document]:
    """Search for general knowledge and overview information on Wikipedia."""
    logger.info("Executing search_wikipedia (sync) with query: '%s'", query)
    try:
        docs = _call_wikipedia_retriever(query)
        if docs:
            logger.info("search_wikipedia found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on Wikipedia", metadata={"source": "wikipedia", "query": query})]
    except Exception as exc:
        logger.warning("search_wikipedia error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from Wikipedia: {exc}", metadata={"source": "wikipedia", "error": str(exc)})]


# Searches Wikipedia asynchronously with retries and returns summaries or a safe message
async def search_wikipedia_async(query: str) -> list[Document]:
    """Search for general knowledge on Wikipedia asynchronously with rate limiting."""
    logger.info("Executing search_wikipedia (async) with query: '%s'", query)
    try:
        docs = await async_retry_with_backoff(_acall_wikipedia_retriever, query, max_attempts=3, min_seconds=1.0, max_seconds=8.0)
        if docs:
            logger.info("asearch_wikipedia found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on Wikipedia", metadata={"source": "wikipedia", "query": query})]
    except Exception as exc:
        logger.warning("asearch_wikipedia error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from Wikipedia: {exc}", metadata={"source": "wikipedia", "error": str(exc)})]


search_wikipedia = StructuredTool.from_function(
    func=search_wikipedia_sync,
    coroutine=search_wikipedia_async,
    name="search_wikipedia",
    description="Search for general knowledge and overview information on Wikipedia.",
)
