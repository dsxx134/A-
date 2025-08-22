# -*- coding: utf-8 -*-
"""
卡片布局系统 - 提供各种卡片布局组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class CardLayout:
    """卡片布局管理器"""
    
    def __init__(self):
        """初始化卡片布局管理器"""
        self.logger = logger
        
    def create_info_card(
        self,
        title: str,
        value: Union[str, int, float],
        subtitle: str = "",
        icon: str = "",
        color: str = "primary",
        trend: Optional[Dict] = None,
        className: str = ""
    ) -> dbc.Card:
        """
        创建信息卡片
        
        Args:
            title: 卡片标题
            value: 主要数值
            subtitle: 副标题
            icon: 图标类名
            color: 颜色主题
            trend: 趋势信息 {"value": 5.2, "direction": "up", "label": "较昨日"}
            className: 额外CSS类名
            
        Returns:
            信息卡片
        """
        card_body = []
        
        # 卡片头部
        header_content = []
        if icon:
            header_content.append(
                html.I(className=f"{icon} text-{color} me-2")
            )
        header_content.append(
            html.H6(title, className="card-title text-muted mb-0")
        )
        
        card_body.append(
            html.Div(header_content, className="d-flex align-items-center mb-2")
        )
        
        # 主要数值
        card_body.append(
            html.H3(str(value), className=f"text-{color} mb-1")
        )
        
        # 副标题
        if subtitle:
            card_body.append(
                html.P(subtitle, className="text-muted small mb-2")
            )
        
        # 趋势信息
        if trend:
            trend_color = "success" if trend.get("direction") == "up" else "danger"
            trend_icon = "fa-arrow-up" if trend.get("direction") == "up" else "fa-arrow-down"
            
            card_body.append(
                html.Div([
                    html.I(className=f"fas {trend_icon} me-1"),
                    html.Span(f"{trend.get('value', 0):+.1f}%"),
                    html.Small(f" {trend.get('label', '')}", className="text-muted ms-1")
                ], className=f"text-{trend_color} small")
            )
        
        return dbc.Card(
            dbc.CardBody(card_body),
            className=f"info-card border-0 shadow-sm {className}"
        )
    
    def create_chart_card(
        self,
        title: str,
        chart_component: Any,
        subtitle: str = "",
        actions: Optional[List] = None,
        height: str = "400px",
        className: str = ""
    ) -> dbc.Card:
        """
        创建图表卡片
        
        Args:
            title: 卡片标题
            chart_component: 图表组件
            subtitle: 副标题
            actions: 操作按钮列表
            height: 图表高度
            className: 额外CSS类名
            
        Returns:
            图表卡片
        """
        # 卡片头部
        header_content = []
        
        # 标题区域
        title_area = [
            html.H5(title, className="card-title mb-0")
        ]
        if subtitle:
            title_area.append(
                html.P(subtitle, className="card-subtitle text-muted small")
            )
        
        header_content.append(
            html.Div(title_area)
        )
        
        # 操作按钮
        if actions:
            header_content.append(
                html.Div(actions, className="card-actions")
            )
        
        card_children = []
        
        # 添加头部
        if header_content:
            card_children.append(
                dbc.CardHeader(
                    dbc.Row([
                        dbc.Col(header_content[0], width="auto"),
                        dbc.Col(header_content[1] if len(header_content) > 1 else "", 
                               width="auto", className="ms-auto")
                    ], align="center"),
                    className="bg-transparent border-bottom"
                )
            )
        
        # 图表内容
        card_children.append(
            dbc.CardBody([
                html.Div(
                    chart_component,
                    style={"height": height}
                )
            ], className="p-0")
        )
        
        return dbc.Card(
            card_children,
            className=f"chart-card border-0 shadow-sm {className}"
        )
    
    def create_list_card(
        self,
        title: str,
        items: List[Dict[str, Any]],
        subtitle: str = "",
        show_index: bool = False,
        max_items: int = 10,
        actions: Optional[List] = None,
        className: str = ""
    ) -> dbc.Card:
        """
        创建列表卡片
        
        Args:
            title: 卡片标题
            items: 列表项目
            subtitle: 副标题
            show_index: 是否显示序号
            max_items: 最大显示项目数
            actions: 操作按钮
            className: 额外CSS类名
            
        Returns:
            列表卡片
        """
        # 卡片头部
        header_content = []
        
        title_area = [html.H5(title, className="card-title mb-0")]
        if subtitle:
            title_area.append(
                html.P(subtitle, className="card-subtitle text-muted small")
            )
        
        header_content.append(html.Div(title_area))
        
        if actions:
            header_content.append(html.Div(actions, className="card-actions"))
        
        # 列表内容
        list_items = []
        display_items = items[:max_items] if max_items else items
        
        for i, item in enumerate(display_items):
            item_content = []
            
            # 序号
            if show_index:
                item_content.append(
                    html.Span(f"{i+1}.", className="list-index text-muted me-2")
                )
            
            # 主要内容
            if isinstance(item, dict):
                if "title" in item:
                    item_content.append(
                        html.Span(item["title"], className="list-title")
                    )
                if "subtitle" in item:
                    item_content.append(
                        html.Small(item["subtitle"], className="text-muted ms-2")
                    )
                if "value" in item:
                    item_content.append(
                        html.Span(
                            str(item["value"]),
                            className="list-value ms-auto"
                        )
                    )
            else:
                item_content.append(html.Span(str(item)))
            
            list_items.append(
                html.Li(
                    html.Div(item_content, className="d-flex align-items-center"),
                    className="list-group-item border-0 px-0 py-2"
                )
            )
        
        card_children = []
        
        # 添加头部
        if header_content:
            card_children.append(
                dbc.CardHeader(
                    dbc.Row([
                        dbc.Col(header_content[0], width="auto"),
                        dbc.Col(header_content[1] if len(header_content) > 1 else "",
                               width="auto", className="ms-auto")
                    ], align="center"),
                    className="bg-transparent"
                )
            )
        
        # 列表内容
        card_children.append(
            dbc.CardBody([
                html.Ul(list_items, className="list-group list-group-flush")
            ], className="p-0")
        )
        
        return dbc.Card(
            card_children,
            className=f"list-card border-0 shadow-sm {className}"
        )
    
    def create_metric_card(
        self,
        metrics: List[Dict[str, Any]],
        title: str = "",
        layout: str = "horizontal",
        className: str = ""
    ) -> dbc.Card:
        """
        创建指标卡片
        
        Args:
            metrics: 指标列表
            title: 卡片标题
            layout: 布局方式 (horizontal, vertical)
            className: 额外CSS类名
            
        Returns:
            指标卡片
        """
        card_children = []
        
        # 标题
        if title:
            card_children.append(
                dbc.CardHeader([
                    html.H5(title, className="card-title mb-0")
                ], className="bg-transparent")
            )
        
        # 指标内容
        metric_components = []
        
        for metric in metrics:
            metric_item = html.Div([
                html.H6(metric.get("label", ""), className="metric-label text-muted mb-1"),
                html.H4(metric.get("value", ""), className="metric-value mb-0"),
                html.Small(metric.get("unit", ""), className="metric-unit text-muted")
            ], className="metric-item text-center")
            
            metric_components.append(metric_item)
        
        # 根据布局方式排列
        if layout == "horizontal":
            metrics_content = dbc.Row([
                dbc.Col(metric, width=12//len(metric_components))
                for metric in metric_components
            ])
        else:
            metrics_content = html.Div(metric_components)
        
        card_children.append(
            dbc.CardBody(metrics_content)
        )
        
        return dbc.Card(
            card_children,
            className=f"metric-card border-0 shadow-sm {className}"
        )

# 创建全局实例
card_layout = CardLayout()

# 导出便捷函数
def create_info_card(*args, **kwargs):
    """创建信息卡片的便捷函数"""
    return card_layout.create_info_card(*args, **kwargs)

def create_chart_card(*args, **kwargs):
    """创建图表卡片的便捷函数"""
    return card_layout.create_chart_card(*args, **kwargs)

def create_list_card(*args, **kwargs):
    """创建列表卡片的便捷函数"""
    return card_layout.create_list_card(*args, **kwargs)

def create_metric_card(*args, **kwargs):
    """创建指标卡片的便捷函数"""
    return card_layout.create_metric_card(*args, **kwargs)
