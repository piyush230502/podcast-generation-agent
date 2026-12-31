"""Integration tests for the async LangGraph state machine workflow."""

import pytest
from langgraph.checkpoint.memory import MemorySaver

from controllers.graph.workflow import build_podcast_graph


# Checks that the async podcast LangGraph workflow compiles without errors
def test_build_and_compile_graph(mock_llm):
    saver = MemorySaver()
    graph = build_podcast_graph(model=mock_llm, checkpointer=saver)
    assert graph is not None


# Checks that the async workflow runs end to end and creates an outline and draft
@pytest.mark.asyncio
async def test_async_graph_execution_flow(mock_llm):
    saver = MemorySaver()
    graph = build_podcast_graph(model=mock_llm, checkpointer=saver)

    initial_state = {
        "task": "Underwater Robotics with biomimicry",
        "revision_number": 1,
        "max_revisions": 1,
        "search_count": 0,
        "max_searches": 1,
        "content": [],
        "queries": [],
        "tool_calls": [],
    }

    config = {"configurable": {"thread_id": "test_async_thread"}}
    final_state = {}

    async for event in graph.astream(initial_state, config):
        for node_name, update in event.items():
            final_state.update(update)

    assert "outline" in final_state
    assert "draft" in final_state
    assert len(final_state["draft"]) > 0
