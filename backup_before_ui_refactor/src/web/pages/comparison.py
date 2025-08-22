# -*- coding: utf-8 -*-
"""
股票对比页面 - 多只股票对比分析
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

logger = logging.getLogger(__name__)

def create_comparison_page(app_instance) -> html.Div:
    """
    创建股票对比页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        股票对比页面布局
    """
    try:
        return html.Div([
            # 页面标题
            _create_page_header(),
            
            # 股票选择区域
            _create_stock_selection_section(),
            
            # 对比结果展示区域
            html.Div(id="comparison-results-section", className="mt-4")
        ], className="comparison-page")
        
    except Exception as e:
        logger.error(f"对比页面创建失败: {e}")
        return _create_error_page(str(e))

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        html.H1([
            html.I(className="fas fa-balance-scale me-3"),
            "股票对比"
        ], className="page-title"),
        html.P("多只股票的综合对比分析，帮助您做出更好的投资决策", className="page-subtitle text-muted")
    ], className="page-header mb-4")

def _create_stock_selection_section() -> dbc.Card:
    """创建股票选择区域"""
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-plus me-2"),
                "选择对比股票"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    dbc.Label("股票代码（用逗号分隔）"),
                    dbc.Input(
                        id="comparison-stocks-input",
                        placeholder="例如：000001,000002,600036",
                        type="text"
                    ),
                    dbc.FormText("最多可对比5只股票")
                ], md=6),
                dbc.Col([
                    dbc.Label("对比周期"),
                    dcc.Dropdown(
                        id="comparison-period-dropdown",
                        options=[
                            {"label": "1个月", "value": "1M"},
                            {"label": "3个月", "value": "3M"},
                            {"label": "6个月", "value": "6M"},
                            {"label": "1年", "value": "1Y"}
                        ],
                        value="3M"
                    )
                ], md=3),
                dbc.Col([
                    dbc.Label("对比指标"),
                    dcc.Dropdown(
                        id="comparison-metrics-dropdown",
                        options=[
                            {"label": "价格走势", "value": "price"},
                            {"label": "收益率", "value": "return"},
                            {"label": "波动率", "value": "volatility"},
                            {"label": "成交量", "value": "volume"}
                        ],
                        value="price",
                        multi=True
                    )
                ], md=3)
            ], className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        [html.I(className="fas fa-chart-line me-1"), "开始对比"],
                        id="start-comparison-button",
                        color="primary",
                        size="lg"
                    )
                ], width="auto")
            ])
        ])
    ], className="border-0 shadow-sm")

def _create_comparison_results(stocks_data: List[Dict]) -> html.Div:
    """创建对比结果展示"""
    if not stocks_data:
        return html.Div([
            dbc.Alert("请先选择股票进行对比", color="info")
        ])
    
    return html.Div([
        # 基本信息对比表
        _create_basic_info_comparison(stocks_data),
        
        # 价格走势对比图
        html.Div([
            _create_price_comparison_chart(stocks_data)
        ], className="mt-4"),
        
        # 技术指标对比
        html.Div([
            _create_technical_comparison(stocks_data)
        ], className="mt-4"),
        
        # 相关性分析
        html.Div([
            _create_correlation_analysis(stocks_data)
        ], className="mt-4")
    ])

def _create_basic_info_comparison(stocks_data: List[Dict]) -> dbc.Card:
    """创建基本信息对比表"""
    # 创建对比表格
    table_header = html.Thead([
        html.Tr([
            html.Th("指标"),
            *[html.Th(f"{stock['name']} ({stock['code']})") for stock in stocks_data]
        ])
    ])
    
    metrics = [
        {"label": "当前价格", "key": "price", "format": "¥{:.2f}"},
        {"label": "涨跌幅", "key": "change_pct", "format": "{:+.2f}%"},
        {"label": "成交量", "key": "volume", "format": "{:,}"},
        {"label": "市值", "key": "market_cap", "format": "¥{:,.0f}万"},
        {"label": "市盈率", "key": "pe_ratio", "format": "{:.2f}"}
    ]
    
    table_rows = []
    for metric in metrics:
        row_cells = [html.Td(metric["label"], className="fw-bold")]
        for stock in stocks_data:
            value = stock.get(metric["key"], 0)
            formatted_value = metric["format"].format(value)
            
            # 为涨跌幅添加颜色
            cell_class = ""
            if metric["key"] == "change_pct":
                cell_class = "text-success" if value >= 0 else "text-danger"
            
            row_cells.append(html.Td(formatted_value, className=cell_class))
        
        table_rows.append(html.Tr(row_cells))
    
    table_body = html.Tbody(table_rows)
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-table me-2"),
                "基本信息对比"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Table([table_header, table_body], striped=True, bordered=True, hover=True)
        ])
    ], className="border-0 shadow-sm")

def _create_price_comparison_chart(stocks_data: List[Dict]) -> dbc.Card:
    """创建价格对比图表"""
    # 创建模拟价格数据
    import numpy as np
    dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
    
    fig = go.Figure()
    
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
    
    for i, stock in enumerate(stocks_data):
        # 模拟价格走势
        np.random.seed(42 + i)
        base_price = 10 + i * 2
        returns = np.random.normal(0, 0.02, len(dates))
        prices = [base_price]
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        fig.add_trace(go.Scatter(
            x=dates,
            y=prices,
            mode='lines',
            name=f"{stock['name']} ({stock['code']})",
            line=dict(color=colors[i % len(colors)], width=2)
        ))
    
    fig.update_layout(
        title="股票价格走势对比",
        xaxis_title="日期",
        yaxis_title="价格",
        height=400,
        showlegend=True,
        hovermode='x unified'
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-chart-line me-2"),
                "价格走势对比"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': True})
        ])
    ], className="border-0 shadow-sm")

def _create_technical_comparison(stocks_data: List[Dict]) -> dbc.Card:
    """创建技术指标对比"""
    # 技术指标数据
    indicators = ["RSI", "MACD", "KDJ", "布林带位置"]
    
    comparison_data = []
    for stock in stocks_data:
        stock_indicators = {
            "股票": f"{stock['name']} ({stock['code']})",
            "RSI": np.random.uniform(30, 70),
            "MACD": np.random.uniform(-0.5, 0.5),
            "KDJ": np.random.uniform(20, 80),
            "布林带位置": np.random.uniform(0.2, 0.8)
        }
        comparison_data.append(stock_indicators)
    
    df = pd.DataFrame(comparison_data)
    
    # 创建雷达图
    fig = go.Figure()
    
    for i, stock in enumerate(stocks_data):
        values = [
            df.iloc[i]['RSI'],
            df.iloc[i]['MACD'] * 100 + 50,  # 标准化到0-100
            df.iloc[i]['KDJ'],
            df.iloc[i]['布林带位置'] * 100
        ]
        
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=indicators,
            fill='toself',
            name=f"{stock['name']} ({stock['code']})"
        ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )),
        showlegend=True,
        title="技术指标对比雷达图"
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-radar me-2"),
                "技术指标对比"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': False})
        ])
    ], className="border-0 shadow-sm")

def _create_correlation_analysis(stocks_data: List[Dict]) -> dbc.Card:
    """创建相关性分析"""
    # 创建模拟相关性矩阵
    import numpy as np
    n_stocks = len(stocks_data)
    correlation_matrix = np.random.rand(n_stocks, n_stocks)
    correlation_matrix = (correlation_matrix + correlation_matrix.T) / 2  # 使矩阵对称
    np.fill_diagonal(correlation_matrix, 1)  # 对角线为1
    
    stock_names = [f"{stock['name']}" for stock in stocks_data]
    
    fig = px.imshow(
        correlation_matrix,
        x=stock_names,
        y=stock_names,
        color_continuous_scale='RdBu',
        aspect="auto",
        title="股票相关性矩阵"
    )
    
    fig.update_layout(height=400)
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-project-diagram me-2"),
                "相关性分析"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': False}),
            html.P("相关性越接近1表示股票走势越相似，越接近-1表示走势越相反", 
                   className="text-muted small mt-2")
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
