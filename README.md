
# data-analyst-agent
AI智能数据分析系统

# Intelligent Data Analyst Agent System

A multi-agent AI system for automated data analysis using LangChain framework.

## 🌟 Features

### Core Capabilities

- **Multi-Agent Architecture**: Supervisor + Worker pattern for complex task orchestration
- **Task Planning & Decomposition**: Automatic breakdown of complex queries into executable subtasks
- **Tool Calling**: Dynamic tool invocation for database queries, code execution, and data manipulation
- **Secure Code Execution**: Sandboxed Python code execution with resource limits
- **Visualization & Reporting**: Automatic chart generation and report formatting
- **Memory & Context**: Vector-based memory for persistent context management
- **Reflexion Mechanism**: Self-correction on task failures with automatic replanning
- **LangSmith Observability**: Full tracing and monitoring of agent execution
- **Structured Output**: Pydantic-based LLM response validation

### Agent Roles

| Agent | Role | Capabilities |
|-------|------|-------------|
| **Supervisor** | Coordinator | Task planning, orchestration, result aggregation, reflexion |
| **Data Analyst** | Analyst | SQL queries, statistical analysis, trend detection |
| **Code Executor** | Executor | Secure Python code execution, data manipulation |
| **Report Generator** | Reporter | Visualization, markdown reports, summaries |

### Advanced Features

#### Reflexion (Self-Correction)
When a task fails, the system automatically analyzes the failure and generates a corrected plan:

```python
result = await system.supervisor.execute_query(
    "Analyze complex query",
    max_reflections=2  # Up to 2 automatic retry attempts
)
print(f"Reflection attempts: {result['reflection_attempts']}")
```

#### LangSmith Tracing
Enable full observability by setting environment variables:

```bash
export LANGSMITH_API_KEY="your-api-key"
export LANGSMITH_TRACING_PROJECT="data-analyst-agent"
python app.py
```

## 📦 Project Structure

```
data-analyst-agent/
├── core/
│   ├── __init__.py
│   ├── agent.py              # Base agent implementation
│   ├── task_graph.py         # Task orchestration engine
│   ├── supervisor.py         # Supervisor agent & coordination
│   ├── memory.py             # Vector-based memory store
│   ├── schemas.py            # Pydantic schemas for structured output
│   └── tracing.py            # LangSmith tracing integration
├── agents/
│   ├── __init__.py
│   ├── data_analyst.py       # Data analysis agent
│   ├── code_executor.py      # Code execution agent
│   └── report_generator.py  # Report generation agent
├── config/
│   ├── __init__.py
│   └── settings.py           # Configuration management
├── data_generators/
│   ├── __init__.py
│   └── sales_data_generator.py  # Synthetic data generation
├── data/
│   └── init.py               # Database initialization script
├── demo/
│   ├── __init__.py
│   └── run_analysis.py       # Demo and interactive mode
├── tests/
│   ├── test_agents.py
│   ├── test_tools.py
│   └── test_integration.py
├── app.py                    # Main application entry point
├── main.py                   # CLI interface
├── requirements.txt          # Python dependencies
├── LICENSE                   # MIT License
└── README.md                 # This file
```

## 🚀 Installation

### Prerequisites

- Python 3.9+
- OpenAI API key (for LLM integration) or Ollama for local models

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/data-analyst-agent.git
cd data-analyst-agent

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize sample data database
python data/init.py

# Run the demo
python demo/run_analysis.py
```

## 💻 Usage

### Quick Start

```python
import asyncio
from app import DataAnalystSystem

async def main():
    # Initialize system
    system = DataAnalystSystem()

    # Process a query
    result = await system.process_query(
        "Analyze sales trends by region"
    )

    print(result['final_response'])

asyncio.run(main())
```

### Using Ollama (Local Model)

```python
system = DataAnalystSystem(use_ollama=True)
result = await system.process_query("Analyze sales")
```

### Using DeepSeek

```bash
python app.py --use-deepseek
```

### Interactive Mode

```bash
python demo/run_analysis.py --interactive
```

### Run Specific Query

```bash
python demo/run_analysis.py --query "Show top 10 customers by spending"
```

### Demo Mode

```bash
python demo/run_analysis.py
```

## 📊 Example Queries

| Query | Description |
|-------|-------------|
| "Show total sales for last 30 days" | Get sales metrics with daily breakdown |
| "Analyze sales trends by region" | Compare performance across regions |
| "Compare product category performance" | Analyze which categories sell best |
| "Find top 10 customers by spending" | Identify top customers |
| "Analyze order patterns" | Identify peak ordering times |

## 🔧 Configuration

Configuration is managed through `config/settings.py`:

```python
from config.settings import config

# LLM Configuration
config.llm.model_name = "gpt-3.5-turbo"
config.llm.temperature = 0.7

# Database Configuration
config.database.db_path = "data/sample_data.db"

# Agent Configuration
config.agent.max_iterations = 10
config.agent.timeout_seconds = 300

# Execution Limits
config.max_execution_time = 30
config.max_memory_mb = 500
```

Environment variables are also supported:

```bash
export OPENAI_API_KEY="your-api-key"
export LLM_MODEL="gpt-3.5-turbo"
export DATABASE_PATH="data/sample_data.db"

# LangSmith Tracing (optional)
export LANGSMITH_API_KEY="your-langsmith-key"
export LANGSMITH_TRACING_PROJECT="data-analyst-agent"
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_agents.py -v
```

## 📈 Data Model

### Database Schema

```sql
-- Customers
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT,
    email TEXT UNIQUE,
    phone TEXT,
    region TEXT,
    segment TEXT,
    registration_date TEXT,
    total_orders INTEGER,
    total_spent REAL
);

-- Products
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT,
    category TEXT,
    cost_price REAL,
    suggested_price REAL
);

-- Orders
CREATE TABLE sales_orders (
    order_id INTEGER PRIMARY KEY,
    order_date TEXT,
    customer_id INTEGER,
    region TEXT,
    product_id INTEGER,
    quantity INTEGER,
    unit_price REAL,
    total_amount REAL,
    status TEXT
);

-- Daily Metrics
CREATE TABLE daily_metrics (
    date TEXT PRIMARY KEY,
    total_sales REAL,
    order_count INTEGER,
    unique_customers INTEGER,
    avg_order_value REAL
);
```

### Data Generator

Generate custom sample data:

```python
from data_generators.sales_data_generator import SalesDataGenerator

generator = SalesDataGenerator(
    num_customers=5000,
    num_products=200,
    num_orders=50000,
    date_range_days=365
)

result = generator.create_database('custom_data.db', overwrite=True)
```

## 🏗️ Architecture

### Agent Orchestration Flow

```
User Query
    ↓
Supervisor Agent (with Reflexion)
    ↓ (Plans tasks with structured output)
Task Graph
    ├─→ Data Analyst Agent → Query Database → Analysis Results
    ├─→ Code Executor Agent → Execute Python → Calculations
    └─→ Report Generator Agent → Visualizations → Reports
    ↓ (Aggregates + LangSmith Tracing)
Final Response
```

### Reflexion Flow (Self-Correction)

```
Task Fails
    ↓
SupervisorAgent.critique_and_replan()
    ↓ (Analyzes error, generates corrected plan)
New Task Graph Created
    ↓
Retry Execution
    ↓ (Up to max_reflections times)
Success or Give Up
```

### Tool System

```python
# Available tools for agents
tools = {
    'query_database': 'Execute SQL queries',
    'analyze_trends': 'Analyze trends over time',
    'get_statistics': 'Get statistical summaries',
    'detect_patterns': 'Detect anomalies and patterns',
    'list_tables': 'List database tables',
    'get_schema': 'Get table schema',
    'execute_code': 'Execute Python code',
    'generate_visualization': 'Create charts',
    'create_markdown_report': 'Generate reports',
    'generate_summary': 'Create executive summaries',
}
```

## 🛡️ Security Features

- **SQL Injection Protection**: Only SELECT queries allowed
- **Sandboxed Code Execution**: Resource-limited Python execution
- **Prohibited Functions**: Blocked eval, exec, open, etc.
- **Network Isolation**: No external network calls
- **CPU/Memory Limits**: Configurable execution limits

## 📝 License

MIT License - See LICENSE file for details

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📧 Support

For issues and questions, please open an issue on the repository.

---

**Note**: This is a demonstration project designed to showcase AI agent development capabilities for interview/portfolio purposes.
>>>>>>> 66b8809 (feat: 初始提交 - 多智能体数据分析系统)
