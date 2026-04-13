"""
Database Initialization Script

Run this script to create/populate the sample data database.
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_generators.sales_data_generator import initialize_database, SalesDataGenerator


def main():
    parser = argparse.ArgumentParser(
        description='Initialize the sales data database'
    )
    parser.add_argument(
        '--path',
        type=str,
        default='data/sample_data.db',
        help='Path to SQLite database file'
    )
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='Overwrite existing database'
    )
    parser.add_argument(
        '--customers',
        type=int,
        default=5000,
        help='Number of customers to generate'
    )
    parser.add_argument(
        '--products',
        type=int,
        default=200,
        help='Number of products to generate'
    )
    parser.add_argument(
        '--orders',
        type=int,
        default=50000,
        help='Number of orders to generate'
    )

    args = parser.parse_args()

    print("=" * 60)
    print("Sales Data Database Initialization")
    print("=" * 60)
    print(f"Database path: {args.path}")
    print(f"Customers: {args.customers}")
    print(f"Products: {args.products}")
    print(f"Orders: {args.orders}")
    print(f"Overwrite: {args.overwrite}")
    print("=" * 60)

    try:
        result = initialize_database(args.path, args.overwrite)

        if result.get('skipped'):
            print("\nDatabase already exists.")
            print("Use --overwrite to regenerate.")
        else:
            print("\n" + "=" * 60)
            print("SUCCESS! Database created successfully!")
            print("=" * 60)
            print(f"  Database: {result['database_path']}")
            print(f"  Customers: {result['stats']['customers']}")
            print(f"  Products: {result['stats']['products']}")
            print(f"  Orders: {result['stats']['orders']}")
            print(f"  Daily records: {result['stats']['daily_records']}")
            print("=" * 60)

    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
