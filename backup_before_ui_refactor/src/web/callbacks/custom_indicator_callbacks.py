# -*- coding: utf-8 -*-
"""
自定义指标回调函数 - 处理自定义指标相关的用户交互
"""

import logging
from typing import Dict, List, Optional, Any, Union, Tuple
import pandas as pd
import json
from datetime import datetime

from dash import callback, Input, Output, State, no_update, ctx
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go

from ...features.custom_indicator_framework import (
    global_indicator_registry,
    global_calculation_engine,
    IndicatorCategory,
    ParameterType
)
from ..components.custom_indicator_components import custom_indicator_components

logger = logging.getLogger(__name__)

def register_custom_indicator_callbacks(app):
    """
    注册自定义指标相关的回调函数
    
    Args:
        app: Dash应用实例
    """
    
    @app.callback(
        [Output('custom-indicator-selector', 'options'),
         Output('custom-indicator-info', 'children')],
        [Input('custom-indicator-category-filter', 'value'),
         Input('custom-indicator-selector', 'value')]
    )
    def update_indicator_selector(category_filter, selected_indicator):
        """更新指标选择器和信息显示"""
        # 获取指标列表
        if category_filter:
            try:
                category = IndicatorCategory(category_filter)
                indicators = global_indicator_registry.list_indicators(category)
            except ValueError:
                indicators = global_indicator_registry.list_indicators()
        else:
            indicators = global_indicator_registry.list_indicators()
        
        # 生成选项
        options = []
        for indicator in indicators:
            options.append({
                "label": indicator.display_name,
                "value": indicator.name
            })
        
        # 生成信息显示
        info_content = []
        if selected_indicator:
            indicator = global_indicator_registry.get_indicator(selected_indicator)
            if indicator:
                info_content = custom_indicator_components.create_indicator_info_display(indicator.metadata)
            else:
                info_content = dbc.Alert("指标不存在", color="warning")
        else:
            info_content = dbc.Alert("请选择一个指标查看详细信息", color="info")
        
        return options, info_content
    
    @app.callback(
        [Output('custom-indicator-parameters', 'children'),
         Output('custom-indicator-apply', 'disabled'),
         Output('custom-indicator-reset', 'disabled'),
         Output('custom-indicator-save-template', 'disabled'),
         Output('custom-indicator-current-indicator', 'data')],
        [Input('custom-indicator-selector', 'value')]
    )
    def update_parameter_configurator(selected_indicator):
        """更新参数配置器"""
        if not selected_indicator:
            return (
                dbc.Alert("请先选择一个指标", color="info"),
                True, True, True, None
            )
        
        indicator = global_indicator_registry.get_indicator(selected_indicator)
        if not indicator:
            return (
                dbc.Alert("指标不存在", color="warning"),
                True, True, True, None
            )
        
        # 生成参数输入组件
        parameter_inputs = []
        for param_def in indicator.metadata.parameters:
            input_group = custom_indicator_components.create_parameter_input(param_def)
            input_group.children[1].id = f"custom-indicator-param-{param_def.name}"
            parameter_inputs.append(input_group)
        
        if not parameter_inputs:
            parameter_inputs = [dbc.Alert("此指标无需配置参数", color="info")]
        
        return (
            parameter_inputs,
            False, False, False,
            {
                "name": selected_indicator,
                "parameters": {param.name: param.default_value for param in indicator.metadata.parameters}
            }
        )
    
    @app.callback(
        [Output('custom-indicator-current-parameters', 'data'),
         Output('custom-indicator-calculate', 'disabled')],
        [Input('custom-indicator-apply', 'n_clicks')],
        [State('custom-indicator-current-indicator', 'data')] + 
        [State(f'custom-indicator-param-{param.name}', 'value') 
         for indicator in global_indicator_registry.indicators.values() 
         for param in indicator.metadata.parameters]
    )
    def apply_parameter_configuration(apply_clicks, current_indicator, *param_values):
        """应用参数配置"""
        if not apply_clicks or not current_indicator:
            return no_update, True
        
        indicator_name = current_indicator["name"]
        indicator = global_indicator_registry.get_indicator(indicator_name)
        
        if not indicator:
            return no_update, True
        
        # 收集参数值
        parameters = {}
        param_index = 0
        
        for param_def in indicator.metadata.parameters:
            if param_index < len(param_values):
                value = param_values[param_index]
                
                # 处理不同类型的参数值
                if param_def.type == ParameterType.BOOLEAN:
                    value = bool(value and len(value) > 0)
                elif param_def.type == ParameterType.INTEGER:
                    try:
                        value = int(value) if value is not None else param_def.default_value
                    except (ValueError, TypeError):
                        value = param_def.default_value
                elif param_def.type == ParameterType.FLOAT:
                    try:
                        value = float(value) if value is not None else param_def.default_value
                    except (ValueError, TypeError):
                        value = param_def.default_value
                
                parameters[param_def.name] = value
                param_index += 1
        
        return parameters, False
    
    @app.callback(
        Output('custom-indicator-template-selector', 'options'),
        [Input('custom-indicator-save-template', 'n_clicks')],
        prevent_initial_call=True
    )
    def refresh_template_list(save_clicks):
        """刷新模板列表"""
        templates = global_indicator_registry.list_templates()
        return [{"label": name, "value": name} for name in templates]
    
    @app.callback(
        [Output('custom-indicator-template-info', 'children'),
         Output('custom-indicator-load-template', 'disabled')],
        [Input('custom-indicator-template-selector', 'value')]
    )
    def update_template_info(selected_template):
        """更新模板信息"""
        if not selected_template:
            return dbc.Alert("请选择一个模板", color="info"), True
        
        template = global_indicator_registry.load_template(selected_template)
        if not template:
            return dbc.Alert("模板不存在", color="warning"), True
        
        info_content = dbc.Alert([
            html.H6(f"模板: {selected_template}"),
            html.P(f"指标: {template['indicator_name']}"),
            html.P(f"描述: {template.get('description', '无描述')}"),
            html.P(f"创建时间: {template.get('created_date', '未知')}"),
            html.Hr(),
            html.H6("参数配置:"),
            html.Pre(json.dumps(template['parameters'], indent=2, ensure_ascii=False))
        ], color="info")
        
        return info_content, False
    
    @app.callback(
        [Output('custom-indicator-results', 'children'),
         Output('custom-indicator-chart', 'children'),
         Output('custom-indicator-calculation-result', 'data')],
        [Input('custom-indicator-calculate', 'n_clicks')],
        [State('custom-indicator-current-indicator', 'data'),
         State('custom-indicator-current-parameters', 'data'),
         State('custom-indicator-options', 'value'),
         State('current-stock-data', 'data')]  # 假设有当前股票数据
    )
    def calculate_custom_indicator(calculate_clicks, current_indicator, current_parameters, options, stock_data):
        """计算自定义指标"""
        if not calculate_clicks or not current_indicator or not stock_data:
            return no_update, no_update, no_update
        
        try:
            # 转换股票数据为DataFrame
            df = pd.DataFrame(stock_data)
            
            # 计算指标
            use_cache = "use_cache" in (options or [])
            show_chart = "show_chart" in (options or [])
            
            result = global_calculation_engine.calculate_indicator(
                current_indicator["name"],
                df,
                current_parameters or {},
                use_cache
            )
            
            # 生成结果显示
            result_display = custom_indicator_components.create_calculation_result_display({
                "success": result.success,
                "values": result.values,
                "calculation_time": result.calculation_time,
                "error_message": result.error_message
            })
            
            # 生成图表
            chart_content = []
            if show_chart and result.success and result.values:
                chart_content = create_indicator_chart(result, df)
            
            return result_display, chart_content, {
                "success": result.success,
                "values": result.values,
                "metadata": {
                    "name": result.metadata.name,
                    "display_name": result.metadata.display_name
                },
                "calculation_time": result.calculation_time
            }
            
        except Exception as e:
            logger.error(f"计算自定义指标失败: {e}")
            error_display = dbc.Alert([
                html.H6("计算失败"),
                html.P(str(e))
            ], color="danger")
            
            return error_display, [], {"success": False, "error": str(e)}


def create_indicator_chart(result, data: pd.DataFrame) -> dcc.Graph:
    """
    创建指标图表
    
    Args:
        result: 计算结果
        data: 原始数据
        
    Returns:
        图表组件
    """
    fig = go.Figure()
    
    # 添加价格线（如果有收盘价）
    if "close" in data.columns:
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data["close"],
            mode="lines",
            name="收盘价",
            line=dict(color="blue"),
            yaxis="y1"
        ))
    
    # 添加指标线
    colors = ["red", "green", "orange", "purple", "brown"]
    color_index = 0
    
    for col_name, col_values in result.values.items():
        if col_values:
            fig.add_trace(go.Scatter(
                x=data.index[:len(col_values)],
                y=col_values,
                mode="lines",
                name=col_name,
                line=dict(color=colors[color_index % len(colors)]),
                yaxis="y2"
            ))
            color_index += 1
    
    # 设置布局
    fig.update_layout(
        title=f"{result.metadata.display_name} 指标图表",
        xaxis_title="时间",
        yaxis=dict(
            title="价格",
            side="left"
        ),
        yaxis2=dict(
            title="指标值",
            side="right",
            overlaying="y"
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        height=400
    )
    
    return dcc.Graph(figure=fig)


# 快速注册回调函数
def register_quick_custom_indicator_callbacks(app, component_id: str):
    """
    注册快速自定义指标回调函数
    
    Args:
        app: Dash应用实例
        component_id: 组件ID前缀
    """
    
    @app.callback(
        Output(f'{component_id}-quick-result', 'children'),
        [Input(f'{component_id}-quick-calculate', 'n_clicks')],
        [State(f'{component_id}-quick-indicator', 'value'),
         State(f'{component_id}-quick-parameters', 'value'),
         State('current-stock-data', 'data')]
    )
    def handle_quick_calculation(calculate_clicks, indicator_name, parameters_json, stock_data):
        """处理快速计算"""
        if not calculate_clicks or not indicator_name or not stock_data:
            return no_update
        
        try:
            # 解析参数
            parameters = json.loads(parameters_json) if parameters_json else {}
            
            # 转换数据
            df = pd.DataFrame(stock_data)
            
            # 计算指标
            result = global_calculation_engine.calculate_indicator(indicator_name, df, parameters)
            
            if result.success:
                return dbc.Alert(
                    f"计算成功！耗时: {result.calculation_time:.3f} 秒",
                    color="success",
                    dismissable=True
                )
            else:
                return dbc.Alert(
                    f"计算失败: {result.error_message}",
                    color="danger",
                    dismissable=True
                )
                
        except Exception as e:
            return dbc.Alert(
                f"计算失败: {str(e)}",
                color="danger",
                dismissable=True
            )
