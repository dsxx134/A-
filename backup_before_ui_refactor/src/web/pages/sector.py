# -*- coding: utf-8 -*-
"""
板块分析页面 - 行业板块分析和热点追踪
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

def create_sector_page(app_instance) -> html.Div:
    """
    创建板块分析页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        板块分析页面布局
    """
    try:
        return html.Div([
            # 页面标题
            _create_page_header(),
            
            # 板块概览
            _create_sector_overview(),
            
            # 板块热力图
            html.Div([
                _create_sector_heatmap()
            ], className="mt-4"),
            
            # 板块排行榜
            html.Div([
                _create_sector_ranking()
            ], className="mt-4"),
            
            # 板块详细分析
            html.Div([
                _create_sector_details()
            ], className="mt-4")
        ], className="sector-page")
        
    except Exception as e:
        logger.error(f"板块页面创建失败: {e}")
        return _create_error_page(str(e))

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        html.H1([
            html.I(className="fas fa-layer-group me-3"),
            "板块分析"
        ], className="page-title"),
        html.P("深度分析各行业板块表现，把握市场热点和投资机会", className="page-subtitle text-muted")
    ], className="page-header mb-4")

def _create_sector_overview() -> html.Div:
    """创建板块概览"""
    # 模拟板块数据
    sectors_data = [
        {"name": "新能源", "change_pct": 3.45, "stocks_count": 156, "total_value": 2.5},
        {"name": "人工智能", "change_pct": 2.87, "stocks_count": 89, "total_value": 1.8},
        {"name": "生物医药", "change_pct": 1.23, "stocks_count": 234, "total_value": 3.2},
        {"name": "半导体", "change_pct": -0.45, "stocks_count": 67, "total_value": 1.2},
        {"name": "新材料", "change_pct": -1.23, "stocks_count": 123, "total_value": 0.9},
        {"name": "5G通信", "change_pct": 0.98, "stocks_count": 78, "total_value": 1.5}
    ]
    
    cards = []
    for sector in sectors_data:
        color = "success" if sector["change_pct"] >= 0 else "danger"
        icon = "fa-arrow-up" if sector["change_pct"] >= 0 else "fa-arrow-down"
        
        cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6(sector["name"], className="card-title mb-1"),
                        html.H4(f"{sector['change_pct']:+.2f}%", className=f"text-{color} mb-2"),
                        html.Small([
                            html.I(className=f"fas {icon} me-1"),
                            f"{sector['stocks_count']}只股票"
                        ], className="text-muted"),
                        html.Br(),
                        html.Small(f"总市值: {sector['total_value']:.1f}万亿", className="text-muted")
                    ])
                ], className="h-100 border-0 shadow-sm")
            ], md=2)
        )
    
    return html.Div([
        html.H3([
            html.I(className="fas fa-chart-pie me-2"),
            "板块概览"
        ], className="section-title"),
        dbc.Row(cards, className="g-3")
    ], className="sector-overview-section mb-4")

def _create_sector_heatmap() -> dbc.Card:
    """创建板块热力图"""
    # 创建模拟热力图数据
    sectors = ["新能源", "人工智能", "生物医药", "半导体", "新材料", "5G通信", 
               "新基建", "消费电子", "汽车", "房地产", "银行", "保险"]
    
    # 生成随机涨跌幅数据
    np.random.seed(42)
    changes = np.random.normal(0, 2, len(sectors))
    
    # 创建热力图
    fig = go.Figure(data=go.Heatmap(
        z=[changes],
        x=sectors,
        y=["板块涨跌幅"],
        colorscale=[
            [0, '#d62728'],      # 红色（下跌）
            [0.5, '#ffffff'],    # 白色（平盘）
            [1, '#2ca02c']       # 绿色（上涨）
        ],
        zmid=0,
        text=[[f"{change:+.2f}%" for change in changes]],
        texttemplate="%{text}",
        textfont={"size": 12},
        hoverongaps=False
    ))
    
    fig.update_layout(
        title="板块热力图",
        height=200,
        xaxis=dict(side="bottom"),
        yaxis=dict(showticklabels=False)
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-th me-2"),
                "板块热力图"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': False})
        ])
    ], className="border-0 shadow-sm")

def _create_sector_ranking() -> dbc.Card:
    """创建板块排行榜"""
    # 模拟排行数据
    ranking_data = [
        {"rank": 1, "name": "新能源", "change_pct": 3.45, "leader": "比亚迪", "leader_change": 5.2},
        {"rank": 2, "name": "人工智能", "change_pct": 2.87, "leader": "科大讯飞", "leader_change": 4.1},
        {"rank": 3, "name": "生物医药", "change_pct": 1.23, "leader": "恒瑞医药", "leader_change": 2.8},
        {"rank": 4, "name": "5G通信", "change_pct": 0.98, "leader": "中兴通讯", "leader_change": 1.5},
        {"rank": 5, "name": "半导体", "change_pct": -0.45, "leader": "中芯国际", "leader_change": -0.8}
    ]
    
    ranking_items = []
    for item in ranking_data:
        color = "success" if item["change_pct"] >= 0 else "danger"
        leader_color = "success" if item["leader_change"] >= 0 else "danger"
        
        ranking_items.append(
            html.Div([
                dbc.Row([
                    dbc.Col([
                        dbc.Badge(
                            str(item["rank"]),
                            color="primary" if item["rank"] <= 3 else "secondary",
                            className="me-2"
                        ),
                        html.Strong(item["name"])
                    ], width=3),
                    dbc.Col([
                        html.Span(
                            f"{item['change_pct']:+.2f}%",
                            className=f"text-{color} fw-bold"
                        )
                    ], width=2, className="text-center"),
                    dbc.Col([
                        html.Span(item["leader"])
                    ], width=4),
                    dbc.Col([
                        html.Span(
                            f"{item['leader_change']:+.2f}%",
                            className=f"text-{leader_color}"
                        )
                    ], width=3, className="text-end")
                ], align="center")
            ], className="ranking-item py-2 border-bottom")
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-trophy me-2"),
                "板块排行榜"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            # 表头
            html.Div([
                dbc.Row([
                    dbc.Col("板块名称", width=3, className="fw-bold text-muted"),
                    dbc.Col("涨跌幅", width=2, className="fw-bold text-muted text-center"),
                    dbc.Col("龙头股票", width=4, className="fw-bold text-muted"),
                    dbc.Col("龙头涨跌", width=3, className="fw-bold text-muted text-end")
                ])
            ], className="mb-2"),
            # 排行数据
            html.Div(ranking_items)
        ])
    ], className="border-0 shadow-sm")

def _create_sector_details() -> dbc.Card:
    """创建板块详细分析"""
    # 创建板块资金流向图
    sectors = ["新能源", "人工智能", "生物医药", "半导体", "新材料"]
    inflow = [12.5, 8.3, 15.2, -3.4, 6.7]  # 资金流入（亿元）
    
    colors = ['green' if x > 0 else 'red' for x in inflow]
    
    fig = go.Figure(data=[
        go.Bar(
            x=sectors,
            y=inflow,
            marker_color=colors,
            text=[f"{x:+.1f}亿" for x in inflow],
            textposition='auto'
        )
    ])
    
    fig.update_layout(
        title="板块资金流向",
        xaxis_title="板块",
        yaxis_title="资金流入（亿元）",
        height=300,
        showlegend=False
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-chart-bar me-2"),
                "板块资金流向"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': False}),
            html.P("正值表示资金净流入，负值表示资金净流出", 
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
