"""
API Client - Interact with Data Analyst System via Python
This provides a pure Python way to use the system
"""

import asyncio
import sys
from pathlib import Path

# 设置路径
sys.path.insert(0, str(Path(__file__).parent))

from app import DataAnalystSystem


class DataAnalystClient:
    """Python client for Data Analyst System"""

    def __init__(self, use_ollama=True):
        """
        Initialize the client

        Args:
            use_ollama: Whether to use Ollama model
        """
        self.system = DataAnalystSystem(use_ollama=use_ollama)
        print(f"System initialized. Using Ollama: {use_ollama}")

    def get_status(self):
        """Get system status"""
        return self.system.get_system_status()

    async def analyze(self, query: str):
        """
        Execute a query

        Args:
            query: Natural language query

        Returns:
            Analysis result dictionary
        """
        return await self.system.process_query(query)

    def run_demo(self):
        """Run demo with example queries"""
        queries = [
            "Show total sales for the last 30 days",
            "Analyze sales trends by region",
            "Compare product category performance",
            "Find top 10 customers by spending",
        ]

        print("\n" + "=" * 60)
        print("  RUNNING DEMO QUERIES")
        print("=" * 60)

        for query in queries:
            print(f"\nQuery: {query}")
            try:
                result = asyncio.run(self.analyze(query))
                print(f"Result: {result['final_response'][:200]}...")
                print(f"Status: {result['status']}")
            except Exception as e:
                print(f"Error: {e}")

    def interactive(self):
        """Run interactive mode"""
        print("\n" + "=" * 60)
        print("  INTERACTIVE MODE")
        print("  Type 'quit' to exit")
        print("=" * 60)

        while True:
            query = input("\nYour query: ").strip()

            if query.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break

            if not query:
                continue

            try:
                result = asyncio.run(self.analyze(query))
                print(f"\nResult:\n{result['final_response']}")
            except Exception as e:
                print(f"\nError: {e}")


async def main():
    """Main entry point for running as a script"""
    import argparse

    parser = argparse.ArgumentParser(description='Data Analyst Client')
    parser.add_argument('--no-ollama', action='store_true', help='Don\'t use Ollama')
    parser.add_argument('--demo', action='store_true', help='Run demo mode')
    parser.add_argument('--interactive', '-i', action='store_true', help='Run interactive mode')
    parser.add_argument('--query', '-q', type=str, help='Execute a single query')

    args = parser.parse_args()

    client = DataAnalystClient(use_ollama=not args.no_ollama)

    if args.query:
        result = await client.analyze(args.query)
        print(f"\nResult:\n{result['final_response']}")
    elif args.demo:
        client.run_demo()
    elif args.interactive:
        client.interactive()
    else:
        # Show status
        status = client.get_status()
        print(f"\nSystem Status:")
        print(f"  Version: {status['version']}")
        print(f"  Database: {status['database_path']}")
        print(f"  Agents: {len(status['agents'])}")


if __name__ == "__main__":
    asyncio.run(main())
