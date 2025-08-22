# -*- coding: utf-8 -*-
"""
导航栏组件 - 基础导航栏组件
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class NavbarComponent:
    """导航栏组件管理器"""
    
    def __init__(self):
        """初始化导航栏组件"""
        self.logger = logger
        
    def create_navbar(
        self,
        brand_text: str = "A股数据可视化平台",
        brand_href: str = "/",
        nav_items: Optional[List[Dict]] = None,
        color: str = "primary",
        dark: bool = True,
        sticky: str = "top",
        className: str = ""
    ) -> dbc.Navbar:
        """
        创建导航栏
        
        Args:
            brand_text: 品牌文字
            brand_href: 品牌链接
            nav_items: 导航项目列表
            color: 颜色主题
            dark: 是否为深色主题
            sticky: 粘性定位 (top, bottom, None)
            className: 额外CSS类名
            
        Returns:
            导航栏组件
        """
        if nav_items is None:
            nav_items = [
                {"text": "首页", "href": "/", "icon": "fas fa-home"},
                {"text": "市场", "href": "/market", "icon": "fas fa-chart-line"},
                {"text": "股票", "href": "/stock", "icon": "fas fa-search"},
                {"text": "对比", "href": "/comparison", "icon": "fas fa-balance-scale"},
                {"text": "监控", "href": "/monitor", "icon": "fas fa-bell"}
            ]
        
        # 品牌区域
        brand = dbc.NavbarBrand([
            html.I(className="fas fa-chart-line me-2"),
            brand_text
        ], href=brand_href, className="fw-bold")
        
        # 导航项目
        nav_links = []
        for item in nav_items:
            nav_links.append(
                dbc.NavItem(
                    dbc.NavLink([
                        html.I(className=f"{item.get('icon', '')} me-1") if item.get('icon') else "",
                        item.get('text', '')
                    ], href=item.get('href', '#'), active="exact")
                )
            )
        
        # 用户菜单（可选）
        user_menu = dbc.DropdownMenu([
            dbc.DropdownMenuItem("设置", href="/settings"),
            dbc.DropdownMenuItem("帮助", href="/help"),
            dbc.DropdownMenuItem(divider=True),
            dbc.DropdownMenuItem("退出", href="/logout")
        ], label="用户", nav=True, className="ms-auto")
        
        # 构建导航栏
        navbar_content = dbc.Container([
            brand,
            dbc.NavbarToggler(id="navbar-toggler"),
            dbc.Collapse([
                dbc.Nav(nav_links + [user_menu], navbar=True, className="ms-auto")
            ], id="navbar-collapse", navbar=True)
        ], fluid=True)
        
        navbar_class = f"navbar-{sticky}" if sticky else ""
        navbar_class += f" {className}"
        
        return dbc.Navbar(
            navbar_content,
            color=color,
            dark=dark,
            className=navbar_class.strip()
        )
    
    def create_breadcrumb(
        self,
        items: List[Dict[str, str]],
        className: str = ""
    ) -> dbc.Breadcrumb:
        """
        创建面包屑导航
        
        Args:
            items: 面包屑项目列表 [{"text": "首页", "href": "/"}, ...]
            className: 额外CSS类名
            
        Returns:
            面包屑导航
        """
        breadcrumb_items = []
        
        for i, item in enumerate(items):
            is_active = i == len(items) - 1
            if is_active:
                breadcrumb_items.append(
                    html.Span(item.get("text", ""), className="breadcrumb-item active")
                )
            else:
                breadcrumb_items.append(
                    html.A(item.get("text", ""), href=item.get("href", "#"), className="breadcrumb-item")
                )
        
        return html.Nav([
            html.Ol(breadcrumb_items, className="breadcrumb")
        ], className=f"bg-light {className}", **{"aria-label": "breadcrumb"})
    
    def create_tab_navigation(
        self,
        tabs: List[Dict[str, str]],
        active_tab: str = "",
        className: str = ""
    ) -> dbc.Tabs:
        """
        创建标签页导航
        
        Args:
            tabs: 标签页列表 [{"id": "tab1", "label": "标签1"}, ...]
            active_tab: 当前激活的标签页ID
            className: 额外CSS类名
            
        Returns:
            标签页导航
        """
        tab_items = []
        
        for tab in tabs:
            tab_items.append(
                dbc.Tab(
                    label=tab.get("label", ""),
                    tab_id=tab.get("id", ""),
                    active_tab_style={"textTransform": "uppercase"}
                )
            )
        
        return dbc.Tabs(
            tab_items,
            id="navigation-tabs",
            active_tab=active_tab,
            className=className
        )

# 创建全局实例
navbar_component = NavbarComponent()

# 导出便捷函数
def create_navbar(*args, **kwargs):
    """创建导航栏的便捷函数"""
    return navbar_component.create_navbar(*args, **kwargs)

def create_breadcrumb(*args, **kwargs):
    """创建面包屑导航的便捷函数"""
    return navbar_component.create_breadcrumb(*args, **kwargs)

def create_tab_navigation(*args, **kwargs):
    """创建标签页导航的便捷函数"""
    return navbar_component.create_tab_navigation(*args, **kwargs)
