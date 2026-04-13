"""
Test Functionality of Data Analyst Agent System

This module tests the core functionality:
1. Database connectivity
2. Agent tools execution
3. Query processing
4. System integration
"""

import pytest
import asyncio
import sqlite3
from pathlib import Path
from datetime import datetime

# 设置路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import config
from app import DataAnalystSystem


class TestDatabase:
    """测试数据库连接和查询"""

    def test_database_exists(self):
        """测试数据库文件是否存在"""
        db_path = config.database.full_path
        assert Path(db_path).exists(), f"数据库文件不存在：{db_path}"

    def test_database_tables(self):
        """测试数据库表结构"""
        db_path = config.database.full_path
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # 检查基本表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]

        expected_tables = ['customers', 'products', 'sales_orders', 'daily_metrics']
        for table in expected_tables:
            assert table in tables, f"缺少表：{table}"

        conn.close()

    def test_data_volume(self):
        """测试数据量"""
        db_path = config.database.full_path
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # 检查客户数量
        cursor.execute("SELECT COUNT(*) FROM customers")
        customer_count = cursor.fetchone()[0]
        assert customer_count >= 100, f"客户数量不足：{customer_count}"

        # 检查产品数量
        cursor.execute("SELECT COUNT(*) FROM products")
        product_count = cursor.fetchone()[0]
        assert product_count >= 10, f"产品数量不足：{product_count}"

        # 检查订单数量
        cursor.execute("SELECT COUNT(*) FROM sales_orders")
        order_count = cursor.fetchone()[0]
        assert order_count >= 100, f"订单数量不足：{order_count}"

        conn.close()


class TestSystemInitialization:
    """测试系统初始化"""

    @pytest.fixture
    def system(self):
        """创建系统实例"""
        return DataAnalystSystem()

    def test_system_created(self, system):
        """测试系统创建"""
        assert system is not None
        assert system.supervisor is not None
        assert system.data_analyst is not None
        assert system.code_executor is not None
        assert system.report_generator is not None

    def test_system_status(self, system):
        """测试系统状态"""
        status = system.get_system_status()

        assert 'system' in status
        assert 'version' in status
        assert 'agents' in status
        assert 'database_path' in status
        assert status['version'] == '1.0.0'

    def test_agents_initialized(self, system):
        """测试智能体初始化"""
        agents = system.get_system_status()['agents']

        assert 'supervisor' in agents
        assert 'data_analyst' in agents
        assert 'code_executor' in agents
        assert 'report_generator' in agents


class TestTools:
    """测试工具功能"""

    @pytest.fixture
    def data_analyst(self):
        """创建数据分析师实例"""
        from langchain_ollama import ChatOllama
        llm = ChatOllama(
            model=config.llm.ollama_model or "qwen2.5:32b",
            base_url=config.llm.ollama_base_url or "http://localhost:11434",
            temperature=0.1
        )
        return DataAnalystSystem(use_ollama=True).data_analyst

    def test_list_tables(self, data_analyst):
        """测试列出表功能"""
        result = asyncio.run(data_analyst.call_tool('list_tables'))

        assert result['success'] is True
        assert 'tables' in result
        assert len(result['tables']) > 0

    def test_query_database_select(self, data_analyst):
        """测试 SELECT 查询"""
        query = "SELECT customer_id, customer_name, region FROM customers LIMIT 5"
        result = asyncio.run(data_analyst.execute_query(query))

        assert result['success'] is True
        assert 'results' in result
        assert len(result['results']) > 0

    def test_query_database_invalid(self, data_analyst):
        """测试无效查询（INSERT/UPDATE）"""
        result = asyncio.run(data_analyst.execute_query("INSERT INTO customers VALUES (1, 'test', 'test@test.com', 'test', 'test', 'test', '2024-01-01', 0, 0)"))

        assert result['error'] is not None
        assert 'SELECT' in result['error'] or 'error' in result.get('error', '').lower()


class TestQueryProcessing:
    """测试查询处理"""

    @pytest.fixture
    def system(self):
        """创建系统实例"""
        return DataAnalystSystem(use_ollama=False)

    @pytest.mark.asyncio
    async def test_total_sales_query(self, system):
        """测试销售总额查询"""
        result = await system.process_query("Show total sales amount")

        assert 'final_response' in result
        assert len(result['final_response']) > 0
        assert result['status'] in ['complete', 'completed']

    @pytest.mark.asyncio
    async def test_customer_query(self, system):
        """测试客户相关查询"""
        result = await system.process_query("Count total number of customers")

        assert 'final_response' in result
        assert len(result['final_response']) > 0


class TestIntegration:
    """测试系统集成"""

    @pytest.fixture
    def system(self):
        """创建系统实例"""
        return DataAnalystSystem(use_ollama=False)

    @pytest.mark.asyncio
    async def test_end_to_end_analysis(self, system):
        """测试端到端分析"""
        query = "Show top 5 regions by sales performance"
        result = await system.process_query(query)

        # 验证结果结构
        assert 'final_response' in result
        assert 'status' in result
        assert 'time_taken' in result
        assert 'tasks_planned' in result

        # 验证结果质量
        assert len(result['final_response']) > 20
        assert result['time_taken'] > 0


class TestDataAnalysis:
    """测试数据分析功能"""

    @pytest.fixture
    def system(self):
        """创建系统实例"""
        return DataAnalystSystem(use_ollama=False)

    @pytest.mark.asyncio
    async def test_regional_analysis(self, system):
        """测试区域分析"""
        result = await system.process_query(
            "Analyze sales by region and show which region performs best"
        )

        assert 'final_response' in result
        assert len(result['final_response']) > 0

    @pytest.mark.asyncio
    async def test_product_category_analysis(self, system):
        """测试产品类别分析"""
        result = await system.process_query(
            "Analyze product category performance"
        )

        assert 'final_response' in result
        assert len(result['final_response']) > 0


def run_quick_test():
    """运行快速测试"""
    print("\n" + "=" * 60)
    print("  DATA ANALYST SYSTEM - QUICK TEST")
    print("=" * 60)

    # 测试数据库
    print("\n[1] 测试数据库连接...")
    db_path = config.database.full_path
    if Path(db_path).exists():
        print(f"    数据库路径：{db_path}")
        print("    数据库状态：OK")

        # 检查数据量
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM customers")
        customers = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM products")
        products = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM sales_orders")
        orders = cursor.fetchone()[0]
        conn.close()

        print(f"    客户数量：{customers:,}")
        print(f"    产品数量：{products:,}")
        print(f"    订单数量：{orders:,}")
        print("    数据状态：OK")
    else:
        print("    数据库文件不存在!")

    # 测试系统初始化
    print("\n[2] 测试系统初始化...")
    try:
        system = DataAnalystSystem(use_ollama=False)
        status = system.get_system_status()
        print(f"    系统版本：{status['version']}")
        print(f"    数据库：{status['database_path']}")
        print(f"    智能体：{len(status['agents'])} 个")
        print("    系统状态：OK")
    except Exception as e:
        print(f"    系统初始化失败：{e}")

    print("\n" + "=" * 60)
    print("  测试完成!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_quick_test()

    # 运行 pytest
    pytest.main([__file__, "-v"])
