"""The AI agent behind the chat. See interface.py for the contract."""

from app.agent.interface import Agent
from app.agent.mock import MockAgent


def get_agent() -> Agent:
    """FastAPI dependency that returns the agent.

    Person 2: return your LangGraph agent here instead of the mock.
    """
    return MockAgent()
