# Intelligent Data Analyst Agent System - 项目文档

## 项目概述

这是一个基于 LangChain 框架的 **AI Agent 智能体系统**，专注于数据分析任务。该系统展示了 AI Agent 开发、任务编排（Chain）、工具调用（Tool Calling）等核心能力。

## 核心技术亮点

### 1. Agent 智能体架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户查询                              │
└───────────────────┬─────────────────────────────────────┘
                    │
          ┌────────▼─────────┐
          │  Supervisor Agent│  ← 任务规划与编排
          │  (任务拆解器)     │
          └────────┬─────────┘
                   │
        ┌──────────┼──────────┐
        │          │          │
   ┌────▼────┐ ┌──▼───┐ ┌─────▼────┐
   │ 数据分析师 │ │ 代码执行│ │ 报告生成  │
   │ Agent   │ │ Agent │ │ Agent    │
   └─────────┘ └───────┘ └──────────┘
```

### 2. 任务编排（Chain）

- **动态任务规划**：Supervisor Agent 将复杂查询自动拆解为多个子任务
- **依赖管理**：支持任务间的依赖关系，实现有序执行
- **并行处理**：无依赖关系的任务可并行执行，提高效率
- **容错机制**：包含重试、超时控制、错误恢复

### 3. 工具调用（Tool Calling）

系统实现了丰富的工具集：

| 工具名称 | 功能 | 用途 |
|---------|------|------|
| `query_database` | SQL 查询 | 执行数据检索 |
| `analyze_trends` | 趋势分析 | 识别数据趋势 |
| `get_statistics` | 统计摘要 | 获取数据特征 |
| `detect_patterns` | 模式检测 | 发现异常和关联 |
| `execute_code` | 代码执行 | 安全运行 Python 代码 |
| `generate_visualization` | 图表生成 | 创建可视化 |
| `create_markdown_report` | 报告生成 | 结构化输出 |

### 4. 安全沙箱

- **代码执行隔离**：AI 生成的代码在受限环境中运行
- **资源限制**：CPU 时间、内存使用限制
- **安全验证**：阻止危险操作（eval, exec, 文件访问等）

## 项目结构

```
D:\Project\14k\data-analyst-agent/
├── core/                          # 核心模块
│   ├── agent.py                  # BaseAgent 基类
│   ├── task_graph.py             # 任务编排引擎
│   ├── supervisor.py             # Supervisor Agent
│   └── memory.py                 # 向量记忆系统
├── agents/                        # Agent 实现
│   ├── data_analyst.py           # 数据分析 Agent
│   ├── code_executor.py          # 代码执行 Agent
│   └── report_generator.py        # 报告生成 Agent
├── config/
│   └── settings.py               # 配置管理
├── data_generators/
│   └── sales_data_generator.py   # 数据生成器
├── demo/
│   └── run_analysis.py           # 演示脚本
├── examples/
│   ├── basic_analysis.py         # 基础示例
│   └── advanced_analysis.py      # 高级示例
├── tests/
│   ├── test_agents.py            # Agent 测试
│   ├── test_tools.py             # 工具测试
│   └── test_integration.py       # 集成测试
├── data/
│   ├── init.py                   # 数据库初始化
│   └── sample_data.db            # 示例数据库
├── app.py                        # 主应用入口
├── requirements.txt              # 依赖列表
└── README.md                     # 项目文档
```

## 使用方法

### 环境配置

1. 激活虚拟环境：
```bash
cd D:\Project\14k\14k
Scripts\activate  # Windows
source bin/activate  # Linux/Mac
```

2. 设置 OpenAI API Key:
```bash
set OPENAI_API_KEY=your_api_key_here
```

3. 初始化数据库：
```bash
cd D:\Project\14k\data-analyst-agent
python data/init.py --overwrite
```

### 运行方式

#### 1. 演示模式
```bash
python demo/run_analysis.py
```

#### 2. 交互模式
```bash
python demo/run_analysis.py --interactive
```

#### 3. 运行特定查询
```bash
python demo/run_analysis.py --query "分析最近 30 天的销售趋势"
```

#### 4. 运行示例脚本
```bash
# 基础示例
python examples/basic_analysis.py

# 高级分析
python examples/advanced_analysis.py
```

#### 5. 程序化使用
```python
import asyncio
from app import DataAnalystSystem

async def main():
    system = DataAnalystSystem()
    result = await system.process_query("分析华东地区销售趋势")
    print(result['final_response'])

asyncio.run(main())
```

## 面试要点

### 1. Agent 设计模式

- **BaseAgent 抽象类**：定义了 Agent 的通用接口（think/act）
- **多 Agent 协作**：不同 Agent 负责不同职责，分工明确
- **Supervisor 模式**：一个主控制器协调多个 Worker Agent

### 2. 任务编排技术

- **TaskGraph 数据结构**：有向无环图（DAG）
- **依赖解析**：确保任务按正确顺序执行
- **并行执行**：使用 asyncio 实现并发处理

### 3. 工具调用机制

- **动态工具注册**：Agent 可在运行时注册/注销工具
- **工具描述**：LLM 可根据工具描述选择合适的工具
- **结果传递**：工具结果自动传递给下一步处理

### 4. 工程化实践

- **沙箱安全**：代码执行隔离与限制
- **错误处理**：重试机制、超时控制
- **配置管理**：集中化配置管理
- **测试覆盖**：单元测试和集成测试

## 数据库说明

示例电商销售数据库包含以下表：

- `customers` - 客户信息（5000 条）
- `products` - 商品目录（200 个）
- `sales_orders` - 销售订单（50000 条）
- `daily_metrics` - 每日指标（365 天）

数据特点：
- 包含季节性波动
- 地区销售差异
- 客户细分（VIP、普通、潜在、流失）
- 产品类别分布

## 技术栈

| 类别 | 技术 |
|------|------|
| 核心框架 | LangChain |
| LLM | OpenAI GPT |
| 数据库 | SQLite |
| 数据分析 | Pandas, NumPy |
| 可视化 | Matplotlib, Plotly |
| 向量存储 | ChromaDB |
| 测试 | pytest |

## 总结

这个项目全面展示了：
1. ✅ **Agent 开发**：从抽象基类到具体实现
2. ✅ **任务编排**：复杂查询自动拆解与执行
3. ✅ **工具调用**：丰富的工具集与动态调用
4. ✅ **工程化**：安全沙箱、错误处理、测试

适合用于展示 AI Agent 开发能力！
