# -*- coding: utf-8 -*-
"""
现代化导航栏组件 - 响应式、主题感知的导航栏
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback

from ..design_system import (
    design_tokens, theme_system, icon_system, component_library
)

logger = logging.getLogger(__name__)

class ModernNavbar:
    """现代化导航栏组件"""
    
    def __init__(self):
        """初始化导航栏组件"""
        self.theme_system = theme_system
        self.icon_system = icon_system
        self.component_library = component_library
        
    def create_navbar(
        self,
        brand_name: str = "A股数据可视化平台",
        brand_logo: Optional[str] = None,
        nav_items: Optional[List[Dict[str, Any]]] = None,
        show_theme_toggle: bool = True,
        show_user_menu: bool = True,
        show_search: bool = True,
        sticky: bool = True,
        className: str = ""
    ) -> dbc.Navbar:
        """
        创建现代化导航栏
        
        Args:
            brand_name: 品牌名称
            brand_logo: 品牌Logo URL
            nav_items: 导航项列表
            show_theme_toggle: 是否显示主题切换
            show_user_menu: 是否显示用户菜单
            show_search: 是否显示搜索框
            sticky: 是否固定在顶部
            className: 额外CSS类名
            
        Returns:
            导航栏组件
        """
        # 默认导航项
        if nav_items is None:
            nav_items = [
                {
                    "label": "首页",
                    "href": "/",
                    "icon": "home",
                    "active": True
                },
                {
                    "label": "数据分析",
                    "href": "/analysis",
                    "icon": "chart_line",
                    "dropdown": [
                        {"label": "技术指标", "href": "/analysis/indicators"},
                        {"label": "K线图表", "href": "/analysis/candlestick"},
                        {"label": "量价分析", "href": "/analysis/volume"}
                    ]
                },
                {
                    "label": "策略回测",
                    "href": "/backtest",
                    "icon": "backtest"
                },
                {
                    "label": "数据导出",
                    "href": "/export",
                    "icon": "export"
                }
            ]
        
        # 构建品牌区域
        brand_content = self._create_brand_section(brand_name, brand_logo)
        
        # 构建导航项
        nav_content = self._create_nav_items(nav_items)
        
        # 构建右侧工具栏
        toolbar_content = self._create_toolbar(
            show_search, show_theme_toggle, show_user_menu
        )
        
        # 构建移动端菜单切换按钮
        mobile_toggle = dbc.NavbarToggler(id="navbar-toggler", n_clicks=0)
        
        # 构建导航栏
        navbar_style = {
            "backgroundColor": "var(--theme-surface-primary)",
            "borderBottom": f"1px solid var(--theme-border-primary)",
            "boxShadow": design_tokens.shadows.sm,
            "transition": design_tokens.transitions.all,
            "zIndex": design_tokens.z_index.sticky
        }
        
        if sticky:
            navbar_style["position"] = "sticky"
            navbar_style["top"] = "0"
        
        navbar = dbc.Navbar(
            dbc.Container([
                # 品牌区域
                brand_content,
                
                # 移动端切换按钮
                mobile_toggle,
                
                # 可折叠内容
                dbc.Collapse([
                    dbc.Row([
                        # 导航项
                        dbc.Col(nav_content, width="auto", className="me-auto"),
                        
                        # 工具栏
                        dbc.Col(toolbar_content, width="auto")
                    ], align="center", className="w-100")
                ], id="navbar-collapse", is_open=False, navbar=True)
            ], fluid=True),
            style=navbar_style,
            className=f"modern-navbar {className}",
            color="light",
            light=True
        )
        
        return navbar
    
    def _create_brand_section(self, brand_name: str, brand_logo: Optional[str]) -> dbc.NavbarBrand:
        """创建品牌区域"""
        brand_content = []
        
        if brand_logo:
            brand_content.append(
                html.Img(
                    src=brand_logo,
                    height="32px",
                    className="me-2"
                )
            )
        else:
            # 使用图标作为默认Logo
            brand_content.append(
                self.icon_system.get_icon(
                    "chart_line",
                    size="lg",
                    color=design_tokens.colors.primary_500,
                    className="me-2"
                )
            )
        
        brand_content.append(
            html.Span(brand_name, style={
                "fontSize": design_tokens.typography.font_size_lg,
                "fontWeight": design_tokens.typography.font_weight_semibold,
                "color": "var(--theme-text-primary)"
            })
        )
        
        return dbc.NavbarBrand(
            brand_content,
            href="/",
            style={
                "textDecoration": "none",
                "transition": design_tokens.transitions.colors
            },
            className="d-flex align-items-center"
        )
    
    def _create_nav_items(self, nav_items: List[Dict[str, Any]]) -> dbc.Nav:
        """创建导航项"""
        nav_links = []
        
        for item in nav_items:
            if "dropdown" in item:
                # 下拉菜单项
                dropdown_items = []
                for dropdown_item in item["dropdown"]:
                    dropdown_items.append(
                        dbc.DropdownMenuItem(
                            [
                                self.icon_system.get_icon(
                                    dropdown_item.get("icon", "circle"),
                                    size="sm",
                                    className="me-2"
                                ) if dropdown_item.get("icon") else None,
                                dropdown_item["label"]
                            ],
                            href=dropdown_item["href"],
                            style={"fontSize": design_tokens.typography.font_size_sm}
                        )
                    )
                
                nav_links.append(
                    dbc.DropdownMenu(
                        children=dropdown_items,
                        nav=True,
                        in_navbar=True,
                        label=[
                            self.icon_system.get_icon(
                                item.get("icon", "menu"),
                                size="sm",
                                className="me-1"
                            ) if item.get("icon") else None,
                            item["label"]
                        ],
                        style={
                            "fontSize": design_tokens.typography.font_size_base,
                            "fontWeight": design_tokens.typography.font_weight_medium
                        }
                    )
                )
            else:
                # 普通链接项
                link_style = {
                    "color": "var(--theme-text-primary)",
                    "textDecoration": "none",
                    "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px",
                    "borderRadius": design_tokens.border_radius.md,
                    "transition": design_tokens.transitions.all,
                    "fontSize": design_tokens.typography.font_size_base,
                    "fontWeight": design_tokens.typography.font_weight_medium
                }
                
                if item.get("active"):
                    link_style.update({
                        "backgroundColor": "var(--theme-surface-active)",
                        "color": "var(--theme-brand-primary)"
                    })
                
                nav_links.append(
                    dbc.NavItem(
                        dbc.NavLink(
                            [
                                self.icon_system.get_icon(
                                    item.get("icon", "circle"),
                                    size="sm",
                                    className="me-1"
                                ) if item.get("icon") else None,
                                item["label"]
                            ],
                            href=item["href"],
                            style=link_style,
                            className="modern-nav-link"
                        )
                    )
                )
        
        return dbc.Nav(nav_links, navbar=True, className="me-auto")
    
    def _create_toolbar(
        self,
        show_search: bool,
        show_theme_toggle: bool,
        show_user_menu: bool
    ) -> html.Div:
        """创建工具栏"""
        toolbar_items = []
        
        # 搜索框
        if show_search:
            search_input = dbc.InputGroup([
                dbc.Input(
                    id="navbar-search-input",
                    placeholder="搜索股票代码...",
                    size="sm",
                    style={
                        "borderRadius": design_tokens.border_radius.full,
                        "border": f"1px solid var(--theme-border-primary)",
                        "backgroundColor": "var(--theme-surface-secondary)"
                    }
                ),
                dbc.Button(
                    self.icon_system.get_icon("search", size="sm"),
                    id="navbar-search-button",
                    color="primary",
                    size="sm",
                    style={"borderRadius": design_tokens.border_radius.full}
                )
            ], size="sm", className="me-3 d-none d-md-flex")
            
            toolbar_items.append(search_input)
        
        # 主题切换
        if show_theme_toggle:
            theme_toggle = dbc.DropdownMenu([
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("sun", size="sm", className="me-2"),
                        "明亮主题"
                    ],
                    id="theme-light",
                    n_clicks=0
                ),
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("moon", size="sm", className="me-2"),
                        "暗黑主题"
                    ],
                    id="theme-dark",
                    n_clicks=0
                ),
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("palette", size="sm", className="me-2"),
                        "蓝色主题"
                    ],
                    id="theme-blue",
                    n_clicks=0
                )
            ], 
            label=self.icon_system.get_icon("palette", size="sm"),
            color="light",
            size="sm",
            className="me-2",
            toggle_style={
                "border": "none",
                "backgroundColor": "transparent",
                "color": "var(--theme-text-primary)"
            })
            
            toolbar_items.append(theme_toggle)
        
        # 通知按钮
        notification_button = dbc.Button(
            [
                self.icon_system.get_icon("notification", size="sm"),
                dbc.Badge("3", color="danger", pill=True, className="position-absolute top-0 start-100 translate-middle")
            ],
            id="navbar-notifications",
            color="light",
            size="sm",
            className="me-2 position-relative",
            style={
                "border": "none",
                "backgroundColor": "transparent",
                "color": "var(--theme-text-primary)"
            }
        )
        toolbar_items.append(notification_button)
        
        # 用户菜单
        if show_user_menu:
            user_menu = dbc.DropdownMenu([
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("user", size="sm", className="me-2"),
                        "个人资料"
                    ],
                    href="/profile"
                ),
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("settings", size="sm", className="me-2"),
                        "设置"
                    ],
                    href="/settings"
                ),
                dbc.DropdownMenuItem(divider=True),
                dbc.DropdownMenuItem(
                    [
                        self.icon_system.get_icon("logout", size="sm", className="me-2"),
                        "退出登录"
                    ],
                    id="navbar-logout"
                )
            ],
            label=[
                html.Img(
                    src="/assets/images/default-avatar.png",
                    className="rounded-circle me-1",
                    style={"width": "24px", "height": "24px"}
                ),
                "用户"
            ],
            color="light",
            size="sm",
            toggle_style={
                "border": "none",
                "backgroundColor": "transparent",
                "color": "var(--theme-text-primary)"
            })
            
            toolbar_items.append(user_menu)
        
        return html.Div(
            toolbar_items,
            className="d-flex align-items-center"
        )
    
    def register_callbacks(self, app):
        """注册导航栏回调函数"""
        
        @app.callback(
            Output("navbar-collapse", "is_open"),
            [Input("navbar-toggler", "n_clicks")],
            [State("navbar-collapse", "is_open")]
        )
        def toggle_navbar_collapse(n_clicks, is_open):
            """切换移动端导航栏折叠状态"""
            if n_clicks:
                return not is_open
            return is_open
        
        @app.callback(
            [Output("theme-store", "data", allow_duplicate=True)],
            [Input("theme-light", "n_clicks"),
             Input("theme-dark", "n_clicks"),
             Input("theme-blue", "n_clicks")],
            prevent_initial_call=True
        )
        def change_theme(light_clicks, dark_clicks, blue_clicks):
            """切换主题"""
            ctx = callback_context
            if not ctx.triggered:
                return [theme_system.current_theme]
            
            button_id = ctx.triggered[0]["prop_id"].split(".")[0]
            
            theme_map = {
                "theme-light": "light",
                "theme-dark": "dark",
                "theme-blue": "blue"
            }
            
            new_theme = theme_map.get(button_id, "light")
            theme_system.set_theme(new_theme)
            
            return [new_theme]


# 全局导航栏实例
modern_navbar = ModernNavbar()
