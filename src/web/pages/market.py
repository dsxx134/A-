# -*- coding: utf-8 -*-
"""
市场概览页面 - 显示市场整体情况和主要指数
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

logger = logging.getLogger(__name__)

# 导入业务服务
try:
    from ...business import MarketService
    from ...data.sources import DataSourceManager
except ImportError:
    logger.warning("无法导入业务服务，将使用模拟数据")
    MarketService = None
    DataSourceManager = None

def create_market_page(app_instance) -> html.Div:
    """
    创建市场概览页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        市场概览页面布局
    """
    try:
        # 获取市场数据
        market_data = _get_market_data(app_instance)
        
        return html.Div([
            # 页面标题
            _create_page_header(),
            
            # 市场概览卡片
            _create_market_overview_cards(market_data),
            
            # 主要指数图表
            _create_indices_charts(market_data),
            
            # 市场热点和板块分析
            dbc.Row([
                dbc.Col([
                    _create_hot_sectors_card(market_data)
                ], md=6),
                dbc.Col([
                    _create_market_sentiment_card(market_data)
                ], md=6)
            ], className="mt-4")
        ], className="market-page")
        
    except Exception as e:
        logger.error(f"市场页面创建失败: {e}")
        return _create_error_page(str(e))

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        html.H1([
            html.I(className="fas fa-chart-line me-3"),
            "市场概览"
        ], className="page-title"),
        html.P("实时监控A股市场动态和主要指数表现", className="page-subtitle text-muted")
    ], className="page-header mb-4")

def _create_market_overview_cards(market_data: Dict) -> html.Div:
    """创建市场概览卡片"""
    # 尝试从真实数据中获取指数信息
    indices_data = []

    if market_data and "indices" in market_data:
        indices = market_data["indices"]

        # 处理不同的数据格式
        if isinstance(indices, dict):
            # 字典格式：{code: info}
            for index_code, index_info in indices.items():
                indices_data.append({
                    "name": index_info.get("name", index_code),
                    "value": index_info.get("price", 0),
                    "change": index_info.get("change", 0),
                    "change_pct": index_info.get("change_pct", 0)
                })
        elif isinstance(indices, list):
            # 列表格式：[{info}, {info}]
            for index_info in indices:
                indices_data.append({
                    "name": index_info.get("name", "未知指数"),
                    "value": index_info.get("price", 0),
                    "change": index_info.get("change", 0),
                    "change_pct": index_info.get("change_pct", 0)
                })

    # 如果没有真实数据，使用默认数据
    if not indices_data:
        indices_data = [
            {"name": "上证指数", "value": 3200.45, "change": 15.23, "change_pct": 0.48},
            {"name": "深证成指", "value": 12500.67, "change": -8.45, "change_pct": -0.07},
            {"name": "创业板指", "value": 2800.12, "change": 25.67, "change_pct": 0.93},
            {"name": "科创50", "value": 1150.89, "change": 12.34, "change_pct": 0.11}
        ]
    
    cards = []
    for index in indices_data:
        color = "success" if index["change"] >= 0 else "danger"
        icon = "fa-arrow-up" if index["change"] >= 0 else "fa-arrow-down"
        
        cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6(index["name"], className="card-title text-muted mb-1"),
                        html.H4(f"{index['value']:.2f}", className="mb-2"),
                        html.Div([
                            html.I(className=f"fas {icon} me-1"),
                            html.Span(f"{index['change']:+.2f} ({index['change_pct']:+.2f}%)")
                        ], className=f"text-{color}")
                    ])
                ], className="h-100 border-0 shadow-sm")
            ], md=3)
        )
    
    return html.Div([
        html.H3([
            html.I(className="fas fa-tachometer-alt me-2"),
            "主要指数"
        ], className="section-title"),
        dbc.Row(cards, className="g-3")
    ], className="market-overview-section mb-4")

def _create_indices_charts(market_data: Dict) -> html.Div:
    """创建指数图表"""
    # 创建模拟的指数走势图
    import numpy as np
    dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
    
    # 模拟上证指数数据
    np.random.seed(42)
    base_price = 3200
    returns = np.random.normal(0, 0.02, len(dates))
    prices = [base_price]
    for ret in returns[1:]:
        prices.append(prices[-1] * (1 + ret))
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates,
        y=prices,
        mode='lines',
        name='上证指数',
        line=dict(color='#1f77b4', width=2)
    ))
    
    fig.update_layout(
        title="上证指数走势图",
        xaxis_title="日期",
        yaxis_title="指数点位",
        height=400,
        showlegend=True,
        hovermode='x unified'
    )
    
    return html.Div([
        html.H3([
            html.I(className="fas fa-chart-area me-2"),
            "指数走势"
        ], className="section-title"),
        dbc.Card([
            dbc.CardBody([
                dcc.Graph(figure=fig, config={'displayModeBar': False})
            ])
        ], className="border-0 shadow-sm")
    ], className="indices-charts-section mb-4")

def _create_hot_sectors_card(market_data: Dict) -> dbc.Card:
    """创建热门板块卡片"""
    # 尝试从真实数据中获取板块信息
    sectors_data = []

    if market_data and "sectors" in market_data:
        # 使用真实数据
        for sector_info in market_data["sectors"]:
            sectors_data.append({
                "name": sector_info.get("name", "未知板块"),
                "change_pct": sector_info.get("change_pct", 0),
                "stocks_count": sector_info.get("stocks_count", 0)
            })

    # 如果没有真实数据，使用默认数据
    if not sectors_data:
        sectors_data = [
            {"name": "新能源", "change_pct": 3.45, "stocks_count": 156},
            {"name": "人工智能", "change_pct": 2.87, "stocks_count": 89},
            {"name": "生物医药", "change_pct": 1.23, "stocks_count": 234},
            {"name": "半导体", "change_pct": 0.98, "stocks_count": 67},
            {"name": "新材料", "change_pct": -0.45, "stocks_count": 123}
        ]
    
    sector_items = []
    for sector in sectors_data:
        color = "success" if sector["change_pct"] >= 0 else "danger"
        
        sector_items.append(
            html.Div([
                dbc.Row([
                    dbc.Col([
                        html.Strong(sector["name"]),
                        html.Small(f" ({sector['stocks_count']}只)", className="text-muted")
                    ], width=8),
                    dbc.Col([
                        html.Span(
                            f"{sector['change_pct']:+.2f}%",
                            className=f"text-{color} fw-bold"
                        )
                    ], width=4, className="text-end")
                ], align="center")
            ], className="sector-item py-2 border-bottom")
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-fire me-2"),
                "热门板块"
            ], className="mb-0")
        ]),
        dbc.CardBody(sector_items)
    ], className="border-0 shadow-sm")

def _create_market_sentiment_card(market_data: Dict) -> dbc.Card:
    """创建市场情绪卡片"""
    # 尝试从真实数据中获取市场情绪信息
    sentiment_data = {}

    if market_data:
        # 尝试多个可能的字段名
        if "sentiment" in market_data:
            sentiment_data = market_data["sentiment"]
        elif "statistics" in market_data:
            # 将statistics转换为sentiment格式
            stats = market_data["statistics"]
            sentiment_data = {
                "涨停股票": stats.get("limit_up", 0),
                "跌停股票": stats.get("limit_down", 0),
                "上涨股票": stats.get("rising", 0),
                "下跌股票": stats.get("falling", 0),
                "平盘股票": stats.get("unchanged", 0)
            }

    # 如果没有真实数据，使用默认数据
    if not sentiment_data:
        sentiment_data = {
            "涨停股票": 45,
            "跌停股票": 12,
            "上涨股票": 2156,
            "下跌股票": 1834,
            "平盘股票": 234
        }
    
    total_stocks = sum(sentiment_data.values())

    sentiment_items = []
    colors = {
        "涨停股票": "danger",
        "跌停股票": "success",
        "上涨股票": "success",
        "下跌股票": "danger",
        "平盘股票": "secondary"
    }

    for label, count in sentiment_data.items():
        # 避免除零错误
        if total_stocks > 0:
            percentage = (count / total_stocks) * 100
        else:
            percentage = 0
        color = colors.get(label, "primary")
        
        sentiment_items.append(
            html.Div([
                dbc.Row([
                    dbc.Col([
                        html.Span(label)
                    ], width=6),
                    dbc.Col([
                        html.Span(str(count), className="fw-bold")
                    ], width=3, className="text-end"),
                    dbc.Col([
                        html.Span(f"{percentage:.1f}%", className=f"text-{color}")
                    ], width=3, className="text-end")
                ], align="center")
            ], className="sentiment-item py-1")
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-heartbeat me-2"),
                "市场情绪"
            ], className="mb-0")
        ]),
        dbc.CardBody(sentiment_items)
    ], className="border-0 shadow-sm")

def _get_market_data(app_instance) -> Dict:
    """获取市场数据"""
    try:
        # 尝试使用真实的业务服务
        if MarketService and DataSourceManager:
            logger.info("使用真实业务服务获取市场数据")

            # 创建数据源管理器和市场服务
            data_source_manager = DataSourceManager()
            market_service = MarketService()

            # 获取市场概览数据
            market_overview = market_service.get_market_overview()

            if market_overview:
                logger.info("成功获取真实市场数据")
                return market_overview
            else:
                logger.warning("业务服务返回空数据，使用默认数据")
        else:
            logger.warning("业务服务不可用，使用默认数据")

        # 返回默认数据
        return {
            "indices": {},
            "sectors": [],
            "sentiment": {}
        }

    except Exception as e:
        logger.error(f"获取市场数据失败: {e}")
        return {
            "indices": {},
            "sectors": [],
            "sentiment": {}
        }

def _create_error_page(error_message: str) -> html.Div:
    """创建错误页面"""
    return html.Div([
        dbc.Alert([
            html.H4([
                html.I(className="fas fa-exclamation-triangle me-2"),
                "页面加载失败"
            ]),
            html.P(f"错误信息: {error_message}"),
            html.Hr(),
            html.P("请刷新页面重试，或联系技术支持。", className="mb-0")
        ], color="danger")
    ], className="error-page p-4")
