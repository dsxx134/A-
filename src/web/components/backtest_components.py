# -*- coding: utf-8 -*-
"""
回测界面组件 - 提供完整的回测功能Web界面
包括策略选择、参数配置、回测执行、结果展示等组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback, no_update
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import pandas as pd

from ...features.strategy_templates import global_strategy_manager
from ...features.backtesting_engine import BacktestConfig
from ...features.risk_management import RiskConfig, RiskLevel

logger = logging.getLogger(__name__)

class BacktestComponents:
    """回测组件管理器"""
    
    def __init__(self):
        """初始化回测组件管理器"""
        self.strategy_manager = global_strategy_manager
    
    def create_strategy_selector(self, component_id: str = "backtest") -> dbc.Card:
        """
        创建策略选择器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            策略选择器组件
        """
        # 获取可用策略
        available_strategies = self.strategy_manager.list_available_strategy_types()
        
        strategy_options = [
            {"label": strategy["name"], "value": strategy["type"]}
            for strategy in available_strategies
        ]
        
        return dbc.Card([
            dbc.CardHeader([
                html.H5("策略选择", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("选择策略"),
                        dcc.Dropdown(
                            id=f"{component_id}-strategy-selector",
                            options=strategy_options,
                            placeholder="请选择回测策略",
                            value="dual_ma"  # 默认选择双均线策略
                        )
                    ], width=8),
                    dbc.Col([
                        dbc.Label("策略风险等级"),
                        html.Div(
                            id=f"{component_id}-strategy-risk-level",
                            children=dbc.Badge("中等", color="warning", className="mt-2")
                        )
                    ], width=4)
                ]),
                html.Hr(),
                html.Div(id=f"{component_id}-strategy-description", className="mt-3")
            ])
        ])
    
    def create_parameter_configurator(self, component_id: str = "backtest") -> dbc.Card:
        """
        创建参数配置器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            参数配置器组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("策略参数配置", className="mb-0")
            ]),
            dbc.CardBody([
                html.Div(
                    id=f"{component_id}-strategy-parameters",
                    children=[
                        dbc.Alert("请先选择策略", color="info")
                    ]
                ),
                html.Hr(),
                dbc.Row([
                    dbc.Col([
                        dbc.Button(
                            "重置为默认值",
                            id=f"{component_id}-reset-params",
                            color="secondary",
                            outline=True,
                            size="sm"
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            "保存参数配置",
                            id=f"{component_id}-save-params",
                            color="success",
                            outline=True,
                            size="sm"
                        )
                    ], width="auto")
                ])
            ])
        ])
    
    def create_backtest_config(self, component_id: str = "backtest") -> dbc.Card:
        """
        创建回测配置器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            回测配置器组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("回测配置", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("初始资金"),
                        dbc.Input(
                            id=f"{component_id}-initial-capital",
                            type="number",
                            value=100000,
                            min=10000,
                            max=10000000,
                            step=10000
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("手续费率"),
                        dbc.Input(
                            id=f"{component_id}-commission-rate",
                            type="number",
                            value=0.0003,
                            min=0,
                            max=0.01,
                            step=0.0001
                        )
                    ], width=6)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Label("开始日期"),
                        dcc.DatePickerSingle(
                            id=f"{component_id}-start-date",
                            date=datetime.now() - timedelta(days=365),
                            display_format="YYYY-MM-DD"
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("结束日期"),
                        dcc.DatePickerSingle(
                            id=f"{component_id}-end-date",
                            date=datetime.now(),
                            display_format="YYYY-MM-DD"
                        )
                    ], width=6)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Label("滑点率"),
                        dbc.Input(
                            id=f"{component_id}-slippage-rate",
                            type="number",
                            value=0.001,
                            min=0,
                            max=0.01,
                            step=0.0001
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("最大仓位比例"),
                        dbc.Input(
                            id=f"{component_id}-max-position",
                            type="number",
                            value=0.95,
                            min=0.1,
                            max=1.0,
                            step=0.05
                        )
                    ], width=6)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Checklist(
                            id=f"{component_id}-advanced-options",
                            options=[
                                {"label": "启用做空", "value": "enable_short"},
                                {"label": "复利计算", "value": "compound_returns"},
                                {"label": "考虑分红", "value": "include_dividends"}
                            ],
                            value=[],
                            inline=True
                        )
                    ], width=12)
                ])
            ])
        ])
    
    def create_execution_panel(self, component_id: str = "backtest") -> dbc.Card:
        """
        创建执行面板
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            执行面板组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("回测执行", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Button(
                            "开始回测",
                            id=f"{component_id}-start-button",
                            color="primary",
                            size="lg",
                            className="w-100"
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Button(
                            "停止回测",
                            id=f"{component_id}-stop-button",
                            color="danger",
                            size="lg",
                            className="w-100",
                            disabled=True
                        )
                    ], width=6)
                ], className="mb-3"),
                
                html.Div(id=f"{component_id}-progress-container", children=[
                    dbc.Progress(
                        id=f"{component_id}-progress",
                        value=0,
                        striped=True,
                        animated=False,
                        style={"display": "none"}
                    )
                ]),
                
                html.Div(id=f"{component_id}-status", className="mt-3"),
                
                html.Hr(),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Button(
                            "导出结果",
                            id=f"{component_id}-export-button",
                            color="success",
                            outline=True,
                            disabled=True
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            "保存策略",
                            id=f"{component_id}-save-strategy",
                            color="info",
                            outline=True
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            "比较策略",
                            id=f"{component_id}-compare-button",
                            color="warning",
                            outline=True,
                            disabled=True
                        )
                    ], width="auto")
                ])
            ])
        ])
    
    def create_results_display(self, component_id: str = "backtest") -> dbc.Card:
        """
        创建结果展示面板
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            结果展示组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("回测结果", className="mb-0"),
                dbc.ButtonGroup([
                    dbc.Button("概览", id=f"{component_id}-tab-overview", size="sm", outline=True),
                    dbc.Button("详细", id=f"{component_id}-tab-details", size="sm", outline=True),
                    dbc.Button("交易", id=f"{component_id}-tab-trades", size="sm", outline=True),
                    dbc.Button("风险", id=f"{component_id}-tab-risk", size="sm", outline=True)
                ], className="ms-auto")
            ]),
            dbc.CardBody([
                html.Div(id=f"{component_id}-results-content", children=[
                    dbc.Alert("请先运行回测以查看结果", color="info")
                ])
            ])
        ])
    
    def create_performance_summary(self, results: Dict[str, Any]) -> html.Div:
        """
        创建绩效摘要
        
        Args:
            results: 回测结果
            
        Returns:
            绩效摘要组件
        """
        if not results or "performance_metrics" not in results:
            return dbc.Alert("暂无数据", color="warning")
        
        metrics = results["performance_metrics"]
        
        # 创建指标卡片
        metric_cards = [
            self._create_metric_card("总收益率", f"{metrics.total_return:.2%}", "success" if metrics.total_return > 0 else "danger"),
            self._create_metric_card("年化收益率", f"{metrics.annual_return:.2%}", "info"),
            self._create_metric_card("夏普比率", f"{metrics.sharpe_ratio:.2f}", "primary"),
            self._create_metric_card("最大回撤", f"{metrics.max_drawdown:.2%}", "warning"),
            self._create_metric_card("胜率", f"{results.get('trade_analysis', {}).get('summary', {}).get('win_rate', 0):.1%}", "secondary"),
            self._create_metric_card("交易次数", f"{results.get('trade_analysis', {}).get('summary', {}).get('total_trades', 0)}", "dark")
        ]
        
        return html.Div([
            dbc.Row([
                dbc.Col(card, width=4) for card in metric_cards[:3]
            ], className="mb-3"),
            dbc.Row([
                dbc.Col(card, width=4) for card in metric_cards[3:]
            ])
        ])
    
    def _create_metric_card(self, title: str, value: str, color: str) -> dbc.Card:
        """创建指标卡片"""
        return dbc.Card([
            dbc.CardBody([
                html.H6(title, className="card-title text-muted"),
                html.H4(value, className=f"text-{color}")
            ])
        ], className="text-center")
    
    def create_equity_curve_chart(self, results: Dict[str, Any]) -> dcc.Graph:
        """
        创建资金曲线图
        
        Args:
            results: 回测结果
            
        Returns:
            资金曲线图组件
        """
        if not results or "portfolio_values" not in results:
            return dcc.Graph(figure=go.Figure())
        
        portfolio_values = results["portfolio_values"]
        dates = results.get("dates", list(range(len(portfolio_values))))
        
        fig = go.Figure()
        
        # 添加资金曲线
        fig.add_trace(go.Scatter(
            x=dates,
            y=portfolio_values,
            mode="lines",
            name="投资组合价值",
            line=dict(color="blue", width=2)
        ))
        
        # 添加基准线（初始资金）
        if portfolio_values:
            initial_value = portfolio_values[0]
            fig.add_hline(
                y=initial_value,
                line_dash="dash",
                line_color="gray",
                annotation_text="初始资金"
            )
        
        fig.update_layout(
            title="投资组合资金曲线",
            xaxis_title="时间",
            yaxis_title="资金价值",
            hovermode="x unified",
            height=400
        )
        
        return dcc.Graph(figure=fig)
    
    def create_drawdown_chart(self, results: Dict[str, Any]) -> dcc.Graph:
        """
        创建回撤图
        
        Args:
            results: 回测结果
            
        Returns:
            回撤图组件
        """
        if not results or "drawdown_analysis" not in results:
            return dcc.Graph(figure=go.Figure())
        
        drawdown_series = results["drawdown_analysis"].get("drawdown_series", [])
        dates = results.get("dates", list(range(len(drawdown_series))))
        
        fig = go.Figure()
        
        # 添加回撤曲线
        fig.add_trace(go.Scatter(
            x=dates,
            y=[dd * 100 for dd in drawdown_series],  # 转换为百分比
            mode="lines",
            name="回撤",
            fill="tonexty",
            line=dict(color="red", width=1),
            fillcolor="rgba(255, 0, 0, 0.3)"
        ))
        
        # 添加零线
        fig.add_hline(y=0, line_color="black", line_width=1)
        
        fig.update_layout(
            title="回撤分析",
            xaxis_title="时间",
            yaxis_title="回撤 (%)",
            hovermode="x unified",
            height=300
        )
        
        return dcc.Graph(figure=fig)
    
    def create_complete_backtest_interface(self, component_id: str = "backtest") -> html.Div:
        """
        创建完整的回测界面
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            完整回测界面组件
        """
        return html.Div([
            dbc.Row([
                dbc.Col([
                    self.create_strategy_selector(component_id)
                ], width=12)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    self.create_parameter_configurator(component_id)
                ], width=6),
                dbc.Col([
                    self.create_backtest_config(component_id)
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    self.create_execution_panel(component_id)
                ], width=12)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    self.create_results_display(component_id)
                ], width=12)
            ]),
            
            # 隐藏的存储组件
            dcc.Store(id=f"{component_id}-current-strategy"),
            dcc.Store(id=f"{component_id}-current-config"),
            dcc.Store(id=f"{component_id}-backtest-results"),
            dcc.Store(id=f"{component_id}-comparison-data")
        ])


# 全局回测组件管理器实例
backtest_components = BacktestComponents()
