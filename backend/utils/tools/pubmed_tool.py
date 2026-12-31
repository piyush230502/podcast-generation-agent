"""PubMed research retriever tool with sync & async execution and rate limiting."""

import asyncio
import logging
from langchain_community.retrievers import PubMedRetriever
from langchain_core.documents import Document
from langchain_core.tools import StructuredTool

from utils.tools.rate_limiter import async_retry_with_backoff, retry_with_backoff

logger = logging.getLogger(__name__)


# Calls PubMed to fetch matching research articles and retries on failure
@retry_with_backoff(max_attempts=3, min_seconds=1.5, max_seconds=10.0)
def _call_pubmed_retriever(query: str) -> list[Document]:
    retriever = PubMedRetriever()
    return retriever.invoke(query)


# Runs the PubMed search in a background thread so async code is not blocked
async def _acall_pubmed_retriever(query: str) -> list[Document]:
    return await asyncio.to_thread(_call_pubmed_retriever, query)


# Searches PubMed synchronously and returns articles or a safe message if empty
def search_pubmed_sync(query: str) -> list[Document]:
    """Search for biomedical and life sciences literature on PubMed."""
    logger.info("Executing search_pubmed (sync) with query: '%s'", query)
    try:
        docs = _call_pubmed_retriever(query)
        if docs:
            logger.info("search_pubmed found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on PubMed", metadata={"source": "pubmed", "query": query})]
    except Exception as exc:
        logger.warning("search_pubmed error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from PubMed: {exc}", metadata={"source": "pubmed", "error": str(exc)})]


# Searches PubMed asynchronously with retries and returns articles or a safe message
async def search_pubmed_async(query: str) -> list[Document]:
    """Search for biomedical literature on PubMed asynchronously with rate limiting."""
    logger.info("Executing search_pubmed (async) with query: '%s'", query)
    try:
        docs = await async_retry_with_backoff(_acall_pubmed_retriever, query, max_attempts=3, min_seconds=1.5, max_seconds=10.0)
        if docs:
            logger.info("asearch_pubmed found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on PubMed", metadata={"source": "pubmed", "query": query})]
    except Exception as exc:
        logger.warning("asearch_pubmed error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from PubMed: {exc}", metadata={"source": "pubmed", "error": str(exc)})]


search_pubmed = StructuredTool.from_function(
    func=search_pubmed_sync,
    coroutine=search_pubmed_async,
    name="search_pubmed",
    description="Search for biomedical and life sciences literature on PubMed.",
)
