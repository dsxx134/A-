# -*- coding: utf-8 -*-
"""
回测页面 - 提供完整的策略回测功能界面
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, register_page

from ..components.backtest_components import backtest_components

logger = logging.getLogger(__name__)

# 注册页面
register_page(__name__, path="/backtest", title="策略回测")

def create_backtest_page() -> html.Div:
    """
    创建回测页面
    
    Returns:
        回测页面布局
    """
    return html.Div([
        # 页面标题
        dbc.Row([
            dbc.Col([
                html.H2("策略回测", className="mb-4"),
                html.P("使用历史数据验证交易策略的有效性，评估策略的收益和风险特征。", 
                       className="text-muted")
            ])
        ], className="mb-4"),
        
        # 主要内容区域
        dbc.Container([
            # 策略配置区域
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H5("策略配置", className="mb-0"),
                            dbc.Badge("第1步", color="primary", className="ms-auto")
                        ]),
                        dbc.CardBody([
                            backtest_components.create_strategy_selector("backtest"),
                            html.Hr(),
                            dbc.Row([
                                dbc.Col([
                                    backtest_components.create_parameter_configurator("backtest")
                                ], width=6),
                                dbc.Col([
                                    backtest_components.create_backtest_config("backtest")
                                ], width=6)
                            ])
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # 执行控制区域
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H5("回测执行", className="mb-0"),
                            dbc.Badge("第2步", color="primary", className="ms-auto")
                        ]),
                        dbc.CardBody([
                            backtest_components.create_execution_panel("backtest")
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # 结果展示区域
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H5("回测结果", className="mb-0"),
                            dbc.Badge("第3步", color="primary", className="ms-auto")
                        ]),
                        dbc.CardBody([
                            backtest_components.create_results_display("backtest")
                        ])
                    ])
                ], width=12)
            ], className="mb-4"),
            
            # 快速操作区域
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader([
                            html.H5("快速操作", className="mb-0")
                        ]),
                        dbc.CardBody([
                            create_quick_actions_panel()
                        ])
                    ])
                ], width=12)
            ])
        ], fluid=True),
        
        # 隐藏的数据存储
        dcc.Store(id="backtest-current-strategy"),
        dcc.Store(id="backtest-current-config"),
        dcc.Store(id="backtest-backtest-results"),
        dcc.Store(id="backtest-comparison-data"),
        dcc.Store(id="backtest-saved-strategies"),
        
        # 模态框
        create_strategy_comparison_modal(),
        create_strategy_save_modal(),
        create_export_modal()
    ])


def create_quick_actions_panel() -> html.Div:
    """
    创建快速操作面板
    
    Returns:
        快速操作面板组件
    """
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6("预设策略", className="mb-3"),
                dbc.ButtonGroup([
                    dbc.Button("保守型", id="backtest-preset-conservative", 
                              color="success", outline=True, size="sm"),
                    dbc.Button("平衡型", id="backtest-preset-balanced", 
                              color="primary", outline=True, size="sm"),
                    dbc.Button("激进型", id="backtest-preset-aggressive", 
                              color="danger", outline=True, size="sm")
                ], className="w-100")
            ], width=4),
            
            dbc.Col([
                html.H6("快速回测", className="mb-3"),
                dbc.ButtonGroup([
                    dbc.Button("1年", id="backtest-quick-1y", 
                              color="info", outline=True, size="sm"),
                    dbc.Button("3年", id="backtest-quick-3y", 
                              color="info", outline=True, size="sm"),
                    dbc.Button("5年", id="backtest-quick-5y", 
                              color="info", outline=True, size="sm"),
                    dbc.Button("全部", id="backtest-quick-all", 
                              color="info", outline=True, size="sm")
                ], className="w-100")
            ], width=4),
            
            dbc.Col([
                html.H6("策略管理", className="mb-3"),
                dbc.ButtonGroup([
                    dbc.Button("保存策略", id="backtest-save-strategy-btn", 
                              color="success", outline=True, size="sm"),
                    dbc.Button("加载策略", id="backtest-load-strategy-btn", 
                              color="primary", outline=True, size="sm"),
                    dbc.Button("策略库", id="backtest-strategy-library-btn", 
                              color="info", outline=True, size="sm")
                ], className="w-100")
            ], width=4)
        ])
    ])


def create_strategy_comparison_modal() -> dbc.Modal:
    """
    创建策略比较模态框
    
    Returns:
        策略比较模态框组件
    """
    return dbc.Modal([
        dbc.ModalHeader([
            dbc.ModalTitle("策略比较")
        ]),
        dbc.ModalBody([
            html.Div(id="backtest-comparison-content", children=[
                dbc.Alert("请先运行多个策略的回测以进行比较", color="info")
            ])
        ]),
        dbc.ModalFooter([
            dbc.Button("导出比较报告", id="backtest-export-comparison", 
                      color="primary", className="me-2"),
            dbc.Button("关闭", id="backtest-close-comparison", 
                      color="secondary")
        ])
    ], id="backtest-comparison-modal", size="xl")


def create_strategy_save_modal() -> dbc.Modal:
    """
    创建策略保存模态框
    
    Returns:
        策略保存模态框组件
    """
    return dbc.Modal([
        dbc.ModalHeader([
            dbc.ModalTitle("保存策略")
        ]),
        dbc.ModalBody([
            dbc.Form([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("策略名称"),
                        dbc.Input(
                            id="backtest-strategy-name-input",
                            placeholder="请输入策略名称"
                        )
                    ], width=12)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Label("策略描述"),
                        dbc.Textarea(
                            id="backtest-strategy-description-input",
                            placeholder="请输入策略描述（可选）",
                            rows=3
                        )
                    ], width=12)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Label("标签"),
                        dbc.Input(
                            id="backtest-strategy-tags-input",
                            placeholder="请输入标签，用逗号分隔"
                        )
                    ], width=12)
                ])
            ])
        ]),
        dbc.ModalFooter([
            dbc.Button("保存", id="backtest-confirm-save-strategy", 
                      color="primary", className="me-2"),
            dbc.Button("取消", id="backtest-cancel-save-strategy", 
                      color="secondary")
        ])
    ], id="backtest-save-strategy-modal")


def create_export_modal() -> dbc.Modal:
    """
    创建导出模态框
    
    Returns:
        导出模态框组件
    """
    return dbc.Modal([
        dbc.ModalHeader([
            dbc.ModalTitle("导出回测结果")
        ]),
        dbc.ModalBody([
            dbc.Form([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("导出格式"),
                        dbc.RadioItems(
                            id="backtest-export-format",
                            options=[
                                {"label": "Excel报告", "value": "excel"},
                                {"label": "PDF报告", "value": "pdf"},
                                {"label": "JSON数据", "value": "json"},
                                {"label": "CSV数据", "value": "csv"}
                            ],
                            value="excel",
                            inline=True
                        )
                    ], width=12)
                ], className="mb-3"),
                
                dbc.Row([
                    dbc.Col([
                        dbc.Label("包含内容"),
                        dbc.Checklist(
                            id="backtest-export-content",
                            options=[
                                {"label": "绩效摘要", "value": "summary"},
                                {"label": "详细指标", "value": "metrics"},
                                {"label": "交易记录", "value": "trades"},
                                {"label": "资金曲线图", "value": "equity_curve"},
                                {"label": "回撤分析", "value": "drawdown"},
                                {"label": "风险分析", "value": "risk"}
                            ],
                            value=["summary", "metrics", "equity_curve"],
                            inline=True
                        )
                    ], width=12)
                ])
            ])
        ]),
        dbc.ModalFooter([
            dbc.Button("导出", id="backtest-confirm-export", 
                      color="primary", className="me-2"),
            dbc.Button("取消", id="backtest-cancel-export", 
                      color="secondary")
        ])
    ], id="backtest-export-modal")


def create_help_section() -> dbc.Collapse:
    """
    创建帮助说明区域
    
    Returns:
        帮助说明组件
    """
    return dbc.Collapse([
        dbc.Card([
            dbc.CardBody([
                html.H5("使用说明"),
                html.Ol([
                    html.Li("选择要测试的交易策略"),
                    html.Li("配置策略参数和回测设置"),
                    html.Li("点击"开始回测"执行策略验证"),
                    html.Li("查看回测结果和绩效分析"),
                    html.Li("导出报告或保存策略配置")
                ]),
                
                html.H6("策略说明", className="mt-4"),
                html.Ul([
                    html.Li("双均线交叉：基于快慢移动平均线交叉的趋势跟踪策略"),
                    html.Li("RSI反转：基于RSI超买超卖的反转交易策略"),
                    html.Li("布林带突破：基于布林带突破和回归的交易策略"),
                    html.Li("MACD背离：基于MACD金叉死叉的交易策略"),
                    html.Li("多指标综合：综合多个技术指标的复合策略")
                ]),
                
                html.H6("风险提示", className="mt-4"),
                dbc.Alert([
                    html.Strong("重要提示："),
                    " 回测结果仅供参考，不构成投资建议。历史表现不代表未来收益，实际交易中可能面临更多风险因素。"
                ], color="warning")
            ])
        ])
    ], id="backtest-help-collapse")


# 页面布局
layout = create_backtest_page()
