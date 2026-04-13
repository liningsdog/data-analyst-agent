# Ollama 本地模型配置指南

## 快速开始

### 1. 在 Linux 服务器上安装 Ollama

```bash
# 如果还没有安装 Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 拉取 qwen2.5:32b 模型
ollama pull qwen2.5:32b
```

### 2. 配置环境变量

在 Linux 服务器上设置环境变量：

```bash
export OLLAMA_HOST="0.0.0.0"  # 允许远程访问
export OPENAI_API_BASE="http://your-server-ip:11434/v1"  # 可选

# 项目配置文件
cd D:\Project\14k\data-analyst-agent
cp .env.example .env
```

编辑 `.env` 文件：

```bash
# Ollama 配置
OLLAMA_BASE_URL=http://your-linux-server-ip:11434
OLLAMA_MODEL=qwen2.5:32b
```

### 3. 安装依赖

```bash
cd D:\Project\14k\data-analyst-agent

# 安装 Ollama 集成
pip install langchain-ollama

# 或者使用 requirements.txt
pip install -r requirements.txt
```

## 运行方式

### 方法 1: 命令行参数（推荐）

```bash
# 使用本地 Ollama 模型运行演示
python demo/run_analysis.py --ollama --model qwen2.5:32b

# 指定不同的模型
python demo/run_analysis.py --ollama --model qwen2.5:14b

# 指定自定义 URL
python demo/run_analysis.py --ollama --base-url http://192.168.1.100:11434
```

### 方法 2: 环境变量

```bash
# 设置环境变量
export OLLAMA_BASE_URL="http://your-server-ip:11434"
export OLLAMA_MODEL="qwen2.5:32b"

# 运行项目
python demo/run_analysis.py --ollama
```

### 方法 3: 交互式模式

```bash
python demo/run_analysis.py --interactive --ollama
```

## Python 代码使用

```python
import asyncio
from app import DataAnalystSystem

async def main():
    # 使用 Ollama 本地模型
    system = DataAnalystSystem(use_ollama=True)

    # 处理查询
    result = await system.process_query("分析销售趋势")
    print(result['final_response'])

asyncio.run(main())
```

## 模型推荐

| 模型 | 参数量 | 适用场景 | 内存需求 |
|------|--------|----------|----------|
| qwen2.5:32b | 32B | 复杂任务、高质量输出 | ~20GB |
| qwen2.5:14b | 14B | 中等任务 | ~10GB |
| qwen2.5:7b | 7B | 简单任务 | ~5GB |

## 常见问题

### Q: Ollama 无法连接

```bash
# 检查 Ollama 服务状态
ollama list

# 确保 Ollama 服务正在运行
ollama serve

# 检查端口
netstat -an | grep 11434
```

### Q: 跨服务器访问

```bash
# Linux 服务器上的 Ollama
export OLLAMA_HOST="0.0.0.0"
ollama serve

# 确保防火墙允许 11434 端口
sudo ufw allow 11434/tcp
```

### Q: 模型拉取失败

```bash
# 清除缓存
ollama rm qwen2.5:32b

# 重新拉取
ollama pull qwen2.5:32b
```

## 性能优化建议

1. **使用 SSD**: 大模型加载速度受磁盘 I/O 影响较大
2. **增加内存**: 32B 模型至少需要 32GB RAM + GPU VRAM
3. **量化模型**: 考虑使用 `qwen2.5:7b-q4_K_M` 等量化版本
4. **并行请求**: 多个 Agent 并行时考虑并发数

## Windows 与 Linux 服务器连接

如果你的开发环境在 Windows，但 Ollama 在 Linux 服务器：

1. **确保网络可达**: Windows 可以 `ping` Linux IP
2. **防火墙**: Linux 服务器开放 11434 端口
3. **环境变量**: 在 Windows 上设置环境变量指向 Linux IP
4. **测试连接**:
   ```bash
   curl http://your-linux-ip:11434/api/tags
   ```

---

**注意**: 本地模型响应速度会比云端 API 慢，这是正常现象。
