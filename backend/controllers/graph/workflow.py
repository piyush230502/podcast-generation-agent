"""Workflow module: constructs and compiles the async LangGraph StateGraph with retry policies."""

import logging
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.types import RetryPolicy

from controllers.graph.edges import should_continue, should_continue_tools
from controllers.graph.nodes import PodcastGraphNodes
from schemas.state import AgentState
from utils.llm import get_llm
from utils.storage import get_checkpointer

logger = logging.getLogger(__name__)


# Builds and connects all async LangGraph steps into a runnable podcast workflow
def build_podcast_graph(
    model: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    mongodb_uri: str | None = None,
) -> Any:
    """Build and compile the async LangGraph workflow for podcast generation."""
    if model is None:
        model = get_llm()

    if checkpointer is None:
        checkpointer = get_checkpointer(mongodb_uri=mongodb_uri)

    nodes = PodcastGraphNodes(model=model)

    workflow = StateGraph(AgentState)

    node_retry = RetryPolicy(
        max_attempts=3,
        backoff_factor=1.5,
    )

    workflow.add_node("podcast_outline", nodes.apodcast_outline_node, retry_policy=node_retry)
    workflow.add_node("research_plan", nodes.aresearch_plan_node, retry_policy=node_retry)
    workflow.add_node("research_agent", nodes.aresearch_agent_node, retry_policy=node_retry)
    workflow.add_node("generate_script", nodes.agenerate_script_node, retry_policy=node_retry)
    workflow.add_node("perform_critique", nodes.aperform_critique_node, retry_policy=node_retry)
    workflow.add_node("research_critique", nodes.aresearch_critique_node, retry_policy=node_retry)

    workflow.set_entry_point("podcast_outline")

    workflow.add_edge("podcast_outline", "research_plan")
    workflow.add_edge("research_plan", "research_agent")
    workflow.add_edge("perform_critique", "research_critique")
    workflow.add_edge("research_critique", "research_agent")

    workflow.add_conditional_edges(
        "research_agent",
        should_continue_tools,
        {
            "generate_script": "generate_script",
            "research_plan": "research_plan",
        },
    )

    workflow.add_conditional_edges(
        "generate_script",
        should_continue,
        {
            END: END,
            "perform_critique": "perform_critique",
        },
    )

    logger.info("Compiling async StateGraph with checkpointer...")
    return workflow.compile(checkpointer=checkpointer)
