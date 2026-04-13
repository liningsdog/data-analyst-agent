"""
Configuration settings for the data analyst agent system

This module centralizes all configuration values.
"""

from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMConfig:
    """Configuration for language model"""
    model_name: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 2048
    api_key: Optional[str] = None

    # Ollama settings
    ollama_base_url: str = "http://192.168.1.253:11434"
    ollama_model: str = "qwen3.5:35b"

    # DeepSeek settings
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    def __post_init__(self):
        if self.api_key is None:
            self.api_key = os.getenv('OPENAI_API_KEY')


@dataclass
class DatabaseConfig:
    """Configuration for database"""
    db_path: str = "data/sample_data.db"

    def __post_init__(self):
        self.full_path = str(Path(__file__).parent.parent / self.db_path)


@dataclass
class AgentConfig:
    """Configuration for agents"""
    max_iterations: int = 10
    timeout_seconds: int = 300


@dataclass
class SystemConfig:
    """
    Complete system configuration
    """
    # Language model
    llm: LLMConfig = None

    # Database
    database: DatabaseConfig = None

    # Agents
    agent: AgentConfig = None

    # Memory
    memory_path: str = "data/analytics_memory"

    # Execution limits
    max_execution_time: int = 30
    max_memory_mb: int = 500

    def __post_init__(self):
        if self.llm is None:
            self.llm = LLMConfig()
        if self.database is None:
            self.database = DatabaseConfig()
        if self.agent is None:
            self.agent = AgentConfig()

    @classmethod
    def from_env(cls) -> "SystemConfig":
        """Load configuration from environment variables"""
        return cls(
            llm=LLMConfig(
                model_name=os.getenv('LLM_MODEL', 'gpt-3.5-turbo'),
                api_key=os.getenv('OPENAI_API_KEY')
            ),
            database=DatabaseConfig(
                db_path=os.getenv('DATABASE_PATH', 'data/sample_data.db')
            )
        )


# Global configuration instance
config = SystemConfig()
