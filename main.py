"""
FastAPI Web Application for Data Analyst Agent System
Provides a REST API and serves a modern web interface
"""

import os
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config.settings import config
from app import DataAnalystSystem

# 系统状态
system_instance = None
current_model = {"provider": "ollama", "name": ""}  # 当前模型信息


def get_model_type() -> tuple:
    """Determine which model to use based on environment or settings"""
    # Check environment variable first
    model_type = os.getenv("LLM_PROVIDER", "").lower()

    if model_type == "ollama":
        return True, False
    elif model_type == "deepseek":
        return False, True
    elif model_type == "openai":
        return False, False
    else:
        # Default to Ollama if available, otherwise OpenAI
        use_ollama = os.getenv("USE_OLLAMA", "true").lower() == "true"
        use_deepseek = os.getenv("USE_DEEPSEEK", "false").lower() == "true"
        return use_ollama, use_deepseek


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    global system_instance
    print("\n" + "=" * 60)
    print("Starting Data Analyst Agent System API")
    print("=" * 60)

    use_ollama, use_deepseek = get_model_type()
    system_instance = DataAnalystSystem(use_ollama=use_ollama, use_deepseek=use_deepseek)

    if use_ollama:
        current_model["provider"] = "ollama"
        current_model["name"] = config.llm.ollama_model
        print(f"System initialized. Model: {config.llm.ollama_model} (Ollama)")
    elif use_deepseek:
        current_model["provider"] = "deepseek"
        current_model["name"] = config.llm.deepseek_model
        print(f"System initialized. Model: {config.llm.deepseek_model} (DeepSeek)")
    else:
        current_model["provider"] = "openai"
        current_model["name"] = config.llm.model_name
        print(f"System initialized. Model: {config.llm.model_name} (OpenAI)")

    print("=" * 60 + "\n")
    yield
    print("Shutting down API server...")


app = FastAPI(
    title="Data Analyst Agent API",
    description="Multi-Agent AI System for Automated Data Analysis",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求/响应模型
class QueryRequest(BaseModel):
    query: str
    model: Optional[str] = None  # 可选：指定模型 (ollama/deepseek/openai)

class QueryResponse(BaseModel):
    status: str
    query: str
    response: str
    time_taken: float
    tasks_planned: int
    tasks_completed: int
    tasks_failed: int
    timestamp: str

class SystemStatus(BaseModel):
    version: str
    model: str
    model_provider: str
    database: str
    agents: dict
    timestamp: str

class ModelSwitchRequest(BaseModel):
    provider: str = Field(..., description="模型提供商: ollama, deepseek, openai")

class ModelSwitchResponse(BaseModel):
    success: bool
    message: str
    model: str
    provider: str

# 示例查询
EXAMPLE_QUERIES = [
    "显示最近 30 天的销售总额及每日明细",
    "按区域分析销售趋势，哪个区域表现最好",
    "对比不同产品类别的销售表现",
    "找出消费最高的 10 大客户及其平均订单价值",
    "分析订单模式，识别下单高峰期",
    "查看客户总数和产品销售概况",
]

# API 路由
@app.get("/", response_class=HTMLResponse)
async def root():
    """服务主页"""
    return get_html_page()

@app.get("/api/health", response_class=JSONResponse)
async def health_check():
    """健康检查"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/status", response_class=JSONResponse)
async def get_status():
    """获取系统状态"""
    if not system_instance:
        raise HTTPException(status_code=503, detail="System not initialized")

    status = system_instance.get_system_status()
    return SystemStatus(
        version=status['version'],
        model=status['config']['llm_model'],
        model_provider=current_model.get("provider", "unknown"),
        database=status['database_path'],
        agents=status['agents'],
        timestamp=status['timestamp']
    )

@app.post("/api/query")
async def analyze_query(request: QueryRequest):
    """执行分析查询"""
    if not system_instance:
        raise HTTPException(status_code=503, detail="System not initialized")

    try:
        result = await system_instance.process_query(request.query)
        return {
            "status": result.get('status', 'complete'),
            "query": request.query,
            "response": result.get('final_response', 'No response'),
            "time_taken": result.get('time_taken', 0),
            "tasks_planned": result.get('tasks_planned', 0),
            "tasks_completed": len(result.get('tasks_completed', [])),
            "tasks_failed": len(result.get('tasks_failed', [])),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"detail": str(e)}, 500

@app.get("/api/examples", response_class=JSONResponse)
async def get_examples():
    """获取示例查询"""
    return {"examples": EXAMPLE_QUERIES}

@app.get("/api/database/tables", response_class=JSONResponse)
async def list_tables():
    """获取数据库表列表"""
    if not system_instance:
        raise HTTPException(status_code=503, detail="System not initialized")

    try:
        result = await system_instance.data_analyst.call_tool('list_tables')
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/models", response_class=JSONResponse)
async def get_available_models():
    """获取可用的模型列表"""
    return {
        "models": [
            {
                "id": "ollama",
                "name": "Ollama (本地模型)",
                "default_model": config.llm.ollama_model,
                "description": "本地部署的开源模型，如 Qwen、Llama 等"
            },
            {
                "id": "deepseek",
                "name": "DeepSeek",
                "default_model": config.llm.deepseek_model,
                "description": "深度求索大模型 API"
            },
            {
                "id": "openai",
                "name": "OpenAI (GPT)",
                "default_model": config.llm.model_name,
                "description": "OpenAI GPT 系列模型"
            }
        ],
        "current": current_model
    }

@app.post("/api/model/switch", response_class=JSONResponse)
async def switch_model(request: ModelSwitchRequest):
    """切换 LLM 模型提供商"""
    global system_instance, current_model

    provider = request.provider.lower()
    print(f"\n{'='*60}")
    print(f"切换模型提供商: {provider}")
    print(f"{'='*60}")

    try:
        if provider == "ollama":
            use_ollama, use_deepseek = True, False
            model_name = config.llm.ollama_model
        elif provider == "deepseek":
            use_ollama, use_deepseek = False, True
            model_name = config.llm.deepseek_model
        elif provider == "openai":
            use_ollama, use_deepseek = False, False
            model_name = config.llm.model_name
        else:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "message": f"不支持的模型提供商: {provider}",
                    "model": "",
                    "provider": provider
                }
            )

        # 重建 Agent 系统
        system_instance = DataAnalystSystem(use_ollama=use_ollama, use_deepseek=use_deepseek)
        current_model = {"provider": provider, "name": model_name}

        print(f"模型切换成功: {model_name} ({provider})")
        print(f"{'='*60}\n")

        return ModelSwitchResponse(
            success=True,
            message=f"模型切换成功",
            model=model_name,
            provider=provider
        )

    except Exception as e:
        print(f"模型切换失败: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": f"模型切换失败: {str(e)}",
                "model": current_model.get("name", ""),
                "provider": current_model.get("provider", "")
            }
        )

# HTML 前端页面
def get_html_page():
    """返回现代 Web 界面"""
    return HTMLResponse(content="""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>智能数据分析师 - 多智能体 AI 系统</title>
    <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {
            --primary: #4f46e5;
            --primary-hover: #4338ca;
            --bg-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        * { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: var(--bg-gradient); min-height: 100vh; }
        .card {
            background: rgba(255,255,255,0.95);
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            transition: transform 0.3s ease;
        }
        .card:hover { transform: translateY(-5px); }
        .btn {
            background: var(--primary);
            color: white;
            padding: 12px 24px;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s ease;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        .btn:hover { background: var(--primary-hover); transform: scale(1.05); }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .query-box {
            border: 2px solid #e5e7eb;
            border-radius: 12px;
            padding: 16px;
            font-size: 16px;
            width: 100%;
            box-sizing: border-box;
        }
        .query-box:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(79,70,229,0.1);
        }
        .result-box {
            background: #f9fafb;
            border-radius: 12px;
            padding: 20px;
            max-height: 500px;
            overflow-y: auto;
        }
        .result-content {
            white-space: pre-wrap;
            line-height: 1.8;
            color: #1f2937;
        }
        .status-badge {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }
        .status-success { background: #d1fae5; color: #065f46; }
        .status-loading { background: #fef3c7; color: #92400e; }
        .status-error { background: #fee2e2; color: #991b1b; }
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 12px;
            text-align: center;
        }
        .stat-number { font-size: 36px; font-weight: 700; }
        .stat-label { font-size: 14px; opacity: 0.9; }
        .example-btn {
            background: #f3f4f6;
            padding: 10px 16px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 14px;
            border: 1px solid transparent;
        }
        .example-btn:hover {
            background: var(--primary);
            color: white;
            transform: translateX(5px);
        }
        .loader {
            border: 3px solid #f3f3f3;
            border-top: 3px solid var(--primary);
            border-radius: 50%;
            width: 24px;
            height: 24px;
            animation: spin 1s linear infinite;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .query-tag {
            display: inline-block;
            background: #e0e7ff;
            color: #4338ca;
            padding: 4px 12px;
            border-radius: 16px;
            font-size: 12px;
            margin-right: 8px;
            margin-bottom: 8px;
        }
        .table-container { overflow-x: auto; }
        .data-table { width: 100%; border-collapse: collapse; }
        .data-table th { background: #f9fafb; padding: 12px; text-align: left; font-weight: 600; }
        .data-table td { padding: 10px 12px; border-bottom: 1px solid #e5e7eb; }
        .data-table tr:hover { background: #f9fafb; }
        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: #f1f1f1; border-radius: 4px; }
        ::-webkit-scrollbar-thumb { background: #c7c7c7; border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #a8a8a8; }
        .model-select {
            padding: 8px 16px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            font-size: 14px;
            background: white;
            cursor: pointer;
            min-width: 200px;
        }
        .model-select:focus {
            outline: none;
            border-color: var(--primary);
        }
        .switching-overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.5);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 1000;
        }
        .switching-card {
            background: white;
            padding: 40px;
            border-radius: 16px;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
    </style>
</head>
<body>
    <div class="container mx-auto px-4 py-8 max-w-7xl">
        <!-- Header -->
        <header class="text-center mb-12">
            <div class="inline-flex items-center justify-center w-20 h-20 bg-white rounded-2xl mb-6 shadow-lg">
                <i class="fas fa-brain text-4xl text-indigo-600"></i>
            </div>
            <h1 class="text-4xl font-bold text-white mb-3">智能数据分析师</h1>
            <p class="text-xl text-white/90">多智能体 AI 系统 - 自动化数据分析平台</p>
        </header>

        <!-- Status Bar -->
        <div class="card p-6 mb-8">
            <div class="flex flex-wrap items-center justify-between gap-4">
                <div class="flex items-center gap-4">
                    <span class="status-badge status-success">
                        <i class="fas fa-check-circle mr-2"></i>系统运行中
                    </span>
                    <span id="model-info" class="text-gray-600 font-medium">
                        <i class="fas fa-microchip mr-2"></i>加载模型中...
                    </span>
                </div>
                <div class="flex items-center gap-4">
                    <select id="modelSelector" class="model-select" onchange="switchModel()">
                        <option value="">加载中...</option>
                    </select>
                    <button onclick="checkStatus()" class="btn bg-gray-100 text-gray-700 hover:bg-gray-200">
                        <i class="fas fa-sync-alt mr-2"></i>刷新状态
                    </button>
                </div>
            </div>
        </div>

        <div class="grid md:grid-cols-3 gap-6 mb-8">
            <!-- Example Queries -->
            <div class="card p-6">
                <h3 class="font-semibold text-lg mb-4 flex items-center">
                    <i class="fas fa-lightbulb text-yellow-500 mr-2"></i>示例查询
                </h3>
                <div id="examples" class="flex flex-wrap"></div>
            </div>

            <!-- Database Tables -->
            <div class="card p-6">
                <h3 class="font-semibold text-lg mb-4 flex items-center">
                    <i class="fas fa-table text-green-500 mr-2"></i>数据库表
                </h3>
                <div id="tables" class="flex flex-wrap"></div>
            </div>

            <!-- System Stats -->
            <div class="stat-card">
                <div class="stat-number" id="system-uptime">--</div>
                <div class="stat-label">系统运行时间</div>
                <div class="mt-4 flex gap-2">
                    <button onclick="testAllExamples()" class="btn text-sm py-2 px-4" style="background: rgba(255,255,255,0.2);">
                        <i class="fas fa-play mr-1"></i>运行所有测试
                    </button>
                </div>
            </div>
        </div>

        <!-- Main Query Section -->
        <div class="grid md:grid-cols-2 gap-6">
            <!-- Query Input -->
            <div class="card p-6">
                <h3 class="font-semibold text-lg mb-4 flex items-center">
                    <i class="fas fa-search text-indigo-500 mr-2"></i>输入查询
                </h3>
                <textarea id="queryInput" class="query-box mb-4" rows="4"
                    placeholder="请输入分析查询，例如：显示最近 30 天的销售总额..."></textarea>
                <button onclick="executeQuery()" id="executeBtn" class="btn w-full">
                    <i class="fas fa-rocket mr-2"></i>执行查询
                </button>
            </div>

            <!-- Result Display -->
            <div class="card p-6">
                <h3 class="font-semibold text-lg mb-4 flex items-center">
                    <i class="fas fa-chart-line text-green-500 mr-2"></i>分析结果
                </h3>
                <div class="result-box">
                    <div id="resultContent" class="result-content text-gray-500">
                        查询结果将显示在这里...
                    </div>
                </div>
            </div>
        </div>

        <!-- Execution Details -->
        <div class="card p-6 mt-6" style="display: none;" id="detailsCard">
            <h3 class="font-semibold text-lg mb-4 flex items-center">
                <i class="fas fa-list-ol text-purple-500 mr-2"></i>执行详情
            </h3>
            <div class="grid md:grid-cols-4 gap-4">
                <div class="stat-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                    <div class="stat-number" id="tasksPlanned">--</div>
                    <div class="stat-label">计划任务</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                    <div class="stat-number" id="tasksCompleted">--</div>
                    <div class="stat-label">完成任务</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
                    <div class="stat-number" id="timeTaken">--</div>
                    <div class="stat-label">执行时间 (秒)</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);">
                    <div class="stat-number" id="tasksFailed">--</div>
                    <div class="stat-label">失败任务</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const API_BASE = '/api';

        async function checkStatus() {
            try {
                const res = await fetch(API_BASE + '/status');
                const data = await res.json();
                document.getElementById('model-info').innerHTML =
                    '<i class="fas fa-microchip mr-2"></i>' + data.model +
                    ' ( <span style="color:#6366f1;font-weight:600">' + data.model_provider.toUpperCase() + '</span> )' +
                    ' | DB: ' + data.database.split('/').pop();

                // Update selector if not loaded yet
                const selector = document.getElementById('modelSelector');
                if (selector.options.length <= 1) {
                    await loadModelOptions();
                }
                // Set current model as selected
                for (let i = 0; i < selector.options.length; i++) {
                    if (selector.options[i].value === data.model_provider) {
                        selector.selectedIndex = i;
                        break;
                    }
                }
            } catch (e) {
                console.error('Status check failed:', e);
            }
        }

        async function loadModelOptions() {
            try {
                const res = await fetch(API_BASE + '/models');
                const data = await res.json();
                const selector = document.getElementById('modelSelector');
                selector.innerHTML = '';

                data.models.forEach(model => {
                    const option = document.createElement('option');
                    option.value = model.id;
                    option.textContent = model.name + ' - ' + model.default_model;
                    option.title = model.description;
                    selector.appendChild(option);
                });

                // Set current model as selected
                for (let i = 0; i < selector.options.length; i++) {
                    if (selector.options[i].value === data.current.provider) {
                        selector.selectedIndex = i;
                        break;
                    }
                }
            } catch (e) {
                console.error('Failed to load models:', e);
            }
        }

        async function switchModel() {
            const selector = document.getElementById('modelSelector');
            const newProvider = selector.value;

            if (!newProvider) return;

            // Show switching overlay
            const overlay = document.createElement('div');
            overlay.className = 'switching-overlay';
            overlay.id = 'switchingOverlay';
            overlay.innerHTML = `
                <div class="switching-card">
                    <div class="loader" style="margin:0 auto 20px;"></div>
                    <h3 style="margin:0 0 10px;">正在切换模型...</h3>
                    <p style="color:#666;margin:0;">请稍候，系统正在重新初始化</p>
                </div>
            `;
            document.body.appendChild(overlay);

            try {
                const res = await fetch(API_BASE + '/model/switch', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ provider: newProvider })
                });

                const data = await res.json();

                if (data.success) {
                    // Update model info
                    document.getElementById('model-info').innerHTML =
                        '<i class="fas fa-microchip mr-2"></i>' + data.model +
                        ' ( <span style="color:#6366f1;font-weight:600">' + data.provider.toUpperCase() + '</span> )' +
                        ' | DB: --';
                    showToast('模型切换成功: ' + data.model, 'success');
                } else {
                    showToast('模型切换失败: ' + data.message, 'error');
                }
            } catch (e) {
                showToast('模型切换失败: ' + e.message, 'error');
            } finally {
                // Remove overlay
                const overlay = document.getElementById('switchingOverlay');
                if (overlay) overlay.remove();
            }
        }

        function showToast(message, type) {
            const toast = document.createElement('div');
            toast.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 16px 24px;
                border-radius: 8px;
                color: white;
                font-weight: 500;
                z-index: 1001;
                animation: slideIn 0.3s ease;
                background: ${type === 'success' ? '#10b981' : '#ef4444'};
            `;
            toast.textContent = message;
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 3000);
        }

        async function loadExamples() {
            const res = await fetch(API_BASE + '/examples');
            const data = await res.json();
            const container = document.getElementById('examples');
            data.examples.forEach(query => {
                const btn = document.createElement('div');
                btn.className = 'example-btn';
                btn.innerHTML = '<i class="fas fa-quote-right mr-1"></i>' + query;
                btn.onclick = () => {
                    document.getElementById('queryInput').value = query;
                };
                container.appendChild(btn);
            });
        }

        async function loadTables() {
            try {
                const res = await fetch(API_BASE + '/database/tables');
                const data = await res.json();
                const container = document.getElementById('tables');
                data.tables.forEach(table => {
                    const tag = document.createElement('span');
                    tag.className = 'query-tag';
                    tag.innerHTML = '<i class="fas fa-table mr-1"></i>' + table;
                    container.appendChild(tag);
                });
            } catch (e) {
                console.error('Tables load failed:', e);
            }
        }

        async function executeQuery() {
            const query = document.getElementById('queryInput').value.trim();
            if (!query) {
                alert('请输入查询内容！');
                return;
            }

            const btn = document.getElementById('executeBtn');
            const resultContent = document.getElementById('resultContent');
            const detailsCard = document.getElementById('detailsCard');

            btn.disabled = true;
            btn.innerHTML = '<div class="loader" style="width:20px;height:20px;"></div> 执行中...';
            resultContent.innerHTML = '<div class="text-gray-400"><i class="fas fa-spinner fa-spin mr-2"></i>正在分析，请稍候...</div>';
            detailsCard.style.display = 'none';

            try {
                const startTime = Date.now();
                const res = await fetch(API_BASE + '/query', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query, use_ollama: true })
                });

                const data = await res.json();
                const timeTaken = ((Date.now() - startTime) / 1000).toFixed(2);

                resultContent.innerHTML = '<div style="color: #059669;"><i class="fas fa-check-circle mr-2"></i>分析完成!</div><br>' + data.response;

                document.getElementById('tasksPlanned').textContent = data.tasks_planned;
                document.getElementById('tasksCompleted').textContent = data.tasks_completed;
                document.getElementById('tasksFailed').textContent = data.tasks_failed;
                document.getElementById('timeTaken').textContent = timeTaken;

                detailsCard.style.display = 'block';
            } catch (error) {
                resultContent.innerHTML = '<div class="text-red-500"><i class="fas fa-exclamation-circle mr-2"></i>错误：' + error.message + '</div>';
            } finally {
                btn.disabled = false;
                btn.innerHTML = '<i class="fas fa-rocket mr-2"></i>执行查询';
            }
        }

        async function testAllExamples() {
            const res = await fetch(API_BASE + '/examples');
            const data = await res.json();

            for (const query of data.examples) {
                const resultBox = document.querySelector('.result-content');
                const detailsCard = document.getElementById('detailsCard');

                resultBox.innerHTML = '<div class="text-gray-500">━━━━━━━━━━━━━━━━━━━━━━━━━━</div>' +
                    '<div class="text-indigo-600 font-semibold mt-2 mb-2">' + query + '</div>' +
                    '<div class="text-gray-500">━━━━━━━━━━━━━━━━━━━━━━━━━━</div><br>';
                detailsCard.style.display = 'block';

                try {
                    const startTime = Date.now();
                    const fetchRes = await fetch(API_BASE + '/query', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ query, use_ollama: true })
                    });
                    const fetchData = await fetchRes.json();
                    const timeTaken = ((Date.now() - startTime) / 1000).toFixed(2);

                    resultBox.innerHTML += fetchData.response + '<br><br>';
                    document.getElementById('tasksPlanned').textContent = fetchData.tasks_planned;
                    document.getElementById('tasksCompleted').textContent = fetchData.tasks_completed;
                    document.getElementById('tasksFailed').textContent = fetchData.tasks_failed;
                    document.getElementById('timeTaken').textContent = timeTaken;

                    await new Promise(r => setTimeout(r, 1000));
                } catch (e) {
                    resultBox.innerHTML += '<div class="text-red-500">执行失败：' + e.message + '</div><br><br>';
                }
            }
        }

        document.getElementById('queryInput').addEventListener('keydown', function(e) {
            if (e.ctrlKey && e.key === 'Enter') {
                executeQuery();
            }
        });

        checkStatus();
        loadExamples();
        loadTables();
    </script>
</body>
</html>
""")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
