#!/usr/bin/env python3
"""
Ollama 连接测试脚本

这个脚本测试 Windows 机器是否能连接到 Linux 服务器的 Ollama 服务
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage


def test_ollama_connection(base_url: str, model: str):
    """
    测试 Ollama 连接

    Args:
        base_url: Ollama 服务地址
        model: 模型名称
    """
    print("=" * 60)
    print("OLLAMA 连接测试")
    print("=" * 60)
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print()

    try:
        # 创建 Ollama 客户端
        llm = ChatOllama(
            model=model,
            base_url=base_url,
            temperature=0.7
        )
        print("✓ Ollama 客户端创建成功")

        # 测试连接
        print("\n正在测试连接...")
        response = asyncio.get_event_loop().run_until_complete(
            llm.ainvoke("Hello, this is a test. Can you hear me?")
        )

        print(f"✓ 连接成功！")
        print(f"回复：{response.content}")
        print()

        return True

    except Exception as e:
        print(f"✗ 连接失败：{str(e)}")
        print()
        print("可能的原因:")
        print("  1. Ollama 服务未运行")
        print("  2. 防火墙阻止了 11434 端口")
        print("  3. Linux 服务器未设置 OLLAMA_HOST=0.0.0.0")
        print("  4. 模型名称不正确")
        print()
        return False


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="测试 Ollama 连接")
    parser.add_argument(
        "--url",
        type=str,
        default="http://localhost:11434",
        help="Ollama 服务地址"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="qwen2.5:32b",
        help="模型名称"
    )

    args = parser.parse_args()

    success = test_ollama_connection(args.url, args.model)

    if success:
        print("恭喜！连接测试通过，可以正常使用 Ollama 模型。")
    else:
        print("\n请检查:")
        print("  1. 在 Linux 服务器上运行：ollama serve")
        print("  2. 设置环境变量：export OLLAMA_HOST=0.0.0.0")
        print("  3. 确保防火墙允许 11434 端口")
        print("  4. 确认模型已拉取：ollama pull qwen2.5:32b")

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
