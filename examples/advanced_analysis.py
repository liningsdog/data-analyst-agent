"""
Advanced Analysis Examples

This module demonstrates advanced analysis techniques using the
Data Analyst Agent System.
"""

import asyncio
import sqlite3
import pandas as pd
import numpy as np


async def trend_analysis():
    """Analyze sales trends over time"""

    print("\n" + "=" * 60)
    print("TREND ANALYSIS")
    print("=" * 60)

    conn = sqlite3.connect("data/sample_data.db")

    # Get daily metrics
    daily = pd.read_sql_query("""
        SELECT date, total_sales, order_count
        FROM daily_metrics
        ORDER BY date
    """, conn)

    print(f"\nAnalyzing {len(daily)} days of data...")

    # Calculate trend
    daily['date'] = pd.to_datetime(daily['date'])
    daily = daily.set_index('date')

    # Simple trend analysis
    first_half = daily.iloc[:len(daily)//2]['total_sales'].mean()
    second_half = daily.iloc[len(daily)//2:]['total_sales'].mean()

    trend_direction = "increasing" if second_half > first_half else "decreasing"
    trend_change = ((second_half - first_half) / first_half) * 100

    print(f"\nTrend: {trend_direction.upper()} ({abs(trend_change):.1f}%)")
    print(f"First half avg: ${first_half:,.2f}")
    print(f"Second half avg: ${second_half:,.2f}")

    # Calculate moving average
    daily['moving_avg_7'] = daily['total_sales'].rolling(window=7).mean()

    conn.close()
    print("=" * 60)


async def customer_segmentation():
    """Analyze customer segments"""

    print("\n" + "=" * 60)
    print("CUSTOMER SEGMENTATION ANALYSIS")
    print("=" * 60)

    conn = sqlite3.connect("data/sample_data.db")

    # Customer analysis by segment
    customers = pd.read_sql_query("""
        SELECT segment,
               COUNT(*) as customer_count,
               SUM(total_orders) as total_orders,
               SUM(total_spent) as total_spent,
               AVG(total_spent) as avg_customer_value,
               AVG(total_orders) as avg_orders
        FROM customers
        GROUP BY segment
    """, conn)

    print("\nCustomer Segments:")
    print(customers.to_string(index=False))

    # Calculate segment percentages
    customers['customer_pct'] = (customers['customer_count'] / customers['customer_count'].sum() * 100).round(1)
    customers['revenue_pct'] = (customers['total_spent'] / customers['total_spent'].sum() * 100).round(1)

    print("\nSegment Distribution:")
    segment_data = customers[['segment', 'customer_count', 'customer_pct', 'revenue_pct']].round(1)
    print(segment_data.to_string(index=False))

    conn.close()
    print("=" * 60)


async def regional_performance():
    """Analyze regional performance"""

    print("\n" + "=" * 60)
    print("REGIONAL PERFORMANCE ANALYSIS")
    print("=" * 60)

    conn = sqlite3.connect("data/sample_data.db")

    # Regional sales breakdown
    regions = pd.read_sql_query("""
        SELECT region,
               COUNT(*) as orders,
               COUNT(DISTINCT customer_id) as unique_customers,
               SUM(total_amount) as total_revenue,
               AVG(total_amount) as avg_order_value,
               SUM(quantity) as total_items
        FROM sales_orders
        WHERE status = '已完成'
        GROUP BY region
        ORDER BY total_revenue DESC
    """, conn)

    print("\nRegional Performance:")
    print(regions.to_string(index=False))

    # Market share
    total_revenue = regions['total_revenue'].sum()
    regions['market_share'] = (regions['total_revenue'] / total_revenue * 100).round(1)

    print("\nMarket Share by Region:")
    market_data = regions[['region', 'total_revenue', 'market_share']].round(1)
    for _, row in market_data.iterrows():
        bar = "█" * int(row['market_share'])
        print(f"  {row['region']}: {row['market_share']:.1f}% {bar}")

    conn.close()
    print("=" * 60)


async def product_analysis():
    """Analyze product performance"""

    print("\n" + "=" * 60)
    print("PRODUCT CATEGORY ANALYSIS")
    print("=" * 60)

    conn = sqlite3.connect("data/sample_data.db")

    # Category performance
    categories = pd.read_sql_query("""
        SELECT p.category,
               COUNT(*) as order_count,
               SUM(s.total_amount) as total_revenue,
               SUM(s.quantity) as total_quantity,
               AVG(s.unit_price) as avg_price,
               COUNT(DISTINCT p.product_id) as product_count
        FROM sales_orders s
        JOIN products p ON s.product_id = p.product_id
        WHERE s.status = '已完成'
        GROUP BY p.category
        ORDER BY total_revenue DESC
    """, conn)

    print("\nCategory Performance:")
    print(categories.to_string(index=False))

    # Profit margin by category
    margin_analysis = pd.read_sql_query("""
        SELECT p.category,
               SUM(s.total_amount) as revenue,
               SUM(s.quantity * p.cost_price) as cost,
               (SUM(s.total_amount) - SUM(s.quantity * p.cost_price)) as profit,
               (SUM(s.total_amount) - SUM(s.quantity * p.cost_price)) / SUM(s.total_amount) * 100 as margin_pct
        FROM sales_orders s
        JOIN products p ON s.product_id = p.product_id
        WHERE s.status = '已完成'
        GROUP BY p.category
    """, conn)

    print("\nProfit Margins by Category:")
    margin_analysis = margin_analysis.sort_values('margin_pct', ascending=False)
    print(margin_analysis[['category', 'revenue', 'cost', 'profit', 'margin_pct']].round(2).to_string(index=False))

    conn.close()
    print("=" * 60)


async def order_patterns():
    """Analyze order patterns"""

    print("\n" + "=" * 60)
    print("ORDER PATTERN ANALYSIS")
    print("=" * 60)

    conn = sqlite3.connect("data/sample_data.db")

    orders = pd.read_sql_query("""
        SELECT order_date, status
        FROM sales_orders
    """, conn)

    orders['order_date'] = pd.to_datetime(orders['order_date'])
    orders['day_of_week'] = orders['order_date'].dt.day_name()
    orders['hour'] = orders['order_date'].dt.hour

    # Orders by day of week
    daily_pattern = orders['day_of_week'].value_counts()
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    daily_pattern = daily_pattern.reindex(day_order)

    print("\nOrders by Day of Week:")
    print(daily_pattern.to_string())

    # Orders by hour
    hourly_pattern = orders[orders['day_of_week'].isin(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'])]['hour'].value_counts()
    hourly_pattern = hourly_pattern.reindex(range(9, 22))

    print("\nWeekday Orders by Hour:")
    for hour, count in hourly_pattern.items():
        bar = "█" * int(count / hourly_pattern.max() * 20)
        print(f"  {hour:02d}:00 - {hour:02d}:59: {count:5d} {bar}")

    conn.close()
    print("=" * 60)


async def main():
    """Run all advanced analysis examples"""
    print("\n" + "=" * 70)
    print("  ADVANCED ANALYSIS EXAMPLES")
    print("=" * 70)

    await trend_analysis()
    await customer_segmentation()
    await regional_performance()
    await product_analysis()
    await order_patterns()

    print("\n" + "=" * 70)
    print("  ALL ANALYSES COMPLETE")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
