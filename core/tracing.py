"""
LangSmith Tracing Integration Module

Provides observability for the agent system through LangSmith tracing.
"""

import os
import asyncio
from typing import Optional, Dict, Any, Callable
from functools import wraps

from langchain.callbacks.tracers import LangSmithTracer
from langchain.callbacks.manager import CallbackManager
from langchain_core.language_models import BaseLanguageModel
from langchain_core.outputs import ChatGeneration, LLMResult

import logging

logger = logging.getLogger(__name__)


def setup_langsmith(
    project_name: str = "data-analyst-agent",
    api_key: Optional[str] = None,
    tracer_kwargs: Optional[Dict[str, Any]] = None
) -> Optional[LangSmithTracer]:
    """
    Initialize LangSmith tracer with configuration from environment.

    Args:
        project_name: LangSmith project name (default: "data-analyst-agent")
        api_key: Optional explicit API key, otherwise reads from LANGSMITH_API_KEY env
        tracer_kwargs: Additional tracer configuration options

    Returns:
        LangSmithTracer instance if API key available, None otherwise

    Environment Variables:
        LANGSMITH_API_KEY: Required for LangSmith tracing
        LANGSMITH_TRACING_PROJECT: Override project name (default: "data-analyst-agent")
        LANGSMITH_ENDPOINT: Custom endpoint (default: https://api.langsmith.com)
        LANGSMITH_TRACING_V2: Enable v2 tracing (default: true)
    """
    # Get API key from env or parameter
    api_key = api_key or os.getenv("LANGSMITH_API_KEY")

    if not api_key:
        logger.info("LANGSMITH_API_KEY not set - LangSmith tracing disabled")
        return None

    try:
        tracer = LangSmithTracer(
            project_name=project_name,
            **tracer_kwargs or {}
        )
        logger.info(f"LangSmith tracing initialized for project: {project_name}")
        return tracer
    except Exception as e:
        logger.warning(f"Failed to initialize LangSmith tracer: {e}")
        return None


def traceable(
    name: Optional[str] = None,
    tags: Optional[list] = None
) -> Callable:
    """
    Decorator to add tracing to a function.

    Usage:
        @traceable(name="my_function", tags=["task_planning"])
        async def plan_tasks(query: str):
            ...

    Args:
        name: Custom name for the trace (defaults to function name)
        tags: List of tags for filtering in LangSmith dashboard
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            from langchain_core.tracers.context import trace_as_chain_group

            trace_name = name or func.__name__
            with trace_as_chain_group(group_name=trace_name) as group:
                if tags:
                    for tag in tags:
                        group.end_config(metadata={"tags": tags})
                result = await func(*args, **kwargs)
                return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            from langchain_core.tracers.context import trace_as_chain_group

            trace_name = name or func.__name__
            with trace_as_chain_group(group_name=trace_name) as group:
                if tags:
                    for tag in tags:
                        group.end_config(metadata={"tags": tags})
                result = func(*args, **kwargs)
                return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def get_tracer_callbacks(tracer: Optional[LangSmithTracer] = None):
    """
    Get callback list for LLM configuration.

    Args:
        tracer: Optional LangSmithTracer instance

    Returns:
        List of callbacks for use with llm.with_config(callbacks=[...])
    """
    if tracer is None:
        return []
    return [tracer]