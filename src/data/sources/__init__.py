"""
数据源管理模块
提供多数据源管理和智能切换功能
"""

from .manager import DataSourceManager
from .akshare_client import AKShareClient
from .tushare_client import TushareClient
from .eastmoney_client import EastMoneyClient
from .local_cache_client import LocalCacheClient

__all__ = [
    "DataSourceManager",
    "AKShareClient", 
    "TushareClient",
    "EastMoneyClient",
    "LocalCacheClient",
]
