# -*- coding: utf-8 -*-
"""
侧边栏组件 - 基础侧边栏组件
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class SidebarComponent:
    """侧边栏组件管理器"""
    
    def __init__(self):
        """初始化侧边栏组件"""
        self.logger = logger
        
    def create_sidebar(
        self,
        menu_items: Optional[List[Dict]] = None,
        collapsed: bool = False,
        width: str = "250px",
        collapsed_width: str = "60px",
        className: str = ""
    ) -> html.Div:
        """
        创建侧边栏
        
        Args:
            menu_items: 菜单项目列表
            collapsed: 是否默认折叠
            width: 展开时宽度
            collapsed_width: 折叠时宽度
            className: 额外CSS类名
            
        Returns:
            侧边栏组件
        """
        if menu_items is None:
            menu_items = [
                {
                    "id": "dashboard",
                    "text": "仪表板",
                    "icon": "fas fa-tachometer-alt",
                    "href": "/"
                },
                {
                    "id": "market",
                    "text": "市场概览",
                    "icon": "fas fa-chart-line",
                    "href": "/market"
                },
                {
                    "id": "stock",
                    "text": "股票分析",
                    "icon": "fas fa-search",
                    "href": "/stock"
                },
                {
                    "id": "comparison",
                    "text": "股票对比",
                    "icon": "fas fa-balance-scale",
                    "href": "/comparison"
                },
                {
                    "id": "sector",
                    "text": "板块分析",
                    "icon": "fas fa-layer-group",
                    "href": "/sector"
                },
                {
                    "id": "monitor",
                    "text": "监控预警",
                    "icon": "fas fa-bell",
                    "href": "/monitor"
                }
            ]
        
        # 折叠按钮
        toggle_button = html.Div([
            dbc.Button(
                html.I(className="fas fa-bars"),
                id="sidebar-toggle",
                color="link",
                className="text-white p-2"
            )
        ], className="sidebar-toggle")
        
        # 菜单项目
        menu_components = []
        for item in menu_items:
            menu_components.append(
                self._create_menu_item(item, collapsed)
            )
        
        # 侧边栏内容
        sidebar_content = [
            toggle_button,
            html.Hr(className="sidebar-divider"),
            html.Nav(menu_components, className="sidebar-nav")
        ]
        
        sidebar_style = {
            "width": collapsed_width if collapsed else width,
            "minHeight": "100vh",
            "backgroundColor": "#343a40",
            "color": "white",
            "transition": "width 0.3s ease",
            "position": "fixed",
            "top": "0",
            "left": "0",
            "zIndex": "1000",
            "overflowX": "hidden"
        }
        
        return html.Div(
            sidebar_content,
            id="sidebar",
            className=f"sidebar {'collapsed' if collapsed else 'expanded'} {className}",
            style=sidebar_style
        )
    
    def _create_menu_item(self, item: Dict, collapsed: bool = False) -> html.Div:
        """创建菜单项目"""
        icon = html.I(className=f"{item.get('icon', 'fas fa-circle')} me-2")
        text = html.Span(item.get('text', ''), className="menu-text")
        
        if item.get('children'):
            # 有子菜单的项目
            return self._create_submenu_item(item, collapsed)
        else:
            # 普通菜单项目
            return html.Div([
                dcc.Link([
                    icon,
                    text if not collapsed else ""
                ], href=item.get('href', '#'), className="menu-link")
            ], className="menu-item")
    
    def _create_submenu_item(self, item: Dict, collapsed: bool = False) -> html.Div:
        """创建子菜单项目"""
        icon = html.I(className=f"{item.get('icon', 'fas fa-folder')} me-2")
        text = html.Span(item.get('text', ''), className="menu-text")
        arrow = html.I(className="fas fa-chevron-down ms-auto submenu-arrow")
        
        # 主菜单项
        main_item = html.Div([
            icon,
            text if not collapsed else "",
            arrow if not collapsed else ""
        ], className="menu-link submenu-toggle", id=f"submenu-{item.get('id', '')}")
        
        # 子菜单项
        submenu_items = []
        for child in item.get('children', []):
            submenu_items.append(
                html.Div([
                    dcc.Link([
                        html.I(className=f"{child.get('icon', 'fas fa-circle')} me-2"),
                        html.Span(child.get('text', ''))
                    ], href=child.get('href', '#'), className="submenu-link")
                ], className="submenu-item")
            )
        
        submenu = html.Div(
            submenu_items,
            className="submenu",
            style={"display": "none" if collapsed else "block"}
        )
        
        return html.Div([
            main_item,
            submenu
        ], className="menu-item has-submenu")
    
    def create_mini_sidebar(
        self,
        quick_actions: Optional[List[Dict]] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建迷你侧边栏
        
        Args:
            quick_actions: 快速操作列表
            className: 额外CSS类名
            
        Returns:
            迷你侧边栏组件
        """
        if quick_actions is None:
            quick_actions = [
                {"icon": "fas fa-home", "href": "/", "tooltip": "首页"},
                {"icon": "fas fa-chart-line", "href": "/market", "tooltip": "市场"},
                {"icon": "fas fa-search", "href": "/stock", "tooltip": "股票"},
                {"icon": "fas fa-bell", "href": "/monitor", "tooltip": "监控"}
            ]
        
        action_buttons = []
        for action in quick_actions:
            action_buttons.append(
                dbc.Button(
                    html.I(className=action.get('icon', 'fas fa-circle')),
                    href=action.get('href', '#'),
                    color="link",
                    className="text-white p-2 mb-2",
                    title=action.get('tooltip', ''),
                    size="sm"
                )
            )
        
        return html.Div(
            action_buttons,
            className=f"mini-sidebar {className}",
            style={
                "width": "50px",
                "minHeight": "100vh",
                "backgroundColor": "#495057",
                "position": "fixed",
                "top": "0",
                "left": "0",
                "zIndex": "999",
                "display": "flex",
                "flexDirection": "column",
                "alignItems": "center",
                "paddingTop": "1rem"
            }
        )
    
    def create_floating_sidebar(
        self,
        content: Any,
        position: str = "left",
        width: str = "300px",
        className: str = ""
    ) -> html.Div:
        """
        创建浮动侧边栏
        
        Args:
            content: 侧边栏内容
            position: 位置 (left, right)
            width: 宽度
            className: 额外CSS类名
            
        Returns:
            浮动侧边栏组件
        """
        position_style = {
            "left": {"left": "0"},
            "right": {"right": "0"}
        }
        
        sidebar_style = {
            "width": width,
            "height": "100vh",
            "position": "fixed",
            "top": "0",
            "backgroundColor": "white",
            "boxShadow": "0 0 10px rgba(0,0,0,0.1)",
            "zIndex": "1050",
            "transform": "translateX(-100%)" if position == "left" else "translateX(100%)",
            "transition": "transform 0.3s ease",
            **position_style.get(position, {})
        }
        
        return html.Div([
            # 关闭按钮
            html.Div([
                dbc.Button(
                    html.I(className="fas fa-times"),
                    id="floating-sidebar-close",
                    color="link",
                    className="p-2"
                )
            ], className="text-end p-2"),
            
            # 内容区域
            html.Div(content, className="p-3")
        ], 
        id="floating-sidebar",
        className=f"floating-sidebar floating-sidebar-{position} {className}",
        style=sidebar_style)

# 创建全局实例
sidebar_component = SidebarComponent()

# 导出便捷函数
def create_sidebar(*args, **kwargs):
    """创建侧边栏的便捷函数"""
    return sidebar_component.create_sidebar(*args, **kwargs)

def create_mini_sidebar(*args, **kwargs):
    """创建迷你侧边栏的便捷函数"""
    return sidebar_component.create_mini_sidebar(*args, **kwargs)

def create_floating_sidebar(*args, **kwargs):
    """创建浮动侧边栏的便捷函数"""
    return sidebar_component.create_floating_sidebar(*args, **kwargs)
