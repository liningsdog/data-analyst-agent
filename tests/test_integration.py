"""
Integration tests for the complete agent system
"""

import pytest
import asyncio


@pytest.mark.asyncio
async def test_data_analyst_agent():
    """Test data analyst agent execution"""
    from agents.data_analyst import DataAnalystAgent
    from unittest.mock import MagicMock

    mock_llm = MagicMock()
    agent = DataAnalystAgent(
        llm=mock_llm,
        db_path="data/sample_data.db"
    )

    assert len(agent.tools) > 0
    assert 'query_database' in agent.tool_names


@pytest.mark.asyncio
async def test_code_executor_agent():
    """Test code executor agent execution"""
    from agents.code_executor import CodeExecutorAgent
    from unittest.mock import MagicMock

    mock_llm = MagicMock()
    agent = CodeExecutorAgent(llm=mock_llm)

    assert len(agent.tools) > 0
    assert 'execute_code' in agent.tool_names


@pytest.mark.asyncio
async def test_report_generator_agent():
    """Test report generator agent execution"""
    from agents.report_generator import ReportGeneratorAgent
    from unittest.mock import MagicMock

    mock_llm = MagicMock()
    agent = ReportGeneratorAgent(llm=mock_llm)

    assert len(agent.tools) > 0
    assert 'create_markdown_report' in agent.tool_names


@pytest.mark.asyncio
async def test_supervisor_agent():
    """Test supervisor agent coordination"""
    from core.supervisor import SupervisorAgent
    from agents.data_analyst import DataAnalystAgent
    from core.agent import AgentRole
    from unittest.mock import MagicMock

    mock_llm = MagicMock()

    workers = {
        AgentRole.DATA_ANALYST: MagicMock(),
        AgentRole.CODE_EXECUTOR: MagicMock(),
        AgentRole.REPORT_GENERATOR: MagicMock(),
    }

    supervisor = SupervisorAgent(llm=mock_llm, workers=workers)

    assert supervisor.name == "SupervisorAgent"
    assert len(supervisor.workers) == 3
