# -*- coding: utf-8 -*-
"""
响应式布局系统 - 支持多设备适配的响应式布局组件
提供灵活的栅格系统和自适应布局功能
"""

import logging
from typing import Dict, List, Optional, Any, Union
from dash import html, dcc
import dash_bootstrap_components as dbc
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class BreakPoint(Enum):
    """断点枚举"""
    XS = "xs"  # <576px
    SM = "sm"  # ≥576px
    MD = "md"  # ≥768px
    LG = "lg"  # ≥992px
    XL = "xl"  # ≥1200px
    XXL = "xxl"  # ≥1400px

class LayoutType(Enum):
    """布局类型"""
    FLUID = "fluid"         # 流式布局
    FIXED = "fixed"         # 固定布局
    SIDEBAR = "sidebar"     # 侧边栏布局
    DASHBOARD = "dashboard" # 仪表板布局
    CARD_GRID = "card_grid" # 卡片网格布局

@dataclass
class ResponsiveConfig:
    """响应式配置"""
    xs: Optional[int] = None
    sm: Optional[int] = None
    md: Optional[int] = None
    lg: Optional[int] = None
    xl: Optional[int] = None
    xxl: Optional[int] = None

@dataclass
class LayoutConfig:
    """布局配置"""
    layout_type: LayoutType = LayoutType.FLUID
    container_fluid: bool = True
    sidebar_width: ResponsiveConfig = None
    content_width: ResponsiveConfig = None
    spacing: int = 3
    gutters: bool = True

class ResponsiveLayout:
    """响应式布局管理器"""
    
    def __init__(self, config: Optional[LayoutConfig] = None):
        """
        初始化响应式布局
        
        Args:
            config: 布局配置
        """
        self.config = config or LayoutConfig()
        
        # 默认断点配置
        self.breakpoints = {
            BreakPoint.XS: 576,
            BreakPoint.SM: 768,
            BreakPoint.MD: 992,
            BreakPoint.LG: 1200,
            BreakPoint.XL: 1400,
            BreakPoint.XXL: 1600
        }
        
        # 默认栅格配置
        self.default_grid = {
            "xs": 12,
            "sm": 12,
            "md": 6,
            "lg": 4,
            "xl": 3,
            "xxl": 2
        }
    
    def create_container(
        self,
        children: List[Any],
        fluid: bool = True,
        className: str = "",
        **kwargs
    ) -> dbc.Container:
        """
        创建响应式容器
        
        Args:
            children: 子组件列表
            fluid: 是否流式布局
            className: CSS类名
            **kwargs: 其他属性
            
        Returns:
            容器组件
        """
        return dbc.Container(
            children=children,
            fluid=fluid,
            className=f"responsive-container {className}".strip(),
            **kwargs
        )
    
    def create_row(
        self,
        children: List[Any],
        className: str = "",
        align: str = "start",
        justify: str = "start",
        no_gutters: bool = False,
        **kwargs
    ) -> dbc.Row:
        """
        创建响应式行
        
        Args:
            children: 子组件列表
            className: CSS类名
            align: 垂直对齐方式
            justify: 水平对齐方式
            no_gutters: 是否移除间距
            **kwargs: 其他属性
            
        Returns:
            行组件
        """
        return dbc.Row(
            children=children,
            className=f"responsive-row {className}".strip(),
            align=align,
            justify=justify,
            no_gutters=no_gutters,
            **kwargs
        )
    
    def create_col(
        self,
        children: Any,
        responsive_config: Optional[ResponsiveConfig] = None,
        className: str = "",
        **kwargs
    ) -> dbc.Col:
        """
        创建响应式列
        
        Args:
            children: 子组件
            responsive_config: 响应式配置
            className: CSS类名
            **kwargs: 其他属性
            
        Returns:
            列组件
        """
        # 构建响应式宽度配置
        width_config = {}
        if responsive_config:
            for breakpoint in BreakPoint:
                value = getattr(responsive_config, breakpoint.value, None)
                if value is not None:
                    width_config[breakpoint.value] = value
        
        return dbc.Col(
            children=children,
            className=f"responsive-col {className}".strip(),
            **width_config,
            **kwargs
        )
    
    def create_card_grid(
        self,
        cards: List[Any],
        responsive_config: Optional[ResponsiveConfig] = None,
        className: str = "",
        spacing: int = 3
    ) -> html.Div:
        """
        创建卡片网格布局
        
        Args:
            cards: 卡片列表
            responsive_config: 响应式配置
            className: CSS类名
            spacing: 间距
            
        Returns:
            网格布局组件
        """
        if not responsive_config:
            responsive_config = ResponsiveConfig(
                xs=12, sm=12, md=6, lg=4, xl=3, xxl=2
            )
        
        # 创建卡片列
        card_cols = []
        for card in cards:
            col = self.create_col(
                children=card,
                responsive_config=responsive_config,
                className=f"mb-{spacing}"
            )
            card_cols.append(col)
        
        # 创建行和容器
        row = self.create_row(card_cols, className="card-grid-row")
        
        return html.Div([row], className=f"card-grid {className}".strip())
    
    def create_sidebar_layout(
        self,
        sidebar_content: Any,
        main_content: Any,
        sidebar_config: Optional[ResponsiveConfig] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建侧边栏布局
        
        Args:
            sidebar_content: 侧边栏内容
            main_content: 主要内容
            sidebar_config: 侧边栏响应式配置
            className: CSS类名
            
        Returns:
            侧边栏布局组件
        """
        if not sidebar_config:
            sidebar_config = ResponsiveConfig(
                xs=12, sm=12, md=3, lg=3, xl=2, xxl=2
            )
        
        # 计算主内容区域宽度
        main_config = ResponsiveConfig()
        for breakpoint in BreakPoint:
            sidebar_width = getattr(sidebar_config, breakpoint.value, None)
            if sidebar_width is not None:
                main_width = 12 - sidebar_width if sidebar_width < 12 else 12
                setattr(main_config, breakpoint.value, main_width)
        
        # 创建侧边栏
        sidebar_col = self.create_col(
            children=html.Div([
                sidebar_content
            ], className="sidebar-content"),
            responsive_config=sidebar_config,
            className="sidebar-col"
        )
        
        # 创建主内容区域
        main_col = self.create_col(
            children=html.Div([
                main_content
            ], className="main-content"),
            responsive_config=main_config,
            className="main-col"
        )
        
        # 创建布局
        row = self.create_row([sidebar_col, main_col], className="sidebar-layout-row")
        
        return html.Div([row], className=f"sidebar-layout {className}".strip())
    
    def create_dashboard_layout(
        self,
        header: Optional[Any] = None,
        sidebar: Optional[Any] = None,
        main_content: Any = None,
        footer: Optional[Any] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建仪表板布局
        
        Args:
            header: 头部内容
            sidebar: 侧边栏内容
            main_content: 主要内容
            footer: 页脚内容
            className: CSS类名
            
        Returns:
            仪表板布局组件
        """
        layout_components = []
        
        # 头部
        if header:
            layout_components.append(
                html.Div([header], className="dashboard-header")
            )
        
        # 主体区域
        if sidebar:
            # 有侧边栏的布局
            main_area = self.create_sidebar_layout(
                sidebar_content=sidebar,
                main_content=main_content,
                className="dashboard-main"
            )
        else:
            # 无侧边栏的布局
            main_area = html.Div([
                self.create_container([
                    self.create_row([
                        self.create_col(main_content, className="dashboard-content")
                    ])
                ])
            ], className="dashboard-main")
        
        layout_components.append(main_area)
        
        # 页脚
        if footer:
            layout_components.append(
                html.Div([footer], className="dashboard-footer")
            )
        
        return html.Div(
            layout_components,
            className=f"dashboard-layout {className}".strip()
        )
    
    def create_responsive_table(
        self,
        data: List[Dict[str, Any]],
        columns: List[str],
        className: str = "",
        striped: bool = True,
        bordered: bool = True,
        hover: bool = True,
        responsive: bool = True,
        size: str = "sm"
    ) -> html.Div:
        """
        创建响应式表格
        
        Args:
            data: 表格数据
            columns: 列名列表
            className: CSS类名
            striped: 是否斑马纹
            bordered: 是否边框
            hover: 是否悬停效果
            responsive: 是否响应式
            size: 表格大小
            
        Returns:
            响应式表格组件
        """
        if not data:
            return html.Div([
                dbc.Alert("暂无数据", color="info", className="text-center")
            ], className="responsive-table-container")
        
        # 创建表头
        header = html.Thead([
            html.Tr([
                html.Th(col, className="table-header-cell") for col in columns
            ])
        ])
        
        # 创建表体
        rows = []
        for row_data in data:
            cells = []
            for col in columns:
                value = row_data.get(col, "")
                # 格式化数值
                if isinstance(value, float):
                    if abs(value) >= 1:
                        formatted_value = f"{value:.2f}"
                    else:
                        formatted_value = f"{value:.4f}"
                else:
                    formatted_value = str(value)
                
                cells.append(html.Td(formatted_value, className="table-data-cell"))
            
            rows.append(html.Tr(cells))
        
        body = html.Tbody(rows)
        
        # 创建表格
        table = dbc.Table(
            [header, body],
            striped=striped,
            bordered=bordered,
            hover=hover,
            responsive=responsive,
            size=size,
            className=f"responsive-table {className}".strip()
        )
        
        return html.Div([table], className="responsive-table-container")
    
    def create_metric_cards(
        self,
        metrics: List[Dict[str, Any]],
        responsive_config: Optional[ResponsiveConfig] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建指标卡片
        
        Args:
            metrics: 指标数据列表
            responsive_config: 响应式配置
            className: CSS类名
            
        Returns:
            指标卡片组件
        """
        if not responsive_config:
            responsive_config = ResponsiveConfig(
                xs=12, sm=6, md=4, lg=3, xl=3, xxl=2
            )
        
        cards = []
        for metric in metrics:
            card = dbc.Card([
                dbc.CardBody([
                    html.H4(
                        metric.get("value", "N/A"),
                        className="metric-value text-primary"
                    ),
                    html.P(
                        metric.get("title", ""),
                        className="metric-title text-muted mb-0"
                    ),
                    html.Small(
                        metric.get("subtitle", ""),
                        className="metric-subtitle text-muted"
                    ) if metric.get("subtitle") else None
                ])
            ], className="metric-card h-100")
            
            cards.append(card)
        
        return self.create_card_grid(
            cards=cards,
            responsive_config=responsive_config,
            className=f"metric-cards {className}".strip()
        )
    
    def create_loading_placeholder(
        self,
        height: str = "200px",
        text: str = "正在加载...",
        className: str = ""
    ) -> html.Div:
        """
        创建加载占位符
        
        Args:
            height: 高度
            text: 加载文本
            className: CSS类名
            
        Returns:
            加载占位符组件
        """
        return html.Div([
            dbc.Spinner(color="primary", size="lg"),
            html.P(text, className="loading-text mt-3")
        ], className=f"loading-placeholder d-flex flex-column align-items-center justify-content-center {className}".strip(),
           style={"height": height})
    
    def create_error_placeholder(
        self,
        error_message: str = "数据加载失败",
        retry_callback: Optional[str] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建错误占位符
        
        Args:
            error_message: 错误信息
            retry_callback: 重试回调ID
            className: CSS类名
            
        Returns:
            错误占位符组件
        """
        components = [
            html.I(className="fas fa-exclamation-triangle text-warning fa-3x mb-3"),
            html.H5("出现错误", className="text-muted"),
            html.P(error_message, className="text-muted")
        ]
        
        if retry_callback:
            components.append(
                dbc.Button(
                    "重试",
                    id=retry_callback,
                    color="primary",
                    size="sm",
                    className="mt-2"
                )
            )
        
        return html.Div(
            components,
            className=f"error-placeholder text-center py-4 {className}".strip()
        )

# 创建全局实例
responsive_layout_manager = ResponsiveLayout()

# 导出便捷函数
def create_responsive_layout(*args, **kwargs):
    """创建响应式布局的便捷函数"""
    return responsive_layout_manager.create_layout(*args, **kwargs)

def create_responsive_grid(*args, **kwargs):
    """创建响应式网格的便捷函数"""
    return responsive_layout_manager.create_responsive_grid(*args, **kwargs)
