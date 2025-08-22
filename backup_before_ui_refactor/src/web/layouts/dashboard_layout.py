# -*- coding: utf-8 -*-
"""
仪表板布局系统 - 专门用于仪表板页面的布局组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go

from .base_layout import BaseLayout

logger = logging.getLogger(__name__)

class DashboardLayout(BaseLayout):
    """仪表板布局管理器"""
    
    def __init__(self):
        """初始化仪表板布局管理器"""
        super().__init__()
        
    def create_dashboard_layout(
        self,
        market_overview: Optional[Dict] = None,
        hot_stocks: Optional[List] = None,
        charts: Optional[List] = None,
        alerts: Optional[List] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建仪表板布局
        
        Args:
            market_overview: 市场概览数据
            hot_stocks: 热门股票数据
            charts: 图表列表
            alerts: 预警信息
            className: 额外CSS类名
            
        Returns:
            完整的仪表板布局
        """
        layout_children = []
        
        # 页面标题
        layout_children.append(
            html.Div([
                html.H1([
                    html.I(className="fas fa-tachometer-alt me-3"),
                    "市场仪表板"
                ], className="page-title"),
                html.P("实时监控A股市场动态", className="page-subtitle text-muted")
            ], className="page-header mb-4")
        )
        
        # 市场概览卡片
        if market_overview:
            layout_children.append(
                self._create_market_overview_section(market_overview)
            )
        
        # 主要内容区域
        content_row = []
        
        # 左侧：图表区域
        if charts:
            content_row.append(
                dbc.Col([
                    self._create_charts_section(charts)
                ], md=8)
            )
        
        # 右侧：热门股票和预警
        sidebar_content = []
        if hot_stocks:
            sidebar_content.append(
                self._create_hot_stocks_section(hot_stocks)
            )
        if alerts:
            sidebar_content.append(
                self._create_alerts_section(alerts)
            )
        
        if sidebar_content:
            content_row.append(
                dbc.Col(sidebar_content, md=4)
            )
        
        if content_row:
            layout_children.append(
                dbc.Row(content_row, className="g-4")
            )
        
        return html.Div(
            layout_children,
            id="dashboard-layout",
            className=f"dashboard-layout {className}"
        )
    
    def _create_market_overview_section(self, market_data: Dict) -> html.Div:
        """创建市场概览区域"""
        cards = []
        
        # 主要指数卡片
        indices = market_data.get("indices", [])
        for index in indices[:4]:  # 显示前4个主要指数
            cards.append({
                "content": self._create_index_card(index),
                "className": "mb-3"
            })
        
        return html.Div([
            html.H3([
                html.I(className="fas fa-chart-line me-2"),
                "市场概览"
            ], className="section-title"),
            self.create_grid_layout(cards, columns=4, gap="3")
        ], className="market-overview-section mb-4")
    
    def _create_index_card(self, index_data: Dict) -> dbc.Card:
        """创建指数卡片"""
        name = index_data.get("name", "未知指数")
        value = index_data.get("value", 0)
        change = index_data.get("change", 0)
        change_pct = index_data.get("change_pct", 0)
        
        # 确定颜色
        color = "success" if change >= 0 else "danger"
        icon = "fa-arrow-up" if change >= 0 else "fa-arrow-down"
        
        return dbc.Card([
            dbc.CardBody([
                html.Div([
                    html.H6(name, className="card-title text-muted mb-1"),
                    html.H4(f"{value:.2f}", className="mb-2"),
                    html.Div([
                        html.I(className=f"fas {icon} me-1"),
                        html.Span(f"{change:+.2f} ({change_pct:+.2f}%)")
                    ], className=f"text-{color}")
                ])
            ])
        ], className="h-100 border-0 shadow-sm")
    
    def _create_charts_section(self, charts: List) -> html.Div:
        """创建图表区域"""
        chart_components = []
        
        for i, chart in enumerate(charts):
            chart_components.append(
                self.create_card_layout(
                    content=dcc.Graph(
                        id=f"dashboard-chart-{i}",
                        figure=chart.get("figure", {}),
                        config={"displayModeBar": False}
                    ),
                    title=chart.get("title", f"图表 {i+1}"),
                    className="mb-3"
                )
            )
        
        return html.Div([
            html.H3([
                html.I(className="fas fa-chart-area me-2"),
                "市场走势"
            ], className="section-title"),
            html.Div(chart_components)
        ], className="charts-section")
    
    def _create_hot_stocks_section(self, hot_stocks: List) -> html.Div:
        """创建热门股票区域"""
        stock_items = []
        
        for stock in hot_stocks[:10]:  # 显示前10只股票
            stock_items.append(
                self._create_stock_item(stock)
            )
        
        return self.create_card_layout(
            content=[
                html.Div(stock_items, className="stock-list")
            ],
            title="热门股票",
            actions=[
                dbc.Button(
                    [html.I(className="fas fa-external-link-alt")],
                    size="sm",
                    color="outline-primary",
                    href="/stock"
                )
            ],
            className="mb-3"
        )
    
    def _create_stock_item(self, stock: Dict) -> html.Div:
        """创建股票项目"""
        code = stock.get("code", "000000")
        name = stock.get("name", "未知股票")
        price = stock.get("price", 0)
        change_pct = stock.get("change_pct", 0)
        
        color = "success" if change_pct >= 0 else "danger"
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.Strong(name, className="stock-name"),
                        html.Small(code, className="text-muted ms-2")
                    ])
                ], width=7),
                dbc.Col([
                    html.Div(f"¥{price:.2f}", className="stock-price")
                ], width=3, className="text-end"),
                dbc.Col([
                    html.Div(
                        f"{change_pct:+.2f}%",
                        className=f"stock-change text-{color}"
                    )
                ], width=2, className="text-end")
            ], align="center")
        ], className="stock-item py-2 border-bottom")
    
    def _create_alerts_section(self, alerts: List) -> html.Div:
        """创建预警区域"""
        alert_items = []
        
        for alert in alerts[:5]:  # 显示前5个预警
            alert_items.append(
                self._create_alert_item(alert)
            )
        
        if not alert_items:
            alert_items.append(
                html.Div([
                    html.I(className="fas fa-check-circle text-success me-2"),
                    "暂无预警信息"
                ], className="text-center text-muted py-3")
            )
        
        return self.create_card_layout(
            content=[
                html.Div(alert_items, className="alerts-list")
            ],
            title="预警信息",
            actions=[
                dbc.Button(
                    [html.I(className="fas fa-bell")],
                    size="sm",
                    color="outline-warning",
                    href="/monitor"
                )
            ],
            className="mb-3"
        )
    
    def _create_alert_item(self, alert: Dict) -> html.Div:
        """创建预警项目"""
        level = alert.get("level", "info")
        message = alert.get("message", "")
        time = alert.get("time", "")
        
        color_map = {
            "error": "danger",
            "warning": "warning", 
            "info": "info",
            "success": "success"
        }
        
        icon_map = {
            "error": "fa-exclamation-circle",
            "warning": "fa-exclamation-triangle",
            "info": "fa-info-circle",
            "success": "fa-check-circle"
        }
        
        color = color_map.get(level, "info")
        icon = icon_map.get(level, "fa-info-circle")
        
        return html.Div([
            html.Div([
                html.I(className=f"fas {icon} text-{color} me-2"),
                html.Span(message, className="alert-message"),
                html.Small(time, className="text-muted ms-auto")
            ], className="d-flex align-items-center")
        ], className="alert-item py-2 border-bottom")

# 创建全局实例
dashboard_layout = DashboardLayout()

# 导出便捷函数
def create_dashboard_layout(*args, **kwargs):
    """创建仪表板布局的便捷函数"""
    return dashboard_layout.create_dashboard_layout(*args, **kwargs)
