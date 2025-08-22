# -*- coding: utf-8 -*-
"""
pytest配置文件 - 测试框架配置和公共fixtures
提供测试环境配置、测试数据和公共测试工具
"""

import pytest
import sys
import os
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.config import get_config
from src.data.sources import DataSourceManager
from src.data.cache import CacheManager
from src.data.network import NetworkAdapter
from src.web.app import DashApp

# 测试配置
TEST_CONFIG = {
    "app": {
        "name": "A股数据可视化平台测试",
        "version": "1.1.0-test",
        "debug": True
    },
    "data_sources": {
        "akshare": {
            "timeout": 5,
            "retry_count": 2,
            "cache_ttl": 60
        }
    },
    "cache": {
        "type": "memory",
        "ttl": 300,
        "max_size": 100
    },
    "network": {
        "timeout": 10,
        "retry_count": 2,
        "retry_delay": 1
    },
    "logging": {
        "level": "DEBUG",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    }
}

@pytest.fixture(scope="session")
def test_config():
    """测试配置fixture"""
    return TEST_CONFIG

@pytest.fixture(scope="session")
def temp_dir():
    """临时目录fixture"""
    temp_path = tempfile.mkdtemp(prefix="stock_test_")
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)

@pytest.fixture
def mock_akshare():
    """模拟AKShare数据源"""
    with patch('akshare.stock_zh_a_hist') as mock_hist, \
         patch('akshare.stock_zh_a_spot_em') as mock_spot, \
         patch('akshare.stock_board_industry_name_em') as mock_board:
        
        # 模拟历史数据
        mock_hist.return_value = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=100, freq='D'),
            'open': np.random.uniform(10, 20, 100),
            'high': np.random.uniform(15, 25, 100),
            'low': np.random.uniform(8, 18, 100),
            'close': np.random.uniform(10, 20, 100),
            'volume': np.random.randint(1000000, 10000000, 100),
            'amount': np.random.uniform(10000000, 100000000, 100)
        })
        
        # 模拟实时数据
        mock_spot.return_value = pd.DataFrame({
            'code': ['000001', '000002', '600036'],
            'name': ['平安银行', '万科A', '招商银行'],
            'price': [15.68, 18.45, 42.15],
            'change': [0.25, -0.32, 1.05],
            'change_pct': [1.62, -1.71, 2.55],
            'volume': [5000000, 3000000, 8000000],
            'amount': [78400000, 55350000, 337200000]
        })
        
        # 模拟板块数据
        mock_board.return_value = pd.DataFrame({
            'name': ['银行', '房地产', '食品饮料', '电子', '医药生物'],
            'change_pct': [2.1, -1.5, 3.2, 4.8, -0.8],
            'stocks_count': [42, 156, 89, 234, 178]
        })
        
        yield {
            'hist': mock_hist,
            'spot': mock_spot,
            'board': mock_board
        }

@pytest.fixture
def sample_stock_data():
    """示例股票数据"""
    dates = pd.date_range('2024-01-01', periods=30, freq='D')
    base_price = 15.0
    
    data = []
    for i, date in enumerate(dates):
        price_change = np.random.normal(0, 0.02)  # 2%的日波动
        price = base_price * (1 + price_change)
        
        data.append({
            'date': date.strftime('%Y-%m-%d'),
            'open': price * np.random.uniform(0.98, 1.02),
            'high': price * np.random.uniform(1.01, 1.05),
            'low': price * np.random.uniform(0.95, 0.99),
            'close': price,
            'volume': np.random.randint(1000000, 5000000),
            'amount': price * np.random.randint(1000000, 5000000)
        })
        
        base_price = price
    
    return data

@pytest.fixture
def sample_market_data():
    """示例市场数据"""
    return {
        "timestamp": datetime.now().isoformat(),
        "source": "test",
        "indices": [
            {
                "code": "000001",
                "name": "上证指数",
                "value": 3200.15,
                "change": 25.8,
                "change_pct": 0.81
            },
            {
                "code": "399001",
                "name": "深证成指",
                "value": 10500.32,
                "change": -15.6,
                "change_pct": -0.15
            }
        ],
        "sectors": [
            {
                "name": "银行",
                "change_pct": 2.1,
                "stocks_count": 42
            },
            {
                "name": "房地产",
                "change_pct": -1.5,
                "stocks_count": 156
            }
        ],
        "market_summary": {
            "total_stocks": 4500,
            "up_stocks": 2700,
            "down_stocks": 1500,
            "flat_stocks": 300,
            "up_ratio": 0.6,
            "total_volume": 850000000000,
            "total_amount": 1200000000000
        }
    }

@pytest.fixture
def data_source_manager(test_config, mock_akshare):
    """数据源管理器fixture"""
    return DataSourceManager(test_config["data_sources"])

@pytest.fixture
def cache_manager(test_config):
    """缓存管理器fixture"""
    return CacheManager(test_config["cache"])

@pytest.fixture
def network_adapter(test_config):
    """网络适配器fixture"""
    return NetworkAdapter(test_config["network"])

@pytest.fixture
def dash_app(test_config):
    """Dash应用fixture"""
    return DashApp(test_config)

@pytest.fixture
def mock_time():
    """模拟时间fixture"""
    fixed_time = datetime(2024, 1, 15, 10, 30, 0)
    with patch('datetime.datetime') as mock_dt:
        mock_dt.now.return_value = fixed_time
        mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)
        yield fixed_time

@pytest.fixture
def performance_monitor():
    """性能监控fixture"""
    class PerformanceMonitor:
        def __init__(self):
            self.start_time = None
            self.end_time = None
            self.memory_usage = []
        
        def start(self):
            self.start_time = datetime.now()
            return self
        
        def stop(self):
            self.end_time = datetime.now()
            return self
        
        def get_duration(self):
            if self.start_time and self.end_time:
                return (self.end_time - self.start_time).total_seconds()
            return None
        
        def record_memory(self, usage):
            self.memory_usage.append(usage)
    
    return PerformanceMonitor()

@pytest.fixture
def error_simulator():
    """错误模拟器fixture"""
    class ErrorSimulator:
        def __init__(self):
            self.network_error = False
            self.timeout_error = False
            self.data_error = False
        
        def simulate_network_error(self):
            self.network_error = True
        
        def simulate_timeout_error(self):
            self.timeout_error = True
        
        def simulate_data_error(self):
            self.data_error = True
        
        def reset(self):
            self.network_error = False
            self.timeout_error = False
            self.data_error = False
    
    return ErrorSimulator()

# 测试标记
def pytest_configure(config):
    """配置pytest标记"""
    config.addinivalue_line(
        "markers", "unit: 单元测试"
    )
    config.addinivalue_line(
        "markers", "integration: 集成测试"
    )
    config.addinivalue_line(
        "markers", "functional: 功能测试"
    )
    config.addinivalue_line(
        "markers", "performance: 性能测试"
    )
    config.addinivalue_line(
        "markers", "api: API测试"
    )
    config.addinivalue_line(
        "markers", "slow: 慢速测试"
    )

# 测试收集钩子
def pytest_collection_modifyitems(config, items):
    """修改测试收集"""
    for item in items:
        # 为慢速测试添加标记
        if "performance" in item.keywords or "api" in item.keywords:
            item.add_marker(pytest.mark.slow)

# 测试报告钩子
def pytest_html_report_title(report):
    """自定义HTML报告标题"""
    report.title = "A股数据可视化平台测试报告"

def pytest_html_results_summary(prefix, summary, postfix):
    """自定义HTML报告摘要"""
    prefix.extend([
        "<h2>测试环境信息</h2>",
        f"<p>Python版本: {sys.version}</p>",
        f"<p>测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>",
        f"<p>项目版本: {TEST_CONFIG['app']['version']}</p>"
    ])

# 测试数据生成器
class TestDataGenerator:
    """测试数据生成器"""
    
    @staticmethod
    def generate_stock_history(symbol: str, days: int = 100) -> list:
        """生成股票历史数据"""
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        base_price = np.random.uniform(10, 50)
        
        data = []
        for date in dates:
            # 模拟价格随机游走
            change = np.random.normal(0, 0.02)
            base_price *= (1 + change)
            
            open_price = base_price * np.random.uniform(0.98, 1.02)
            high_price = max(open_price, base_price) * np.random.uniform(1.0, 1.03)
            low_price = min(open_price, base_price) * np.random.uniform(0.97, 1.0)
            
            data.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(base_price, 2),
                'volume': np.random.randint(1000000, 10000000),
                'amount': round(base_price * np.random.randint(1000000, 10000000), 2)
            })
        
        return data
    
    @staticmethod
    def generate_realtime_data(symbols: list) -> list:
        """生成实时数据"""
        data = []
        for symbol in symbols:
            price = np.random.uniform(10, 50)
            change = np.random.uniform(-2, 2)
            
            data.append({
                'symbol': symbol,
                'name': f'股票{symbol}',
                'price': round(price, 2),
                'change': round(change, 2),
                'change_pct': round(change / price * 100, 2),
                'volume': np.random.randint(1000000, 10000000),
                'amount': round(price * np.random.randint(1000000, 10000000), 2),
                'timestamp': datetime.now().isoformat()
            })
        
        return data

# 全局测试数据生成器实例
test_data_generator = TestDataGenerator()
