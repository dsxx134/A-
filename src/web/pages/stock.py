# -*- coding: utf-8 -*-
"""
股票分析页面 - 个股详细分析和技术指标
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

logger = logging.getLogger(__name__)

def create_stock_page(app_instance) -> html.Div:
    """
    创建股票分析页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        股票分析页面布局
    """
    try:
        return html.Div([
            # 页面标题
            _create_page_header(),
            
            # 股票搜索区域
            _create_stock_search_section(),
            
            # 股票信息展示区域
            html.Div(id="stock-info-section", className="mt-4"),
            
            # 图表展示区域
            html.Div(id="stock-charts-section", className="mt-4"),
            
            # 技术指标区域
            html.Div(id="stock-indicators-section", className="mt-4")
        ], className="stock-page")
        
    except Exception as e:
        logger.error(f"股票页面创建失败: {e}")
        return _create_error_page(str(e))

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        html.H1([
            html.I(className="fas fa-search me-3"),
            "股票分析"
        ], className="page-title"),
        html.P("深度分析个股走势、技术指标和基本面信息", className="page-subtitle text-muted")
    ], className="page-header mb-4")

def _create_stock_search_section() -> dbc.Card:
    """创建股票搜索区域"""
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-search me-2"),
                "股票搜索"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    dbc.Label("股票代码或名称"),
                    dbc.InputGroup([
                        dbc.Input(
                            id="stock-search-input",
                            placeholder="请输入股票代码（如：000001）或股票名称",
                            type="text"
                        ),
                        dbc.Button(
                            [html.I(className="fas fa-search me-1"), "搜索"],
                            id="stock-search-button",
                            color="primary"
                        )
                    ])
                ], md=8),
                dbc.Col([
                    dbc.Label("分析周期"),
                    dcc.Dropdown(
                        id="stock-period-dropdown",
                        options=[
                            {"label": "1个月", "value": "1M"},
                            {"label": "3个月", "value": "3M"},
                            {"label": "6个月", "value": "6M"},
                            {"label": "1年", "value": "1Y"},
                            {"label": "2年", "value": "2Y"}
                        ],
                        value="6M"
                    )
                ], md=4)
            ])
        ])
    ], className="border-0 shadow-sm")

def _create_stock_info_display(stock_data: Dict) -> html.Div:
    """创建股票信息展示"""
    if not stock_data:
        return html.Div()
    
    # 基本信息卡片
    basic_info = dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-info-circle me-2"),
                f"{stock_data.get('name', '未知股票')} ({stock_data.get('code', '000000')})"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H3(f"¥{stock_data.get('price', 0):.2f}", className="text-primary"),
                    html.P("当前价格", className="text-muted small")
                ], md=3),
                dbc.Col([
                    html.H4(f"{stock_data.get('change', 0):+.2f} ({stock_data.get('change_pct', 0):+.2f}%)",
                           className=f"text-{'success' if stock_data.get('change', 0) >= 0 else 'danger'}"),
                    html.P("涨跌幅", className="text-muted small")
                ], md=3),
                dbc.Col([
                    html.H4(f"{stock_data.get('volume', 0):,}", className="text-info"),
                    html.P("成交量", className="text-muted small")
                ], md=3),
                dbc.Col([
                    html.H4(f"¥{stock_data.get('turnover', 0):,.0f}", className="text-warning"),
                    html.P("成交额", className="text-muted small")
                ], md=3)
            ])
        ])
    ], className="border-0 shadow-sm")
    
    return basic_info

def _create_stock_chart(stock_data: Dict) -> dbc.Card:
    """创建股票K线图"""
    # 创建模拟K线数据
    import numpy as np
    dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
    
    np.random.seed(42)
    base_price = 10.0
    prices = []
    
    for i in range(len(dates)):
        if i == 0:
            open_price = base_price
        else:
            open_price = prices[-1]['close']
        
        change = np.random.normal(0, 0.03)
        close_price = open_price * (1 + change)
        high_price = max(open_price, close_price) * (1 + abs(np.random.normal(0, 0.01)))
        low_price = min(open_price, close_price) * (1 - abs(np.random.normal(0, 0.01)))
        
        prices.append({
            'date': dates[i],
            'open': open_price,
            'high': high_price,
            'low': low_price,
            'close': close_price,
            'volume': np.random.randint(1000000, 10000000)
        })
    
    df = pd.DataFrame(prices)
    
    # 创建K线图
    fig = go.Figure()
    
    fig.add_trace(go.Candlestick(
        x=df['date'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        name="K线"
    ))
    
    fig.update_layout(
        title="股票K线图",
        xaxis_title="日期",
        yaxis_title="价格",
        height=500,
        xaxis_rangeslider_visible=False
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-chart-candlestick me-2"),
                "K线图"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': True})
        ])
    ], className="border-0 shadow-sm")

def _create_technical_indicators(stock_data: Dict) -> dbc.Card:
    """创建技术指标展示"""
    # 模拟技术指标数据
    indicators = [
        {"name": "RSI", "value": 65.4, "signal": "中性", "color": "warning"},
        {"name": "MACD", "value": 0.12, "signal": "买入", "color": "success"},
        {"name": "KDJ", "value": 45.6, "signal": "卖出", "color": "danger"},
        {"name": "布林带", "value": 0.8, "signal": "中性", "color": "info"}
    ]
    
    indicator_cards = []
    for indicator in indicators:
        indicator_cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6(indicator["name"], className="card-title"),
                        html.H4(f"{indicator['value']:.2f}", className="mb-2"),
                        dbc.Badge(
                            indicator["signal"],
                            color=indicator["color"],
                            className="w-100"
                        )
                    ])
                ], className="h-100 text-center")
            ], md=3)
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-chart-line me-2"),
                "技术指标"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Row(indicator_cards, className="g-3")
        ])
    ], className="border-0 shadow-sm")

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

# 回调函数示例（需要在应用中注册）
def register_stock_callbacks(app):
    """注册股票页面的回调函数"""
    
    @app.callback(
        [Output("stock-info-section", "children"),
         Output("stock-charts-section", "children"),
         Output("stock-indicators-section", "children")],
        [Input("stock-search-button", "n_clicks")],
        [State("stock-search-input", "value"),
         State("stock-period-dropdown", "value")]
    )
    def update_stock_analysis(n_clicks, stock_code, period):
        """更新股票分析内容"""
        if not n_clicks or not stock_code:
            return html.Div(), html.Div(), html.Div()
        
        # 模拟股票数据
        stock_data = {
            "code": stock_code,
            "name": f"股票{stock_code}",
            "price": 12.34,
            "change": 0.56,
            "change_pct": 4.76,
            "volume": 1234567,
            "turnover": 15234567
        }
        
        return (
            _create_stock_info_display(stock_data),
            _create_stock_chart(stock_data),
            _create_technical_indicators(stock_data)
        )
