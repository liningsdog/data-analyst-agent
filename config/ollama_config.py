"""
Ollama 本地模型配置

用于连接到 Linux 服务器上的 Ollama 服务
"""

from dataclasses import dataclass
import os


@dataclass
class OllamaConfig:
    """
    Ollama 配置参数

    Attributes:
        enabled: 是否启用 Ollama 模式
        base_url: Ollama 服务地址
        model: 使用的模型名称
        temperature: 生成温度
    """
    enabled: bool = False
    base_url: str = "http://localhost:11434"
    model: str = "qwen2.5:32b"
    temperature: float = 0.7


# 默认配置 - 已根据您的服务器设置
DEFAULT_CONFIG = OllamaConfig(
    enabled=True,
    base_url="http://192.168.1.253:11434",  # 您的 Linux 服务器 IP
    model="qwen3.5:35b",  # 您使用的模型名称
    temperature=0.7
)
