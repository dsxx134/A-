# -*- coding: utf-8 -*-
"""
实时更新组件 - 提供数据的自动刷新和实时更新功能
"""

import logging
from typing import Dict, Any, Optional, Callable
from datetime import datetime
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback, ctx
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

class RealtimeUpdateManager:
    """实时更新管理器"""
    
    # 预定义的更新间隔（毫秒）
    UPDATE_INTERVALS = {
        "market": 30000,    # 市场数据：30秒
        "stock": 10000,     # 股票数据：10秒
        "index": 5000,      # 指数数据：5秒
        "sector": 60000,    # 板块数据：1分钟
        "news": 300000,     # 新闻数据：5分钟
    }
    
    def __init__(self):
        self.is_enabled = True
        self.last_update_time = None
    
    @staticmethod
    def create_update_interval(interval_id: str, update_type: str = "market", disabled: bool = False) -> dcc.Interval:
        """
        创建更新间隔组件
        
        Args:
            interval_id: 间隔组件ID
            update_type: 更新类型（market, stock, index等）
            disabled: 是否禁用自动更新
            
        Returns:
            dcc.Interval组件
        """
        interval_ms = RealtimeUpdateManager.UPDATE_INTERVALS.get(update_type, 30000)
        
        return dcc.Interval(
            id=interval_id,
            interval=interval_ms,
            n_intervals=0,
            disabled=disabled
        )
    
    @staticmethod
    def create_update_controls(control_id_prefix: str) -> html.Div:
        """
        创建更新控制组件
        
        Args:
            control_id_prefix: 控制组件ID前缀
            
        Returns:
            更新控制组件
        """
        return html.Div([
            dbc.Row([
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button([
                            html.I(className="fas fa-play me-1"),
                            "开启自动刷新"
                        ], 
                        id=f"{control_id_prefix}-start-btn",
                        color="success",
                        size="sm",
                        outline=True
                        ),
                        dbc.Button([
                            html.I(className="fas fa-pause me-1"),
                            "暂停自动刷新"
                        ], 
                        id=f"{control_id_prefix}-pause-btn",
                        color="warning",
                        size="sm",
                        outline=True,
                        disabled=True
                        ),
                        dbc.Button([
                            html.I(className="fas fa-sync-alt me-1"),
                            "手动刷新"
                        ], 
                        id=f"{control_id_prefix}-refresh-btn",
                        color="primary",
                        size="sm",
                        outline=True
                        )
                    ])
                ], width="auto"),
                dbc.Col([
                    html.Div([
                        html.I(className="fas fa-clock me-1"),
                        html.Span("最后更新: ", className="text-muted"),
                        html.Span(
                            "未更新",
                            id=f"{control_id_prefix}-last-update",
                            className="text-info"
                        )
                    ], className="d-flex align-items-center")
                ], width="auto")
            ], justify="between", align="center")
        ], className="update-controls mb-3 p-2 bg-light rounded")
    
    @staticmethod
    def create_loading_indicator(loading_id: str) -> dcc.Loading:
        """
        创建加载指示器
        
        Args:
            loading_id: 加载指示器ID
            
        Returns:
            加载指示器组件
        """
        return dcc.Loading(
            id=loading_id,
            type="default",
            children=html.Div(id=f"{loading_id}-content")
        )
    
    @staticmethod
    def create_update_status_badge(status_id: str) -> html.Div:
        """
        创建更新状态徽章
        
        Args:
            status_id: 状态徽章ID
            
        Returns:
            状态徽章组件
        """
        return html.Div([
            dbc.Badge([
                html.I(className="fas fa-circle me-1"),
                "实时更新"
            ], 
            id=status_id,
            color="success",
            className="status-badge"
            )
        ])
    
    @staticmethod
    def format_update_time(timestamp: datetime = None) -> str:
        """
        格式化更新时间
        
        Args:
            timestamp: 时间戳
            
        Returns:
            格式化的时间字符串
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        return timestamp.strftime("%H:%M:%S")
    
    @staticmethod
    def create_data_freshness_indicator(data_time: datetime, threshold_minutes: int = 5) -> html.Div:
        """
        创建数据新鲜度指示器
        
        Args:
            data_time: 数据时间
            threshold_minutes: 新鲜度阈值（分钟）
            
        Returns:
            新鲜度指示器
        """
        now = datetime.now()
        time_diff = (now - data_time).total_seconds() / 60  # 转换为分钟
        
        if time_diff <= threshold_minutes:
            color = "success"
            icon = "fa-check-circle"
            text = "数据新鲜"
        elif time_diff <= threshold_minutes * 2:
            color = "warning"
            icon = "fa-exclamation-triangle"
            text = "数据较旧"
        else:
            color = "danger"
            icon = "fa-times-circle"
            text = "数据过期"
        
        return html.Div([
            html.I(className=f"fas {icon} me-1"),
            html.Span(text),
            html.Small(f" ({int(time_diff)}分钟前)", className="text-muted ms-1")
        ], className=f"text-{color} data-freshness")

def create_realtime_market_page_with_updates(app_instance) -> html.Div:
    """
    创建带实时更新的市场页面
    
    Args:
        app_instance: Dash应用实例
        
    Returns:
        带实时更新的市场页面
    """
    from ..pages.market import create_market_page, _get_market_data
    
    # 创建基础页面
    base_page = create_market_page(app_instance)
    
    # 添加实时更新组件
    update_components = html.Div([
        # 更新间隔组件
        RealtimeUpdateManager.create_update_interval(
            interval_id="market-update-interval",
            update_type="market"
        ),
        
        # 更新控制组件
        RealtimeUpdateManager.create_update_controls("market-update"),
        
        # 状态存储
        dcc.Store(id="market-auto-update-enabled", data=True),
        dcc.Store(id="market-last-data", data={}),
        
        # 基础页面内容
        html.Div(id="market-page-content", children=base_page)
    ])
    
    return update_components

def register_realtime_callbacks(app):
    """
    注册实时更新回调函数
    
    Args:
        app: Dash应用实例
    """
    
    @app.callback(
        [Output("market-update-interval", "disabled"),
         Output("market-update-start-btn", "disabled"),
         Output("market-update-pause-btn", "disabled"),
         Output("market-auto-update-enabled", "data")],
        [Input("market-update-start-btn", "n_clicks"),
         Input("market-update-pause-btn", "n_clicks")],
        [State("market-auto-update-enabled", "data")]
    )
    def toggle_auto_update(start_clicks, pause_clicks, current_enabled):
        """切换自动更新状态"""
        if ctx.triggered:
            button_id = ctx.triggered[0]["prop_id"].split(".")[0]
            
            if button_id == "market-update-start-btn":
                # 开启自动更新
                return False, True, False, True
            elif button_id == "market-update-pause-btn":
                # 暂停自动更新
                return True, False, True, False
        
        # 默认状态
        return False, True, False, current_enabled
    
    @app.callback(
        [Output("market-page-content", "children"),
         Output("market-update-last-update", "children"),
         Output("market-last-data", "data")],
        [Input("market-update-interval", "n_intervals"),
         Input("market-update-refresh-btn", "n_clicks")],
        [State("market-auto-update-enabled", "data"),
         State("market-last-data", "data")]
    )
    def update_market_data(n_intervals, refresh_clicks, auto_enabled, last_data):
        """更新市场数据"""
        try:
            # 检查是否需要更新
            should_update = False
            
            if ctx.triggered:
                trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
                
                if trigger_id == "market-update-interval" and auto_enabled:
                    should_update = True
                elif trigger_id == "market-update-refresh-btn":
                    should_update = True
            
            if should_update:
                logger.info("正在更新市场数据...")
                
                # 获取新数据
                from ..pages.market import create_market_page
                
                class MockApp:
                    def __init__(self):
                        self.config = {}
                
                new_page = create_market_page(MockApp())
                update_time = RealtimeUpdateManager.format_update_time()
                
                logger.info("市场数据更新完成")
                
                return new_page, update_time, {"last_update": datetime.now().isoformat()}
            
            # 如果不需要更新，返回当前内容
            from ..pages.market import create_market_page
            
            class MockApp:
                def __init__(self):
                    self.config = {}
            
            current_page = create_market_page(MockApp())
            current_time = last_data.get("last_update", "未更新")
            
            if isinstance(current_time, str) and current_time != "未更新":
                try:
                    dt = datetime.fromisoformat(current_time)
                    current_time = RealtimeUpdateManager.format_update_time(dt)
                except:
                    current_time = "未更新"
            
            return current_page, current_time, last_data
            
        except Exception as e:
            logger.error(f"更新市场数据失败: {e}")
            
            # 返回错误页面
            error_page = html.Div([
                dbc.Alert([
                    html.H4([
                        html.I(className="fas fa-exclamation-triangle me-2"),
                        "数据更新失败"
                    ]),
                    html.P(f"错误信息: {str(e)}"),
                    html.P("请检查网络连接或稍后重试。", className="mb-0")
                ], color="danger")
            ])
            
            return error_page, "更新失败", last_data
