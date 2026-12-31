"""Conditional edge routers for LangGraph workflow."""

import logging
from langgraph.graph import END

from schemas.state import AgentState

logger = logging.getLogger(__name__)


# Decides whether to run more research searches or start writing the script
def should_continue_tools(state: AgentState) -> str:
    """Determine whether to continue research searches or move to script writing."""
    search_count = state.get("search_count", 0)
    max_searches = state.get("max_searches", 3)
    logger.info("Evaluating research loop: search_count=%d, max_searches=%d", search_count, max_searches)

    if search_count > max_searches:
        logger.info("Reached maximum searches threshold. Routing to generate_script.")
        return "generate_script"
    logger.info("Continuing research. Routing to research_plan.")
    return "research_plan"


# Decides whether to revise the script again or finish the workflow
def should_continue(state: AgentState) -> str:
    """Decide whether to perform another critique/revision loop or finalize."""
    revision_number = state.get("revision_number", 1)
    max_revisions = state.get("max_revisions", 2)
    logger.info("Evaluating revision loop: revision_number=%d, max_revisions=%d", revision_number, max_revisions)

    if revision_number > max_revisions:
        logger.info("Reached maximum revisions threshold (%d). Workflow complete.", max_revisions)
        return END
    logger.info("Proceeding with critique and revision loop. Routing to perform_critique.")
    return "perform_critique"
