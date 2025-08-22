# -*- coding: utf-8 -*-
"""
Web界面模块 - Dash应用和前端组件
提供现代化的Web用户界面和交互体验
"""

from .app import create_app, DashApp
from .layouts import BaseLayout, ResponsiveLayout
from .components import ChartComponents, ControlComponents
from .pages import (
    create_home_page, create_market_page, create_stock_page,
    create_comparison_page, create_sector_page, create_monitor_page
)

# 设计系统
from .design_system import (
    design_tokens, theme_system, icon_system, component_library,
    get_design_system_css
)

# 现代化组件
from .components.modern_navbar import modern_navbar
from .components.modern_sidebar import modern_sidebar
from .components.theme_switcher import theme_switcher
from .components.responsive_components import ResponsiveGrid, ResponsiveContainer
from .components.mobile_components import MobileDrawer, MobileBottomSheet

# 布局系统
from .layouts.modern_layout import modern_layout
from .layouts.responsive_layout import responsive_layout_manager

# 工具类
from .utils.theme_persistence import theme_persistence
from .utils.theme_applier import theme_applier

__all__ = [
    # 核心应用
    "create_app",
    "DashApp",

    # 布局系统
    "BaseLayout",
    "ResponsiveLayout",
    "modern_layout",
    "responsive_layout_manager",

    # 组件系统
    "ChartComponents",
    "ControlComponents",
    "modern_navbar",
    "modern_sidebar",
    "theme_switcher",
    "ResponsiveGrid",
    "ResponsiveContainer",
    "MobileDrawer",
    "MobileBottomSheet",

    # 页面
    "create_home_page",
    "create_market_page",
    "create_stock_page",
    "create_comparison_page",
    "create_sector_page",
    "create_monitor_page",

    # 设计系统
    "design_tokens",
    "theme_system",
    "icon_system",
    "component_library",
    "get_design_system_css",

    # 工具类
    "theme_persistence",
    "theme_applier",
]
