"""Unit tests for LangGraph conditional edge routing."""

from langgraph.graph import END
from controllers.graph.edges import should_continue_tools, should_continue


# Checks when the workflow keeps researching versus when it starts writing the script
def test_should_continue_tools():
    # Should continue research when search_count <= max_searches
    state_continue = {"search_count": 1, "max_searches": 3}
    assert should_continue_tools(state_continue) == "research_plan"

    state_boundary = {"search_count": 3, "max_searches": 3}
    assert should_continue_tools(state_boundary) == "research_plan"

    # Should transition to script generation once search_count > max_searches
    state_done = {"search_count": 4, "max_searches": 3}
    assert should_continue_tools(state_done) == "generate_script"


# Checks when the workflow does another critique loop versus when it stops
def test_should_continue_revisions():
    # Should perform critique when revision_number <= max_revisions
    state_continue = {"revision_number": 2, "max_revisions": 2}
    assert should_continue(state_continue) == "perform_critique"

    # Should END when revision_number > max_revisions
    state_end = {"revision_number": 3, "max_revisions": 2}
    assert should_continue(state_end) == END
