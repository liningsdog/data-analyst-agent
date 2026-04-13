#!/usr/bin/env python3
"""
Demo Script - Interactive Analysis

This script demonstrates how to use the Data Analyst Agent system
for various analysis tasks.
"""

import asyncio
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import config
from app import DataAnalystSystem


async def run_demo():
    """Run demonstration of the system"""

    # Initialize system
    print("\n" + "=" * 70)
    print("  INTELLIGENT DATA ANALYST AGENT SYSTEM")
    print("  Multi-Agent System for Automated Data Analysis")
    print("=" * 70)
    print()

    system = DataAnalystSystem()

    # Get status
    status = system.get_system_status()
    print(f"System Version: {status['version']}")
    print(f"LLM Model: {status['config']['llm_model']}")
    print(f"Database: {status['database_path']}")

    # Example queries
    queries = [
        {
            'name': 'Total Sales (Last 30 Days)',
            'query': 'Show me the total sales for the last 30 days with daily breakdown',
        },
        {
            'name': 'Regional Analysis',
            'query': 'Analyze sales trends by region and identify which region performs best',
        },
        {
            'name': 'Product Category Performance',
            'query': 'Compare the performance of different product categories by total sales',
        },
        {
            'name': 'Top Customers',
            'query': 'Find the top 10 customers by total spending and their average order value',
        },
        {
            'name': 'Order Patterns',
            'query': 'Analyze order patterns to identify peak ordering times and days',
        },
    ]

    print("\n" + "-" * 70)
    print("  DEMONSTRATION QUERIES")
    print("-" * 70)

    for i, q in enumerate(queries, 1):
        print(f"\n[{i}] {q['name']}")
        print(f"   '{q['query']}'")

        try:
            result = await system.process_query(q['query'])
            print(f"✓ Completed in {result.get('time_taken', 0):.2f}s")

        except Exception as e:
            print(f"✗ Error: {str(e)}")

    print("\n" + "=" * 70)
    print("  DEMONSTRATION COMPLETE")
    print("=" * 70 + "\n")


async def run_query(query: str):
    """Run a single query"""
    system = DataAnalystSystem()
    result = await system.process_query(query)
    return result


def run_interactive():
    """Run interactive mode"""
    print("\n" + "=" * 70)
    print("  INTERACTIVE ANALYSIS MODE")
    print("  Type 'quit' or 'exit' to end")
    print("=" * 70)

    system = DataAnalystSystem()

    while True:
        query = input("\n📊 Your query: ").strip()

        if query.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!")
            break

        if not query:
            continue

        try:
            asyncio.run(run_query(query))
        except KeyboardInterrupt:
            print("\nInterrupted!")
            break
        except Exception as e:
            print(f"\nError: {str(e)}")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Data Analyst Agent System Demo'
    )
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Run in interactive mode'
    )
    parser.add_argument(
        '--query', '-q',
        type=str,
        help='Run a specific query'
    )
    parser.add_argument(
        '--ollama',
        action='store_true',
        help='Use Ollama local model instead of OpenAI'
    )
    parser.add_argument(
        '--model',
        type=str,
        default='qwen2.5:32b',
        help='Ollama model name (default: qwen2.5:32b)'
    )
    parser.add_argument(
        '--base-url',
        type=str,
        default='http://localhost:11434',
        help='Ollama base URL (default: http://localhost:11434)'
    )

    args = parser.parse_args()

    # Update config if using Ollama
    if args.ollama:
        config.llm.ollama_model = args.model
        config.llm.ollama_base_url = args.base_url

    try:
        if args.interactive:
            run_interactive()
        elif args.query:
            await run_query(args.query)
        else:
            await run_demo()

    except KeyboardInterrupt:
        print("\n\nInterrupted!")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
