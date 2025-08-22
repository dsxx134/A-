# -*- coding: utf-8 -*-
"""
基础布局系统 - 提供页面布局的基础框架和通用组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class BaseLayout:
    """基础布局管理器"""
    
    def __init__(self):
        """初始化基础布局管理器"""
        self.logger = logger
        
    def create_page_layout(
        self,
        content: Union[html.Div, List],
        title: str = "A股数据可视化平台",
        show_header: bool = True,
        show_footer: bool = True,
        fluid: bool = True,
        className: str = ""
    ) -> html.Div:
        """
        创建基础页面布局
        
        Args:
            content: 页面主要内容
            title: 页面标题
            show_header: 是否显示页头
            show_footer: 是否显示页脚
            fluid: 是否使用流式布局
            className: 额外CSS类名
            
        Returns:
            完整的页面布局
        """
        layout_children = []
        
        # 页头
        if show_header:
            layout_children.append(self._create_header(title))
        
        # 主要内容区域
        layout_children.append(
            dbc.Container(
                content,
                fluid=fluid,
                className="main-content py-4"
            )
        )
        
        # 页脚
        if show_footer:
            layout_children.append(self._create_footer())
        
        return html.Div(
            layout_children,
            id="base-layout",
            className=f"base-layout {className}",
            style={
                "minHeight": "100vh",
                "backgroundColor": "#f8f9fa",
                "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"
            }
        )
    
    def _create_header(self, title: str) -> html.Header:
        """创建页头"""
        return html.Header(
            dbc.Navbar(
                dbc.Container([
                    dbc.NavbarBrand(
                        html.Div([
                            html.I(className="fas fa-chart-line me-2"),
                            title
                        ]),
                        href="/",
                        className="fw-bold"
                    ),
                    dbc.Nav([
                        dbc.NavItem(dbc.NavLink("首页", href="/", active="exact")),
                        dbc.NavItem(dbc.NavLink("市场", href="/market", active="exact")),
                        dbc.NavItem(dbc.NavLink("股票", href="/stock", active="exact")),
                        dbc.NavItem(dbc.NavLink("对比", href="/comparison", active="exact")),
                    ], navbar=True)
                ], fluid=True),
                color="primary",
                dark=True,
                className="mb-0"
            ),
            className="header"
        )
    
    def _create_footer(self) -> html.Footer:
        """创建页脚"""
        return html.Footer(
            dbc.Container([
                html.Hr(),
                dbc.Row([
                    dbc.Col([
                        html.P([
                            "© 2025 A股数据可视化平台 | ",
                            html.A("数据来源: AKShare", href="https://akshare.akfamily.xyz/", target="_blank"),
                        ], className="text-muted mb-0")
                    ], md=8),
                    dbc.Col([
                        html.P([
                            html.I(className="fas fa-code me-1"),
                            "技术支持"
                        ], className="text-muted mb-0 text-end")
                    ], md=4)
                ])
            ], fluid=True),
            className="footer py-3 mt-auto"
        )
    
    def create_card_layout(
        self,
        content: Union[html.Div, List],
        title: str = "",
        subtitle: str = "",
        actions: Optional[List] = None,
        className: str = ""
    ) -> dbc.Card:
        """
        创建卡片布局
        
        Args:
            content: 卡片内容
            title: 卡片标题
            subtitle: 卡片副标题
            actions: 操作按钮列表
            className: 额外CSS类名
            
        Returns:
            卡片组件
        """
        card_children = []
        
        # 卡片头部
        if title or subtitle or actions:
            header_children = []
            
            if title or subtitle:
                header_children.append(
                    html.Div([
                        html.H5(title, className="card-title mb-1") if title else None,
                        html.P(subtitle, className="card-subtitle text-muted") if subtitle else None
                    ])
                )
            
            if actions:
                header_children.append(
                    html.Div(actions, className="card-actions")
                )
            
            card_children.append(
                dbc.CardHeader(
                    dbc.Row([
                        dbc.Col(header_children[0] if header_children else "", width="auto"),
                        dbc.Col(header_children[1] if len(header_children) > 1 else "", width="auto", className="ms-auto")
                    ], align="center"),
                    className="d-flex justify-content-between align-items-center"
                )
            )
        
        # 卡片内容
        card_children.append(
            dbc.CardBody(content)
        )
        
        return dbc.Card(
            card_children,
            className=f"shadow-sm {className}"
        )
    
    def create_grid_layout(
        self,
        items: List[Dict[str, Any]],
        columns: int = 3,
        gap: str = "3",
        className: str = ""
    ) -> html.Div:
        """
        创建网格布局
        
        Args:
            items: 网格项目列表，每个项目包含 content 和可选的 className
            columns: 列数
            gap: 间距
            className: 额外CSS类名
            
        Returns:
            网格布局
        """
        col_width = 12 // columns
        rows = []
        
        for i in range(0, len(items), columns):
            row_items = items[i:i + columns]
            cols = []
            
            for item in row_items:
                cols.append(
                    dbc.Col(
                        item.get("content", ""),
                        width=col_width,
                        className=item.get("className", "")
                    )
                )
            
            rows.append(
                dbc.Row(cols, className=f"g-{gap}")
            )
        
        return html.Div(
            rows,
            className=f"grid-layout {className}"
        )
    
    def create_loading_layout(self, message: str = "正在加载...") -> html.Div:
        """创建加载状态布局"""
        return html.Div([
            dbc.Spinner(
                html.Div(id="loading-output"),
                size="lg",
                color="primary",
                type="border",
                fullscreen=False
            ),
            html.P(message, className="text-center mt-3 text-muted")
        ], className="text-center py-5")
    
    def create_error_layout(self, error_message: str, show_retry: bool = True) -> html.Div:
        """创建错误状态布局"""
        children = [
            html.Div([
                html.I(className="fas fa-exclamation-triangle fa-3x text-warning mb-3"),
                html.H4("出现错误", className="text-danger"),
                html.P(error_message, className="text-muted")
            ], className="text-center")
        ]
        
        if show_retry:
            children.append(
                html.Div([
                    dbc.Button(
                        [html.I(className="fas fa-redo me-2"), "重试"],
                        id="retry-button",
                        color="primary",
                        outline=True
                    )
                ], className="text-center mt-3")
            )
        
        return html.Div(children, className="error-layout py-5")

# 创建全局实例
base_layout = BaseLayout()

# 导出常用函数
def create_page_layout(*args, **kwargs):
    """创建页面布局的便捷函数"""
    return base_layout.create_page_layout(*args, **kwargs)

def create_card_layout(*args, **kwargs):
    """创建卡片布局的便捷函数"""
    return base_layout.create_card_layout(*args, **kwargs)

def create_grid_layout(*args, **kwargs):
    """创建网格布局的便捷函数"""
    return base_layout.create_grid_layout(*args, **kwargs)
