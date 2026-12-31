"""LangGraph AgentState schema."""

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    revision_number: int
    max_revisions: int
    search_count: int
    max_searches: int
    task: str
    outline: str
    queries: list[str]
    content: list[str | dict[str, Any]]
    draft: str
    critique: str
    tool_calls: list[Any]
