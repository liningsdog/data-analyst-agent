"""
Structured Output Schemas for LLM Responses

Provides Pydantic models for enforcing structured output from LLMs,
enabling reliable parsing of task definitions and plans.
"""

from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class AgentRoleEnum(str, Enum):
    """Agent role enumeration matching AgentRole"""
    SUPERVISOR = "supervisor"
    DATA_ANALYST = "data_analyst"
    CODE_EXECUTOR = "code_executor"
    REPORT_GENERATOR = "report_generator"


class TaskDefinitionSchema(BaseModel):
    """
    Schema for a single task definition.

    Attributes:
        name: Unique task identifier
        description: What the task should accomplish
        agent_role: Which agent should execute this task
        dependencies: List of task names this task depends on
        required_tools: Specific tools needed for this task
    """
    name: str = Field(..., description="Unique identifier for the task")
    description: str = Field(..., description="Detailed description of what to accomplish")
    agent_role: AgentRoleEnum = Field(..., description="Which agent role should execute this task")
    dependencies: List[str] = Field(default_factory=list, description="Task names this depends on")
    required_tools: List[str] = Field(default_factory=list, description="Tools required for execution")


class TaskPlanSchema(BaseModel):
    """
    Schema for a complete task plan.

    Attributes:
        tasks: List of task definitions
        reasoning: Optional explanation of the planning decisions
    """
    tasks: List[TaskDefinitionSchema] = Field(..., description="Ordered list of task definitions")
    reasoning: Optional[str] = Field(None, description="Explanation of planning rationale")


class CritiqueResultSchema(BaseModel):
    """
    Schema for reflexion critique output.

    Attributes:
        task_name: Name of the failed task
        error_analysis: Analysis of what went wrong
        new_approach: Proposed alternative approach
        modified_tasks: Modified task definitions if replanning needed
    """
    task_name: str = Field(..., description="Name of the task that failed")
    error_analysis: str = Field(..., description="Detailed analysis of the failure")
    new_approach: str = Field(..., description="Proposed strategy to fix the failure")
    modified_tasks: Optional[List[TaskDefinitionSchema]] = Field(
        None,
        description="Modified task definitions if replanning"
    )
    should_retry: bool = Field(..., description="Whether the task should be retried")