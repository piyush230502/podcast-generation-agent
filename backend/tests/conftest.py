"""Pytest configuration and shared fixtures."""

import pytest
from unittest.mock import MagicMock, AsyncMock
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatResult, ChatGeneration
from langchain_core.language_models.chat_models import BaseChatModel


class MockChatModel(BaseChatModel):
    """Deterministic mock ChatModel for unit and integration tests."""

    # Picks a fake AI reply based on what step of the podcast workflow is running
    def _get_response_text(self, messages):
        first_msg = str(messages[0].content).lower() if messages else ""
        if "outline" in first_msg:
            return "Outline:\n1. Intro to underwater robotics\n2. Biomimicry\n3. Conclusion"
        elif "critique" in first_msg and "producer" in first_msg:
            return "Good draft, but needs more references to shark skin."
        elif "researcher tasked" in first_msg:
            return "bio-inspired shark skin drag reduction"
        elif "writing assistant" in first_msg:
            return (
                "Welcome to the deep sea exploration podcast!\n"
                "Did you know shark skin has tiny riblets that reduce drag?\n"
                "In October 2025, researchers found a 7 decibel noise reduction.\n"
                "That allows underwater robots to glide silently like ghosts.\n"
                "Thanks for listening to our podcast today!"
            )
        return "Mock LLM generic response."

    # Returns a fake AI message synchronously for testing
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        response_text = self._get_response_text(messages)
        message = AIMessage(content=response_text)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    # Returns a fake AI message asynchronously for testing
    async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
        return self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)

    # Returns a fake model that always asks to call the Wikipedia search tool
    def bind_tools(self, tools, **kwargs):
        mock_bound = MagicMock()
        ai_tool_msg = AIMessage(
            content="",
            tool_calls=[{
                "name": "search_wikipedia",
                "args": {"query": "biomimicry"},
                "id": "call_12345",
            }],
        )
        mock_bound.invoke.return_value = ai_tool_msg
        mock_bound.ainvoke = AsyncMock(return_value=ai_tool_msg)
        return mock_bound

    # Gives this fake model a short name used by LangChain
    @property
    def _llm_type(self) -> str:
        return "mock-chat-model"


# Pytest fixture that provides a reusable fake AI model to tests
@pytest.fixture
def mock_llm():
    return MockChatModel()
