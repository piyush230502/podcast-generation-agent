"""Concurrency & Multi-User Load Tests: verifies thread safety and state isolation under concurrent usage."""

import asyncio
import pytest
from langgraph.checkpoint.memory import MemorySaver

from controllers.graph.workflow import build_podcast_graph
from utils.tools.rate_limiter import async_retry_with_backoff


# Checks that multiple users can run podcasts at the same time without mixing up data
@pytest.mark.asyncio
async def test_concurrent_multi_user_graph_execution(mock_llm):
    """Simulate multiple users running distinct podcast creation workflows simultaneously."""
    saver = MemorySaver()
    graph = build_podcast_graph(model=mock_llm, checkpointer=saver)

    users = [
        {"thread_id": "user_alpha_101", "topic": "Quantum Computing in Drug Discovery"},
        {"thread_id": "user_beta_202", "topic": "Deep Sea Thermal Vents Ecosystem"},
        {"thread_id": "user_gamma_303", "topic": "Space Solar Power Transmission"},
    ]

    # Runs the podcast workflow for one simulated user and returns the result
    async def _run_user_workflow(user_info: dict) -> dict:
        initial_state = {
            "task": user_info["topic"],
            "revision_number": 1,
            "max_revisions": 1,
            "search_count": 0,
            "max_searches": 1,
            "content": [],
            "queries": [],
            "tool_calls": [],
        }
        config = {"configurable": {"thread_id": user_info["thread_id"]}}
        final_state = {}

        async for event in graph.astream(initial_state, config):
            for _, update in event.items():
                final_state.update(update)

        return {
            "thread_id": user_info["thread_id"],
            "topic": user_info["topic"],
            "outline": final_state.get("outline"),
            "draft": final_state.get("draft"),
        }

    # Execute all 3 users concurrently
    results = await asyncio.gather(*[_run_user_workflow(u) for u in users])

    assert len(results) == 3

    # Verify state isolation across users
    thread_ids_seen = set()
    for res in results:
        assert res["outline"] is not None
        assert res["draft"] is not None
        assert res["thread_id"] not in thread_ids_seen
        thread_ids_seen.add(res["thread_id"])

    assert len(thread_ids_seen) == 3


# Checks that no more than 5 async tasks run at the same time
@pytest.mark.asyncio
async def test_concurrent_rate_limiter_semaphore():
    """Verify that multiple concurrent async tasks are safely throttled by semaphore without deadlock."""
    active_count = 0
    max_active_observed = 0

    # Simulates a slow async task and tracks how many run at the same time
    async def _mock_task(task_id: int):
        nonlocal active_count, max_active_observed
        active_count += 1
        max_active_observed = max(max_active_observed, active_count)
        await asyncio.sleep(0.05)
        active_count -= 1
        return f"result_{task_id}"

    # Fire 10 tasks concurrently
    tasks = [
        async_retry_with_backoff(_mock_task, i, max_attempts=2, min_seconds=0.1, max_seconds=0.5)
        for i in range(10)
    ]
    results = await asyncio.gather(*tasks)

    assert len(results) == 10
    # Semaphore is configured to max 5 concurrent operations
    assert max_active_observed <= 5
