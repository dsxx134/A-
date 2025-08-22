# -*- coding: utf-8 -*-
"""
首页 - 平台首页和概览仪表板
提供市场概览、热门股票、重要指标等信息的综合展示
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dash import html, dcc, Input, Output, State, callback
import dash_bootstrap_components as dbc
import pandas as pd

from ..layouts.responsive_layout import ResponsiveLayout, ResponsiveConfig
from ..components.charts import KLineChart, TrendChart, HeatmapChart
from ...core.exceptions import DataError

logger = logging.getLogger(__name__)

def create_home_page(app_instance) -> html.Div:
    """
    创建首页
    
    Args:
        app_instance: 应用实例
        
    Returns:
        首页布局
    """
    layout = ResponsiveLayout()
    
    # 创建页面内容
    page_content = [
        # 页面标题
        _create_page_header(),
        
        # 市场概览指标卡片
        html.Div(id="home-market-metrics", className="mb-4"),
        
        # 主要图表区域
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("市场热力图", className="mb-0"),
                        dbc.ButtonGroup([
                            dbc.Button("板块", id="heatmap-sector-btn", size="sm", color="primary", outline=True),
                            dbc.Button("指数", id="heatmap-index-btn", size="sm", color="primary", outline=True)
                        ], size="sm")
                    ], className="d-flex justify-content-between align-items-center"),
                    dbc.CardBody([
                        html.Div(id="home-heatmap-chart")
                    ])
                ], className="h-100")
            ], width=12, lg=8),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("市场动态", className="mb-0")
                    ]),
                    dbc.CardBody([
                        html.Div(id="home-market-news")
                    ])
                ], className="h-100")
            ], width=12, lg=4)
        ], className="mb-4"),
        
        # 热门股票和涨跌榜
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("涨幅榜", className="mb-0"),
                        dbc.Badge("实时", color="success", className="ms-2")
                    ]),
                    dbc.CardBody([
                        html.Div(id="home-gainers-list")
                    ])
                ])
            ], width=12, md=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("跌幅榜", className="mb-0"),
                        dbc.Badge("实时", color="danger", className="ms-2")
                    ]),
                    dbc.CardBody([
                        html.Div(id="home-losers-list")
                    ])
                ])
            ], width=12, md=6)
        ], className="mb-4"),
        
        # 技术分析概览
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("技术分析概览", className="mb-0")
                    ]),
                    dbc.CardBody([
                        html.Div(id="home-technical-overview")
                    ])
                ])
            ], width=12)
        ])
    ]
    
    # 注册回调函数
    _register_home_callbacks(app_instance)
    
    return layout.create_container(page_content, className="home-page")

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H2([
                    html.I(className="fas fa-home me-2"),
                    "市场概览"
                ], className="page-title"),
                html.P("实时掌握A股市场动态", className="page-subtitle text-muted")
            ], width=8),
            dbc.Col([
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-sync-alt me-1"),
                        "刷新数据"
                    ], id="home-refresh-btn", color="outline-primary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-cog me-1"),
                        "设置"
                    ], id="home-settings-btn", color="outline-secondary", size="sm")
                ])
            ], width=4, className="text-end")
        ], align="center")
    ], className="page-header mb-4")

def _register_home_callbacks(app_instance):
    """注册首页回调函数"""
    
    @app_instance.app.callback(
        Output("home-market-metrics", "children"),
        [Input("home-refresh-btn", "n_clicks"),
         Input("global-interval", "n_intervals")]
    )
    def update_market_metrics(refresh_clicks, interval_clicks):
        """更新市场指标"""
        try:
            # 获取市场概览数据
            market_data = app_instance.market_service.get_market_overview()
            
            if not market_data:
                return _create_error_alert("无法获取市场数据")
            
            # 创建指标卡片
            metrics = []
            
            # 主要指数指标
            indices = market_data.get("indices", [])
            if indices:
                for index in indices[:4]:  # 显示前4个主要指数
                    change_pct = index.get("change_pct", 0)
                    color = "success" if change_pct >= 0 else "danger"
                    
                    metrics.append({
                        "title": index.get("name", ""),
                        "value": f"{index.get('value', 0):.2f}",
                        "subtitle": f"{change_pct:+.2f}%",
                        "color": color
                    })
            
            # 市场统计指标
            market_summary = market_data.get("market_summary", {})
            if market_summary:
                up_ratio = market_summary.get("up_ratio", 0) * 100
                metrics.append({
                    "title": "上涨股票比例",
                    "value": f"{up_ratio:.1f}%",
                    "subtitle": "个股表现",
                    "color": "success" if up_ratio > 50 else "danger"
                })
            
            # 创建指标卡片布局
            layout = ResponsiveLayout()
            return layout.create_metric_cards(
                metrics=metrics,
                responsive_config=ResponsiveConfig(xs=12, sm=6, md=4, lg=3, xl=2),
                className="market-metrics"
            )
            
        except Exception as e:
            logger.error(f"更新市场指标失败: {e}")
            return _create_error_alert(f"数据更新失败: {e}")
    
    @app_instance.app.callback(
        Output("home-heatmap-chart", "children"),
        [Input("heatmap-sector-btn", "n_clicks"),
         Input("heatmap-index-btn", "n_clicks"),
         Input("home-refresh-btn", "n_clicks")]
    )
    def update_heatmap_chart(sector_clicks, index_clicks, refresh_clicks):
        """更新热力图"""
        try:
            # 确定显示类型
            ctx = callback.context
            if ctx.triggered:
                button_id = ctx.triggered[0]["prop_id"].split(".")[0]
                if button_id == "heatmap-index-btn":
                    chart_type = "index"
                else:
                    chart_type = "sector"
            else:
                chart_type = "sector"  # 默认显示板块
            
            # 获取数据
            if chart_type == "sector":
                market_data = app_instance.market_service.get_market_overview()
                sectors_data = market_data.get("sectors", []) if market_data else []
                
                if not sectors_data:
                    return _create_empty_chart("暂无板块数据")
                
                # 创建板块热力图
                heatmap_chart = HeatmapChart()
                return heatmap_chart.create_sector_heatmap(
                    data=sectors_data,
                    title="板块热力图",
                    height=400
                )
            else:
                # 指数热力图（简化实现）
                market_data = app_instance.market_service.get_market_overview()
                indices_data = market_data.get("indices", []) if market_data else []
                
                if not indices_data:
                    return _create_empty_chart("暂无指数数据")
                
                # 转换为热力图格式
                heatmap_data = []
                for index in indices_data:
                    heatmap_data.append({
                        "name": index.get("name", ""),
                        "change_pct": index.get("change_pct", 0),
                        "stocks_count": 1  # 指数权重简化为1
                    })
                
                heatmap_chart = HeatmapChart()
                return heatmap_chart.create_sector_heatmap(
                    data=heatmap_data,
                    title="指数热力图",
                    height=400
                )
                
        except Exception as e:
            logger.error(f"更新热力图失败: {e}")
            return _create_error_chart(f"热力图更新失败: {e}")
    
    @app_instance.app.callback(
        Output("home-market-news", "children"),
        Input("global-interval", "n_intervals")
    )
    def update_market_news(n_intervals):
        """更新市场动态"""
        # 模拟市场动态数据
        news_items = [
            {
                "time": "09:30",
                "content": "A股开盘，沪指涨0.5%",
                "type": "positive"
            },
            {
                "time": "10:15",
                "content": "科技股活跃，芯片板块领涨",
                "type": "positive"
            },
            {
                "time": "11:00",
                "content": "成交量较昨日同期增长20%",
                "type": "neutral"
            },
            {
                "time": "13:30",
                "content": "午后开盘，市场情绪稳定",
                "type": "neutral"
            },
            {
                "time": "14:45",
                "content": "新能源板块回调，注意风险",
                "type": "negative"
            }
        ]
        
        news_components = []
        for news in news_items:
            color_map = {
                "positive": "success",
                "negative": "danger", 
                "neutral": "secondary"
            }
            
            news_components.append(
                html.Div([
                    dbc.Badge(news["time"], color=color_map[news["type"]], className="me-2"),
                    html.Span(news["content"], className="news-content")
                ], className="news-item mb-2")
            )
        
        return news_components
    
    @app_instance.app.callback(
        [Output("home-gainers-list", "children"),
         Output("home-losers-list", "children")],
        Input("global-interval", "n_intervals")
    )
    def update_gainers_losers(n_intervals):
        """更新涨跌榜"""
        try:
            # 模拟涨跌榜数据
            gainers = [
                {"symbol": "000001", "name": "平安银行", "change_pct": 8.5, "price": 15.68},
                {"symbol": "000002", "name": "万科A", "change_pct": 6.2, "price": 18.45},
                {"symbol": "000858", "name": "五粮液", "change_pct": 5.8, "price": 168.90},
                {"symbol": "600036", "name": "招商银行", "change_pct": 4.9, "price": 42.15},
                {"symbol": "600519", "name": "贵州茅台", "change_pct": 3.7, "price": 1680.00}
            ]
            
            losers = [
                {"symbol": "002415", "name": "海康威视", "change_pct": -7.2, "price": 32.45},
                {"symbol": "000725", "name": "京东方A", "change_pct": -6.8, "price": 4.12},
                {"symbol": "002594", "name": "比亚迪", "change_pct": -5.9, "price": 245.60},
                {"symbol": "300059", "name": "东方财富", "change_pct": -4.5, "price": 18.90},
                {"symbol": "600276", "name": "恒瑞医药", "change_pct": -3.8, "price": 58.75}
            ]
            
            # 创建涨幅榜
            gainers_list = []
            for i, stock in enumerate(gainers, 1):
                gainers_list.append(
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                html.Span(f"{i}", className="rank-number me-2"),
                                html.Strong(stock["name"], className="stock-name"),
                                html.Br(),
                                html.Small(stock["symbol"], className="text-muted")
                            ], width=6),
                            dbc.Col([
                                html.Div(f"¥{stock['price']:.2f}", className="stock-price"),
                                html.Div(f"+{stock['change_pct']:.1f}%", className="text-success fw-bold")
                            ], width=6, className="text-end")
                        ])
                    ], className="stock-item py-2 border-bottom")
                )
            
            # 创建跌幅榜
            losers_list = []
            for i, stock in enumerate(losers, 1):
                losers_list.append(
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                html.Span(f"{i}", className="rank-number me-2"),
                                html.Strong(stock["name"], className="stock-name"),
                                html.Br(),
                                html.Small(stock["symbol"], className="text-muted")
                            ], width=6),
                            dbc.Col([
                                html.Div(f"¥{stock['price']:.2f}", className="stock-price"),
                                html.Div(f"{stock['change_pct']:.1f}%", className="text-danger fw-bold")
                            ], width=6, className="text-end")
                        ])
                    ], className="stock-item py-2 border-bottom")
                )
            
            return gainers_list, losers_list
            
        except Exception as e:
            logger.error(f"更新涨跌榜失败: {e}")
            error_msg = _create_error_alert("涨跌榜数据获取失败")
            return error_msg, error_msg
    
    @app_instance.app.callback(
        Output("home-technical-overview", "children"),
        Input("global-interval", "n_intervals")
    )
    def update_technical_overview(n_intervals):
        """更新技术分析概览"""
        # 模拟技术分析数据
        technical_data = [
            {"indicator": "RSI", "value": 65.2, "signal": "中性", "color": "warning"},
            {"indicator": "MACD", "value": 0.15, "signal": "看涨", "color": "success"},
            {"indicator": "KDJ", "value": 72.8, "signal": "超买", "color": "danger"},
            {"indicator": "布林带", "value": 0.8, "signal": "上轨", "color": "info"}
        ]
        
        components = []
        for data in technical_data:
            components.append(
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(data["indicator"], className="card-title"),
                            html.H4(f"{data['value']:.2f}", className="text-primary"),
                            dbc.Badge(data["signal"], color=data["color"])
                        ], className="text-center")
                    ])
                ], width=6, lg=3, className="mb-3")
            )
        
        return dbc.Row(components)

def _create_error_alert(message: str) -> dbc.Alert:
    """创建错误提示"""
    return dbc.Alert([
        html.I(className="fas fa-exclamation-triangle me-2"),
        message
    ], color="danger", className="mb-0")

def _create_empty_chart(message: str) -> html.Div:
    """创建空图表占位符"""
    return html.Div([
        html.I(className="fas fa-chart-bar fa-3x text-muted mb-3"),
        html.P(message, className="text-muted")
    ], className="text-center py-5")

def _create_error_chart(message: str) -> html.Div:
    """创建错误图表占位符"""
    return html.Div([
        html.I(className="fas fa-exclamation-triangle fa-3x text-danger mb-3"),
        html.P(message, className="text-danger")
    ], className="text-center py-5")
