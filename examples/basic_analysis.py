"""
Basic Analysis Example

This example demonstrates basic usage of the Data Analyst Agent System
for querying and analyzing sales data.
"""

import asyncio
import sqlite3
import pandas as pd


async def basic_sql_queries():
    """Demonstrate basic SQL query execution"""

    # Connect to the database
    db_path = "data/sample_data.db"
    conn = sqlite3.connect(db_path)

    print("\n" + "=" * 60)
    print("BASIC SQL QUERIES")
    print("=" * 60)

    # Query 1: Get table structure
    print("\n1. Available Tables:")
    tables = pd.read_sql_query("""
        SELECT name FROM sqlite_master WHERE type='table'
    """, conn)['name'].tolist()
    for table in tables:
        print(f"   - {table}")

    # Query 2: Sample customers
    print("\n2. Sample Customers (first 5):")
    customers = pd.read_sql_query("""
        SELECT customer_id, customer_name, region, segment, total_orders
        FROM customers
        LIMIT 5
    """, conn)
    print(customers.to_string(index=False))

    # Query 3: Sample products
    print("\n3. Sample Products (first 5):")
    products = pd.read_sql_query("""
        SELECT product_id, product_name, category, suggested_price
        FROM products
        LIMIT 5
    """, conn)
    print(products.to_string(index=False))

    # Query 4: Total orders by region
    print("\n4. Total Sales by Region:")
    region_sales = pd.read_sql_query("""
        SELECT region,
               COUNT(*) as order_count,
               SUM(total_amount) as total_sales,
               AVG(total_amount) as avg_order_value
        FROM sales_orders
        WHERE status = '已完成'
        GROUP BY region
        ORDER BY total_sales DESC
    """, conn)
    print(region_sales.to_string(index=False))

    # Query 5: Daily trends
    print("\n5. Daily Sales Trends (last 7 days):")
    daily = pd.read_sql_query("""
        SELECT date,
               COUNT(*) as orders,
               SUM(total_amount) as sales
        FROM daily_metrics
        ORDER BY date DESC
        LIMIT 7
    """, conn)
    print(daily.to_string(index=False))

    conn.close()
    print("\n" + "=" * 60)


async def pandas_analysis():
    """Demonstrate pandas-based data analysis"""

    # Load data
    db_path = "data/sample_data.db"
    conn = sqlite3.connect(db_path)

    print("\n" + "=" * 60)
    print("PANDAS DATA ANALYSIS")
    print("=" * 60)

    # Load orders
    orders = pd.read_sql_query("""
        SELECT so.*, c.segment, p.category
        FROM sales_orders so
        JOIN customers c ON so.customer_id = c.customer_id
        JOIN products p ON so.product_id = p.product_id
        WHERE so.status = '已完成'
    """, conn)

    print(f"\nDataset loaded: {len(orders)} orders")

    # Basic statistics
    print("\n1. Order Statistics:")
    print(f"   Total Orders: {len(orders)}")
    print(f"   Total Revenue: ${orders['total_amount'].sum():,.2f}")
    print(f"   Average Order Value: ${orders['total_amount'].mean():,.2f}")
    print(f"   Median Order Value: ${orders['total_amount'].median():,.2f}")

    # Sales by region
    print("\n2. Sales by Region:")
    region_sales = orders.groupby('region')['total_amount'].agg([
        ('count', 'sum'),
        ('avg', 'mean'),
        ('total', 'sum')
    ]).round(2)
    print(region_sales.sort_values('total', ascending=False))

    # Sales by category
    print("\n3. Sales by Product Category:")
    category_sales = orders.groupby('category')['total_amount'].agg([
        ('count', 'sum'),
        ('avg', 'mean')
    ]).round(2)
    print(category_sales.sort_values('total', ascending=False))

    # Sales by customer segment
    print("\n4. Sales by Customer Segment:")
    segment_sales = orders.groupby('segment')['total_amount'].agg([
        ('count', 'sum'),
        ('avg', 'mean')
    ]).round(2)
    print(segment_sales.sort_values('total', ascending=False))

    # Order frequency analysis
    print("\n5. Order Frequency Analysis:")
    orders['order_date'] = pd.to_datetime(orders['order_date'])
    orders['day_of_week'] = orders['order_date'].dt.day_name()
    daily_counts = orders['day_of_week'].value_counts()
    print(daily_counts.to_string())

    conn.close()
    print("\n" + "=" * 60)


async def main():
    """Run all examples"""
    print("\n" + "=" * 70)
    print("  DATA ANALYST AGENT - EXAMPLE USAGE")
    print("  Demonstrating basic queries and analysis")
    print("=" * 70)

    await basic_sql_queries()
    await pandas_analysis()

    print("\n\nAll examples completed!\n")


if __name__ == "__main__":
    asyncio.run(main())
