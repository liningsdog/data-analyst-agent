# Linux 服务器 Ollama 连接配置指南

## 您的服务器信息

- **IP 地址**: 192.168.1.253
- **模型名称**: qwen3.5:35b
- **端口**: 11434

---

## 第 1 步：在 Linux 服务器上运行 Ollama

```bash
# 1. 设置环境变量（允许远程连接）
export OLLAMA_HOST="0.0.0.0"

# 2. 启动 Ollama 服务
ollama serve
```

如果要后台运行：
```bash
nohup ollama serve > ollama.log 2>&1 &
```

## 第 2 步：在 Windows 上修改代码

### 文件位置 1: `config/settings.py`

这个文件已经包含 Ollama 支持。您不需要修改它，但需要了解它的作用：

```python
# 打开文件：config/settings.py

@dataclass
class LLMConfig:
    ollama_base_url: str = "http://localhost:11434"  # <-- 这个需要改成您的 IP
    ollama_model: str = "qwen2.5:32b"                # <-- 这个需要改成您的模型
```

**需要修改的位置**：第 25-26 行

或者，您也可以通过环境变量设置：
```bash
set OLLAMA_BASE_URL=http://192.168.1.253:11434
set OLLAMA_MODEL=qwen3.5:35b
```

### 文件位置 2: `app.py`

这个文件已经包含 Ollama 支持。打开文件：

```python
# 打开文件：app.py

def __init__(self, llm=None, use_ollama: bool = False):
    from langchain_ollama import ChatOllama

    if llm is None:
        if use_ollama:
            # 使用 Ollama 本地模型
            llm = ChatOllama(
                model=config.llm.ollama_model,           # <-- 使用 config 中的模型名
                base_url=config.llm.ollama_base_url,      # <-- 使用 config 中的 URL
                temperature=config.llm.temperature
            )
```

**需要修改的位置**：第 32-50 行

---

## 快速测试连接

运行测试脚本验证连接：

```bash
# 激活环境
conda activate 14k

# 运行测试
cd D:\Project\14k\data-analyst-agent
python test_ollama_connection.py --url http://192.168.1.253:11434 --model qwen3.5:35b
```

---

## 使用项目

### 方式 1：命令行参数（推荐）

```bash
# 使用 Ollama 模式运行演示
python demo/run_analysis.py --ollama
```

### 方式 2：Python 代码

```python
from app import DataAnalystSystem

# 使用 Ollama 连接
system = DataAnalystSystem(use_ollama=True)

# 处理查询
result = await system.process_query("分析销售趋势")
```

### 方式 3：环境变量

```bash
# 设置环境变量
set OLLAMA_BASE_URL=http://192.168.1.253:11434
set OLLAMA_MODEL=qwen3.5:35b

# 运行
python demo/run_analysis.py
```

---

## 修改代码的详细步骤

### 修改 `config/settings.py`

找到第 25-26 行：

```python
ollama_base_url: str = "http://localhost:11434"
ollama_model: str = "qwen2.5:32b"
```

修改为：

```python
ollama_base_url: str = "http://192.168.1.253:11434"
ollama_model: str = "qwen3.5:35b"
```

### 修改 `config/ollama_config.py`

找到 DEFAULT_CONFIG：

```python
DEFAULT_CONFIG = OllamaConfig(
    enabled=True,
    base_url="http://192.168.1.253:11434",
    model="qwen3.5:35b",
    temperature=0.7
)
```

---

## 连接测试流程

1. **启动 Linux 服务器 Ollama**
   ```bash
   export OLLAMA_HOST="0.0.0.0"
   ollama serve
   ```

2. **测试连接**
   ```bash
   python test_ollama_connection.py --url http://192.168.1.253:11434 --model qwen3.5:35b
   ```

3. **如果成功，运行项目**
   ```bash
   python demo/run_analysis.py --ollama
   ```

---

## 常见问题

### Q: 连接失败

```bash
# 检查 Ollama 是否运行
ollama list

# 检查端口
netstat -an | find "11434"
```

### Q: 防火墙阻止

Linux 服务器：
```bash
sudo ufw allow 11434/tcp
```

### Q: 模型未拉取

```bash
ollama pull qwen3.5:35b
```

---

## 完整工作流程

```
Windows                            Linux 服务器
------                            --------------
conda activate 14k                 export OLLAMA_HOST="0.0.0.0"
python test_ollama_connection.py   ollama serve
                                   (后台运行 nohup 也可以)
```
