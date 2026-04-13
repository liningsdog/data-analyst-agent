"""
Main Application Entry Point

This module provides the main interface for the intelligent data analyst system.
"""

import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import config
from core.agent import BaseAgent, AgentRole
from core.supervisor import SupervisorAgent, ResultValidator
from core.tracing import setup_langsmith, get_tracer_callbacks
from agents.data_analyst import DataAnalystAgent
from agents.code_executor import CodeExecutorAgent
from agents.report_generator import ReportGeneratorAgent
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama


class DataAnalystSystem:
    """
    Main system class that orchestrates all agents

    Usage:
        system = DataAnalystSystem()
        result = await system.process_query("Analyze sales trends")
    """

    def __init__(self, llm=None, use_ollama: bool = False, use_deepseek: bool = False):
        """
        Initialize the system

        Args:
            llm: Language model instance (auto-created if None)
            use_ollama: Whether to use Ollama local model
            use_deepseek: Whether to use DeepSeek model
        """
        from langchain_ollama import ChatOllama

        # Initialize LangSmith tracer
        self.tracer = setup_langsmith(
            project_name=os.getenv("LANGSMITH_TRACING_PROJECT", "data-analyst-agent"),
            api_key=os.getenv("LANGSMITH_API_KEY")
        )

        # Initialize LLM
        if llm is None:
            if use_ollama:
                # Use Ollama local model
                llm = ChatOllama(
                    model=config.llm.ollama_model or "qwen2.5:32b",
                    base_url=config.llm.ollama_base_url or "http://localhost:11434",
                    temperature=config.llm.temperature
                )
                print(f"Using Ollama model: {config.llm.ollama_model}")
            elif use_deepseek:
                # Use DeepSeek model (OpenAI-compatible API)
                llm = ChatOpenAI(
                    model=config.llm.deepseek_model,
                    base_url=config.llm.deepseek_base_url,
                    api_key=config.llm.api_key,
                    temperature=config.llm.temperature
                )
                print(f"Using DeepSeek model: {config.llm.deepseek_model}")
            else:
                # Use OpenAI
                llm = ChatOpenAI(
                    model=config.llm.model_name,
                    temperature=config.llm.temperature,
                    openai_api_key=config.llm.api_key
                )
                print(f"Using OpenAI model: {config.llm.model_name}")

        self.llm = llm

        # Initialize worker agents
        self.data_analyst = DataAnalystAgent(
            llm=self.llm,
            db_path=config.database.full_path
        )

        self.code_executor = CodeExecutorAgent(
            llm=self.llm,
            max_execution_time=config.max_execution_time,
            max_memory_mb=config.max_memory_mb
        )

        self.report_generator = ReportGeneratorAgent(
            llm=self.llm
        )

        # Create supervisor with all workers and tracer
        workers = {
            AgentRole.DATA_ANALYST: self.data_analyst,
            AgentRole.CODE_EXECUTOR: self.code_executor,
            AgentRole.REPORT_GENERATOR: self.report_generator,
        }

        self.supervisor = SupervisorAgent(
            llm=self.llm,
            workers=workers,
            tracer=self.tracer
        )

        # Initialize result validator
        self.validator = ResultValidator()
        self._setup_validators()

    def _setup_validators(self):
        """Set up result validation rules"""

        def validate_query_result(result):
            """Ensure query results have required fields"""
            if not isinstance(result, dict):
                return False, "Result is not a dictionary"

            if not result.get('success'):
                return False, result.get('error', 'Unknown error')

            return True, "Valid"

        self.validator.register_validator('query_database', validate_query_result)

    async def process_query(self, query: str) -> dict:
        """
        Process a user query through the agent system

        Args:
            query: User's natural language query

        Returns:
            Dictionary containing results and metadata
        """
        print("\n" + "=" * 60)
        print(f"Query: {query}")
        print("=" * 60)

        # Execute through supervisor
        result = await self.supervisor.execute_query(query)

        print("\n" + "=" * 60)
        print("RESULTS")
        print("=" * 60)
        print(f"Final Response:\n{result.get('final_response', 'No response')}")
        print(f"\nExecution Time: {result.get('time_taken', 0):.2f}s")
        print(f"Tasks Planned: {result.get('tasks_planned', 0)}")
        print(f"Tasks Completed: {len(result.get('tasks_completed', set()))}")
        print(f"Tasks Failed: {len(result.get('tasks_failed', set()))}")
        print("=" * 60 + "\n")

        return result

    def get_system_status(self) -> dict:
        """
        Get current system status

        Returns:
            Dictionary with system information
        """
        return {
            'system': 'Data Analyst Agent System',
            'version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'agents': {
                'supervisor': self.supervisor.name,
                'data_analyst': self.data_analyst.name,
                'code_executor': self.code_executor.name,
                'report_generator': self.report_generator.name,
            },
            'database_path': config.database.full_path,
            'config': {
                'llm_model': self.llm.model_name if hasattr(self.llm, 'model_name') else 'ChatOllama',
                'max_iterations': config.agent.max_iterations,
                'timeout': config.max_execution_time
            }
        }


async def main():
    """
    Example usage of the data analyst system
    """
    import argparse

    parser = argparse.ArgumentParser(description="Data Analyst Agent System")
    parser.add_argument("--use-ollama", action="store_true", help="Use Ollama local model")
    parser.add_argument("--use-deepseek", action="store_true", help="Use DeepSeek model")
    args = parser.parse_args()

    # Initialize system with specified model
    system = DataAnalystSystem(
        use_ollama=args.use_ollama,
        use_deepseek=args.use_deepseek
    )

    # Get status
    status = system.get_system_status()
    print(f"\nData Analyst System v{status['version']}")
    print(f"Model: {status['config']['llm_model']}")
    print(f"Database: {status['database_path']}")

    # Process example queries
    example_queries = [
        "Show me the total sales for the last 30 days",
        "Analyze sales trends by region",
        "Compare performance of different product categories",
        "Find the top 10 customers by total spending",
        "Analyze seasonal patterns in sales data",
    ]

    print("\nProcessing example queries...\n")

    for i, query in enumerate(example_queries, 1):
        print(f"\n[{i}/{len(example_queries)}] Query: {query}\n")

        try:
            result = await system.process_query(query)
            print(f"Status: {result.get('status', 'Complete')}\n")
        except Exception as e:
            print(f"Error processing query: {e}\n")

    print("\nAll example queries processed!\n")


if __name__ == "__main__":
    asyncio.run(main())
