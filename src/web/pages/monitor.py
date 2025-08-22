# -*- coding: utf-8 -*-
"""
监控预警页面 - 股票监控和预警管理
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def create_monitor_page(app_instance) -> html.Div:
    """
    创建监控预警页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        监控预警页面布局
    """
    try:
        return html.Div([
            # 页面标题
            _create_page_header(),
            
            # 预警概览
            _create_alert_overview(),
            
            # 预警管理
            dbc.Row([
                dbc.Col([
                    _create_alert_list()
                ], md=8),
                dbc.Col([
                    _create_alert_form()
                ], md=4)
            ], className="mt-4"),
            
            # 监控统计
            html.Div([
                _create_monitor_statistics()
            ], className="mt-4")
        ], className="monitor-page")
        
    except Exception as e:
        logger.error(f"监控页面创建失败: {e}")
        return _create_error_page(str(e))

def _create_page_header() -> html.Div:
    """创建页面头部"""
    return html.Div([
        html.H1([
            html.I(className="fas fa-bell me-3"),
            "监控预警"
        ], className="page-title"),
        html.P("智能监控股票价格变动，及时发现投资机会和风险", className="page-subtitle text-muted")
    ], className="page-header mb-4")

def _create_alert_overview() -> html.Div:
    """创建预警概览"""
    # 模拟预警统计数据
    alert_stats = [
        {"title": "活跃预警", "value": 15, "color": "primary", "icon": "fa-bell"},
        {"title": "今日触发", "value": 3, "color": "warning", "icon": "fa-exclamation-triangle"},
        {"title": "风险预警", "value": 2, "color": "danger", "icon": "fa-shield-alt"},
        {"title": "机会预警", "value": 5, "color": "success", "icon": "fa-chart-line"}
    ]
    
    cards = []
    for stat in alert_stats:
        cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.Div([
                            html.I(className=f"fas {stat['icon']} fa-2x text-{stat['color']} mb-2"),
                            html.H3(str(stat["value"]), className="mb-1"),
                            html.P(stat["title"], className="text-muted mb-0")
                        ], className="text-center")
                    ])
                ], className="h-100 border-0 shadow-sm")
            ], md=3)
        )
    
    return html.Div([
        html.H3([
            html.I(className="fas fa-tachometer-alt me-2"),
            "预警概览"
        ], className="section-title"),
        dbc.Row(cards, className="g-3")
    ], className="alert-overview-section mb-4")

def _create_alert_list() -> dbc.Card:
    """创建预警列表"""
    # 模拟预警数据
    alerts_data = [
        {
            "id": 1,
            "stock": "平安银行(000001)",
            "type": "价格预警",
            "condition": "价格 > 12.50",
            "current": "12.34",
            "status": "监控中",
            "created": "2024-01-15 09:30",
            "triggered": None
        },
        {
            "id": 2,
            "stock": "万科A(000002)",
            "type": "涨跌幅预警",
            "condition": "涨幅 > 5%",
            "current": "2.1%",
            "status": "监控中",
            "created": "2024-01-14 14:20",
            "triggered": None
        },
        {
            "id": 3,
            "stock": "招商银行(600036)",
            "type": "价格预警",
            "condition": "价格 < 40.00",
            "current": "45.67",
            "status": "已触发",
            "created": "2024-01-10 11:15",
            "triggered": "2024-01-12 10:30"
        }
    ]
    
    alert_items = []
    for alert in alerts_data:
        status_color = {
            "监控中": "primary",
            "已触发": "warning",
            "已停止": "secondary"
        }.get(alert["status"], "secondary")
        
        alert_items.append(
            dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.H6(alert["stock"], className="mb-1"),
                            html.Small(alert["type"], className="text-muted")
                        ], md=3),
                        dbc.Col([
                            html.P(alert["condition"], className="mb-1"),
                            html.Small(f"当前: {alert['current']}", className="text-muted")
                        ], md=3),
                        dbc.Col([
                            dbc.Badge(alert["status"], color=status_color, className="mb-1"),
                            html.Br(),
                            html.Small(alert["created"], className="text-muted")
                        ], md=3),
                        dbc.Col([
                            dbc.ButtonGroup([
                                dbc.Button(
                                    html.I(className="fas fa-edit"),
                                    size="sm",
                                    color="outline-primary",
                                    title="编辑"
                                ),
                                dbc.Button(
                                    html.I(className="fas fa-pause"),
                                    size="sm",
                                    color="outline-warning",
                                    title="暂停"
                                ),
                                dbc.Button(
                                    html.I(className="fas fa-trash"),
                                    size="sm",
                                    color="outline-danger",
                                    title="删除"
                                )
                            ])
                        ], md=3, className="text-end")
                    ], align="center")
                ])
            ], className="mb-2")
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-list me-2"),
                "预警列表"
            ], className="mb-0"),
            dbc.Button(
                [html.I(className="fas fa-plus me-1"), "新建预警"],
                size="sm",
                color="primary",
                className="ms-auto"
            )
        ]),
        dbc.CardBody(alert_items if alert_items else [
            dbc.Alert("暂无预警规则，点击右上角按钮创建新的预警", color="info")
        ])
    ], className="border-0 shadow-sm")

def _create_alert_form() -> dbc.Card:
    """创建预警设置表单"""
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-plus me-2"),
                "创建预警"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Form([
                # 股票选择
                html.Div([
                    dbc.Label("股票代码"),
                    dbc.Input(
                        id="alert-stock-input",
                        placeholder="请输入股票代码",
                        type="text"
                    )
                ], className="mb-3"),
                
                # 预警类型
                html.Div([
                    dbc.Label("预警类型"),
                    dcc.Dropdown(
                        id="alert-type-dropdown",
                        options=[
                            {"label": "价格预警", "value": "price"},
                            {"label": "涨跌幅预警", "value": "change"},
                            {"label": "成交量预警", "value": "volume"},
                            {"label": "技术指标预警", "value": "indicator"}
                        ],
                        placeholder="选择预警类型"
                    )
                ], className="mb-3"),
                
                # 条件设置
                html.Div([
                    dbc.Label("预警条件"),
                    dbc.InputGroup([
                        dcc.Dropdown(
                            id="alert-condition-dropdown",
                            options=[
                                {"label": "大于", "value": ">"},
                                {"label": "小于", "value": "<"},
                                {"label": "等于", "value": "="},
                                {"label": "大于等于", "value": ">="},
                                {"label": "小于等于", "value": "<="}
                            ],
                            style={"width": "100px"}
                        ),
                        dbc.Input(
                            id="alert-value-input",
                            placeholder="阈值",
                            type="number"
                        )
                    ])
                ], className="mb-3"),
                
                # 通知方式
                html.Div([
                    dbc.Label("通知方式"),
                    dbc.Checklist(
                        id="alert-notification-checklist",
                        options=[
                            {"label": "浏览器通知", "value": "browser"},
                            {"label": "邮件通知", "value": "email"},
                            {"label": "短信通知", "value": "sms"}
                        ],
                        value=["browser"]
                    )
                ], className="mb-3"),
                
                # 提交按钮
                dbc.Button(
                    [html.I(className="fas fa-save me-1"), "创建预警"],
                    id="create-alert-button",
                    color="primary",
                    className="w-100"
                )
            ])
        ])
    ], className="border-0 shadow-sm")

def _create_monitor_statistics() -> dbc.Card:
    """创建监控统计"""
    # 创建预警触发趋势图
    dates = pd.date_range(start=datetime.now() - timedelta(days=30), end=datetime.now(), freq='D')
    triggered_counts = [np.random.poisson(2) for _ in dates]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates,
        y=triggered_counts,
        mode='lines+markers',
        name='预警触发次数',
        line=dict(color='#ff7f0e', width=2),
        marker=dict(size=6)
    ))
    
    fig.update_layout(
        title="预警触发趋势（近30天）",
        xaxis_title="日期",
        yaxis_title="触发次数",
        height=300,
        showlegend=False
    )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-chart-area me-2"),
                "监控统计"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dcc.Graph(figure=fig, config={'displayModeBar': False})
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
