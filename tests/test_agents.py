"""
Unit tests for agent functionality
"""

import pytest
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import BaseAgent, AgentRole, AgentState


class MockAgent(BaseAgent):
    """Mock agent for testing"""

    async def think(self, query: str, **kwargs):
        return "test_action"

    async def act(self, action: str) -> str:
        return f"executed: {action}"


@pytest.fixture
def mock_agent():
    """Create a mock agent instance"""
    from unittest.mock import MagicMock
    mock_llm = MagicMock()
    return MockAgent(
        llm=mock_llm,
        name="TestAgent",
        description="Test agent",
        role=AgentRole.DATA_ANALYST,
    )


def test_agent_creation(mock_agent):
    """Test agent creation and initialization"""
    assert mock_agent.name == "TestAgent"
    assert mock_agent.role == AgentRole.DATA_ANALYST
    assert len(mock_agent.tools) == 0


def test_agent_state_initialization(mock_agent):
    """Test agent state initialization"""
    assert mock_agent.state.input == ""
    assert len(mock_agent.state.intermediate_steps) == 0
    assert mock_agent.state.output is None


def test_memory_operations(mock_agent):
    """Test memory store and retrieval"""
    mock_agent.store_memory('test_key', 'test_value')
    assert mock_agent.get_memory('test_key') == 'test_value'
    assert mock_agent.get_memory('nonexistent', 'default') == 'default'

    mock_agent.clear_memory()
    assert len(mock_agent.state.memory) == 0


def test_current_task(mock_agent):
    """Test current task setting"""
    mock_agent.set_current_task("test task")
    assert mock_agent.state.current_task == "test task"


@pytest.mark.asyncio
async def test_execute(mock_agent):
    """Test agent execution"""
    result = await mock_agent.execute("test query")

    assert 'result' in result
    assert 'steps' in result
    assert 'time_taken' in result
    assert result['agent_name'] == "TestAgent"


def test_tool_registration(mock_agent):
    """Test tool registration and retrieval"""
    from unittest.mock import MagicMock
    mock_tool = MagicMock()
    mock_tool.name = "test_tool"

    mock_agent.register_tools([mock_tool])
    assert 'test_tool' in mock_agent.tool_names
    assert mock_agent.get_tool('test_tool') == mock_tool


def test_to_dict(mock_agent):
    """Test agent serialization"""
    agent_dict = mock_agent.to_dict()

    assert agent_dict['name'] == "TestAgent"
    assert agent_dict['role'] == "data_analyst"
    assert agent_dict['max_iterations'] == 10
