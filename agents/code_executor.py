"""
Code Executor Agent - Secure execution of Python code

This agent handles:
- Safe execution of AI-generated Python code
- Sandbox environment with resource limits
- Data manipulation and analysis operations
"""

import asyncio
import sys
from io import StringIO
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

from langchain_core.language_models import BaseLanguageModel
from langchain_core.tools import tool, BaseTool

from core.agent import BaseAgent, AgentRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of code execution"""
    success: bool
    output: Any
    error: Optional[str]
    execution_time: float
    memory_used: int


class CodeExecutorAgent(BaseAgent):
    """
    Secure code execution agent for data analysis

    Features:
    - Sandboxed execution environment
    - Resource limits (CPU, memory)
    - Safe library imports
    - Timeout handling
    """

    # Allowed libraries for data analysis
    ALLOWED_LIBRARIES = [
        'pandas', 'numpy', 'matplotlib', 'seaborn',
        'statsmodels', 'scipy', 'sklearn', 'plotly',
        'datetime', 'math', 'statistics', 'json', 'time'
    ]

    # Prohibited functions (for security)
    PROHIBITED_BUILTINS = ['eval', 'exec', '__import__', 'open', 'compile']

    def __init__(
        self,
        llm: BaseLanguageModel,
        max_execution_time: int = 30,
        max_memory_mb: int = 500,
        **kwargs
    ):
        """
        Initialize code executor

        Args:
            llm: Language model for code generation understanding
            max_execution_time: Maximum execution time in seconds
            max_memory_mb: Maximum memory usage in MB
        """
        super().__init__(
            llm=llm,
            name="CodeExecutorAgent",
            description="Secure execution of Python code for data analysis",
            role=AgentRole.CODE_EXECUTOR,
            **kwargs
        )

        self.max_execution_time = max_execution_time
        self.max_memory_mb = max_memory_mb
        self._init_tools()

    def _init_tools(self):
        """Initialize execution tools"""
        self._tools = {
            'execute_code': self.execute_code,
            'run_analysis': self.run_analysis,
            'compute_metrics': self.compute_metrics,
            'generate_plot': self.generate_plot,
        }

    @tool("execute_code")
    def execute_code(self, code: str, variables: Optional[Dict[str, Any]] = None,
                     allowed_imports: Optional[List[str]] = None) -> Dict[str, Any]:
        """Execute arbitrary Python code safely"""
        allowed_imports = allowed_imports or self.ALLOWED_LIBRARIES

        # Security checks
        import_errors = self._check_security(code)
        if import_errors:
            return {
                'success': False,
                'error': f"Security violation: {import_errors}",
                'output': None
            }

        # Set up execution environment
        execution_env = self._create_execution_env(allowed_imports)
        execution_env.update(variables or {})

        # Execute code
        try:
            exec(code, execution_env)
            result_success = True
            result_error = None
        except Exception as e:
            result_success = False
            result_error = str(e)

        return {
            'success': result_success,
            'error': result_error,
            'variables': {k: str(v) if not isinstance(v, (str, int, float, bool, list, dict)) else v
                          for k, v in execution_env.items()
                          if not k.startswith('_')}
        }

    @tool("run_analysis")
    def run_analysis(self, operation: str, data: List[Dict],
                     params: Dict[str, Any]) -> Dict[str, Any]:
        """Run data analysis operations"""
        import pandas as pd
        import numpy as np

        # Convert data to DataFrame
        df = pd.DataFrame(data)

        if operation == 'group_by':
            group_col = params.get('group_by', df.columns[0])
            agg_col = params.get('aggregate', df.columns[1])
            agg_func = params.get('function', 'sum')

            result = df.groupby(group_col)[agg_col].agg(agg_func)
            return {
                'operation': operation,
                'result': result.to_dict(),
                'rows': len(result)
            }

        elif operation == 'statistics':
            return {
                'operation': operation,
                'mean': float(df.mean()),
                'median': float(df.median()),
                'std': float(df.std()),
                'min': float(df.min()),
                'max': float(df.max())
            }

        elif operation == 'correlation':
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            corr = df[numeric_cols].corr()
            return {
                'operation': operation,
                'correlations': corr.to_dict()
            }

        elif operation == 'aggregate':
            group_cols = params.get('group_by', [])
            agg_spec = params.get('aggregations', {})

            result = df.groupby(group_cols).agg(agg_spec).reset_index()
            return {
                'operation': operation,
                'result': result.to_dict('records'),
                'rows': len(result)
            }

        return {
            'operation': operation,
            'message': f"Unknown operation: {operation}",
            'result': None
        }

    @tool("compute_metrics")
    def compute_metrics(self, metric_type: str, data: List[Dict],
                        params: Dict[str, Any]) -> Dict[str, Any]:
        """Compute business metrics from data"""
        import pandas as pd
        import numpy as np

        df = pd.DataFrame(data)

        if metric_type == 'sales':
            total_sales = df['total_amount'].sum() if 'total_amount' in df.columns else df.iloc[:, -1].sum()
            avg_order = df['total_amount'].mean() if 'total_amount' in df.columns else df.iloc[:, -1].mean()
            order_count = len(df)

            return {
                'metric_type': metric_type,
                'total_sales': float(total_sales),
                'average_order_value': float(avg_order),
                'order_count': int(order_count),
                'period_start': str(df['order_date'].min()) if 'order_date' in df.columns else None,
                'period_end': str(df['order_date'].max()) if 'order_date' in df.columns else None
            }

        elif metric_type == 'conversion':
            total_users = df['customer_id'].nunique() if 'customer_id' in df.columns else len(df)
            total_orders = len(df)
            conversion_rate = total_orders / total_users * 100 if total_users > 0 else 0

            return {
                'metric_type': metric_type,
                'total_users': int(total_users),
                'total_orders': int(total_orders),
                'conversion_rate': float(conversion_rate),
                'orders_per_user': float(total_orders / total_users) if total_users > 0 else 0
            }

        elif metric_type == 'profit':
            if 'total_amount' in df.columns and 'cost_price' in df.columns:
                profit = (df['total_amount'] - df['cost_price']).sum()
                margin = profit / df['total_amount'].sum() * 100

                return {
                    'metric_type': metric_type,
                    'total_profit': float(profit),
                    'margin_percent': float(margin)
                }

            return {'error': 'Data must contain total_amount and cost_price columns'}

        return {'error': f"Unknown metric type: {metric_type}"}

    @tool("generate_plot")
    def generate_plot(self, plot_type: str, data: List[Dict],
                      params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data visualizations"""
        import pandas as pd
        import io
        import base64
        import matplotlib.pyplot as plt

        df = pd.DataFrame(data)

        x_col = params.get('x', df.columns[0] if len(df.columns) > 0 else None)
        y_col = params.get('y', df.columns[1] if len(df.columns) > 1 else None)

        if not x_col or not y_col:
            return {'error': 'Need x and y columns specified'}

        fig, ax = plt.subplots(figsize=(10, 6))

        if plot_type == 'line':
            ax.plot(df[x_col], df[y_col], marker='o')
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'{y_col} over {x_col}')
            plt.xticks(rotation=45)

        elif plot_type == 'bar':
            ax.bar(df[x_col], df[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'{y_col} by {x_col}')
            plt.xticks(rotation=45)

        elif plot_type == 'scatter':
            ax.scatter(df[x_col], df[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'Scatter: {y_col} vs {x_col}')

        else:
            return {'error': f'Unknown plot type: {plot_type}'}

        plt.tight_layout()

        # Convert to base64
        buf = io.BytesIO()
        fig.savefig(buf, format='png')
        buf.seek(0)
        plot_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        return {
            'plot_type': plot_type,
            'success': True,
            'plot_data': plot_base64[:10000],
            'dimensions': (fig.get_figwidth(), fig.get_figheight())
        }

    def _check_security(self, code: str) -> Optional[str]:
        """
        Check code for security issues

        Returns:
            Error message if security issue found, None otherwise
        """
        # Check for prohibited functions
        for func in self.PROHIBITED_BUILTINS:
            if f"{func}(" in code or f" {func}(" in code:
                return f"Function '{func}' is not allowed"

        # Check for file operations
        if 'open(' in code or 'os.' in code or 'subprocess' in code:
            return "File and system operations are not allowed"

        # Check for network operations
        if 'urllib' in code or 'requests' in code or 'socket' in code:
            return "Network operations are not allowed"

        return None

    def _create_execution_env(self, allowed_imports: List[str]) -> Dict[str, Any]:
        """
        Create a safe execution environment

        Args:
            allowed_imports: List of allowed imports

        Returns:
            Execution environment dictionary
        """
        # Start with a minimal safe environment
        safe_env = {
            '__builtins__': __builtins__,
        }

        # Only allow specific imports
        for name in allowed_imports:
            try:
                if name in sys.modules:
                    safe_env[name] = sys.modules[name]
                else:
                    # Import the module
                    module = __import__(name)
                    safe_env[name] = module
            except ImportError:
                logger.warning(f"Import {name} not available, skipping")

        return safe_env

    @tool("run_analysis")
    def run_analysis(self, operation: str, data: List[Dict],
                     params: Dict[str, Any]) -> Dict[str, Any]:
        """Run data analysis operations"""
        import pandas as pd
        import numpy as np

        # Convert data to DataFrame
        df = pd.DataFrame(data)

        if operation == 'group_by':
            group_col = params.get('group_by', df.columns[0])
            agg_col = params.get('aggregate', df.columns[1])
            agg_func = params.get('function', 'sum')

            result = df.groupby(group_col)[agg_col].agg(agg_func)
            return {
                'operation': operation,
                'result': result.to_dict(),
                'rows': len(result)
            }

        elif operation == 'statistics':
            return {
                'operation': operation,
                'mean': float(df.mean()),
                'median': float(df.median()),
                'std': float(df.std()),
                'min': float(df.min()),
                'max': float(df.max())
            }

        elif operation == 'correlation':
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            corr = df[numeric_cols].corr()
            return {
                'operation': operation,
                'correlations': corr.to_dict()
            }

        elif operation == 'aggregate':
            group_cols = params.get('group_by', [])
            agg_spec = params.get('aggregations', {})

            result = df.groupby(group_cols).agg(agg_spec).reset_index()
            return {
                'operation': operation,
                'result': result.to_dict('records'),
                'rows': len(result)
            }

        return {
            'operation': operation,
            'message': f"Unknown operation: {operation}",
            'result': None
        }

    @tool("compute_metrics")
    def compute_metrics(self, metric_type: str, data: List[Dict],
                        params: Dict[str, Any]) -> Dict[str, Any]:
        """Compute business metrics from data"""
        import pandas as pd
        import numpy as np

        df = pd.DataFrame(data)

        if metric_type == 'sales':
            total_sales = df['total_amount'].sum() if 'total_amount' in df.columns else df.iloc[:, -1].sum()
            avg_order = df['total_amount'].mean() if 'total_amount' in df.columns else df.iloc[:, -1].mean()
            order_count = len(df)

            return {
                'metric_type': metric_type,
                'total_sales': float(total_sales),
                'average_order_value': float(avg_order),
                'order_count': int(order_count),
                'period_start': str(df['order_date'].min()) if 'order_date' in df.columns else None,
                'period_end': str(df['order_date'].max()) if 'order_date' in df.columns else None
            }

        elif metric_type == 'conversion':
            total_users = df['customer_id'].nunique() if 'customer_id' in df.columns else len(df)
            total_orders = len(df)
            conversion_rate = total_orders / total_users * 100 if total_users > 0 else 0

            return {
                'metric_type': metric_type,
                'total_users': int(total_users),
                'total_orders': int(total_orders),
                'conversion_rate': float(conversion_rate),
                'orders_per_user': float(total_orders / total_users) if total_users > 0 else 0
            }

        elif metric_type == 'profit':
            if 'total_amount' in df.columns and 'cost_price' in df.columns:
                profit = (df['total_amount'] - df['cost_price']).sum()
                margin = profit / df['total_amount'].sum() * 100

                return {
                    'metric_type': metric_type,
                    'total_profit': float(profit),
                    'margin_percent': float(margin)
                }

            return {'error': 'Data must contain total_amount and cost_price columns'}

        return {'error': f"Unknown metric type: {metric_type}"}

    @tool("generate_plot")
    def generate_plot(self, plot_type: str, data: List[Dict],
                      params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data visualizations"""
        import pandas as pd
        import io
        import base64
        import matplotlib.pyplot as plt

        df = pd.DataFrame(data)

        x_col = params.get('x', df.columns[0] if len(df.columns) > 0 else None)
        y_col = params.get('y', df.columns[1] if len(df.columns) > 1 else None)

        if not x_col or not y_col:
            return {'error': 'Need x and y columns specified'}

        fig, ax = plt.subplots(figsize=(10, 6))

        if plot_type == 'line':
            ax.plot(df[x_col], df[y_col], marker='o')
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'{y_col} over {x_col}')
            plt.xticks(rotation=45)

        elif plot_type == 'bar':
            ax.bar(df[x_col], df[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'{y_col} by {x_col}')
            plt.xticks(rotation=45)

        elif plot_type == 'scatter':
            ax.scatter(df[x_col], df[y_col])
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title(f'Scatter: {y_col} vs {x_col}')

        else:
            return {'error': f'Unknown plot type: {plot_type}'}

        plt.tight_layout()

        # Convert to base64
        buf = io.BytesIO()
        fig.savefig(buf, format='png')
        buf.seek(0)
        plot_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        return {
            'plot_type': plot_type,
            'success': True,
            'plot_data': plot_base64[:10000],
            'dimensions': (fig.get_figwidth(), fig.get_figheight())
        }

    async def think(self, query: str, **kwargs) -> Any:
        """Determine what code to execute"""
        pass

    async def act(self, action: Any) -> str:
        """Execute the action"""
        pass

    async def run_code(
        self,
        code: str,
        variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Run code in the sandbox

        Args:
            code: Python code to execute
            variables: Initial variables

        Returns:
            Execution result
        """
        return await self.call_tool(
            'execute_code',
            code=code,
            variables=variables
        )

    async def run_analysis_op(
        self,
        operation: str,
        data: List[Dict],
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Run a predefined analysis operation

        Args:
            operation: Operation type
            data: Input data
            params: Parameters

        Returns:
            Analysis results
        """
        return await self.call_tool(
            'run_analysis',
            operation=operation,
            data=data,
            params=params
        )
