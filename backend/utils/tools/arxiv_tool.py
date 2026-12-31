"""ArXiv research retriever tool with sync & async structured execution and rate limiting."""

import asyncio
import logging
import arxiv
from langchain_core.documents import Document
from langchain_core.tools import StructuredTool

from utils.tools.rate_limiter import async_retry_with_backoff, retry_with_backoff

logger = logging.getLogger(__name__)


# Searches arXiv for up to 2 research papers and retries if the request fails
@retry_with_backoff(max_attempts=3, min_seconds=1.0, max_seconds=8.0)
def _call_arxiv_retriever(query: str) -> list[Document]:
    search = arxiv.Search(query=query[:300], max_results=2)
    results = arxiv.Client().results(search)
    return [
        Document(
            page_content=result.summary,
            metadata={
                "Entry ID": result.entry_id,
                "Published": result.updated.date(),
                "Title": result.title,
                "Authors": ", ".join(author.name for author in result.authors),
            },
        )
        for result in results
    ]


# Runs the arXiv search in a background thread so async code is not blocked
async def _acall_arxiv_retriever(query: str) -> list[Document]:
    return await asyncio.to_thread(_call_arxiv_retriever, query)


# Searches arXiv synchronously and returns papers or a safe message if nothing is found
def search_arxiv_sync(query: str) -> list[Document]:
    """Search for relevant publications on arXiv."""
    logger.info("Executing search_arxiv (sync) with query: '%s'", query)
    try:
        docs = _call_arxiv_retriever(query)
        if docs:
            logger.info("search_arxiv found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on arXiv", metadata={"source": "arxiv", "query": query})]
    except Exception as exc:
        logger.warning("search_arxiv error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from arXiv: {exc}", metadata={"source": "arxiv", "error": str(exc)})]


# Searches arXiv asynchronously with retries and returns papers or a safe message
async def search_arxiv_async(query: str) -> list[Document]:
    """Search for relevant publications on arXiv asynchronously with rate limiting."""
    logger.info("Executing search_arxiv (async) with query: '%s'", query)
    try:
        docs = await async_retry_with_backoff(_acall_arxiv_retriever, query, max_attempts=3, min_seconds=1.0, max_seconds=8.0)
        if docs:
            logger.info("asearch_arxiv found %d document(s)", len(docs))
            return docs
        return [Document(page_content="No results found on arXiv", metadata={"source": "arxiv", "query": query})]
    except Exception as exc:
        logger.warning("asearch_arxiv error after retries: %s", exc)
        return [Document(page_content=f"Error retrieving from arXiv: {exc}", metadata={"source": "arxiv", "error": str(exc)})]


search_arxiv = StructuredTool.from_function(
    func=search_arxiv_sync,
    coroutine=search_arxiv_async,
    name="search_arxiv",
    description="Search for relevant academic publications and preprints on arXiv.",
)
