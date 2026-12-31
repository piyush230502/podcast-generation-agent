"""Async graph node functions for podcast generation with retry policies."""

import logging
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.prebuilt import ToolNode

from schemas.state import AgentState
from utils.prompts.loader import load_raw_template
from utils.tools import ALL_RESEARCH_TOOLS
from utils.tools.rate_limiter import async_retry_with_backoff

logger = logging.getLogger(__name__)


class PodcastGraphNodes:
    """Encapsulates async graph node operations bound to an LLM instance."""

    # Sets up the AI model and attaches the research search tools
    def __init__(self, model: BaseChatModel):
        self.model = model
        self.tools = ALL_RESEARCH_TOOLS
        self.model_with_tools = self.model.bind_tools(self.tools)
        self.tool_node = ToolNode(self.tools)

    # Step 1 (async): creates a high-level outline for the podcast topic
    async def apodcast_outline_node(self, state: AgentState) -> dict[str, Any]:
        """Generates a high-level outline for the podcast (Async with rate limiting & retry)."""
        logger.info("--- [NODE: apodcast_outline] (Async) ---")
        prompt_text = load_raw_template("podcast_outline.md")
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(content=state["task"]),
        ]
        response = await async_retry_with_backoff(
            self.model.ainvoke, messages, max_attempts=3, min_seconds=1.0, max_seconds=8.0
        )
        outline_content = response.content if isinstance(response.content, str) else str(response.content)
        logger.info("Async outline generated (%d chars)", len(outline_content))
        return {"outline": outline_content}

    # Step 2 (async): writes a new search query to gather research for the topic
    async def aresearch_plan_node(self, state: AgentState) -> dict[str, Any]:
        """Generates a research search query (Async)."""
        logger.info("--- [NODE: aresearch_plan] (Async) ---")
        prompt_text = load_raw_template("research_plan.md").format(queries=state.get("queries", []))
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(content=state["task"]),
        ]
        response = await async_retry_with_backoff(
            self.model.ainvoke, messages, max_attempts=3, min_seconds=1.0, max_seconds=8.0
        )
        query_text = (response.content if isinstance(response.content, str) else str(response.content)).strip()
        logger.info("Async generated research query: '%s'", query_text)

        queries = list(state.get("queries", []))
        queries.append(query_text)
        return {"queries": queries}

    # Step 3 (async): runs the search query using ArXiv, PubMed, or Wikipedia tools
    async def aresearch_agent_node(self, state: AgentState) -> dict[str, Any]:
        """Executes research search using tools asynchronously with concurrency protection (Async)."""
        logger.info("--- [NODE: aresearch_agent] (Async) ---")
        tool_calls = list(state.get("tool_calls", []))
        content = list(state.get("content", []))
        queries = state.get("queries", [])
        query = queries[-1] if queries else state["task"]

        prompt_text = load_raw_template("research_task.md").format(
            tool_calls=tool_calls,
            content=content,
        )
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(content=query),
        ]

        logger.info("Async invoking model with tools for query: '%s'", query)
        response_tool_calls = await async_retry_with_backoff(
            self.model_with_tools.ainvoke, messages, max_attempts=3, min_seconds=1.0, max_seconds=8.0
        )
        tool_calls.append(response_tool_calls)

        # Asynchronously invoke ToolNode
        tool_response = await self.tool_node.ainvoke({"messages": [response_tool_calls]})

        added_count = 0
        for message in tool_response.get("messages", []):
            if isinstance(message, ToolMessage):
                content.insert(0, str(message.content))
                added_count += 1

        new_search_count = state.get("search_count", 0) + 1
        logger.info("Async completed search #%d. Added %d evidence piece(s). Total: %d", new_search_count, added_count, len(content))

        return {
            "content": content,
            "tool_calls": tool_calls,
            "search_count": new_search_count,
        }

    # Step 4 (async): writes or revises the two-host podcast script
    async def agenerate_script_node(self, state: AgentState) -> dict[str, Any]:
        """Generates or revises the podcast script dialogue (Async)."""
        current_rev = state.get("revision_number", 1)
        logger.info("--- [NODE: agenerate_script] (Revision #%d) (Async) ---", current_rev)

        prompt_text = load_raw_template("writer.md").format(
            content=state.get("content", []),
            critique=state.get("critique", ""),
        )
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(
                content=f"{state['task']}\n\nHere is my outline:\n\n{state.get('outline', '')}"
            ),
        ]
        response = await async_retry_with_backoff(
            self.model.ainvoke, messages, max_attempts=3, min_seconds=1.5, max_seconds=10.0
        )
        draft_content = response.content if isinstance(response.content, str) else str(response.content)
        logger.info("Async generated script draft (%d chars)", len(draft_content))

        return {
            "draft": draft_content,
            "search_count": 0,
            "revision_number": current_rev + 1,
        }

    # Step 5 (async): reviews the script and suggests ways to improve it
    async def aperform_critique_node(self, state: AgentState) -> dict[str, Any]:
        """Critiques the draft podcast script (Async)."""
        logger.info("--- [NODE: aperform_critique] (Async) ---")
        prompt_text = load_raw_template("critique.md")
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(content=state.get("draft", "")),
        ]
        response = await async_retry_with_backoff(
            self.model.ainvoke, messages, max_attempts=3, min_seconds=1.0, max_seconds=8.0
        )
        critique_content = response.content if isinstance(response.content, str) else str(response.content)
        logger.info("Async generated critique (%d chars)", len(critique_content))
        return {"critique": critique_content}

    # Step 6 (async): turns the review feedback into a new research search query
    async def aresearch_critique_node(self, state: AgentState) -> dict[str, Any]:
        """Generates a targeted research query addressing critique feedback (Async)."""
        logger.info("--- [NODE: aresearch_critique] (Async) ---")
        prompt_text = load_raw_template("research_critique.md").format(
            queries=state.get("queries", [])
        )
        messages = [
            SystemMessage(content=prompt_text),
            HumanMessage(content=state.get("critique", "")),
        ]
        response = await async_retry_with_backoff(
            self.model.ainvoke, messages, max_attempts=3, min_seconds=1.0, max_seconds=8.0
        )
        new_query = (response.content if isinstance(response.content, str) else str(response.content)).strip()
        logger.info("Async critique-guided search query: '%s'", new_query)

        queries = list(state.get("queries", []))
        queries.append(new_query)
        return {"queries": queries}
