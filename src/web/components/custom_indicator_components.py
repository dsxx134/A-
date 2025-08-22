# -*- coding: utf-8 -*-
"""
自定义指标Web组件 - 提供自定义指标的参数配置界面和管理功能
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback, no_update
import plotly.graph_objects as go
import plotly.express as px

from ...features.custom_indicator_framework import (
    global_indicator_registry,
    global_calculation_engine,
    IndicatorCategory,
    ParameterType,
    ParameterDefinition,
    IndicatorMetadata
)

logger = logging.getLogger(__name__)

class CustomIndicatorComponents:
    """自定义指标组件管理器"""
    
    def __init__(self):
        """初始化组件管理器"""
        self.registry = global_indicator_registry
        self.engine = global_calculation_engine
    
    def create_indicator_selector(self, component_id: str = "custom-indicator") -> dbc.Card:
        """
        创建指标选择器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            指标选择器组件
        """
        # 获取所有指标
        indicators = self.registry.list_indicators()
        
        # 按分类分组
        category_options = []
        for category in IndicatorCategory:
            category_indicators = [ind for ind in indicators if ind.category == category]
            if category_indicators:
                category_options.append({
                    "label": category.value.replace("_", " ").title(),
                    "value": category.value
                })
        
        indicator_options = []
        for indicator in indicators:
            indicator_options.append({
                "label": indicator.display_name,
                "value": indicator.name
            })
        
        return dbc.Card([
            dbc.CardHeader([
                html.H5("指标选择", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("指标分类"),
                        dcc.Dropdown(
                            id=f"{component_id}-category-filter",
                            options=category_options,
                            placeholder="选择分类（可选）",
                            clearable=True
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("选择指标"),
                        dcc.Dropdown(
                            id=f"{component_id}-selector",
                            options=indicator_options,
                            placeholder="选择要使用的指标"
                        )
                    ], width=6)
                ]),
                html.Hr(),
                html.Div(id=f"{component_id}-info", className="mt-3")
            ])
        ])
    
    def create_parameter_configurator(self, component_id: str = "custom-indicator") -> dbc.Card:
        """
        创建参数配置器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            参数配置器组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("参数配置", className="mb-0")
            ]),
            dbc.CardBody([
                html.Div(id=f"{component_id}-parameters", children=[
                    dbc.Alert("请先选择一个指标", color="info")
                ]),
                html.Hr(),
                dbc.Row([
                    dbc.Col([
                        dbc.Button(
                            "应用配置",
                            id=f"{component_id}-apply",
                            color="primary",
                            disabled=True
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            "重置默认值",
                            id=f"{component_id}-reset",
                            color="secondary",
                            outline=True,
                            disabled=True
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            "保存为模板",
                            id=f"{component_id}-save-template",
                            color="success",
                            outline=True,
                            disabled=True
                        )
                    ], width="auto")
                ])
            ])
        ])
    
    def create_template_manager(self, component_id: str = "custom-indicator") -> dbc.Card:
        """
        创建模板管理器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            模板管理器组件
        """
        templates = self.registry.list_templates()
        template_options = [{"label": name, "value": name} for name in templates]
        
        return dbc.Card([
            dbc.CardHeader([
                html.H5("模板管理", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("选择模板"),
                        dcc.Dropdown(
                            id=f"{component_id}-template-selector",
                            options=template_options,
                            placeholder="选择已保存的模板"
                        )
                    ], width=8),
                    dbc.Col([
                        dbc.Button(
                            "加载模板",
                            id=f"{component_id}-load-template",
                            color="info",
                            className="mt-4",
                            disabled=True
                        )
                    ], width=4)
                ]),
                html.Hr(),
                html.Div(id=f"{component_id}-template-info")
            ])
        ])
    
    def create_calculation_panel(self, component_id: str = "custom-indicator") -> dbc.Card:
        """
        创建计算面板
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            计算面板组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5("计算结果", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Button(
                            "计算指标",
                            id=f"{component_id}-calculate",
                            color="primary",
                            size="lg",
                            disabled=True
                        )
                    ], width="auto"),
                    dbc.Col([
                        dbc.Checklist(
                            id=f"{component_id}-options",
                            options=[
                                {"label": "使用缓存", "value": "use_cache"},
                                {"label": "显示图表", "value": "show_chart"}
                            ],
                            value=["use_cache", "show_chart"],
                            inline=True
                        )
                    ], width="auto")
                ]),
                html.Hr(),
                html.Div(id=f"{component_id}-results"),
                html.Div(id=f"{component_id}-chart")
            ])
        ])
    
    def create_complete_interface(self, component_id: str = "custom-indicator") -> html.Div:
        """
        创建完整的自定义指标界面
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            完整界面组件
        """
        return html.Div([
            dbc.Row([
                dbc.Col([
                    self.create_indicator_selector(component_id)
                ], width=12)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    self.create_parameter_configurator(component_id)
                ], width=6),
                dbc.Col([
                    self.create_template_manager(component_id)
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    self.create_calculation_panel(component_id)
                ], width=12)
            ]),
            
            # 隐藏的存储组件
            dcc.Store(id=f"{component_id}-current-indicator"),
            dcc.Store(id=f"{component_id}-current-parameters"),
            dcc.Store(id=f"{component_id}-calculation-result")
        ])
    
    def create_parameter_input(self, param_def: ParameterDefinition, current_value: Any = None) -> html.Div:
        """
        根据参数定义创建输入组件

        Args:
            param_def: 参数定义
            current_value: 当前值

        Returns:
            参数输入组件
        """
        value = current_value if current_value is not None else param_def.default_value
        
        if param_def.type == ParameterType.INTEGER:
            input_component = dbc.Input(
                type="number",
                value=value,
                min=param_def.min_value,
                max=param_def.max_value,
                step=1
            )
        elif param_def.type == ParameterType.FLOAT:
            input_component = dbc.Input(
                type="number",
                value=value,
                min=param_def.min_value,
                max=param_def.max_value,
                step=0.01
            )
        elif param_def.type == ParameterType.BOOLEAN:
            input_component = dbc.Checklist(
                options=[{"label": "", "value": True}],
                value=[True] if value else [],
                inline=True
            )
        elif param_def.type == ParameterType.STRING:
            input_component = dbc.Input(
                type="text",
                value=value
            )
        elif param_def.type == ParameterType.CHOICE:
            options = [{"label": str(choice), "value": choice} for choice in param_def.choices]
            input_component = dcc.Dropdown(
                options=options,
                value=value
            )
        else:
            input_component = dbc.Input(
                type="text",
                value=str(value)
            )
        
        return html.Div([
            dbc.Label([
                param_def.name,
                html.Span(" *", className="text-danger") if param_def.required else "",
                html.Small(f" ({param_def.description})", className="text-muted") if param_def.description else ""
            ]),
            input_component
        ], className="mb-3")
    
    def create_indicator_info_display(self, metadata: IndicatorMetadata) -> html.Div:
        """
        创建指标信息显示
        
        Args:
            metadata: 指标元数据
            
        Returns:
            信息显示组件
        """
        return html.Div([
            dbc.Alert([
                html.H6(metadata.display_name, className="mb-2"),
                html.P(metadata.description, className="mb-2"),
                html.Small([
                    f"分类: {metadata.category.value.replace('_', ' ').title()} | ",
                    f"作者: {metadata.author} | ",
                    f"版本: {metadata.version}"
                ], className="text-muted")
            ], color="info"),
            
            dbc.Row([
                dbc.Col([
                    html.H6("输入要求"),
                    html.Ul([
                        html.Li(col) for col in metadata.required_columns
                    ])
                ], width=6),
                dbc.Col([
                    html.H6("输出列"),
                    html.Ul([
                        html.Li(col) for col in metadata.output_columns
                    ])
                ], width=6)
            ]) if metadata.required_columns or metadata.output_columns else html.Div(),
            
            html.Div([
                html.H6("标签"),
                html.Div([
                    dbc.Badge(tag, color="secondary", className="me-1")
                    for tag in metadata.tags
                ])
            ]) if metadata.tags else html.Div()
        ])
    
    def create_calculation_result_display(self, result: Dict[str, Any]) -> html.Div:
        """
        创建计算结果显示
        
        Args:
            result: 计算结果
            
        Returns:
            结果显示组件
        """
        if not result.get("success", False):
            return dbc.Alert([
                html.H6("计算失败", className="mb-2"),
                html.P(result.get("error_message", "未知错误"))
            ], color="danger")
        
        # 成功结果
        values = result.get("values", {})
        calculation_time = result.get("calculation_time", 0)
        
        result_cards = []
        for col_name, col_values in values.items():
            if col_values:
                latest_value = col_values[-1] if col_values else 0
                result_cards.append(
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.H6(col_name, className="card-title"),
                                html.H4(f"{latest_value:.4f}", className="text-primary"),
                                html.Small(f"共 {len(col_values)} 个数据点", className="text-muted")
                            ])
                        ])
                    ], width=6, lg=4)
                )
        
        return html.Div([
            dbc.Alert([
                html.H6("计算成功", className="mb-2"),
                html.P(f"计算耗时: {calculation_time:.3f} 秒")
            ], color="success"),
            
            dbc.Row(result_cards) if result_cards else html.Div(),
            
            html.Hr(),
            
            html.Details([
                html.Summary("查看详细数据"),
                html.Pre(str(values), className="mt-2", style={"max-height": "200px", "overflow-y": "auto"})
            ])
        ])


# 全局组件管理器实例
custom_indicator_components = CustomIndicatorComponents()
