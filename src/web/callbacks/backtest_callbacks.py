# -*- coding: utf-8 -*-
"""
回测回调函数 - 处理回测相关的用户交互
"""

import logging
from typing import Dict, List, Optional, Any, Union, Tuple
import pandas as pd
import json
from datetime import datetime, timedelta
import asyncio
import threading

from dash import callback, Input, Output, State, no_update, ctx
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go

from ...features.strategy_templates import (
    global_strategy_manager, create_strategy, run_strategy_backtest
)
from ...features.backtesting_engine import BacktestConfig
from ...features.backtest_analyzer import analyze_backtest
from ...features.risk_management import RiskConfig
from ..components.backtest_components import backtest_components

logger = logging.getLogger(__name__)

def register_backtest_callbacks(app):
    """
    注册回测相关的回调函数
    
    Args:
        app: Dash应用实例
    """
    
    @app.callback(
        [Output('backtest-strategy-description', 'children'),
         Output('backtest-strategy-risk-level', 'children'),
         Output('backtest-strategy-parameters', 'children'),
         Output('backtest-current-strategy', 'data')],
        [Input('backtest-strategy-selector', 'value')]
    )
    def update_strategy_info(selected_strategy):
        """更新策略信息和参数配置"""
        if not selected_strategy:
            return (
                dbc.Alert("请选择策略", color="info"),
                dbc.Badge("未知", color="secondary"),
                [dbc.Alert("请先选择策略", color="info")],
                None
            )
        
        # 获取策略信息
        available_strategies = global_strategy_manager.list_available_strategy_types()
        strategy_info = next((s for s in available_strategies if s["type"] == selected_strategy), None)
        
        if not strategy_info:
            return (
                dbc.Alert("策略信息不存在", color="warning"),
                dbc.Badge("未知", color="secondary"),
                [dbc.Alert("策略信息不存在", color="warning")],
                None
            )
        
        # 策略描述
        description = dbc.Alert([
            html.H6(strategy_info["name"]),
            html.P(strategy_info["description"])
        ], color="info")
        
        # 风险等级
        risk_colors = {
            "low": "success",
            "medium": "warning", 
            "high": "danger"
        }
        
        # 创建临时策略实例获取配置
        try:
            temp_strategy = create_strategy(selected_strategy)
            if temp_strategy:
                risk_level = temp_strategy.config.risk_level
                risk_badge = dbc.Badge(
                    risk_level.title(),
                    color=risk_colors.get(risk_level, "secondary")
                )
                
                # 生成参数配置界面
                parameters = _generate_parameter_inputs(selected_strategy, temp_strategy.config.parameters)
                
                return description, risk_badge, parameters, {
                    "type": selected_strategy,
                    "config": temp_strategy.config.__dict__
                }
            else:
                return (
                    dbc.Alert("策略创建失败", color="danger"),
                    dbc.Badge("未知", color="secondary"),
                    [dbc.Alert("策略创建失败", color="danger")],
                    None
                )
        except Exception as e:
            logger.error(f"策略信息更新失败: {e}")
            return (
                dbc.Alert(f"策略信息更新失败: {str(e)}", color="danger"),
                dbc.Badge("未知", color="secondary"),
                [dbc.Alert("策略信息更新失败", color="danger")],
                None
            )
    
    @app.callback(
        [Output('backtest-progress', 'value'),
         Output('backtest-progress', 'style'),
         Output('backtest-status', 'children'),
         Output('backtest-start-button', 'disabled'),
         Output('backtest-stop-button', 'disabled'),
         Output('backtest-export-button', 'disabled'),
         Output('backtest-compare-button', 'disabled'),
         Output('backtest-backtest-results', 'data')],
        [Input('backtest-start-button', 'n_clicks'),
         Input('backtest-stop-button', 'n_clicks')],
        [State('backtest-strategy-selector', 'value'),
         State('backtest-current-strategy', 'data'),
         State('backtest-initial-capital', 'value'),
         State('backtest-commission-rate', 'value'),
         State('backtest-start-date', 'date'),
         State('backtest-end-date', 'date'),
         State('backtest-slippage-rate', 'value'),
         State('backtest-max-position', 'value'),
         State('backtest-advanced-options', 'value'),
         State('current-stock-data', 'data')]  # 假设有当前股票数据
    )
    def handle_backtest_execution(
        start_clicks, stop_clicks,
        strategy_type, strategy_data, initial_capital, commission_rate,
        start_date, end_date, slippage_rate, max_position, advanced_options,
        stock_data
    ):
        """处理回测执行"""
        triggered_id = ctx.triggered_id if ctx.triggered else None
        
        if triggered_id == 'backtest-start-button' and start_clicks:
            return _execute_backtest(
                strategy_type, strategy_data, initial_capital, commission_rate,
                start_date, end_date, slippage_rate, max_position, advanced_options,
                stock_data
            )
        
        elif triggered_id == 'backtest-stop-button' and stop_clicks:
            return _stop_backtest()
        
        # 默认状态
        return (
            0, {"display": "none"},
            dbc.Alert("准备就绪", color="info"),
            False, True, True, True, None
        )
    
    @app.callback(
        Output('backtest-results-content', 'children'),
        [Input('backtest-backtest-results', 'data'),
         Input('backtest-tab-overview', 'n_clicks'),
         Input('backtest-tab-details', 'n_clicks'),
         Input('backtest-tab-trades', 'n_clicks'),
         Input('backtest-tab-risk', 'n_clicks')]
    )
    def update_results_display(results_data, overview_clicks, details_clicks, trades_clicks, risk_clicks):
        """更新结果显示"""
        if not results_data:
            return dbc.Alert("请先运行回测以查看结果", color="info")
        
        triggered_id = ctx.triggered_id if ctx.triggered else 'backtest-tab-overview'
        
        try:
            if triggered_id == 'backtest-tab-overview' or not ctx.triggered:
                return _create_overview_tab(results_data)
            elif triggered_id == 'backtest-tab-details':
                return _create_details_tab(results_data)
            elif triggered_id == 'backtest-tab-trades':
                return _create_trades_tab(results_data)
            elif triggered_id == 'backtest-tab-risk':
                return _create_risk_tab(results_data)
            else:
                return _create_overview_tab(results_data)
        except Exception as e:
            logger.error(f"结果显示更新失败: {e}")
            return dbc.Alert(f"结果显示失败: {str(e)}", color="danger")


def _generate_parameter_inputs(strategy_type: str, parameters: Dict[str, Any]) -> List[html.Div]:
    """生成参数输入组件"""
    inputs = []
    
    # 根据策略类型生成不同的参数输入
    if strategy_type == "dual_ma":
        inputs.extend([
            dbc.Row([
                dbc.Col([
                    dbc.Label("快速移动平均周期"),
                    dbc.Input(
                        id="backtest-param-fast-period",
                        type="number",
                        value=parameters.get("fast_period", 5),
                        min=1, max=50, step=1
                    )
                ], width=6),
                dbc.Col([
                    dbc.Label("慢速移动平均周期"),
                    dbc.Input(
                        id="backtest-param-slow-period",
                        type="number",
                        value=parameters.get("slow_period", 20),
                        min=1, max=200, step=1
                    )
                ], width=6)
            ])
        ])
    
    elif strategy_type == "rsi_reversal":
        inputs.extend([
            dbc.Row([
                dbc.Col([
                    dbc.Label("RSI周期"),
                    dbc.Input(
                        id="backtest-param-rsi-period",
                        type="number",
                        value=parameters.get("rsi_period", 14),
                        min=5, max=50, step=1
                    )
                ], width=4),
                dbc.Col([
                    dbc.Label("超买阈值"),
                    dbc.Input(
                        id="backtest-param-overbought",
                        type="number",
                        value=parameters.get("overbought", 70),
                        min=50, max=90, step=1
                    )
                ], width=4),
                dbc.Col([
                    dbc.Label("超卖阈值"),
                    dbc.Input(
                        id="backtest-param-oversold",
                        type="number",
                        value=parameters.get("oversold", 30),
                        min=10, max=50, step=1
                    )
                ], width=4)
            ])
        ])
    
    elif strategy_type == "bollinger_breakout":
        inputs.extend([
            dbc.Row([
                dbc.Col([
                    dbc.Label("布林带周期"),
                    dbc.Input(
                        id="backtest-param-period",
                        type="number",
                        value=parameters.get("period", 20),
                        min=5, max=50, step=1
                    )
                ], width=6),
                dbc.Col([
                    dbc.Label("标准差倍数"),
                    dbc.Input(
                        id="backtest-param-std-dev",
                        type="number",
                        value=parameters.get("std_dev", 2.0),
                        min=1.0, max=3.0, step=0.1
                    )
                ], width=6)
            ])
        ])
    
    elif strategy_type == "macd_divergence":
        inputs.extend([
            dbc.Row([
                dbc.Col([
                    dbc.Label("快线周期"),
                    dbc.Input(
                        id="backtest-param-fast",
                        type="number",
                        value=parameters.get("fast", 12),
                        min=5, max=30, step=1
                    )
                ], width=4),
                dbc.Col([
                    dbc.Label("慢线周期"),
                    dbc.Input(
                        id="backtest-param-slow",
                        type="number",
                        value=parameters.get("slow", 26),
                        min=10, max=50, step=1
                    )
                ], width=4),
                dbc.Col([
                    dbc.Label("信号线周期"),
                    dbc.Input(
                        id="backtest-param-signal",
                        type="number",
                        value=parameters.get("signal", 9),
                        min=5, max=20, step=1
                    )
                ], width=4)
            ])
        ])
    
    else:
        # 通用参数显示
        for key, value in parameters.items():
            if isinstance(value, (int, float)):
                inputs.append(
                    dbc.Row([
                        dbc.Col([
                            dbc.Label(key.replace("_", " ").title()),
                            dbc.Input(
                                id=f"backtest-param-{key}",
                                type="number",
                                value=value,
                                step=0.1 if isinstance(value, float) else 1
                            )
                        ], width=6)
                    ], className="mb-2")
                )
    
    return inputs


def _execute_backtest(
    strategy_type, strategy_data, initial_capital, commission_rate,
    start_date, end_date, slippage_rate, max_position, advanced_options,
    stock_data
) -> Tuple:
    """执行回测"""
    try:
        # 验证输入
        if not strategy_type or not stock_data:
            return (
                0, {"display": "none"},
                dbc.Alert("请选择策略和股票数据", color="danger"),
                False, True, True, True, None
            )
        
        # 显示进度条
        progress_style = {"display": "block"}
        status = dbc.Alert("正在执行回测...", color="info")
        
        # 创建策略
        strategy = create_strategy(strategy_type)
        if not strategy:
            return (
                0, {"display": "none"},
                dbc.Alert("策略创建失败", color="danger"),
                False, True, True, True, None
            )
        
        # 配置回测参数
        config = BacktestConfig(
            initial_capital=initial_capital or 100000,
            commission_rate=commission_rate or 0.0003,
            slippage_rate=slippage_rate or 0.001,
            max_position_size=max_position or 0.95,
            enable_short_selling="enable_short" in (advanced_options or []),
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None
        )
        
        # 准备数据
        df = pd.DataFrame(stock_data)
        
        # 执行回测
        results = run_strategy_backtest(strategy, df, config)
        
        if results:
            # 分析结果
            analysis = analyze_backtest(results)
            
            return (
                100, {"display": "block"},
                dbc.Alert("回测完成", color="success"),
                False, True, False, False,
                analysis
            )
        else:
            return (
                0, {"display": "none"},
                dbc.Alert("回测执行失败", color="danger"),
                False, True, True, True, None
            )
    
    except Exception as e:
        logger.error(f"回测执行失败: {e}")
        return (
            0, {"display": "none"},
            dbc.Alert(f"回测执行失败: {str(e)}", color="danger"),
            False, True, True, True, None
        )


def _stop_backtest() -> Tuple:
    """停止回测"""
    return (
        0, {"display": "none"},
        dbc.Alert("回测已停止", color="warning"),
        False, True, True, True, None
    )


def _create_overview_tab(results_data: Dict[str, Any]) -> html.Div:
    """创建概览标签页"""
    return html.Div([
        # 绩效摘要
        backtest_components.create_performance_summary(results_data),
        
        html.Hr(),
        
        # 资金曲线图
        dbc.Row([
            dbc.Col([
                backtest_components.create_equity_curve_chart(results_data)
            ], width=8),
            dbc.Col([
                backtest_components.create_drawdown_chart(results_data)
            ], width=4)
        ])
    ])


def _create_details_tab(results_data: Dict[str, Any]) -> html.Div:
    """创建详细标签页"""
    if "performance_metrics" not in results_data:
        return dbc.Alert("详细数据不可用", color="warning")
    
    metrics = results_data["performance_metrics"]
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6("收益指标"),
                html.Ul([
                    html.Li(f"总收益率: {metrics.total_return:.2%}"),
                    html.Li(f"年化收益率: {metrics.annual_return:.2%}"),
                    html.Li(f"累计收益率: {metrics.cumulative_return:.2%}")
                ])
            ], width=4),
            dbc.Col([
                html.H6("风险指标"),
                html.Ul([
                    html.Li(f"波动率: {metrics.volatility:.2%}"),
                    html.Li(f"最大回撤: {metrics.max_drawdown:.2%}"),
                    html.Li(f"VaR(95%): {metrics.var_95:.2%}")
                ])
            ], width=4),
            dbc.Col([
                html.H6("风险调整收益"),
                html.Ul([
                    html.Li(f"夏普比率: {metrics.sharpe_ratio:.2f}"),
                    html.Li(f"索提诺比率: {metrics.sortino_ratio:.2f}"),
                    html.Li(f"卡玛比率: {metrics.calmar_ratio:.2f}")
                ])
            ], width=4)
        ])
    ])


def _create_trades_tab(results_data: Dict[str, Any]) -> html.Div:
    """创建交易标签页"""
    if "trade_analysis" not in results_data:
        return dbc.Alert("交易数据不可用", color="warning")
    
    trade_summary = results_data["trade_analysis"]["summary"]
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6("交易统计"),
                html.Ul([
                    html.Li(f"总交易次数: {trade_summary.total_trades}"),
                    html.Li(f"盈利交易: {trade_summary.winning_trades}"),
                    html.Li(f"亏损交易: {trade_summary.losing_trades}"),
                    html.Li(f"胜率: {trade_summary.win_rate:.1%}")
                ])
            ], width=6),
            dbc.Col([
                html.H6("盈亏分析"),
                html.Ul([
                    html.Li(f"平均盈利: {trade_summary.avg_win:.2f}"),
                    html.Li(f"平均亏损: {trade_summary.avg_loss:.2f}"),
                    html.Li(f"最大盈利: {trade_summary.largest_win:.2f}"),
                    html.Li(f"最大亏损: {trade_summary.largest_loss:.2f}")
                ])
            ], width=6)
        ])
    ])


def _create_risk_tab(results_data: Dict[str, Any]) -> html.Div:
    """创建风险标签页"""
    if "risk_metrics" not in results_data:
        return dbc.Alert("风险数据不可用", color="warning")
    
    risk_metrics = results_data["risk_metrics"]
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6("风险价值"),
                html.Ul([
                    html.Li(f"VaR(95%): {risk_metrics.var_95:.2%}"),
                    html.Li(f"VaR(99%): {risk_metrics.var_99:.2%}"),
                    html.Li(f"CVaR(95%): {risk_metrics.cvar_95:.2%}")
                ])
            ], width=6),
            dbc.Col([
                html.H6("其他风险指标"),
                html.Ul([
                    html.Li(f"贝塔系数: {risk_metrics.beta:.2f}"),
                    html.Li(f"跟踪误差: {risk_metrics.tracking_error:.2%}"),
                    html.Li(f"当前回撤: {risk_metrics.current_drawdown:.2%}")
                ])
            ], width=6)
        ])
    ])
