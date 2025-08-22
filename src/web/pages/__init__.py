# -*- coding: utf-8 -*-
"""
页面模块 - 各种功能页面的实现
提供完整的页面布局和交互逻辑
"""

from .home import create_home_page
from .market import create_market_page
from .stock import create_stock_page
from .comparison import create_comparison_page
from .sector import create_sector_page
from .monitor import create_monitor_page

__all__ = [
    "create_home_page",
    "create_market_page",
    "create_stock_page",
    "create_comparison_page",
    "create_sector_page",
    "create_monitor_page",
]
