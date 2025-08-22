#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版Web应用启动器 - 集成实时更新和错误处理功能的A股数据可视化平台
"""

import dash
from dash import html, dcc, Input, Output, callback
import dash_bootstrap_components as dbc
import logging

# 导入我们创建的组件
from src.web.layouts.base_layout import create_page_layout
from src.web.components.navbar import create_navbar
from src.web.components.realtime_update import (
    RealtimeUpdateManager, 
    register_realtime_callbacks
)
from src.web.components.error_handling import (
    ErrorHandler,
    with_error_handling,
    create_error_monitoring_dashboard
)
from src.web.pages.market import create_market_page
from src.web.pages.stock import create_stock_page
from src.web.pages.sector import create_sector_page
from src.web.pages.monitor import create_monitor_page

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedWebApp:
    """增强版Web应用 - 集成实时更新和错误处理"""
    
    def __init__(self):
        """初始化应用"""
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[
                dbc.themes.BOOTSTRAP,
                "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"
            ],
            suppress_callback_exceptions=True
        )
        
        self.app.title = "A股数据可视化平台 - 增强版"
        self.setup_layout()
        self.setup_callbacks()
        
        # 注册实时更新回调
        register_realtime_callbacks(self.app)
    
    def setup_layout(self):
        """设置应用布局"""
        # 创建导航栏
        navbar = create_navbar(
            brand_text="A股数据可视化平台 - 增强版",
            nav_items=[
                {"text": "首页", "href": "/", "icon": "fas fa-home"},
                {"text": "市场", "href": "/market", "icon": "fas fa-chart-line"},
                {"text": "股票", "href": "/stock", "icon": "fas fa-search"},
                {"text": "板块", "href": "/sector", "icon": "fas fa-layer-group"},
                {"text": "监控", "href": "/monitor", "icon": "fas fa-bell"},
                {"text": "错误监控", "href": "/error-monitor", "icon": "fas fa-shield-alt"}
            ]
        )
        
        # 主布局
        self.app.layout = html.Div([
            dcc.Location(id='url', refresh=False),
            navbar,
            
            # 全局错误边界
            html.Div([
                # 网络状态指示器
                html.Div(id="network-status", className="position-fixed top-0 end-0 m-3", style={"z-index": 1050}),
                
                # 页面内容
                html.Div(id='page-content')
            ]),
            
            # 全局存储
            dcc.Store(id="global-error-count", data=0),
            dcc.Store(id="network-status-data", data={"is_online": True, "last_check": None})
        ])
    
    def setup_callbacks(self):
        """设置回调函数"""
        @self.app.callback(
            [Output('page-content', 'children'),
             Output('global-error-count', 'data')],
            Input('url', 'pathname'),
            prevent_initial_call=False
        )
        @with_error_handling
        def display_page(pathname):
            """根据URL显示不同页面"""
            try:
                if pathname == '/market':
                    return self.create_enhanced_market_page(), 0
                elif pathname == '/stock':
                    return self.create_enhanced_stock_page(), 0
                elif pathname == '/sector':
                    return self.create_enhanced_sector_page(), 0
                elif pathname == '/monitor':
                    return self.create_enhanced_monitor_page(), 0
                elif pathname == '/error-monitor':
                    return self.create_error_monitor_page(), 0
                else:
                    return self.create_home_page(), 0
            except Exception as e:
                logger.error(f"页面加载失败: {e}")
                error_page = ErrorHandler.create_error_alert(
                    error=e,
                    show_details=True,
                    show_retry=True
                )
                return error_page, 1
        
        @self.app.callback(
            Output("network-status", "children"),
            Input("network-status-data", "data")
        )
        def update_network_status(status_data):
            """更新网络状态显示"""
            return ErrorHandler.create_network_status_indicator(
                is_online=status_data.get("is_online", True),
                last_check_time=status_data.get("last_check")
            )
    
    def create_home_page(self):
        """创建首页"""
        # 增强功能介绍
        feature_alert = dbc.Alert([
            html.H4([
                html.I(className="fas fa-star me-2"),
                "🌟 增强版功能全面上线！"
            ]),
            html.P("本版本集成了实时数据更新和完善的错误处理机制，为您提供更稳定、更智能的使用体验。", className="mb-2"),
            html.Hr(),
            html.P([
                "🔄 **实时更新**: 智能数据刷新，可控制开启/暂停  ",
                html.Br(),
                "🛡️ **错误处理**: 智能错误分类，优雅降级机制  ",
                html.Br(), 
                "📊 **状态监控**: 实时网络状态，错误统计分析  ",
                html.Br(),
                "🎯 **用户体验**: 友好提示，快速恢复机制  ",
                html.Br(),
                "⚡ **高可用性**: 容错保护，系统稳定运行"
            ], className="mb-0")
        ], color="success")
        
        # 功能特性对比
        comparison_table = dbc.Table([
            html.Thead([
                html.Tr([
                    html.Th("功能特性"),
                    html.Th("基础版"),
                    html.Th("增强版", className="text-success")
                ])
            ]),
            html.Tbody([
                html.Tr([
                    html.Td("数据更新"),
                    html.Td([html.I(className="fas fa-times text-danger me-1"), "手动刷新"]),
                    html.Td([html.I(className="fas fa-check text-success me-1"), "自动实时更新"])
                ]),
                html.Tr([
                    html.Td("错误处理"),
                    html.Td([html.I(className="fas fa-times text-danger me-1"), "基础错误提示"]),
                    html.Td([html.I(className="fas fa-check text-success me-1"), "智能错误分类"])
                ]),
                html.Tr([
                    html.Td("容错机制"),
                    html.Td([html.I(className="fas fa-times text-danger me-1"), "页面崩溃"]),
                    html.Td([html.I(className="fas fa-check text-success me-1"), "优雅降级"])
                ]),
                html.Tr([
                    html.Td("状态监控"),
                    html.Td([html.I(className="fas fa-times text-danger me-1"), "无监控"]),
                    html.Td([html.I(className="fas fa-check text-success me-1"), "实时状态监控"])
                ]),
                html.Tr([
                    html.Td("用户体验"),
                    html.Td([html.I(className="fas fa-minus text-warning me-1"), "一般"]),
                    html.Td([html.I(className="fas fa-star text-success me-1"), "优秀"])
                ])
            ])
        ], striped=True, bordered=True, hover=True)
        
        # 快速开始指南
        quick_start = dbc.Card([
            dbc.CardHeader([
                html.H5([
                    html.I(className="fas fa-rocket me-2"),
                    "快速开始"
                ], className="mb-0")
            ]),
            dbc.CardBody([
                html.Ol([
                    html.Li([
                        html.Strong("体验实时更新: "),
                        "访问市场页面，观察数据自动刷新"
                    ]),
                    html.Li([
                        html.Strong("测试错误处理: "),
                        "断开网络连接，查看错误提示和降级机制"
                    ]),
                    html.Li([
                        html.Strong("监控系统状态: "),
                        "查看右上角网络状态指示器"
                    ]),
                    html.Li([
                        html.Strong("错误监控面板: "),
                        "访问错误监控页面，查看系统健康状态"
                    ])
                ])
            ])
        ])
        
        return create_page_layout(
            content=[
                feature_alert,
                html.H3("功能对比", className="mt-4 mb-3"),
                comparison_table,
                html.Div(className="mt-4"),
                quick_start
            ],
            title="A股数据可视化平台 - 增强版首页"
        )
    
    @with_error_handling
    def create_enhanced_market_page(self):
        """创建增强版市场页面"""
        # 添加实时更新控制
        update_controls = RealtimeUpdateManager.create_update_controls("market-update")
        
        # 创建基础市场页面
        base_page = create_market_page(self)
        
        # 包装在错误边界中
        return ErrorHandler.create_error_boundary(
            content=html.Div([
                update_controls,
                base_page
            ]),
            fallback_content=ErrorHandler.create_fallback_content("data", "市场数据暂时不可用")
        )
    
    @with_error_handling
    def create_enhanced_stock_page(self):
        """创建增强版股票页面"""
        return ErrorHandler.create_error_boundary(
            content=create_stock_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "股票数据暂时不可用")
        )
    
    @with_error_handling
    def create_enhanced_sector_page(self):
        """创建增强版板块页面"""
        return ErrorHandler.create_error_boundary(
            content=create_sector_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "板块数据暂时不可用")
        )
    
    @with_error_handling
    def create_enhanced_monitor_page(self):
        """创建增强版监控页面"""
        return ErrorHandler.create_error_boundary(
            content=create_monitor_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "监控数据暂时不可用")
        )
    
    def create_error_monitor_page(self):
        """创建错误监控页面"""
        return create_page_layout(
            content=[
                html.H2([
                    html.I(className="fas fa-shield-alt me-2"),
                    "系统错误监控"
                ], className="mb-4"),
                create_error_monitoring_dashboard()
            ],
            title="错误监控 - 系统健康状态"
        )
    
    def run(self, debug=True, host="0.0.0.0", port=8055):
        """运行应用"""
        logger.info("🚀 启动A股数据可视化平台 - 增强版...")
        logger.info(f"📍 访问地址: http://localhost:{port}")
        logger.info("✅ 增强版功能已启用！")
        logger.info("🎯 新增功能:")
        logger.info("   • 实时数据更新机制")
        logger.info("   • 智能错误处理系统")
        logger.info("   • 优雅降级机制")
        logger.info("   • 网络状态监控")
        logger.info("   • 错误统计分析")
        
        self.app.run(debug=debug, host=host, port=port)

def main():
    """主函数"""
    app = EnhancedWebApp()
    app.run()

if __name__ == "__main__":
    main()
