"""
Task Graph Module - Core component for task orchestration and scheduling.

This module provides:
- Task definition and dependency management
- Task graph construction and execution
- Parallel and conditional task execution
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any, Set
from enum import Enum
import asyncio


class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Task:
    """
    Represents a single task in the execution graph

    Attributes:
        task_id: Unique identifier for the task
        name: Human-readable task name
        func: Function to execute
        args: Positional arguments for the function
        kwargs: Keyword arguments for the function
        dependencies: List of task IDs that must complete first
        description: Task description
        status: Current execution status
        result: Result after execution
        error: Error message if failed
    """
    task_id: str
    name: str
    func: Callable
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    description: str = ""
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __hash__(self):
        return hash(self.task_id)


@dataclass
class TaskGraph:
    """
    Orchestrator for task execution with dependency management

    Features:
    - Directed Acyclic Graph (DAG) structure
    - Parallel execution where possible
    - Error handling and recovery
    - Progress tracking
    """
    tasks: Dict[str, Task] = field(default_factory=dict)
    completed_tasks: Set[str] = field(default_factory=set)
    failed_tasks: Set[str] = field(default_factory=set)
    execution_order: List[str] = field(default_factory=list)

    def add_task(self, task: Task) -> 'TaskGraph':
        """Add a task to the graph"""
        self.tasks[task.task_id] = task
        return self

    def remove_task(self, task_id: str) -> bool:
        """Remove a task from the graph"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self.completed_tasks.discard(task_id)
            self.failed_tasks.discard(task_id)
            return True
        return False

    def get_ready_tasks(self) -> List[Task]:
        """Get all tasks that are ready to execute (dependencies satisfied)"""
        ready = []
        for task_id, task in self.tasks.items():
            if task.status != TaskStatus.PENDING:
                continue
            # Check all dependencies are completed
            if all(dep in self.completed_tasks for dep in task.dependencies):
                ready.append(task)
        return ready

    def has_unsatisfied_dependencies(self, task_id: str) -> bool:
        """Check if task has dependencies that aren't satisfied"""
        task = self.tasks.get(task_id)
        if not task:
            return False
        pending_deps = [dep for dep in task.dependencies
                       if dep not in self.completed_tasks and dep not in self.failed_tasks]
        return len(pending_deps) > 0

    def get_dependencies(self, task_id: str) -> List[str]:
        """Get immediate dependencies for a task"""
        task = self.tasks.get(task_id)
        return task.dependencies if task else []

    def get_dependents(self, task_id: str) -> List[str]:
        """Get tasks that depend on the given task"""
        return [tid for tid, task in self.tasks.items()
                if task_id in task.dependencies]

    def topological_sort(self) -> List[str]:
        """Get execution order using topological sort"""
        result = []
        visited = set()

        def visit(task_id: str):
            if task_id in visited:
                return
            visited.add(task_id)
            for dep in self.tasks[task_id].dependencies:
                visit(dep)
            result.append(task_id)

        for task_id in self.tasks:
            visit(task_id)

        return result

    def get_execution_status(self) -> Dict[str, int]:
        """Get count of tasks by status"""
        return {
            'pending': sum(1 for t in self.tasks.values() if t.status == TaskStatus.PENDING),
            'running': sum(1 for t in self.tasks.values() if t.status == TaskStatus.RUNNING),
            'completed': len(self.completed_tasks),
            'failed': len(self.failed_tasks),
            'skipped': sum(1 for t in self.tasks.values() if t.status == TaskStatus.SKIPPED),
        }

    def clear_status(self):
        """Reset all task statuses"""
        for task in self.tasks.values():
            task.status = TaskStatus.PENDING
            task.result = None
            task.error = None
        self.completed_tasks.clear()
        self.failed_tasks.clear()
        self.execution_order.clear()

    def reset_failed_tasks(self):
        """Reset failed tasks for retry"""
        for task_id in self.failed_tasks.copy():
            task = self.tasks[task_id]
            task.status = TaskStatus.PENDING
            task.result = None
            task.error = None
            self.failed_tasks.discard(task_id)
        self.completed_tasks.clear()
        self.execution_order.clear()


class TaskOrchestrator:
    """
    Async orchestrator for executing task graphs

    Features:
    - Parallel execution with max concurrency limit
    - Timeout handling for each task
    - Retry logic with exponential backoff
    - Error recovery mechanisms
    - Optional tracing via LangSmith tracer
    """

    def __init__(self, max_concurrent: int = 5, default_timeout: int = 300, tracer=None):
        """
        Args:
            max_concurrent: Maximum number of parallel tasks
            default_timeout: Default timeout in seconds for each task
            tracer: Optional LangSmith tracer for observability
        """
        self.max_concurrent = max_concurrent
        self.default_timeout = default_timeout
        self.tracer = tracer
        self.semaphore = None
        self.running_tasks: List[asyncio.Task] = []

    async def _execute_task_with_timeout(
        self,
        task: Task,
        timeout: Optional[int] = None
    ) -> Task:
        """Execute a single task with timeout"""
        timeout = timeout or self.default_timeout
        task.status = TaskStatus.RUNNING

        try:
            # Execute sync or async function
            if asyncio.iscoroutinefunction(task.func):
                result = await asyncio.wait_for(
                    task.func(*task.args, **task.kwargs),
                    timeout=timeout
                )
            else:
                # Run in executor for sync functions
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: task.func(*task.args, **task.kwargs)),
                    timeout=timeout
                )

            task.result = result
            task.status = TaskStatus.COMPLETED
            return task

        except asyncio.TimeoutError:
            task.error = f"Task '{task.task_id}' timed out after {timeout}s"
            task.status = TaskStatus.FAILED
            return task

        except Exception as e:
            task.error = str(e)
            task.status = TaskStatus.FAILED
            return task

    async def _execute_task_with_retry(
        self,
        task: Task,
        max_retries: int = 3,
        base_delay: float = 1.0
    ) -> Task:
        """Execute a task with retry logic"""
        for attempt in range(max_retries + 1):
            result_task = await self._execute_task_with_timeout(task)

            if result_task.status == TaskStatus.COMPLETED:
                return result_task

            if attempt < max_retries:
                # Exponential backoff
                delay = base_delay * (2 ** attempt)
                print(f"Task '{task.task_id}' failed, retrying in {delay:.1f}s "
                      f"(attempt {attempt + 1}/{max_retries})")
                await asyncio.sleep(delay)

        return result_task

    async def _run_task_worker(
        self,
        task: Task,
        task_id: str,
        execute_queue: asyncio.Queue,
        results: Dict[str, Task]
    ):
        """Worker coroutine for executing tasks"""
        async with self.semaphore:
            print(f"Executing task: {task.name} ({task_id})")
            result = await self._execute_task_with_retry(task)
            results[task_id] = result

            # Mark task as completed
            if result.status == TaskStatus.COMPLETED:
                self.completed_tasks.add(task_id)
            else:
                self.failed_tasks.add(task_id)

            self.execution_order.append(task_id)
            print(f"Completed task: {task.name} - {result.status.value}")

            # Trigger dependent tasks
            dependent_tasks = self.graph.get_dependents(task_id)
            for dep_id in dependent_tasks:
                dep_task = self.graph.tasks.get(dep_id)
                if dep_task and dep_task.status == TaskStatus.PENDING:
                    await execute_queue.put(dep_id)

    async def execute(self, graph: TaskGraph) -> Dict[str, Task]:
        """
        Execute all tasks in the graph

        Returns:
            Dictionary of task_id -> Task result
        """
        self.graph = graph
        self.completed_tasks = set()
        self.failed_tasks = set()
        self.execution_order = []
        self.semaphore = asyncio.Semaphore(self.max_concurrent)
        results: Dict[str, Task] = {}

        # Use a queue to manage task submission
        execute_queue: asyncio.Queue = asyncio.Queue()
        pending_work: Set[str] = set()

        # Initialize with first tasks
        ready_tasks = graph.get_ready_tasks()
        for task in ready_tasks:
            await execute_queue.put(task.task_id)
            pending_work.add(task.task_id)
            task.status = TaskStatus.PENDING

        # Create workers for initial tasks
        workers = []
        while len(workers) < self.max_concurrent and not execute_queue.empty():
            task_id = await execute_queue.get()
            task = graph.tasks[task_id]
            workers.append(asyncio.create_task(
                self._run_task_worker(task, task_id, execute_queue, results)
            ))

        # Wait for all workers to complete
        while workers:
            done, _ = await asyncio.wait(workers, return_when=asyncio.FIRST_COMPLETED)
            workers = list(done | set(w for w in workers if w not in done))

            # Start new workers if available
            while len(workers) < self.max_concurrent and not execute_queue.empty():
                task_id = await execute_queue.get()
                task = graph.tasks[task_id]
                workers.append(asyncio.create_task(
                    self._run_task_worker(task, task_id, execute_queue, results)
                ))

        # Handle any remaining tasks
        remaining = []
        while not execute_queue.empty():
            remaining.append(execute_queue.get_nowait())
        for task_id in remaining:
            task = graph.tasks[task_id]
            if task.status == TaskStatus.PENDING:
                results[task_id] = await self._execute_task_with_retry(task)
                if results[task_id].status == TaskStatus.COMPLETED:
                    self.completed_tasks.add(task_id)
                else:
                    self.failed_tasks.add(task_id)
                self.execution_order.append(task_id)

        return results

    def print_execution_summary(self) -> None:
        """Print a summary of the execution"""
        print("\n" + "="*60)
        print("EXECUTION SUMMARY")
        print("="*60)
        print(f"Total Tasks: {len(self.graph.tasks)}")
        print(f"Completed: {len(self.completed_tasks)}")
        print(f"Failed: {len(self.failed_tasks)}")
        print(f"Skipped: {sum(1 for t in self.graph.tasks.values() if t.status == TaskStatus.SKIPPED)}")
        print(f"\nExecution Order: {' -> '.join(self.execution_order)}")

        if self.failed_tasks:
            print("\nFAILED TASKS:")
            for task_id in self.failed_tasks:
                task = self.graph.tasks[task_id]
                print(f"  - {task.name}: {task.error}")
        print("="*60 + "\n")
