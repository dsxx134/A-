"""
A股数据可视化平台 V1.1 - 核心模块
提供网络连接、缓存管理、异常处理等核心功能
"""

__version__ = "1.1.0"
__author__ = "A股数据可视化平台开发团队"

from .exceptions import *
from .network import *
from .cache import *

__all__ = [
    # 异常类
    "PlatformError",
    "NetworkError", 
    "DataError",
    "CacheError",
    "ConfigError",
    
    # 网络模块
    "NetworkAdapter",
    "ConnectionStrategy",
    
    # 缓存模块
    "CacheManager",
    "CacheConfig",
]
