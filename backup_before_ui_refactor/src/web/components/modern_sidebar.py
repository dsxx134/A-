# -*- coding: utf-8 -*-
"""
现代化侧边栏组件 - 可折叠、响应式的侧边栏导航
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback

from ..design_system import (
    design_tokens, theme_system, icon_system, component_library
)

logger = logging.getLogger(__name__)

class ModernSidebar:
    """现代化侧边栏组件"""
    
    def __init__(self):
        """初始化侧边栏组件"""
        self.theme_system = theme_system
        self.icon_system = icon_system
        self.component_library = component_library
        
    def create_sidebar(
        self,
        nav_items: Optional[List[Dict[str, Any]]] = None,
        collapsed: bool = False,
        show_footer: bool = True,
        width: str = "280px",
        collapsed_width: str = "64px",
        className: str = ""
    ) -> html.Div:
        """
        创建现代化侧边栏
        
        Args:
            nav_items: 导航项列表
            collapsed: 是否默认折叠
            show_footer: 是否显示底部信息
            width: 展开时宽度
            collapsed_width: 折叠时宽度
            className: 额外CSS类名
            
        Returns:
            侧边栏组件
        """
        # 默认导航项
        if nav_items is None:
            nav_items = [
                {
                    "label": "仪表板",
                    "href": "/",
                    "icon": "dashboard",
                    "active": True
                },
                {
                    "label": "数据分析",
                    "icon": "chart_line",
                    "children": [
                        {"label": "技术指标", "href": "/analysis/indicators", "icon": "chart_bar"},
                        {"label": "K线图表", "href": "/analysis/candlestick", "icon": "chart_area"},
                        {"label": "量价分析", "href": "/analysis/volume", "icon": "trending_up"}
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
                },
                {
                    "label": "设置",
                    "icon": "settings",
                    "children": [
                        {"label": "系统设置", "href": "/settings/system", "icon": "gear"},
                        {"label": "用户设置", "href": "/settings/user", "icon": "user"},
                        {"label": "数据源", "href": "/settings/datasource", "icon": "database"}
                    ]
                }
            ]
        
        # 构建侧边栏样式
        sidebar_style = {
            "position": "fixed",
            "top": "0",
            "left": "0",
            "height": "100vh",
            "width": collapsed_width if collapsed else width,
            "backgroundColor": "var(--theme-surface-secondary)",
            "borderRight": f"1px solid var(--theme-border-primary)",
            "transition": f"width {design_tokens.transitions.duration_normal} {design_tokens.transitions.ease_in_out}",
            "zIndex": design_tokens.z_index.docked,
            "overflow": "hidden"
        }
        
        # 构建头部
        header_content = self._create_sidebar_header(collapsed)
        
        # 构建导航内容
        nav_content = self._create_sidebar_nav(nav_items, collapsed)
        
        # 构建底部
        footer_content = self._create_sidebar_footer(collapsed) if show_footer else None
        
        sidebar_children = [header_content, nav_content]
        if footer_content:
            sidebar_children.append(footer_content)
        
        return html.Div(
            sidebar_children,
            id="modern-sidebar",
            style=sidebar_style,
            className=f"modern-sidebar {'collapsed' if collapsed else 'expanded'} {className}"
        )
    
    def _create_sidebar_header(self, collapsed: bool) -> html.Div:
        """创建侧边栏头部"""
        if collapsed:
            # 折叠状态只显示图标
            header_content = html.Div([
                self.icon_system.get_icon(
                    "chart_line",
                    size="lg",
                    color=design_tokens.colors.primary_500
                )
            ], className="text-center py-3")
        else:
            # 展开状态显示完整品牌信息
            header_content = html.Div([
                html.Div([
                    self.icon_system.get_icon(
                        "chart_line",
                        size="lg",
                        color=design_tokens.colors.primary_500,
                        className="me-2"
                    ),
                    html.Span("A股数据平台", style={
                        "fontSize": design_tokens.typography.font_size_lg,
                        "fontWeight": design_tokens.typography.font_weight_semibold,
                        "color": "var(--theme-text-primary)"
                    })
                ], className="d-flex align-items-center"),
                
                html.Small("专业股票分析工具", style={
                    "color": "var(--theme-text-tertiary)",
                    "fontSize": design_tokens.typography.font_size_xs
                })
            ], className="p-3 border-bottom", style={
                "borderColor": "var(--theme-border-primary)"
            })
        
        # 折叠切换按钮
        toggle_button = dbc.Button(
            self.icon_system.get_icon(
                "chevron_left" if not collapsed else "chevron_right",
                size="sm"
            ),
            id="sidebar-toggle",
            color="light",
            size="sm",
            className="position-absolute",
            style={
                "top": "16px",
                "right": "-12px",
                "width": "24px",
                "height": "24px",
                "borderRadius": "50%",
                "border": f"1px solid var(--theme-border-primary)",
                "backgroundColor": "var(--theme-surface-primary)",
                "color": "var(--theme-text-secondary)",
                "zIndex": design_tokens.z_index.dropdown
            }
        )
        
        return html.Div([
            header_content,
            toggle_button
        ], className="position-relative")
    
    def _create_sidebar_nav(self, nav_items: List[Dict[str, Any]], collapsed: bool) -> html.Div:
        """创建侧边栏导航"""
        nav_children = []
        
        for item in nav_items:
            nav_children.append(self._create_nav_item(item, collapsed))
        
        return html.Div(
            nav_children,
            className="flex-grow-1 overflow-auto",
            style={"padding": f"{design_tokens.spacing.sm}px 0"}
        )
    
    def _create_nav_item(self, item: Dict[str, Any], collapsed: bool) -> html.Div:
        """创建单个导航项"""
        has_children = "children" in item and item["children"]
        is_active = item.get("active", False)
        
        # 基础样式
        item_style = {
            "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px",
            "margin": f"0 {design_tokens.spacing.xs}px",
            "borderRadius": design_tokens.border_radius.md,
            "transition": design_tokens.transitions.all,
            "cursor": "pointer",
            "color": "var(--theme-text-primary)",
            "textDecoration": "none"
        }
        
        if is_active:
            item_style.update({
                "backgroundColor": "var(--theme-surface-active)",
                "color": "var(--theme-brand-primary)"
            })
        
        # 构建主项内容
        main_content = []
        
        # 图标
        if item.get("icon"):
            main_content.append(
                self.icon_system.get_icon(
                    item["icon"],
                    size="sm",
                    className="me-2" if not collapsed else "",
                    color="currentColor"
                )
            )
        
        # 标签（折叠时隐藏）
        if not collapsed:
            main_content.append(
                html.Span(item["label"], style={
                    "fontSize": design_tokens.typography.font_size_sm,
                    "fontWeight": design_tokens.typography.font_weight_medium
                })
            )
            
            # 展开/折叠图标（有子项时）
            if has_children:
                main_content.append(
                    self.icon_system.get_icon(
                        "chevron_down",
                        size="xs",
                        className="ms-auto nav-item-chevron"
                    )
                )
        
        # 主项元素
        if item.get("href") and not has_children:
            # 直接链接
            main_item = html.A(
                main_content,
                href=item["href"],
                style=item_style,
                className="d-flex align-items-center nav-item-link"
            )
        else:
            # 可展开项或纯展示项
            main_item = html.Div(
                main_content,
                style=item_style,
                className=f"d-flex align-items-center nav-item {'nav-item-expandable' if has_children else ''}",
                id=f"nav-item-{item['label'].replace(' ', '-').lower()}" if has_children else None
            )
        
        # 构建完整项
        nav_item_children = [main_item]
        
        # 子项（折叠时隐藏）
        if has_children and not collapsed:
            children_content = []
            for child in item["children"]:
                child_style = {
                    "padding": f"{design_tokens.spacing.xs}px {design_tokens.spacing.lg}px",
                    "margin": f"0 {design_tokens.spacing.md}px",
                    "borderRadius": design_tokens.border_radius.sm,
                    "transition": design_tokens.transitions.all,
                    "color": "var(--theme-text-secondary)",
                    "textDecoration": "none",
                    "fontSize": design_tokens.typography.font_size_xs
                }
                
                child_content = []
                if child.get("icon"):
                    child_content.append(
                        self.icon_system.get_icon(
                            child["icon"],
                            size="xs",
                            className="me-2",
                            color="currentColor"
                        )
                    )
                child_content.append(child["label"])
                
                children_content.append(
                    html.A(
                        child_content,
                        href=child["href"],
                        style=child_style,
                        className="d-flex align-items-center nav-child-link"
                    )
                )
            
            nav_item_children.append(
                html.Div(
                    children_content,
                    className="nav-children",
                    style={"marginTop": f"{design_tokens.spacing.xs}px"}
                )
            )
        
        return html.Div(
            nav_item_children,
            className="nav-item-container mb-1"
        )
    
    def _create_sidebar_footer(self, collapsed: bool) -> html.Div:
        """创建侧边栏底部"""
        if collapsed:
            # 折叠状态只显示版本图标
            footer_content = html.Div([
                self.icon_system.get_icon(
                    "info",
                    size="sm",
                    color="var(--theme-text-tertiary)"
                )
            ], className="text-center py-2")
        else:
            # 展开状态显示完整信息
            footer_content = html.Div([
                html.Div([
                    html.Small("版本 1.0.0", style={
                        "color": "var(--theme-text-tertiary)",
                        "fontSize": design_tokens.typography.font_size_xs
                    }),
                    html.Br(),
                    html.Small("© 2024 A股数据平台", style={
                        "color": "var(--theme-text-tertiary)",
                        "fontSize": design_tokens.typography.font_size_xs
                    })
                ])
            ], className="p-3 border-top", style={
                "borderColor": "var(--theme-border-primary)"
            })
        
        return footer_content
    
    def register_callbacks(self, app):
        """注册侧边栏回调函数"""
        
        @app.callback(
            [Output("modern-sidebar", "style"),
             Output("sidebar-toggle", "children")],
            [Input("sidebar-toggle", "n_clicks")],
            [State("modern-sidebar", "className")]
        )
        def toggle_sidebar(n_clicks, current_class):
            """切换侧边栏折叠状态"""
            if n_clicks is None:
                n_clicks = 0
            
            collapsed = n_clicks % 2 == 1
            
            # 更新样式
            new_style = {
                "position": "fixed",
                "top": "0",
                "left": "0",
                "height": "100vh",
                "width": "64px" if collapsed else "280px",
                "backgroundColor": "var(--theme-surface-secondary)",
                "borderRight": f"1px solid var(--theme-border-primary)",
                "transition": f"width {design_tokens.transitions.duration_normal} {design_tokens.transitions.ease_in_out}",
                "zIndex": design_tokens.z_index.docked,
                "overflow": "hidden"
            }
            
            # 更新按钮图标
            new_icon = self.icon_system.get_icon(
                "chevron_right" if collapsed else "chevron_left",
                size="sm"
            )
            
            return new_style, new_icon


# 全局侧边栏实例
modern_sidebar = ModernSidebar()
