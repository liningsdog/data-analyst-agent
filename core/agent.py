"""
Base Agent Implementation

This module provides the foundation for all agent types in the system.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Type
from enum import Enum
import json
import logging

from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.language_models import BaseLanguageModel
from langchain_core.tools import BaseTool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentRole(Enum):
    """Defines the role/capability of an agent"""
    SUPERVISOR = "supervisor"
    DATA_ANALYST = "data_analyst"
    CODE_EXECUTOR = "code_executor"
    REPORT_GENERATOR = "report_generator"
    REFLECTION = "reflection"


@dataclass
class AgentState:
    """
    Encapsulates the state of an agent interaction

    Attributes:
        input: Original user query
        intermediate_steps: List of tool usage and observation steps
        current_task: Currently executing task description
        output: Final result from the agent
        memory: Shared memory/context for multi-step reasoning
    """
    input: str = ""
    intermediate_steps: List[Dict[str, Any]] = field(default_factory=list)
    current_task: str = ""
    output: Optional[str] = None
    memory: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system

    This class defines the interface that all agents must implement.
    It handles common functionality like tool registration and state management.
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        name: str,
        description: str,
        role: AgentRole,
        tools: Optional[List[BaseTool]] = None,
        system_message: Optional[str] = None,
        max_iterations: int = 10,
        **kwargs
    ):
        """
        Initialize the agent

        Args:
            llm: Language model for reasoning and decision making
            name: Unique identifier for the agent
            description: Description of the agent's purpose
            role: Role classification of the agent
            tools: List of tools available to this agent
            system_message: Custom system prompt
            max_iterations: Maximum number of steps before termination
        """
        self.llm = llm
        self.name = name
        self.description = description
        self.role = role
        self.max_iterations = max_iterations
        self.state = AgentState()

        # Tool management
        self._tools: Dict[str, BaseTool] = {}
        self.register_tools(tools or [])

        # Custom system message
        self.system_message = system_message or self._default_system_message()

        # Agent-specific configuration
        self.config = kwargs

    @property
    def tools(self) -> List[BaseTool]:
        """Return list of available tools"""
        return list(self._tools.values())

    @property
    def tool_names(self) -> List[str]:
        """Return list of tool names"""
        return list(self._tools.keys())

    def register_tools(self, tools: List[BaseTool]):
        """Register tools with the agent"""
        for tool in tools:
            self._tools[tool.name] = tool
            logger.info(f"Registered tool: {tool.name}")

    def unregister_tool(self, tool_name: str):
        """Remove a tool from the agent"""
        if tool_name in self._tools:
            del self._tools[tool_name]
            logger.info(f"Unregistered tool: {tool_name}")

    def _default_system_message(self) -> str:
        """Generate default system message based on agent role"""
        tool_descriptions = "\n".join([
            f"- {tool.name}: {tool.description}"
            for tool in self.tools
        ])

        return f"""You are {self.name}, an AI assistant specialized in {self.description}.

Your role is: {self.role.value}

AVAILABLE TOOLS:
{tool_descriptions}

INSTRUCTIONS:
1. Analyze the user's request and determine if a tool is needed
2. If a tool is needed, choose the most appropriate tool and call it
3. If no tool is needed, provide a direct answer
4. Be helpful, accurate, and concise

REMEMBER:
- Think step by step
- Use tools when they can help answer the query
- Provide clear and well-structured responses
- If you're unsure, ask for clarification or use a tool to gather more information"""

    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """Get a specific tool by name"""
        return self._tools.get(tool_name)

    def call_tool(self, tool_name: str, **kwargs) -> Any:
        """
        Call a tool with given arguments

        Args:
            tool_name: Name of the tool to call
            **kwargs: Arguments to pass to the tool

        Returns:
            Tool execution result

        Raises:
            ValueError: If tool doesn't exist
            Exception: If tool execution fails
        """
        if tool_name not in self._tools:
            raise ValueError(f"Tool '{tool_name}' not found. Available: {self.tool_names}")

        tool = self._tools[tool_name]
        logger.debug(f"Calling tool: {tool_name} with args: {kwargs}")

        try:
            result = tool.invoke(kwargs)
            logger.debug(f"Tool result: {result}")
            return result
        except Exception as e:
            logger.error(f"Error calling tool {tool_name}: {e}")
            raise

    def store_memory(self, key: str, value: Any):
        """Store information in agent memory"""
        self.state.memory[key] = value
        logger.debug(f"Stored in memory: {key} = {value}")

    def get_memory(self, key: str, default: Any = None) -> Any:
        """Retrieve information from agent memory"""
        return self.state.memory.get(key, default)

    def clear_memory(self):
        """Clear agent memory"""
        self.state.memory.clear()

    def reset_state(self):
        """Reset agent state to initial values"""
        self.state = AgentState()

    def set_current_task(self, task: str):
        """Set the current task description"""
        self.state.current_task = task
        logger.debug(f"Set current task: {task}")

    @abstractmethod
    async def think(self, query: str, **kwargs) -> AgentAction:
        """
        Core thinking/decision-making logic

        This determines what action to take next based on:
        - Current query/state
        - Available tools
        - Previous steps

        Args:
            query: Current query or problem statement
            **kwargs: Additional context

        Returns:
            AgentAction: The action to take (tool call or completion)
        """
        pass

    @abstractmethod
    async def act(self, action: AgentAction) -> str:
        """
        Execute an action and return observation

        Args:
            action: The action to execute

        Returns:
            Observation from executing the action
        """
        pass

    async def execute(self, query: str, **kwargs) -> Dict[str, Any]:
        """
        Execute a query using the agent

        This is the main entry point for agents. It orchestrates the
        think-act cycle until a result is obtained.

        Args:
            query: User query to process
            **kwargs: Additional configuration

        Returns:
            Dictionary containing:
            - result: Final output
            - steps: List of intermediate steps
            - time_taken: Execution duration
            - memory: Agent memory state
        """
        import time
        start_time = time.time()
        self.reset_state()
        self.state.input = query

        for iteration in range(self.max_iterations):
            logger.info(f"Step {iteration + 1}/{self.max_iterations}: Thinking...")

            # Think phase
            action = await self.think(query, **kwargs)

            # Check if we should finish
            if isinstance(action, AgentFinish):
                result = action.return_values['output']
                self.state.output = result
                break

            # Act phase
            logger.info(f"Executing action: {action}")
            observation = await self.act(action)
            logger.info(f"Observation: {observation}")

            # Store intermediate step
            step_info = {
                'step': iteration + 1,
                'action': action.tool if hasattr(action, 'tool') else str(action),
                'observation': observation,
            }
            self.state.intermediate_steps.append(step_info)

            # Check for completion signal in observation
            if "[COMPLETE]" in observation or "[DONE]" in observation:
                self.state.output = observation
                break

        time_taken = time.time() - start_time

        return {
            'result': self.state.output,
            'steps': self.state.intermediate_steps,
            'time_taken': time_taken,
            'memory': self.state.memory,
            'agent_name': self.name,
            'iterations': iteration + 1,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serialize agent configuration"""
        return {
            'name': self.name,
            'description': self.description,
            'role': self.role.value,
            'tools': self.tool_names,
            'max_iterations': self.max_iterations,
            'config': self.config,
        }

    def __repr__(self) -> str:
        return f"Agent(name='{self.name}', role='{self.role.value}')"
