"""
Unit tests for tools
"""

import pytest
import asyncio
import pandas as pd
from unittest.mock import MagicMock


def test_data_analyst_tools():
    """Test data analyst agent tool creation"""
    from data_generators.sales_data_generator import SalesDataGenerator
    from agents.data_analyst import DataAnalystAgent
    from config.settings import config

    # Mock LLM
    mock_llm = MagicMock()

    agent = DataAnalystAgent(
        llm=mock_llm,
        db_path=config.database.full_path
    )

    # Check tools are registered
    assert len(agent.tools) > 0
    assert 'query_database' in agent.tool_names
    assert 'analyze_trends' in agent.tool_names
    assert 'list_tables' in agent.tool_names


def test_code_executor_tools():
    """Test code executor agent tool creation"""
    from agents.code_executor import CodeExecutorAgent
    from config.settings import config

    # Mock LLM
    mock_llm = MagicMock()

    agent = CodeExecutorAgent(
        llm=mock_llm,
        max_execution_time=30
    )

    # Check tools are registered
    assert len(agent.tools) > 0
    assert 'execute_code' in agent.tool_names
    assert 'run_analysis' in agent.tool_names


def test_report_generator_tools():
    """Test report generator agent tool creation"""
    from agents.report_generator import ReportGeneratorAgent

    # Mock LLM
    from unittest.mock import MagicMock
    mock_llm = MagicMock()

    agent = ReportGeneratorAgent(llm=mock_llm)

    # Check tools are registered
    assert len(agent.tools) > 0
    assert 'generate_visualization' in agent.tool_names
    assert 'create_markdown_report' in agent.tool_names


def test_tool_calling():
    """Test tool invocation mechanism"""
    from agents.code_executor import CodeExecutorAgent

    # Mock LLM
    from unittest.mock import MagicMock
    mock_llm = MagicMock()

    agent = CodeExecutorAgent(llm=mock_llm)

    # Test tool invocation
    result = agent.call_tool('run_analysis', operation='statistics')
    assert result is not None


def test_security_checks():
    """Test code security checks"""
    from agents.code_executor import CodeExecutorAgent
    from unittest.mock import MagicMock

    agent = CodeExecutorAgent(llm=MagicMock())

    # Test prohibited functions detection
    code_with_eval = "result = eval(user_input)"
    assert agent._check_security(code_with_eval) is not None

    code_with_os = "import os; os.system('ls')"
    assert agent._check_security(code_with_os) is not None

    # Test allowed code
    safe_code = "import pandas as pd; df = pd.DataFrame()"
    assert agent._check_security(safe_code) is None
