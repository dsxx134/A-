# -*- coding: utf-8 -*-
"""
数据层模块 V1.1
提供数据源管理、数据处理和数据验证功能
负责与AKShare API的真实数据交互，严格禁止Mock数据
"""

from .sources import *
from .processors import *
from .validators import *

__all__ = [
    # 数据源
    "DataSourceManager",
    "AKShareClient",
    "TushareClient",
    "EastMoneyClient",

    # 数据处理器
    "DataProcessor",
    "StockDataProcessor",
    "MarketDataProcessor",

    # 数据验证器
    "DataValidator",
    "StockDataValidator",
    "MarketDataValidator",
]
