"""
Sales Data Generator

Generates realistic synthetic sales data for demonstration purposes.
Creates data with:
- Seasonal patterns
- Regional variations
- Customer segmentation
- Product categories
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from faker import Faker
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SalesDataGenerator:
    """
    Generates synthetic sales data with realistic patterns
    """

    def __init__(
        self,
        num_customers: int = 5000,
        num_products: int = 200,
        num_orders: int = 50000,
        date_range_days: int = 365
    ):
        """
        Initialize the data generator

        Args:
            num_customers: Number of unique customers
            num_products: Number of unique products
            num_orders: Total number of orders to generate
            date_range_days: Number of days for date range
        """
        self.num_customers = num_customers
        self.num_products = num_products
        self.num_orders = num_orders
        self.date_range_days = date_range_days

        self.fake = Faker('zh_CN')

        # Configuration
        self.regions = ['华东', '华南', '华北', '华西']
        self.customer_segments = ['VIP', '普通', '潜在', '流失']
        self.product_categories = ['电子产品', '服装', '家居', '食品', '图书']

    def generate_customers(self) -> pd.DataFrame:
        """
        Generate customer data

        Returns:
            DataFrame with customer information
        """
        logger.info(f"Generating {self.num_customers} customers...")

        customers = []
        base_date = datetime.now() - timedelta(days=365 * 3)

        for i in range(self.num_customers):
            # Registration date follows exponential distribution (more recent users)
            days_ago = np.random.exponential(180)
            reg_date = base_date + timedelta(days=int(days_ago))

            # Generate unique email by adding index
            import random
            base_email = self.fake.email().replace('@', f'_{i}@')
            phone_num = f"1{random.randint(1000000000, 9999999999)}"
            customer = {
                'customer_id': i + 1,
                'customer_name': self.fake.name(),
                'email': base_email,
                'phone': phone_num,
                'region': np.random.choice(self.regions, p=[0.35, 0.25, 0.25, 0.15]),
                'segment': np.random.choice(
                    self.customer_segments,
                    p=[0.15, 0.55, 0.20, 0.10]
                ),
                'registration_date': reg_date.strftime('%Y-%m-%d'),
                'total_orders': 0,
                'total_spent': 0.0
            }
            customers.append(customer)

        df = pd.DataFrame(customers)
        logger.info(f"Generated {len(df)} customers")

        return df

    def generate_products(self) -> pd.DataFrame:
        """
        Generate product catalog data

        Returns:
            DataFrame with product information
        """
        logger.info(f"Generating {self.num_products} products...")

        products = []

        for i in range(1, self.num_products + 1):
            category = np.random.choice(self.product_categories)

            # Price varies by category
            if category == '电子产品':
                min_price, max_price = 500, 10000
            elif category == '服装':
                min_price, max_price = 50, 2000
            elif category == '家居':
                min_price, max_price = 100, 5000
            elif category == '食品':
                min_price, max_price = 20, 500
            else:  # 图书
                min_price, max_price = 30, 300

            # Generate product name using available Faker providers
            product_prefix = np.random.choice(['优质', '精品', '时尚', '经典', '创新', '智能'])
            product_suffix = np.random.choice(['系列', '款', '型', '版'])
            product_name = f"{product_prefix} {category} {product_suffix} {i}"

            product = {
                'product_id': i,
                'product_name': product_name,
                'category': category,
                'cost_price': round(np.random.uniform(min_price * 0.4, min_price * 0.7), 2),
                'suggested_price': round(np.random.uniform(max_price * 0.7, max_price), 2)
            }
            products.append(product)

        df = pd.DataFrame(products)
        logger.info(f"Generated {len(df)} products")

        return df

    def generate_orders(
        self,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        base_date: datetime = None
    ) -> pd.DataFrame:
        """
        Generate order data with realistic patterns

        Args:
            customers: Customer DataFrame
            products: Product DataFrame
            base_date: Start date for order period

        Returns:
            DataFrame with order information
        """
        logger.info(f"Generating {self.num_orders} orders...")

        if base_date is None:
            base_date = datetime.now() - timedelta(days=self.date_range_days)

        # Generate order dates with seasonal and weekly patterns
        orders_data = []

        # Base probabilities for seasonal variation
        month_weights = [1.0, 0.9, 1.0, 1.2, 1.1, 0.9,
                        0.8, 0.9, 1.1, 1.3, 1.5, 1.4]

        for i in range(self.num_orders):
            # Select date with monthly weight
            days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            cumulative_weights = np.cumsum([w * d for w, d in zip(month_weights, days_in_month)])
            total = cumulative_weights[-1]
            random_day = np.random.random() * total

            month_idx = 0
            for j, weight in enumerate(cumulative_weights):
                if random_day <= weight:
                    month_idx = j
                    break

            day_in_month = min(
                np.random.randint(1, days_in_month[month_idx] + 1),
                days_in_month[month_idx]
            )

            order_date = base_date.replace(month=month_idx + 1, day=day_in_month)

            # Weekly pattern (weekends have fewer orders)
            while order_date.weekday() >= 5:
                order_date += timedelta(days=1)

            # Time of order
            hours = [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
            hour_probs = [0.04, 0.06, 0.08, 0.07, 0.10, 0.09, 0.09, 0.09, 0.09, 0.07, 0.06, 0.05, 0.11]
            hour = np.random.choice(hours, p=hour_probs)
            minute = np.random.randint(0, 60)
            second = np.random.randint(0, 60)

            order_time = order_date.replace(hour=hour, minute=minute, second=second)

            # Order details
            customer_id = np.random.choice(customers['customer_id'].values)
            product_id = np.random.choice(products['product_id'].values)

            # Quantity and price with correlation
            customer = customers[customers['customer_id'] == customer_id].iloc[0]
            product = products[products['product_id'] == product_id].iloc[0]

            # VIP customers tend to buy more expensive items
            if customer['segment'] == 'VIP':
                price_factor = 1.1
                quantity_mean = 2.5
            else:
                price_factor = 1.0
                quantity_mean = 1.5

            # Order status distribution
            status = np.random.choice(
                ['已确认', '已发货', '已完成', '已取消', '退款中'],
                p=[0.15, 0.20, 0.55, 0.05, 0.05]
            )

            # Generate price
            suggested_price = product['suggested_price']
            final_price = suggested_price * np.random.uniform(0.85, 1.15) * price_factor

            # Quantity
            quantity = max(1, int(np.random.normal(quantity_mean, 1)))

            order = {
                'order_id': i + 1,
                'order_date': order_time.strftime('%Y-%m-%d %H:%M:%S'),
                'customer_id': customer_id,
                'region': customer['region'],
                'product_id': product_id,
                'quantity': quantity,
                'unit_price': round(final_price, 2),
                'total_amount': round(final_price * quantity, 2),
                'status': status
            }
            orders_data.append(order)

        df = pd.DataFrame(orders_data)

        # Update customer stats
        for _, order in df.iterrows():
            cust_mask = customers['customer_id'] == order['customer_id']
            customers.loc[cust_mask, 'total_orders'] += 1
            customers.loc[cust_mask, 'total_spent'] += order['total_amount']

        logger.info(f"Generated {len(df)} orders")

        return df

    def generate_daily_metrics(self, orders: pd.DataFrame) -> pd.DataFrame:
        """
        Generate daily aggregate metrics

        Args:
            orders: Orders DataFrame

        Returns:
            DataFrame with daily metrics
        """
        logger.info("Generating daily metrics...")

        orders['order_date'] = pd.to_datetime(orders['order_date'])
        orders['date'] = orders['order_date'].dt.strftime('%Y-%m-%d')

        daily_stats = orders.groupby('date').agg({
            'total_amount': 'sum',
            'order_id': 'count',
            'customer_id': 'nunique'
        }).reset_index()

        daily_stats.columns = ['date', 'total_sales', 'order_count', 'unique_customers']
        daily_stats['avg_order_value'] = daily_stats['total_sales'] / daily_stats['order_count']

        daily_stats = daily_stats.sort_values('date').reset_index(drop=True)
        logger.info(f"Generated {len(daily_stats)} days of metrics")

        return daily_stats

    def create_database(
        self,
        db_path: str,
        overwrite: bool = False
    ) -> dict:
        """
        Create SQLite database with all tables

        Args:
            db_path: Path to SQLite database file
            overwrite: Whether to overwrite existing database

        Returns:
            Dictionary with database statistics
        """
        db_path = Path(db_path)

        if db_path.exists() and not overwrite:
            logger.info(f"Database already exists: {db_path}")
            return {'skipped': True}

        if overwrite and db_path.exists():
            db_path.unlink()

        db_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"Creating database at {db_path}")

        conn = sqlite3.connect(db_path)

        try:
            # Create tables
            logger.info("Creating tables...")

            # Customers table
            conn.execute("""
                CREATE TABLE customers (
                    customer_id INTEGER PRIMARY KEY,
                    customer_name TEXT NOT NULL,
                    email TEXT UNIQUE,
                    phone TEXT,
                    region TEXT NOT NULL,
                    segment TEXT NOT NULL,
                    registration_date TEXT NOT NULL,
                    total_orders INTEGER DEFAULT 0,
                    total_spent REAL DEFAULT 0.0
                )
            """)

            # Products table
            conn.execute("""
                CREATE TABLE products (
                    product_id INTEGER PRIMARY KEY,
                    product_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    cost_price REAL NOT NULL,
                    suggested_price REAL NOT NULL
                )
            """)

            # Orders table
            conn.execute("""
                CREATE TABLE sales_orders (
                    order_id INTEGER PRIMARY KEY,
                    order_date TEXT NOT NULL,
                    customer_id INTEGER NOT NULL,
                    region TEXT NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_amount REAL NOT NULL,
                    status TEXT NOT NULL,
                    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                )
            """)

            # Daily metrics table - simplified without regional breakdown
            conn.execute("""
                CREATE TABLE daily_metrics (
                    date TEXT PRIMARY KEY,
                    total_sales REAL NOT NULL,
                    order_count INTEGER NOT NULL,
                    unique_customers INTEGER NOT NULL,
                    avg_order_value REAL NOT NULL
                )
            """)

            # Generate and insert data
            logger.info("Generating data...")
            customers = self.generate_customers()
            products = self.generate_products()
            orders = self.generate_orders(customers, products)

            customers.to_sql('customers', conn, if_exists='append', index=False)
            products.to_sql('products', conn, if_exists='append', index=False)
            orders.to_sql('sales_orders', conn, if_exists='append', index=False)

            daily_metrics = self.generate_daily_metrics(orders)
            daily_metrics.to_sql('daily_metrics', conn, if_exists='append', index=False)

            conn.commit()

            logger.info("Database created successfully!")

            return {
                'success': True,
                'database_path': str(db_path),
                'stats': {
                    'customers': len(customers),
                    'products': len(products),
                    'orders': len(orders),
                    'daily_records': len(daily_metrics)
                },
                'tables': ['customers', 'products', 'sales_orders', 'daily_metrics']
            }

        finally:
            conn.close()


def initialize_database(db_path: str, overwrite: bool = False):
    """
    Convenience function to initialize the database

    Args:
        db_path: Path to database file
        overwrite: Whether to overwrite existing database
    """
    generator = SalesDataGenerator(
        num_customers=5000,
        num_products=200,
        num_orders=50000,
        date_range_days=365
    )

    result = generator.create_database(db_path, overwrite)

    if result.get('skipped'):
        print(f"Database exists at {db_path}")
    else:
        print(f"Database created successfully!")
        print(f"  Customers: {result['stats']['customers']}")
        print(f"  Products: {result['stats']['products']}")
        print(f"  Orders: {result['stats']['orders']}")
        print(f"  Daily records: {result['stats']['daily_records']}")

    return result


if __name__ == "__main__":
    initialize_database("data/sample_data.db", overwrite=True)
