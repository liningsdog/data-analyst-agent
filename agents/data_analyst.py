"""
Data Analyst Agent - Specialized for data analysis tasks

This agent handles:
- Database queries and data retrieval
- Statistical analysis
- Pattern detection
"""

import sqlite3
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta

from langchain_core.language_models import BaseLanguageModel
from langchain_core.tools import tool, BaseTool
from langchain_core.prompts import ChatPromptTemplate

from core.agent import BaseAgent, AgentRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataAnalystAgent(BaseAgent):
    """
    Specialized agent for data analysis tasks

    Capabilities:
    - Query databases
    - Perform statistical analysis
    - Detect patterns and trends
    - Generate data summaries
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        db_path: str = "data/sample_data.db",
        **kwargs
    ):
        """
        Initialize data analyst agent

        Args:
            llm: Language model for analysis reasoning
            db_path: Path to SQLite database
        """
        super().__init__(
            llm=llm,
            name="DataAnalystAgent",
            description="Data analysis, query execution, and pattern detection",
            role=AgentRole.DATA_ANALYST,
            **kwargs
        )

        self.db_path = db_path
        self._init_tools()

    def _init_tools(self):
        """Initialize analysis tools"""
        # Store tool functions directly (decorator returns a wrapper)
        self._tools = {
            'query_database': self.execute_query,
            'analyze_trends': self.analyze_trend,
            'get_statistics': self.get_stats,
            'detect_patterns': self.detect_patterns,
            'list_tables': self.list_tables,
            'get_schema': self.get_table_schema,
        }

    # Tool functions - wrapped with @tool decorator
    @tool("query_database")
    def execute_query(self, query: str, limit: int = 1000) -> Dict[str, Any]:
        """Execute a SELECT SQL query on the sales database"""
        import sqlite3

        # Validate query type
        if not query.strip().upper().startswith('SELECT'):
            return {
                'error': 'Only SELECT queries are allowed',
                'results': None
            }

        try:
            conn = sqlite3.connect(self.db_path)
            df = pd.read_sql_query(query, conn)
            conn.close()

            # Apply limit manually
            if limit:
                df = df.head(limit)

            return {
                'success': True,
                'rows_returned': len(df),
                'columns': list(df.columns),
                'results': df.to_dict('records'),
                'preview': df.head(10).to_dict('records')
            }

        except Exception as e:
            return {
                'error': str(e),
                'results': None
            }

    @tool("analyze_trends")
    def analyze_trend(self, table: str, date_column: str, value_column: str,
                      group_by: Optional[str] = None) -> Dict[str, Any]:
        """Analyze trends in data over time"""
        query = f"""
            SELECT {date_column}, {value_column}
            FROM {table}
            ORDER BY {date_column}
        """

        if group_by:
            query = f"""
                SELECT {date_column}, {group_by}, {value_column}
                FROM {table}
                ORDER BY {date_column}
            """

        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query(query, conn)
        conn.close()

        # Set date as index
        df[date_column] = pd.to_datetime(df[date_column])
        df = df.set_index(date_column)

        # Calculate trend metrics
        values = df[value_column]

        return {
            'date_range': {
                'start': df.index.min().strftime('%Y-%m-%d'),
                'end': df.index.max().strftime('%Y-%m-%d'),
                'days': (df.index.max() - df.index.min()).days
            },
            'trend': {
                'direction': 'increasing' if values.pct_change().mean() > 0 else 'decreasing',
                'average_change': values.pct_change().mean() * 100,
                'volatility': values.pct_change().std() * 100
            },
            'summary': {
                'min': float(values.min()),
                'max': float(values.max()),
                'mean': float(values.mean()),
                'median': float(values.median())
            },
            'data_points': len(df)
        }

    @tool("get_statistics")
    def get_stats(self, table: str, columns: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get statistical summary of columns"""
        conn = sqlite3.connect(self.db_path)

        if columns:
            query = f"SELECT {', '.join(columns)} FROM {table}"
        else:
            query = f"SELECT * FROM {table}"

        df = pd.read_sql_query(query, conn)
        conn.close()

        # Calculate statistics
        stats = {
            'sample_size': len(df),
            'columns': {}
        }

        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                stats['columns'][col] = {
                    'mean': float(df[col].mean()),
                    'median': float(df[col].median()),
                    'std': float(df[col].std()),
                    'min': float(df[col].min()),
                    'max': float(df[col].max()),
                    'null_count': int(df[col].isnull().sum())
                }

        return stats

    @tool("detect_patterns")
    def detect_patterns(self, table: str, target_column: str,
                        pattern_type: str = 'anomaly') -> Dict[str, Any]:
        """Detect patterns and anomalies in data"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query(f"SELECT {target_column} FROM {table}", conn)
        conn.close()

        values = df[target_column].dropna()

        if pattern_type == 'anomaly':
            # Detect anomalies using IQR method
            Q1 = values.quantile(0.25)
            Q3 = values.quantile(0.75)
            IQR = Q3 - Q1

            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR

            anomalies = df[
                (df[target_column] < lower_bound) |
                (df[target_column] > upper_bound)
            ]

            return {
                'pattern_type': 'anomaly',
                'anomaly_count': len(anomalies),
                'anomaly_percentage': len(anomalies) / len(df) * 100,
                'bounds': {
                    'lower': float(lower_bound),
                    'upper': float(upper_bound)
                }
            }

        elif pattern_type == 'correlation':
            # Detect correlations with other numeric columns
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            numeric_cols.remove(target_column)

            correlations = {}
            for col in numeric_cols:
                corr = df[target_column].corr(df[col])
                if abs(corr) > 0.3:
                    correlations[col] = float(corr)

            return {
                'pattern_type': 'correlation',
                'correlations': correlations
            }

        return {
            'pattern_type': pattern_type,
            'message': f'Pattern type {pattern_type} not implemented'
        }

    @tool("list_tables")
    def list_tables(self) -> Dict[str, Any]:
        """List all tables in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()

        return {
            'tables': tables,
            'count': len(tables)
        }

    @tool("get_schema")
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get schema information for a table"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get column info
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [
            {'name': row[1], 'type': row[2], 'notnull': row[3]}
            for row in cursor.fetchall()
        ]

        # Get sample data
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 5")
        rows = cursor.fetchall()
        column_names = [desc[0] for desc in cursor.description]
        sample_data = [dict(zip(column_names, row)) for row in rows]

        conn.close()

        return {
            'table_name': table_name,
            'columns': columns,
            'column_count': len(columns),
            'sample_data': sample_data
        }

    async def think(self, query: str, **kwargs) -> Any:
        """Determine what analysis to perform using LLM"""
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.agents import AgentAction

        # Create a prompt for tool selection
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are {self.name}, a data analyst specialist.
You have access to these tools:
{chr(10).join([f"- {t.name}: {t.description}" for t in self.tools])}

Analyze the user's query and determine which tool to use.
Return the tool name and arguments needed.

If no tool is needed, return [COMPLETE]: Your response"""),
            ("user", "{query}"),
            ("placeholder", "{agent_scratchpad}"),
        ])

        # Create a chain
        from langchain_core.output_parsers import StrOutputParser
        from langchain_ollama import ChatOllama

        chain = prompt | self.llm | StrOutputParser()

        # Get the response
        response = chain.invoke({
            "query": query,
            "agent_scratchpad": ""
        })

        # Check if we should finish
        if "[COMPLETE]" in response or "[DONE]" in response:
            from langchain_core.agents import AgentFinish
            text = response.split("[COMPLETE]")[-1].strip() or response.split("[DONE]")[-1].strip()
            return AgentFinish(return_values={"output": text}, log=response)

        # Otherwise, try to extract tool call
        # For now, just return the query for tool-based execution
        return AgentAction(tool="query_database", tool_input={"query": query}, log=response)

    async def act(self, action: Any) -> str:
        """Execute the action and return observation"""
        try:
            tool_name = action.tool
            tool_input = action.tool_input if hasattr(action, 'tool_input') else {}

            result = self.call_tool(tool_name, **tool_input)

            if isinstance(result, dict):
                if result.get('error'):
                    return f"Error: {result['error']}"
                return str(result)
            return str(result)
        except Exception as e:
            return f"Error executing action: {str(e)}"

    def execute_query(self, query: str) -> Dict[str, Any]:
        """
        Execute a SQL query

        Args:
            query: SQL query string

        Returns:
            Query results
        """
        tool_result = self.call_tool('query_database', query=query)
        return tool_result

    def get_data_summary(self, table: str) -> Dict[str, Any]:
        """
        Get summary statistics for a table

        Args:
            table: Table name

        Returns:
            Summary statistics
        """
        stats_result = self.call_tool('get_statistics', table=table)
        schema_result = self.call_tool('get_table_schema', table_name=table)

        return {
            'statistics': stats_result,
            'schema': schema_result
        }

    def analyze_trend(
        self,
        table: str,
        date_column: str,
        value_column: str
    ) -> Dict[str, Any]:
        """
        Analyze trends in data

        Args:
            table: Table name
            date_column: Column with dates
            value_column: Column with values to analyze

        Returns:
            Trend analysis results
        """
        return self.call_tool(
            'analyze_trend',
            table=table,
            date_column=date_column,
            value_column=value_column
        )
