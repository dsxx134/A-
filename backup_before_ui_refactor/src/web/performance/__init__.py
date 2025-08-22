# -*- coding: utf-8 -*-
"""
前端性能优化模块 - 提升用户体验的性能优化功能
包括数据缓存、懒加载、组件优化等性能提升措施
"""

from .cache_manager import FrontendCacheManager
from .lazy_loading import LazyLoader
from .component_optimizer import ComponentOptimizer
from .data_prefetcher import DataPrefetcher

__all__ = [
    "FrontendCacheManager",
    "LazyLoader",
    "ComponentOptimizer",
    "DataPrefetcher",
]
