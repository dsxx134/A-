# -*- coding: utf-8 -*-
"""
错误处理和容错机制组件 - 提供完善的错误处理和用户友好的错误显示
"""

import logging
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
import traceback
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

class ErrorHandler:
    """错误处理器"""
    
    # 错误类型定义
    ERROR_TYPES = {
        "network": {
            "icon": "fas fa-wifi",
            "color": "warning",
            "title": "网络连接错误",
            "description": "无法连接到数据源，请检查网络连接"
        },
        "data": {
            "icon": "fas fa-database",
            "color": "danger", 
            "title": "数据获取失败",
            "description": "数据源暂时不可用，请稍后重试"
        },
        "timeout": {
            "icon": "fas fa-clock",
            "color": "warning",
            "title": "请求超时",
            "description": "数据请求超时，请检查网络状况"
        },
        "permission": {
            "icon": "fas fa-lock",
            "color": "danger",
            "title": "权限不足",
            "description": "没有访问该数据的权限"
        },
        "validation": {
            "icon": "fas fa-exclamation-triangle",
            "color": "warning",
            "title": "数据验证失败",
            "description": "接收到的数据格式不正确"
        },
        "system": {
            "icon": "fas fa-cog",
            "color": "danger",
            "title": "系统错误",
            "description": "系统内部错误，请联系技术支持"
        }
    }
    
    def __init__(self):
        self.error_count = 0
        self.last_error_time = None
        self.error_history = []
    
    @staticmethod
    def classify_error(error: Exception) -> str:
        """
        根据异常类型分类错误

        Args:
            error: 异常对象

        Returns:
            错误类型字符串
        """
        error_str = str(error).lower()
        error_type = type(error).__name__.lower()

        # 首先根据异常类型进行分类
        if 'connectionerror' in error_type or 'networkerror' in error_type:
            return "network"
        elif 'timeouterror' in error_type or 'timeout' in error_type:
            return "timeout"
        elif 'permissionerror' in error_type or 'permission' in error_type:
            return "permission"
        elif 'valueerror' in error_type or 'typeerror' in error_type:
            return "validation"

        # 然后根据错误消息内容进行分类
        # 网络相关错误
        elif any(keyword in error_str for keyword in ['connection', 'network', 'unreachable', 'dns']):
            return "network"
        elif any(keyword in error_str for keyword in ['timeout', 'timed out']):
            return "timeout"
        # 数据相关错误
        elif any(keyword in error_str for keyword in ['data', 'empty', 'null', 'none']):
            return "data"
        # 权限相关错误
        elif any(keyword in error_str for keyword in ['permission', 'unauthorized', 'forbidden', 'access denied']):
            return "permission"
        # 验证相关错误
        elif any(keyword in error_str for keyword in ['validation', 'invalid', 'format', 'parse']):
            return "validation"
        # 系统错误
        else:
            return "system"
    
    @staticmethod
    def create_error_alert(
        error: Exception = None,
        error_type: str = "system",
        custom_message: str = None,
        show_details: bool = False,
        show_retry: bool = True,
        retry_callback_id: str = None
    ) -> dbc.Alert:
        """
        创建错误提示组件
        
        Args:
            error: 异常对象
            error_type: 错误类型
            custom_message: 自定义错误消息
            show_details: 是否显示详细错误信息
            show_retry: 是否显示重试按钮
            retry_callback_id: 重试按钮的回调ID
            
        Returns:
            错误提示组件
        """
        if error:
            error_type = ErrorHandler.classify_error(error)
        
        error_config = ErrorHandler.ERROR_TYPES.get(error_type, ErrorHandler.ERROR_TYPES["system"])
        
        # 错误标题
        title_content = [
            html.I(className=f"{error_config['icon']} me-2"),
            error_config["title"]
        ]
        
        # 错误描述
        description = custom_message or error_config["description"]
        
        # 错误详情
        details = []
        if show_details and error:
            details = [
                html.Hr(),
                html.Details([
                    html.Summary("查看详细错误信息", className="text-muted"),
                    html.Pre(str(error), className="mt-2 p-2 bg-light rounded small")
                ])
            ]
        
        # 重试按钮
        retry_button = []
        if show_retry:
            retry_button = [
                html.Hr(),
                dbc.Button([
                    html.I(className="fas fa-redo me-1"),
                    "重试"
                ], 
                id=retry_callback_id or "error-retry-btn",
                color="outline-primary",
                size="sm"
                )
            ]
        
        return dbc.Alert([
            html.H5(title_content, className="alert-heading"),
            html.P(description, className="mb-0"),
            *details,
            *retry_button
        ], color=error_config["color"], className="error-alert")
    
    @staticmethod
    def create_fallback_content(
        content_type: str = "data",
        message: str = None
    ) -> html.Div:
        """
        创建降级内容
        
        Args:
            content_type: 内容类型
            message: 自定义消息
            
        Returns:
            降级内容组件
        """
        fallback_configs = {
            "data": {
                "icon": "fas fa-chart-line",
                "title": "数据暂时不可用",
                "message": "正在尝试获取数据，请稍候..."
            },
            "chart": {
                "icon": "fas fa-chart-bar",
                "title": "图表加载中",
                "message": "图表数据正在加载，请稍候..."
            },
            "table": {
                "icon": "fas fa-table",
                "title": "表格数据加载中",
                "message": "表格数据正在加载，请稍候..."
            }
        }
        
        config = fallback_configs.get(content_type, fallback_configs["data"])
        display_message = message or config["message"]
        
        return html.Div([
            html.Div([
                html.I(className=f"{config['icon']} fa-3x text-muted mb-3"),
                html.H5(config["title"], className="text-muted"),
                html.P(display_message, className="text-muted")
            ], className="text-center py-5")
        ], className="fallback-content")
    
    @staticmethod
    def create_loading_placeholder(
        loading_text: str = "加载中...",
        show_spinner: bool = True
    ) -> html.Div:
        """
        创建加载占位符
        
        Args:
            loading_text: 加载文本
            show_spinner: 是否显示加载动画
            
        Returns:
            加载占位符组件
        """
        spinner = []
        if show_spinner:
            spinner = [
                dbc.Spinner(size="lg", color="primary"),
                html.Br(),
                html.Br()
            ]
        
        return html.Div([
            html.Div([
                *spinner,
                html.H5(loading_text, className="text-muted")
            ], className="text-center py-5")
        ], className="loading-placeholder")
    
    @staticmethod
    def create_error_boundary(
        content: Any,
        error_callback: Callable = None,
        fallback_content: Any = None
    ) -> html.Div:
        """
        创建错误边界组件
        
        Args:
            content: 要保护的内容
            error_callback: 错误回调函数
            fallback_content: 降级内容
            
        Returns:
            错误边界组件
        """
        try:
            return html.Div([
                content
            ], className="error-boundary")
        except Exception as e:
            logger.error(f"错误边界捕获异常: {e}")
            
            if error_callback:
                error_callback(e)
            
            if fallback_content:
                return fallback_content
            else:
                return ErrorHandler.create_error_alert(
                    error=e,
                    show_details=True
                )
    
    @staticmethod
    def create_network_status_indicator(
        is_online: bool = True,
        last_check_time: datetime = None
    ) -> html.Div:
        """
        创建网络状态指示器
        
        Args:
            is_online: 是否在线
            last_check_time: 最后检查时间
            
        Returns:
            网络状态指示器
        """
        if is_online:
            color = "success"
            icon = "fa-wifi"
            text = "网络正常"
        else:
            color = "danger"
            icon = "fa-wifi"
            text = "网络异常"
        
        time_text = ""
        if last_check_time:
            time_text = f" (检查时间: {last_check_time.strftime('%H:%M:%S')})"
        
        return html.Div([
            dbc.Badge([
                html.I(className=f"fas {icon} me-1"),
                text
            ], color=color, className="network-status"),
            html.Small(time_text, className="text-muted ms-2")
        ], className="d-flex align-items-center")
    
    @staticmethod
    def create_retry_mechanism(
        retry_function: Callable,
        max_retries: int = 3,
        retry_delay: int = 1000,
        component_id: str = "retry-component"
    ) -> html.Div:
        """
        创建重试机制组件
        
        Args:
            retry_function: 重试函数
            max_retries: 最大重试次数
            retry_delay: 重试延迟（毫秒）
            component_id: 组件ID
            
        Returns:
            重试机制组件
        """
        return html.Div([
            dcc.Store(id=f"{component_id}-retry-count", data=0),
            dcc.Store(id=f"{component_id}-max-retries", data=max_retries),
            dcc.Interval(
                id=f"{component_id}-retry-interval",
                interval=retry_delay,
                n_intervals=0,
                disabled=True
            ),
            html.Div(id=f"{component_id}-content")
        ], id=component_id)

def create_error_monitoring_dashboard() -> html.Div:
    """
    创建错误监控仪表板
    
    Returns:
        错误监控仪表板
    """
    return html.Div([
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5([
                            html.I(className="fas fa-exclamation-triangle me-2"),
                            "错误监控"
                        ], className="mb-0")
                    ]),
                    dbc.CardBody([
                        html.Div(id="error-stats"),
                        html.Hr(),
                        html.Div(id="error-history")
                    ])
                ])
            ], md=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5([
                            html.I(className="fas fa-heartbeat me-2"),
                            "系统健康状态"
                        ], className="mb-0")
                    ]),
                    dbc.CardBody([
                        html.Div(id="system-health"),
                        html.Hr(),
                        html.Div(id="performance-metrics")
                    ])
                ])
            ], md=6)
        ])
    ], className="error-monitoring-dashboard")

def with_error_handling(func: Callable) -> Callable:
    """
    错误处理装饰器
    
    Args:
        func: 要装饰的函数
        
    Returns:
        装饰后的函数
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行失败: {e}")
            logger.error(traceback.format_exc())
            
            # 返回错误提示组件
            return ErrorHandler.create_error_alert(
                error=e,
                show_details=True,
                show_retry=True
            )
    
    return wrapper
