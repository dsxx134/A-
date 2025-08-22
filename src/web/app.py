# -*- coding: utf-8 -*-
"""
Dash应用主框架 - 应用初始化、路由管理和基础配置
提供统一的应用入口和配置管理
"""

import logging
import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
import os

from ..data.sources import DataSourceManager
from ..business import StockService, MarketService, AnalysisService
from ..core.config import get_config
from ..core.exceptions import ApplicationError

logger = logging.getLogger(__name__)

class DashApp:
    """Dash应用主类"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化Dash应用
        
        Args:
            config: 应用配置
        """
        self.config = config or get_config()
        
        # 初始化Dash应用
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[
                dbc.themes.BOOTSTRAP,
                "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css",
                "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
            ],
            external_scripts=[
                "https://cdn.plot.ly/plotly-latest.min.js"
            ],
            meta_tags=[
                {"name": "viewport", "content": "width=device-width, initial-scale=1"},
                {"name": "description", "content": "A股数据可视化平台 - 专业的股票数据分析工具"},
                {"name": "keywords", "content": "股票,A股,数据可视化,技术分析,投资"},
                {"name": "author", "content": "A股数据可视化平台"}
            ],
            title="A股数据可视化平台",
            update_title="正在更新...",
            suppress_callback_exceptions=True
        )
        
        # 设置应用配置
        self.app.config.suppress_callback_exceptions = True
        
        # 初始化业务服务
        self._initialize_services()
        
        # 设置布局
        self._setup_layout()
        
        # 注册回调函数
        self._register_callbacks()
        
        # 应用状态
        self.is_running = False
        self.start_time = None
        
        logger.info("Dash应用初始化完成")
    
    def _initialize_services(self):
        """初始化业务服务"""
        try:
            # 初始化数据源管理器
            data_sources_config = {}
            if hasattr(self.config, 'data_source') and self.config.data_source:
                data_sources_config = {
                    "primary_source": self.config.data_source.primary_source,
                    "backup_sources": getattr(self.config.data_source, 'backup_sources', []),
                    "cache_enabled": getattr(self.config.data_source, 'cache_enabled', True)
                }

            self.data_source_manager = DataSourceManager(data_sources_config)

            # 初始化业务服务
            self.stock_service = StockService(self.data_source_manager)
            self.market_service = MarketService(self.data_source_manager)
            self.analysis_service = AnalysisService(self.data_source_manager)
            
            logger.info("业务服务初始化完成")
            
        except Exception as e:
            logger.error(f"业务服务初始化失败: {e}")
            raise ApplicationError(f"服务初始化失败: {e}")
    
    def _setup_layout(self):
        """设置应用布局"""
        self.app.layout = html.Div([
            # 应用头部
            self._create_header(),
            
            # 导航栏
            self._create_navbar(),
            
            # 主要内容区域
            dcc.Location(id="url", refresh=False),
            html.Div(id="page-content", className="main-content"),
            
            # 页脚
            self._create_footer(),
            
            # 全局存储
            dcc.Store(id="global-store", storage_type="session"),
            dcc.Store(id="theme-store", storage_type="local", data={"theme": "light"}),
            
            # 全局间隔组件（用于定时更新）
            dcc.Interval(
                id="global-interval",
                interval=30*1000,  # 30秒更新一次
                n_intervals=0,
                disabled=False
            ),
            
            # 加载状态
            html.Div(id="loading-overlay", className="loading-overlay", style={"display": "none"}, children=[
                dbc.Spinner(color="primary", size="lg"),
                html.P("正在加载数据...", className="loading-text")
            ]),
            
            # 错误提示
            dbc.Toast(
                id="error-toast",
                header="错误提示",
                is_open=False,
                dismissable=True,
                duration=5000,
                icon="danger",
                style={"position": "fixed", "top": 66, "right": 10, "width": 350, "z-index": 9999}
            ),
            
            # 成功提示
            dbc.Toast(
                id="success-toast",
                header="操作成功",
                is_open=False,
                dismissable=True,
                duration=3000,
                icon="success",
                style={"position": "fixed", "top": 66, "right": 10, "width": 350, "z-index": 9999}
            )
        ], className="app-container")
    
    def _create_header(self):
        """创建应用头部"""
        return dbc.Container([
            dbc.Row([
                dbc.Col([
                    html.H1([
                        html.I(className="fas fa-chart-line me-2"),
                        "A股数据可视化平台"
                    ], className="app-title"),
                    html.P("专业的股票数据分析工具", className="app-subtitle")
                ], width=8),
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button([
                            html.I(className="fas fa-moon me-1"),
                            "深色模式"
                        ], id="theme-toggle", color="outline-secondary", size="sm"),
                        dbc.Button([
                            html.I(className="fas fa-cog me-1"),
                            "设置"
                        ], id="settings-btn", color="outline-primary", size="sm"),
                        dbc.Button([
                            html.I(className="fas fa-question-circle me-1"),
                            "帮助"
                        ], id="help-btn", color="outline-info", size="sm")
                    ], className="header-buttons")
                ], width=4, className="text-end")
            ], align="center")
        ], fluid=True, className="app-header")
    
    def _create_navbar(self):
        """创建导航栏"""
        return dbc.Navbar([
            dbc.Container([
                dbc.Nav([
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-home me-1"),
                        "首页"
                    ], href="/", id="nav-home", className="nav-link-custom")),
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-chart-area me-1"),
                        "市场概览"
                    ], href="/market", id="nav-market", className="nav-link-custom")),
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-search me-1"),
                        "股票分析"
                    ], href="/stock", id="nav-stock", className="nav-link-custom")),
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-balance-scale me-1"),
                        "股票对比"
                    ], href="/comparison", id="nav-comparison", className="nav-link-custom")),
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-layer-group me-1"),
                        "板块分析"
                    ], href="/sector", id="nav-sector", className="nav-link-custom")),
                    dbc.NavItem(dbc.NavLink([
                        html.I(className="fas fa-bell me-1"),
                        "实时监控"
                    ], href="/monitor", id="nav-monitor", className="nav-link-custom"))
                ], navbar=True, className="w-100 justify-content-center")
            ], fluid=True)
        ], color="primary", dark=True, className="main-navbar", sticky="top")
    
    def _create_footer(self):
        """创建页脚"""
        return dbc.Container([
            html.Hr(),
            dbc.Row([
                dbc.Col([
                    html.P([
                        "© 2024 A股数据可视化平台 | ",
                        html.A("GitHub", href="https://github.com", target="_blank", className="footer-link"),
                        " | ",
                        html.A("文档", href="/docs", className="footer-link"),
                        " | ",
                        html.A("反馈", href="/feedback", className="footer-link")
                    ], className="footer-text")
                ], width=8),
                dbc.Col([
                    html.P([
                        "数据来源: AKShare | ",
                        html.Span(id="last-update-time", children="")
                    ], className="footer-text text-end")
                ], width=4)
            ])
        ], fluid=True, className="app-footer")
    
    def _register_callbacks(self):
        """注册回调函数"""
        
        # 页面路由回调
        @self.app.callback(
            Output("page-content", "children"),
            Input("url", "pathname")
        )
        def display_page(pathname):
            """根据URL显示对应页面"""
            try:
                if pathname == "/" or pathname is None:
                    from .pages.home import create_home_page
                    return create_home_page(self)
                elif pathname == "/market":
                    from .pages.market import create_market_page
                    return create_market_page(self)
                elif pathname == "/stock":
                    from .pages.stock import create_stock_page
                    return create_stock_page(self)
                elif pathname == "/comparison":
                    from .pages.comparison import create_comparison_page
                    return create_comparison_page(self)
                elif pathname == "/sector":
                    from .pages.sector import create_sector_page
                    return create_sector_page(self)
                elif pathname == "/monitor":
                    from .pages.monitor import create_monitor_page
                    return create_monitor_page(self)
                else:
                    return self._create_404_page()
            except Exception as e:
                logger.error(f"页面加载失败: {e}")
                return self._create_error_page(str(e))
        
        # 主题切换回调
        @self.app.callback(
            [Output("theme-store", "data"),
             Output("theme-toggle", "children")],
            Input("theme-toggle", "n_clicks"),
            State("theme-store", "data")
        )
        def toggle_theme(n_clicks, theme_data):
            """切换主题"""
            if n_clicks:
                current_theme = theme_data.get("theme", "light")
                new_theme = "dark" if current_theme == "light" else "light"
                
                button_content = [
                    html.I(className="fas fa-sun me-1" if new_theme == "dark" else "fas fa-moon me-1"),
                    "浅色模式" if new_theme == "dark" else "深色模式"
                ]
                
                return {"theme": new_theme}, button_content
            
            return dash.no_update, dash.no_update
        
        # 全局错误处理
        @self.app.callback(
            [Output("error-toast", "is_open"),
             Output("error-toast", "children")],
            Input("global-store", "data")
        )
        def handle_global_errors(store_data):
            """处理全局错误"""
            if store_data and store_data.get("error"):
                error_msg = store_data["error"]
                return True, error_msg
            return False, ""
        
        # 更新时间显示
        @self.app.callback(
            Output("last-update-time", "children"),
            Input("global-interval", "n_intervals")
        )
        def update_time_display(n_intervals):
            """更新最后更新时间显示"""
            return f"最后更新: {datetime.now().strftime('%H:%M:%S')}"
    
    def _create_404_page(self):
        """创建404页面"""
        return dbc.Container([
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.H1("404", className="display-1 text-muted"),
                        html.H3("页面未找到"),
                        html.P("抱歉，您访问的页面不存在。"),
                        dbc.Button("返回首页", href="/", color="primary")
                    ], className="text-center py-5")
                ], width=12)
            ])
        ], className="py-5")
    
    def _create_error_page(self, error_msg: str):
        """创建错误页面"""
        return dbc.Container([
            dbc.Row([
                dbc.Col([
                    dbc.Alert([
                        html.H4("页面加载错误", className="alert-heading"),
                        html.P(f"错误信息: {error_msg}"),
                        html.Hr(),
                        html.P("请刷新页面重试，或联系技术支持。", className="mb-0")
                    ], color="danger")
                ], width=12)
            ])
        ], className="py-5")
    
    def run(self, debug: bool = False, host: str = "127.0.0.1", port: int = 8050):
        """运行应用"""
        try:
            self.is_running = True
            self.start_time = datetime.now()
            
            logger.info(f"启动Dash应用: http://{host}:{port}")
            
            self.app.run_server(
                debug=debug,
                host=host,
                port=port,
                dev_tools_hot_reload=debug,
                dev_tools_ui=debug
            )
            
        except Exception as e:
            logger.error(f"应用运行失败: {e}")
            raise ApplicationError(f"应用启动失败: {e}")
        finally:
            self.is_running = False
    
    def get_app(self):
        """获取Dash应用实例"""
        return self.app
    
    def get_server(self):
        """获取Flask服务器实例"""
        return self.app.server

def create_app(config: Optional[Dict[str, Any]] = None) -> DashApp:
    """
    创建Dash应用实例
    
    Args:
        config: 应用配置
        
    Returns:
        DashApp实例
    """
    try:
        app = DashApp(config)
        logger.info("Dash应用创建成功")
        return app
    except Exception as e:
        logger.error(f"Dash应用创建失败: {e}")
        raise ApplicationError(f"应用创建失败: {e}")

# 全局应用实例（用于开发和测试）
_app_instance = None

def get_app_instance() -> Optional[DashApp]:
    """获取全局应用实例"""
    return _app_instance

def set_app_instance(app: DashApp):
    """设置全局应用实例"""
    global _app_instance
    _app_instance = app
