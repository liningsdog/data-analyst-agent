"""
Supervisor Module - Task orchestration and multi-agent coordination

This module provides:
- Task planning and decomposition
- Multi-agent coordination
- Result aggregation and validation
- Reflexion mechanism for self-correction
"""

from typing import Dict, List, Optional, Any, Callable, Type
from dataclasses import dataclass, field
import logging
import json
import asyncio

from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.outputs import ChatResult

from .agent import BaseAgent, AgentRole, AgentState
from .task_graph import Task, TaskGraph, TaskOrchestrator, TaskStatus
from .schemas import TaskPlanSchema, TaskDefinitionSchema, AgentRoleEnum, CritiqueResultSchema

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Reflexion prompt for task failure analysis
CRITIQUE_PROMPT = """You are a critical reviewer analyzing a failed task execution.

FAILED TASK:
- Task Name: {task_name}
- Original Description: {task_description}
- Error: {error}

CONTEXT:
- The task was part of a larger workflow: {query}
- Completed tasks so far: {completed_tasks}

Your job is to analyze WHY the task failed and propose a corrected approach.

Consider:
1. What specific aspect failed (tool, logic, data, etc.)?
2. Is the failure due to incorrect planning or incorrect execution?
3. Could a different approach succeed?
4. Should this task be retried with modifications, or should the overall plan change?

Output a JSON object with:
- task_name: the failed task name
- error_analysis: why it failed
- new_approach: how to fix it
- modified_tasks: new task definitions if replanning needed (null if simple retry)
- should_retry: true if task should be retried, false if plan needs fundamental change

Output only valid JSON."""


@dataclass
class TaskDefinition:
    """
    Definition of a subtask in the workflow

    Attributes:
        name: Task identifier
        description: What the task should accomplish
        agent_role: Which agent should execute this task
        dependencies: Other tasks this task depends on
        required_tools: Specific tools needed
        validation_fn: Optional validation function after completion
    """
    name: str
    description: str
    agent_role: AgentRole
    dependencies: List[str] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    validation_fn: Optional[Callable] = None


class TaskPlanner:
    """
    Plans and decomposes complex queries into subtasks

    Uses LLM to analyze a query and create a task graph for execution.
    Supports structured output via with_structured_output when available,
    with fallback to JSON parsing for Ollama/local models.
    """

    def __init__(self, llm: BaseLanguageModel, tracer=None):
        """
        Initialize task planner

        Args:
            llm: Language model for planning
            tracer: Optional LangSmith tracer for observability
        """
        self.llm = llm
        self.tracer = tracer

        system_message = """You are a task planner that breaks down complex queries into executable subtasks.

TASK ROLES AVAILABLE:
- supervisor: Overall coordination and final result generation
- data_analyst: Query data, analyze patterns, compute metrics
- code_executor: Execute Python code for complex calculations
- report_generator: Create visualizations and reports

INSTRUCTIONS:
1. Analyze the query and identify required subtasks
2. Assign each subtask to an appropriate agent role
3. Define dependencies between subtasks
4. Output valid JSON list with 'name', 'description', 'agent_role', 'dependencies', and 'required_tools' fields"""

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("human", "{query}")
        ])

        # Try to set up structured output, fall back to JSON parsing
        self._structured_llm = None
        self._use_structured_output = False

        try:
            if hasattr(llm, 'with_structured_output'):
                self._structured_llm = llm.with_structured_output(TaskPlanSchema)
                self._use_structured_output = True
                logger.info("TaskPlanner: Using structured output mode")
        except Exception as e:
            logger.warning(f"Structured output not available: {e}")
            self._use_structured_output = False

    def plan(self, query: str) -> List[TaskDefinition]:
        """
        Plan tasks for a given query

        Args:
            query: User query to analyze

        Returns:
            List of task definitions
        """
        if self._use_structured_output and self._structured_llm:
            return self._plan_structured(query)
        else:
            return self._plan_fallback(query)

    def _plan_structured(self, query: str) -> List[TaskDefinition]:
        """Plan using structured output when available"""
        try:
            callbacks = [self.tracer] if self.tracer else None
            response = self._structured_llm.invoke(
                query,
                config={"callbacks": callbacks} if callbacks else {}
            )

            # Convert schema to TaskDefinition objects
            task_defs = []
            for task_schema in response.tasks:
                task_defs.append(TaskDefinition(
                    name=task_schema.name,
                    description=task_schema.description,
                    agent_role=AgentRole[task_schema.agent_role.value.upper()],
                    dependencies=task_schema.dependencies,
                    required_tools=task_schema.required_tools
                ))
            return task_defs
        except Exception as e:
            logger.warning(f"Structured output failed, falling back: {e}")
            return self._plan_fallback(query)

    def _plan_fallback(self, query: str) -> List[TaskDefinition]:
        """Fallback planning with JSON parsing"""
        callbacks = [self.tracer] if self.tracer else None
        chain = self.prompt | self.llm

        response = chain.invoke(
            {"query": query},
            config={"callbacks": callbacks} if callbacks else {}
        )

        # Parse JSON response
        try:
            content = response.content
            if isinstance(content, dict):
                content = json.dumps(content)

            # Extract JSON from markdown if present
            if "```json" in content:
                parts = content.split("```json")
                if len(parts) > 1:
                    content = parts[1].split("```")[0]

            items = json.loads(content)
            task_definitions = []
            for item in items:
                if 'agent_role' in item and isinstance(item['agent_role'], str):
                    try:
                        item['agent_role'] = AgentRole[item['agent_role'].upper()]
                    except KeyError:
                        logger.warning(f"Unknown agent_role: {item['agent_role']}")
                        item['agent_role'] = AgentRole.SUPERVISOR
                task_definitions.append(TaskDefinition(**item))
            return task_definitions
        except Exception as e:
            logger.error(f"Failed to parse planning response: {e}")
            logger.info(f"Raw response: {response}")
            return []


class SupervisorAgent(BaseAgent):
    """
    Main orchestrator that coordinates multiple agents

    This is the central brain of the system that:
    - Plans complex queries into subtasks
    - Assigns tasks to appropriate agents
    - Coordinates parallel execution
    - Aggregates and validates results
    - Provides reflexion mechanism for self-correction on failures
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        workers: Dict[AgentRole, BaseAgent],
        tracer=None,
        max_reflections: int = 2,
        **kwargs
    ):
        """
        Initialize supervisor

        Args:
            llm: Language model for planning and coordination
            workers: Dictionary of worker agents by role
            tracer: Optional LangSmith tracer for observability
            max_reflections: Maximum number of reflexion attempts on failure
        """
        super().__init__(
            llm=llm,
            name="SupervisorAgent",
            description="Task orchestration and multi-agent coordination",
            role=AgentRole.SUPERVISOR,
            **kwargs
        )

        self.workers = workers
        self.tracer = tracer
        self.max_reflections = max_reflections
        self.planner = TaskPlanner(llm, tracer=tracer)
        self.orchestrator = TaskOrchestrator(max_concurrent=3)

    async def critique_and_replan(
        self,
        query: str,
        failed_task: TaskDefinition,
        error: str,
        completed_tasks: List[str],
        aggregated_results: Dict[str, Any]
    ) -> Optional[List[TaskDefinition]]:
        """
        Analyze a task failure and generate a corrected plan using reflexion.

        Args:
            query: Original user query
            failed_task: The task that failed
            error: Error message from the failure
            completed_tasks: List of completed task names
            aggregated_results: Results from completed tasks

        Returns:
            New task definitions if replanning succeeds, None otherwise
        """
        logger.info(f"Reflexion: Analyzing failure of task '{failed_task.name}'")

        # Prepare context for critique
        context = {
            'task_name': failed_task.name,
            'task_description': failed_task.description,
            'error': error,
            'query': query,
            'completed_tasks': ', '.join(completed_tasks) if completed_tasks else 'None'
        }

        # Build critique prompt
        prompt = CRITIQUE_PROMPT.format(**context)

        # Try structured output first
        try:
            if hasattr(self.llm, 'with_structured_output'):
                structured_llm = self.llm.with_structured_output(CritiqueResultSchema)
                callbacks = [self.tracer] if self.tracer else None
                critique = structured_llm.invoke(
                    prompt,
                    config={"callbacks": callbacks} if callbacks else {}
                )

                if critique.modified_tasks:
                    # Convert schema tasks to TaskDefinition objects
                    new_tasks = []
                    for task_schema in critique.modified_tasks:
                        new_tasks.append(TaskDefinition(
                            name=task_schema.name,
                            description=task_schema.description,
                            agent_role=AgentRole[task_schema.agent_role.value.upper()],
                            dependencies=task_schema.dependencies,
                            required_tools=task_schema.required_tools
                        ))
                    return new_tasks

                if not critique.should_retry:
                    logger.info("Reflexion: Task should not be retried")
                    return None

                # Simple retry with modified approach - return original task
                return [failed_task]

        except Exception as e:
            logger.warning(f"Structured critique failed, using fallback: {e}")

        # Fallback to JSON parsing
        try:
            chain = ChatPromptTemplate.from_messages([
                ("system", "You are a critical reviewer. Output ONLY valid JSON."),
                ("human", prompt)
            ]) | self.llm

            callbacks = [self.tracer] if self.tracer else None
            response = chain.invoke(
                {},
                config={"callbacks": callbacks} if callbacks else {}
            )

            content = response.content
            if isinstance(content, dict):
                content = json.dumps(content)

            # Extract JSON
            if "```json" in content:
                parts = content.split("```json")
                if len(parts) > 1:
                    content = parts[1].split("```")[0]

            critique_data = json.loads(content)

            if critique_data.get('modified_tasks'):
                new_tasks = []
                for task_data in critique_data['modified_tasks']:
                    if 'agent_role' in task_data:
                        task_data['agent_role'] = AgentRole[task_data['agent_role'].upper()]
                    new_tasks.append(TaskDefinition(**task_data))
                return new_tasks

            if not critique_data.get('should_retry', False):
                return None

            return [failed_task]

        except Exception as e:
            logger.error(f"Critique and replan failed: {e}")
            return None

    async def plan_query(self, query: str) -> List[TaskDefinition]:
        """Plan a query into subtasks"""
        return self.planner.plan(query)

    def create_task_graph(self, tasks: List[TaskDefinition]) -> TaskGraph:
        """
        Create a task graph from task definitions

        Args:
            tasks: List of task definitions

        Returns:
            TaskGraph ready for execution
        """
        graph = TaskGraph()

        for task_def in tasks:
            # Find the appropriate worker agent
            worker = self.workers.get(task_def.agent_role)
            if not worker:
                logger.warning(f"No worker for role: {task_def.agent_role}")
                continue

            # Create a task for this step
            task = Task(
                task_id=task_def.name,
                name=task_def.name,
                func=self._execute_task,
                args=(task_def, worker),
                dependencies=task_def.dependencies,
                description=task_def.description,
                metadata={
                    'role': task_def.agent_role.value,
                    'tools': task_def.required_tools,
                }
            )

            graph.add_task(task)

        return graph

    async def _execute_task(
        self,
        task_def: TaskDefinition,
        worker: BaseAgent
    ) -> Dict[str, Any]:
        """
        Execute a subtask using a worker agent

        Args:
            task_def: Task definition
            worker: Worker agent

        Returns:
            Task result
        """
        logger.info(f"Executing subtask: {task_def.name}")

        # Set current task
        worker.set_current_task(task_def.description)

        # Execute using worker's capability
        result = await worker.execute(task_def.description)

        # Store result in shared memory
        self.store_memory(task_def.name, result)

        logger.info(f"Completed subtask: {task_def.name}")

        return result

    async def execute_query(self, query: str, max_reflections: int = None) -> Dict[str, Any]:
        """
        Execute a complex query using multiple agents with reflexion support.

        Args:
            query: User query
            max_reflections: Override max reflections (default: self.max_reflections)

        Returns:
            Execution results and metadata including reflection_attempts
        """
        import time
        start_time = time.time()
        max_reflections = max_reflections or self.max_reflections

        # Plan the query
        logger.info("Planning query...")
        tasks = await self.plan_query(query)

        if not tasks:
            return {
                'error': 'Failed to plan query',
                'query': query,
                'reflection_attempts': 0
            }

        logger.info(f"Planned {len(tasks)} subtasks: {[t.name for t in tasks]}")

        # Create task graph
        graph = self.create_task_graph(tasks)

        # Execute tasks with reflexion support
        reflection_count = 0
        current_tasks = tasks

        while reflection_count <= max_reflections:
            logger.info(f"Execution attempt {reflection_count + 1}/{max_reflections + 1}")

            # Execute tasks
            logger.info("Executing tasks...")
            results = await self.orchestrator.execute(graph)

            # Check for failures
            failed_task_ids = {tid for tid, t in results.items()
                              if t.status == TaskStatus.FAILED}

            if not failed_task_ids:
                # Success - no failures
                break

            # Get failed task info
            failed_task = None
            for task_def in current_tasks:
                if task_def.name in failed_task_ids:
                    failed_task = task_def
                    break

            if not failed_task:
                break

            reflection_count += 1

            if reflection_count > max_reflections:
                logger.info(f"Max reflections ({max_reflections}) reached")
                break

            # Get error info
            error = results[failed_task.name].error if failed_task.name in results else "Unknown"

            # Get completed task names for context
            completed = [t.name for t in current_tasks
                        if t.name not in failed_task_ids]

            logger.info(f"Task '{failed_task.name}' failed: {error}")
            logger.info(f"Reflexion attempt {reflection_count}/{max_reflections}")

            # Call critique and replan
            new_tasks = await self.critique_and_replan(
                query=query,
                failed_task=failed_task,
                error=error,
                completed_tasks=completed,
                aggregated_results={}
            )

            if not new_tasks:
                logger.info("Reflexion determined task should not be retried")
                break

            # Update current tasks and recreate graph
            current_tasks = new_tasks
            graph = self.create_task_graph(new_tasks)
            logger.info(f"Replanned to {len(new_tasks)} tasks")

        # Aggregate results
        logger.info("Aggregating results...")
        aggregated = self._aggregate_results(results, current_tasks)

        # Generate final response
        final_response = await self._generate_response(query, aggregated)

        total_time = time.time() - start_time

        return {
            'query': query,
            'tasks_planned': len(current_tasks),
            'tasks_completed': self.orchestrator.completed_tasks,
            'tasks_failed': self.orchestrator.failed_tasks,
            'results': aggregated,
            'final_response': final_response,
            'time_taken': total_time,
            'reflection_attempts': reflection_count,
        }

    def _aggregate_results(
        self,
        results: Dict[str, Task],
        tasks: List[TaskDefinition]
    ) -> Dict[str, Any]:
        """
        Aggregate results from all subtasks

        Args:
            results: Task execution results
            tasks: Original task definitions

        Returns:
            Aggregated result dictionary
        """
        aggregated = {}

        for task_def in tasks:
            task_id = task_def.name
            task_result = results.get(task_id)

            if task_result and task_result.status == TaskStatus.COMPLETED:
                aggregated[task_id] = {
                    'status': 'completed',
                    'data': task_result.result,
                    'metadata': task_result.metadata
                }
            else:
                aggregated[task_id] = {
                    'status': 'failed',
                    'error': task_result.error if task_result else 'Task not found'
                }

        return aggregated

    async def _generate_response(
        self,
        query: str,
        aggregated: Dict[str, Any]
    ) -> str:
        """
        Generate a natural language response from aggregated results

        Args:
            query: Original query
            aggregated: Aggregated results

        Returns:
            Final response string
        """
        # This would use the LLM to generate a natural language response
        # For now, return a formatted summary

        response_parts = [
            f"Response to: {query}",
            "",
            "Results Summary:"
        ]

        for task_name, result in aggregated.items():
            if result['status'] == 'completed':
                response_parts.append(f"- {task_name}: [OK] Completed")
                # Include key results
                data = result.get('data', {})
                if isinstance(data, dict):
                    for key, value in data.items():
                        response_parts.append(f"  {key}: {value}")
            else:
                response_parts.append(f"- {task_name}: [FAIL] Failed - {result.get('error')}")

        return "\n".join(response_parts)

    async def think(self, query: str, **kwargs) -> Any:
        """Supervisor doesn't need think - it delegates to workers"""
        pass

    async def act(self, action: Any) -> str:
        """Supervisor doesn't need act - it delegates to workers"""
        pass


class ResultValidator:
    """
    Validates results from agent execution

    Provides validation rules and consistency checks.
    """

    def __init__(self):
        self.validation_rules: Dict[str, Callable] = {}

    def register_validator(self, task_name: str, validator: Callable):
        """Register a validation function for a task"""
        self.validation_rules[task_name] = validator

    def validate(self, task_name: str, result: Any) -> tuple[bool, str]:
        """
        Validate a task result

        Args:
            task_name: Name of the task
            result: Task result to validate

        Returns:
            Tuple of (is_valid, message)
        """
        validator = self.validation_rules.get(task_name)

        if validator:
            try:
                is_valid, message = validator(result)
                return is_valid, message
            except Exception as e:
                return False, f"Validation error: {str(e)}"

        # No validator registered - assume valid
        return True, "No validation rule defined"

    def validate_aggregate(self, results: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate aggregated results for consistency

        Args:
            results: Aggregated results

        Returns:
            Tuple of (is_valid, list of validation messages)
        """
        messages = []

        for task_name, result in results.items():
            if result['status'] == 'completed':
                is_valid, message = self.validate(task_name, result.get('data'))
                if not is_valid:
                    messages.append(f"{task_name}: {message}")

        return len(messages) == 0, messages
