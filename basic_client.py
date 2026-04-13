"""
Basic Client - Python-only interface to test the system
"""

import sqlite3
import pandas as pd
from pathlib import Path
import sys

# 设置路径
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import config


def get_status():
    """Get system status"""
    print("\n" + "=" * 60)
    print("  SYSTEM STATUS")
    print("=" * 60)

    print(f"\nDatabase Path: {config.database.full_path}")
    print(f"Database Exists: {Path(config.database.full_path).exists()}")
    print(f"LLM Model: {config.llm.model_name}")
    print(f"Ollama Model: {config.llm.ollama_model}")
    print(f"Ollama URL: {config.llm.ollama_base_url}")


def list_tables():
    """List all database tables"""
    print("\n" + "=" * 60)
    print("  DATABASE TABLES")
    print("=" * 60)

    db_path = config.database.full_path
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    for table in tables:
        print(f"  - {table}")


def query_database(query, limit=10):
    """Execute a SQL query"""
    print("\n" + "=" * 60)
    print(f"  QUERY: {query[:50]}...")
    print("=" * 60)

    db_path = config.database.full_path
    try:
        df = pd.read_sql_query(query, db_path)
        df = df.head(limit)
        print(f"\nRows returned: {len(df)}")
        print(f"Columns: {', '.join(df.columns)}")
        print(f"\nData Preview:\n{df.to_string()}")
        return df
    except Exception as e:
        print(f"Error: {e}")
        return None


def run_demo_queries():
    """Run demonstration queries"""
    print("\n" + "=" * 60)
    print("  DEMO QUERIES")
    print("=" * 60)

    queries = [
        ("客户总数", "SELECT COUNT(*) as total FROM customers"),
        ("产品总数", "SELECT COUNT(*) as total FROM products"),
        ("订单总数", "SELECT COUNT(*) as total FROM sales_orders"),
        ("总销售额", "SELECT SUM(total_amount) as total FROM sales_orders"),
        ("区域销售统计", "SELECT region, COUNT(*) as orders, SUM(total_amount) as total FROM sales_orders GROUP BY region ORDER BY total DESC"),
        ("前 5 大产品类别", "SELECT category, COUNT(*) as count, SUM(unit_price * quantity) as total_sales FROM sales_orders JOIN products ON sales_orders.product_id = products.product_id GROUP BY category ORDER BY total_sales DESC LIMIT 5"),
        ("最新订单", "SELECT * FROM sales_orders ORDER BY order_date DESC LIMIT 5"),
    ]

    for name, query in queries:
        print(f"\n{'=' * 60}")
        print(f"Query: {name}")
        print(f"{'=' * 60}")
        query_database(query)


def interactive_mode():
    """Interactive query mode"""
    print("\n" + "=" * 60)
    print("  INTERACTIVE MODE")
    print("  Type 'quit' to exit")
    print("=" * 60)

    db_path = config.database.full_path
    conn = sqlite3.connect(db_path)

    while True:
        query = input("\nYour SQL query: ").strip()

        if query.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break

        if not query:
            continue

        try:
            cursor = conn.cursor()
            cursor.execute(query)

            if query.strip().upper().startswith('SELECT'):
                columns = [desc[0] for desc in cursor.description]
                rows = cursor.fetchall()
                print(f"\nColumns: {', '.join(columns)}")
                print(f"Rows: {len(rows)}")
                for row in rows[:10]:
                    print(f"  {row}")
                if len(rows) > 10:
                    print(f"  ... and {len(rows) - 10} more rows")
            else:
                conn.commit()
                print(f"Query executed. Rows affected: {cursor.rowcount}")
        except Exception as e:
            print(f"Error: {e}")

    conn.close()


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Data Analyst Basic Client')
    parser.add_argument('--status', action='store_true', help='Show system status')
    parser.add_argument('--tables', action='store_true', help='List database tables')
    parser.add_argument('--demo', action='store_true', help='Run demo queries')
    parser.add_argument('--query', '-q', type=str, help='Execute a SQL query')
    parser.add_argument('--interactive', '-i', action='store_true', help='Interactive mode')
    parser.add_argument('--limit', '-n', type=int, default=10, help='Limit results')

    args = parser.parse_args()

    if args.status:
        get_status()

    if args.tables:
        list_tables()

    if args.query:
        query_database(args.query, args.limit)

    if args.demo:
        run_demo_queries()

    if args.interactive:
        interactive_mode()

    # Default: show status and tables
    if not (args.status or args.tables or args.query or args.demo or args.interactive):
        get_status()
        list_tables()


if __name__ == "__main__":
    main()
