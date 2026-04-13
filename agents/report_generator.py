"""
Report Generator Agent - Data visualization and report generation

This agent handles:
- Chart and visualization generation
- Report formatting (Markdown, JSON)
- Executive summary generation
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from langchain_core.language_models import BaseLanguageModel
from langchain_core.tools import tool, BaseTool

from core.agent import BaseAgent, AgentRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportGeneratorAgent(BaseAgent):
    """
    Agent specialized in generating visualizations and reports

    Features:
    - Multiple visualization types
    - Report formatting in various formats
    - Automated chart selection
    - Executive summary generation
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        **kwargs
    ):
        """
        Initialize report generator

        Args:
            llm: Language model for summary generation
        """
        super().__init__(
            llm=llm,
            name="ReportGeneratorAgent",
            description="Data visualization and report generation",
            role=AgentRole.REPORT_GENERATOR,
            **kwargs
        )
        self._init_tools()

    def _init_tools(self):
        """Initialize reporting tools"""
        self._tools = {
            'generate_visualization': self.generate_viz,
            'create_markdown_report': self.create_report,
            'generate_summary': self.generate_summary,
            'select_chart_type': self.recommend_chart,
            'export_report': self.export_report,
        }

    @tool("generate_visualization")
    def generate_viz(self, data: List[Dict], chart_type: str, x_column: str,
                     y_columns: List[str], title: Optional[str] = None) -> Dict[str, Any]:
        """Generate charts from data"""
        import matplotlib.pyplot as plt
        import base64
        import io
        import pandas as pd

        df = pd.DataFrame(data)

        if not title:
            title = f"Visualization: {y_columns} vs {x_column}"

        fig, ax = plt.subplots(figsize=(10, 6))

        try:
            if chart_type == 'line':
                for y_col in y_columns:
                    ax.plot(df[x_column], df[y_col], marker='o', linewidth=2)
            elif chart_type == 'bar':
                for y_col in y_columns:
                    ax.bar(df[x_column], df[y_col])
            elif chart_type == 'scatter':
                ax.scatter(df[x_column], df[y_columns[0]], alpha=0.6)
            elif chart_type == 'pie':
                if len(y_columns) == 1:
                    ax.pie(df[y_columns[0]], labels=df[x_column], autopct='%1.1f%%')
                else:
                    ax.pie([df[y_col].sum() for y_col in y_columns],
                           labels=y_columns, autopct='%1.1f%%')
            else:
                return {
                    'success': False,
                    'error': f"Unknown chart type: {chart_type}"
                }

            ax.set_xlabel(x_column)
            ax.set_ylabel(y_columns[0] if len(y_columns) == 1 else 'Value')
            ax.set_title(title)
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()

            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=150)
            buf.seek(0)
            chart_base64 = base64.b64encode(buf.read()).decode('utf-8')
            plt.close(fig)

            return {
                'success': True,
                'chart_type': chart_type,
                'chart_data': chart_base64,
                'x_column': x_column,
                'y_columns': y_columns,
                'title': title,
                'dimensions': '10x6 inches',
                'dpi': 150
            }

        except Exception as e:
            plt.close(fig)
            return {
                'success': False,
                'error': f"Chart generation failed: {str(e)}"
            }

    @tool("create_markdown_report")
    def create_report(self, report_title: str, sections: List[Dict],
                      include_charts: bool = True, format_style: str = "professional") -> Dict[str, Any]:
        """Generate structured markdown report"""
        report_lines = []

        # Header
        if format_style == "professional":
            report_lines.append(f"# {report_title}")
            report_lines.append("")
            report_lines.append(f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
            report_lines.append("")
            report_lines.append("---")
            report_lines.append("")
        else:
            report_lines.append(f"## {report_title}")
            report_lines.append("")

        # Executive Summary
        exec_summary = self._generate_executive_summary(sections)
        if exec_summary:
            report_lines.append("## Executive Summary")
            report_lines.append("")
            report_lines.append(exec_summary)
            report_lines.append("")

        # Sections
        for i, section in enumerate(sections, 1):
            # Section title
            if format_style == "professional":
                report_lines.append(f"## {section.get('title', f'Section {i}')}")
            else:
                report_lines.append(f"### {section.get('title', f'Section {i}')}")
            report_lines.append("")

            # Section content
            content = section.get('content', '')
            if isinstance(content, dict):
                # Format as table or key-value
                report_lines.append("```")
                for key, value in content.items():
                    report_lines.append(f"{key}: {value}")
                report_lines.append("```")
            elif isinstance(content, list):
                # Format as list
                for item in content:
                    report_lines.append(f"- {item}")
            else:
                report_lines.append(str(content))

            report_lines.append("")

            # Include charts if requested
            if include_charts:
                charts = section.get('charts', [])
                for chart in charts:
                    report_lines.append(f"**Chart: {chart.get('title', 'Untitled Chart')}**")
                    report_lines.append("")
                    report_lines.append(f"![]({chart.get('base64_data', 'No data')})")
                    report_lines.append("")

            # Separator
            if i < len(sections):
                report_lines.append("---")
                report_lines.append("")

        # Footer
        report_lines.append(f"*End of Report*")
        report_lines.append(f"*Total sections: {len(sections)}*")

        return {
            'success': True,
            'format': 'markdown',
            'content': '\n'.join(report_lines),
            'sections_count': len(sections),
            'generated_at': datetime.now().isoformat()
        }

    @tool("generate_summary")
    def generate_summary(self, analysis_results: Dict[str, Any],
                         focus_areas: Optional[List[str]] = None,
                         max_length: int = 500) -> Dict[str, Any]:
        """Generate executive summary from analysis results"""
        summary_parts = []

        # Key findings
        if analysis_results.get('key_findings'):
            findings = analysis_results['key_findings']
            if focus_areas:
                findings = [f for f in findings if any(fa.lower() in f.lower() for fa in focus_areas)]
            summary_parts.append("**Key Findings**:")
            for finding in findings[:5]:
                summary_parts.append(f"- {finding}")

        # Metrics
        if analysis_results.get('metrics'):
            summary_parts.append("")
            summary_parts.append("**Key Metrics**:")
            for metric, value in list(analysis_results['metrics'].items())[:5]:
                if isinstance(value, (int, float)):
                    summary_parts.append(f"- {metric}: {value:,.2f}")
                else:
                    summary_parts.append(f"- {metric}: {value}")

        # Trends
        if analysis_results.get('trends'):
            summary_parts.append("")
            summary_parts.append("**Trends**:")
            for trend in analysis_results['trends'][:3]:
                summary_parts.append(f"- {trend}")

        # Recommendations
        if analysis_results.get('recommendations'):
            summary_parts.append("")
            summary_parts.append("**Recommendations**:")
            for rec in analysis_results['recommendations'][:3]:
                summary_parts.append(f"- {rec}")

        # Combine into coherent summary
        if summary_parts:
            summary_text = '\n'.join(summary_parts)

            # Estimate length and truncate if needed
            if len(summary_text) > max_length:
                summary_text = summary_text[:max_length] + "..."

            return {
                'success': True,
                'summary': summary_text,
                'length': len(summary_text),
                'sections_included': len([p for p in summary_parts if p.startswith('**')])
            }

        return {
            'success': False,
            'error': 'No content to summarize',
            'summary': 'No summary available'
        }

    @tool("select_chart_type")
    def recommend_chart(self, data: List[Dict], purpose: str = "comparison") -> Dict[str, Any]:
        """Recommend appropriate chart type for data"""
        import pandas as pd
        import numpy as np

        df = pd.DataFrame(data)

        # Analyze data characteristics
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()

        n_numeric = len(numeric_cols)
        n_categorical = len(categorical_cols)

        recommendations = []

        if purpose == 'comparison':
            if n_categorical > 0 and n_numeric > 0:
                recommendations.extend([
                    {
                        'type': 'bar',
                        'confidence': 0.9,
                        'reason': f"Bar chart for comparing {numeric_cols[0]} across {categorical_cols[0]}"
                    },
                    {
                        'type': 'horizontal_bar',
                        'confidence': 0.85,
                        'reason': "Horizontal bar chart as alternative"
                    }
                ])
            elif n_numeric > 1:
                recommendations.append({
                    'type': 'scatter',
                    'confidence': 0.8,
                    'reason': "Scatter plot for relationship between numeric columns"
                })

        elif purpose == 'trend':
            if n_numeric > 0:
                recommendations.extend([
                    {
                        'type': 'line',
                        'confidence': 0.95,
                        'reason': "Line chart for trend visualization"
                    },
                    {
                        'type': 'area',
                        'confidence': 0.8,
                        'reason': "Area chart as alternative for trend"
                    }
                ])

        elif purpose == 'distribution':
            if n_numeric > 0:
                recommendations.extend([
                    {
                        'type': 'histogram',
                        'confidence': 0.9,
                        'reason': f"Histogram for distribution of {numeric_cols[0]}"
                    },
                    {
                        'type': 'boxplot',
                        'confidence': 0.85,
                        'reason': "Box plot for distribution with outliers"
                    },
                    {
                        'type': 'violin',
                        'confidence': 0.75,
                        'reason': "Violin plot for detailed distribution"
                    }
                ])

        elif purpose == 'relationship':
            if n_numeric > 1:
                recommendations.extend([
                    {
                        'type': 'scatter',
                        'confidence': 0.95,
                        'reason': "Scatter plot for correlation analysis"
                    },
                    {
                        'type': 'correlation_heatmap',
                        'confidence': 0.9,
                        'reason': "Heatmap for multiple correlations"
                    },
                    {
                        'type': 'pairplot',
                        'confidence': 0.8,
                        'reason': "Matrix view of all relationships"
                    }
                ])

        # Return best recommendation
        if recommendations:
            return {
                'success': True,
                'data_summary': {
                    'numeric_columns': n_numeric,
                    'categorical_columns': n_categorical,
                    'total_columns': len(df.columns),
                    'total_rows': len(df)
                },
                'purpose': purpose,
                'recommendations': recommendations,
                'best_choice': recommendations[0] if recommendations else None
            }

        return {
            'success': False,
            'error': 'Could not determine suitable chart type',
            'recommendations': []
        }

    @tool("export_report")
    def export_report(self, report_content: str, export_format: str = "json",
                      filename: Optional[str] = None) -> Dict[str, Any]:
        """Export report in various formats"""
        import base64
        from io import BytesIO, StringIO
        import json

        filename = filename or f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        try:
            if export_format == 'json':
                # Store as JSON
                export_data = {
                    'report_title': 'Analysis Report',
                    'generated_at': datetime.now().isoformat(),
                    'content': report_content
                }
                json_str = json.dumps(export_data, indent=2)
                file_content = base64.b64encode(json_str.encode()).decode()

                return {
                    'success': True,
                    'format': 'json',
                    'file_name': f"{filename}.json",
                    'file_content_base64': file_content,
                    'size_bytes': len(json_str)
                }

            elif export_format == 'csv':
                # Try to parse as table and export as CSV
                try:
                    df = pd.read_json(StringIO(report_content))
                    csv_buffer = StringIO()
                    df.to_csv(csv_buffer, index=False)
                    csv_content = base64.b64encode(csv_buffer.getvalue().encode()).decode()

                    return {
                        'success': True,
                        'format': 'csv',
                        'file_name': f"{filename}.csv",
                        'file_content_base64': csv_content,
                        'rows': len(df)
                    }
                except:
                    return {
                        'error': 'Content cannot be converted to CSV',
                        'success': False
                    }

            elif export_format == 'pdf':
                # For PDF, return note that we need a PDF library
                return {
                    'success': True,
                    'format': 'pdf',
                    'message': 'PDF export requires additional library. Content can be converted using markdown-to-pdf tools.',
                    'content_preview': report_content[:500]
                }

            else:
                return {
                    'error': f'Unsupported export format: {export_format}',
                    'success': False
                }

        except Exception as e:
            return {
                'error': f'Export failed: {str(e)}',
                'success': False
            }

    def _generate_executive_summary(
        self,
        sections: List[Dict]
    ) -> str:
        """Generate executive summary from sections"""
        summary_parts = []

        for section in sections:
            content = section.get('content', '')
            if isinstance(content, dict):
                # Extract key metrics
                key_values = [
                    f"{k}: {v}" for k, v in list(content.items())[:3]
                ]
                if key_values:
                    summary_parts.append(", ".join(key_values))
            elif isinstance(content, list):
                # Extract key points
                summary_parts.extend(content[:2])

        if summary_parts:
            return " ".join(summary_parts[:100]) + "..."

        return "Report contains detailed analysis sections."

    async def think(self, query: str, **kwargs) -> Any:
        """Determine what report to generate"""
        pass

    async def act(self, action: Any) -> str:
        """Generate the report"""
        pass

    async def generate_report(
        self,
        title: str,
        analysis_results: Dict[str, Any],
        format: str = "markdown"
    ) -> Dict[str, Any]:
        """
        Generate a complete report from analysis results

        Args:
            title: Report title
            analysis_results: Results from analysis
            format: Output format

        Returns:
            Generated report
        """
        # Create report sections
        sections = [
            {
                'title': 'Executive Summary',
                'content': analysis_results.get('summary', 'No summary available')
            },
            {
                'title': 'Key Findings',
                'content': analysis_results.get('key_findings', [])
            },
            {
                'title': 'Detailed Analysis',
                'content': analysis_results.get('detailed_analysis', {})
            },
            {
                'title': 'Recommendations',
                'content': analysis_results.get('recommendations', [])
            }
        ]

        # Generate the report
        if format == 'markdown':
            return await self.call_tool(
                'create_markdown_report',
                report_title=title,
                sections=sections
            )

        return {
            'error': f'Unsupported format: {format}',
            'result': None
        }
