#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终完整版Web应用启动器 - 集成所有功能的A股数据可视化平台
包含：实时更新、错误处理、性能优化、缓存机制
"""

import dash
from dash import html, dcc, Input, Output, callback
import dash_bootstrap_components as dbc
import logging

# 导入我们创建的所有组件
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
from src.web.components.performance_cache import (
    cached,
    performance_monitor,
    create_performance_dashboard,
    global_cache,
    global_monitor
)
from src.web.pages.market import create_market_page
from src.web.pages.stock import create_stock_page
from src.web.pages.sector import create_sector_page
from src.web.pages.monitor import create_monitor_page

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinalWebApp:
    """最终完整版Web应用 - 集成所有增强功能"""
    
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
        
        self.app.title = "A股数据可视化平台 - 完整版"
        self.setup_layout()
        self.setup_callbacks()
    
    def setup_layout(self):
        """设置应用布局"""
        # 创建导航栏
        navbar = create_navbar(
            brand_text="A股数据可视化平台 - 完整版",
            nav_items=[
                {"text": "首页", "href": "/", "icon": "fas fa-home"},
                {"text": "市场", "href": "/market", "icon": "fas fa-chart-line"},
                {"text": "股票", "href": "/stock", "icon": "fas fa-search"},
                {"text": "板块", "href": "/sector", "icon": "fas fa-layer-group"},
                {"text": "监控", "href": "/monitor", "icon": "fas fa-bell"},
                {"text": "系统状态", "href": "/system", "icon": "fas fa-cogs"}
            ]
        )
        
        # 主布局
        self.app.layout = html.Div([
            dcc.Location(id='url', refresh=False),
            navbar,
            
            # 全局状态指示器
            html.Div([
                html.Div(id="network-status", className="position-fixed top-0 end-0 m-3", style={"z-index": 1050}),
                html.Div(id="cache-status", className="position-fixed top-0 end-0 mt-5 me-3", style={"z-index": 1049})
            ]),
            
            # 页面内容
            html.Div(id='page-content'),
            
            # 全局存储
            dcc.Store(id="global-error-count", data=0),
            dcc.Store(id="network-status-data", data={"is_online": True, "last_check": None}),
            dcc.Store(id="cache-stats-data", data={}),
            
            # 定时更新缓存统计
            dcc.Interval(
                id="cache-stats-interval",
                interval=10000,  # 10秒更新一次
                n_intervals=0
            )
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
        @performance_monitor()
        @cached(ttl=60)  # 页面缓存1分钟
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
                elif pathname == '/system':
                    return self.create_system_status_page(), 0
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
        
        @self.app.callback(
            [Output("cache-status", "children"),
             Output("cache-stats-data", "data")],
            Input("cache-stats-interval", "n_intervals")
        )
        def update_cache_status(n_intervals):
            """更新缓存状态显示"""
            stats = global_cache.get_stats()
            
            # 创建缓存状态徽章
            hit_rate = stats.get("hit_rate", 0)
            if hit_rate >= 0.8:
                color = "success"
            elif hit_rate >= 0.5:
                color = "warning"
            else:
                color = "danger"
            
            cache_badge = dbc.Badge([
                html.I(className="fas fa-database me-1"),
                f"缓存: {hit_rate:.1%}"
            ], color=color, className="cache-status")
            
            return cache_badge, stats

        # 注册实时更新回调
        from src.web.components.realtime_update import register_realtime_callbacks
        register_realtime_callbacks(self.app)

    def create_home_page(self):
        """创建首页"""
        # 完整版功能介绍
        feature_alert = dbc.Alert([
            html.H4([
                html.I(className="fas fa-crown me-2"),
                "👑 完整版功能全面集成！"
            ]),
            html.P("本版本集成了所有增强功能，为您提供最完整、最稳定、最高效的A股数据可视化体验。", className="mb-2"),
            html.Hr(),
            html.P([
                "🔄 **实时数据更新**: 智能频率控制，用户可控  ",
                html.Br(),
                "🛡️ **智能错误处理**: 自动分类，优雅降级  ",
                html.Br(), 
                "⚡ **性能优化**: 智能缓存，监控分析  ",
                html.Br(),
                "📊 **系统监控**: 实时状态，健康检查  ",
                html.Br(),
                "🎯 **用户体验**: 流畅交互，快速响应"
            ], className="mb-0")
        ], color="primary")
        
        # 系统状态概览
        system_overview = dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-rocket me-2"),
                            "系统性能"
                        ], className="card-title text-success"),
                        html.P("缓存命中率、响应时间、错误率等关键指标", className="card-text"),
                        dbc.Button("查看详情", href="/system", color="success", outline=True, size="sm")
                    ])
                ], className="h-100 border-success")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-shield-alt me-2"),
                            "错误监控"
                        ], className="card-title text-info"),
                        html.P("智能错误分类、自动恢复、降级保护", className="card-text"),
                        dbc.Button("查看详情", href="/system", color="info", outline=True, size="sm")
                    ])
                ], className="h-100 border-info")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-sync-alt me-2"),
                            "实时更新"
                        ], className="card-title text-warning"),
                        html.P("自动数据刷新、状态监控、用户控制", className="card-text"),
                        dbc.Button("体验功能", href="/market", color="warning", outline=True, size="sm")
                    ])
                ], className="h-100 border-warning")
            ], md=4)
        ], className="mb-4")
        
        # 技术特性
        tech_features = dbc.Card([
            dbc.CardHeader([
                html.H5([
                    html.I(className="fas fa-cogs me-2"),
                    "技术特性"
                ], className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.H6("🔄 实时更新机制", className="text-primary"),
                        html.Ul([
                            html.Li("智能更新频率（5秒-5分钟）"),
                            html.Li("用户控制开启/暂停"),
                            html.Li("手动刷新支持"),
                            html.Li("更新时间显示")
                        ])
                    ], md=6),
                    dbc.Col([
                        html.H6("🛡️ 错误处理系统", className="text-success"),
                        html.Ul([
                            html.Li("6种错误类型智能分类"),
                            html.Li("用户友好的错误提示"),
                            html.Li("优雅降级机制"),
                            html.Li("自动重试功能")
                        ])
                    ], md=6)
                ], className="mb-3"),
                dbc.Row([
                    dbc.Col([
                        html.H6("⚡ 性能优化", className="text-warning"),
                        html.Ul([
                            html.Li("智能数据缓存"),
                            html.Li("自动过期清理"),
                            html.Li("性能监控统计"),
                            html.Li("缓存命中率分析")
                        ])
                    ], md=6),
                    dbc.Col([
                        html.H6("📊 系统监控", className="text-info"),
                        html.Ul([
                            html.Li("实时网络状态"),
                            html.Li("缓存性能指标"),
                            html.Li("错误统计分析"),
                            html.Li("系统健康检查")
                        ])
                    ], md=6)
                ])
            ])
        ])
        
        return create_page_layout(
            content=[
                feature_alert,
                system_overview,
                tech_features
            ],
            title="A股数据可视化平台 - 完整版首页"
        )
    
    @with_error_handling
    @performance_monitor()
    @cached(ttl=30)
    def create_enhanced_market_page(self):
        """创建增强版市场页面"""
        from src.web.components.realtime_update import create_realtime_market_page_with_updates

        # 使用带实时更新的市场页面
        market_page_with_updates = create_realtime_market_page_with_updates(self)

        # 包装在错误边界中
        return ErrorHandler.create_error_boundary(
            content=market_page_with_updates,
            fallback_content=ErrorHandler.create_fallback_content("data", "市场数据暂时不可用")
        )
    
    @with_error_handling
    @performance_monitor()
    @cached(ttl=60)
    def create_enhanced_stock_page(self):
        """创建增强版股票页面"""
        return ErrorHandler.create_error_boundary(
            content=create_stock_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "股票数据暂时不可用")
        )
    
    @with_error_handling
    @performance_monitor()
    @cached(ttl=120)
    def create_enhanced_sector_page(self):
        """创建增强版板块页面"""
        return ErrorHandler.create_error_boundary(
            content=create_sector_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "板块数据暂时不可用")
        )
    
    @with_error_handling
    @performance_monitor()
    @cached(ttl=30)
    def create_enhanced_monitor_page(self):
        """创建增强版监控页面"""
        return ErrorHandler.create_error_boundary(
            content=create_monitor_page(self),
            fallback_content=ErrorHandler.create_fallback_content("data", "监控数据暂时不可用")
        )
    
    def create_system_status_page(self):
        """创建系统状态页面"""
        return create_page_layout(
            content=[
                html.H2([
                    html.I(className="fas fa-cogs me-2"),
                    "系统状态监控"
                ], className="mb-4"),
                
                # 性能监控仪表板
                html.H4("性能监控", className="mt-4 mb-3"),
                create_performance_dashboard(),
                
                # 错误监控仪表板
                html.H4("错误监控", className="mt-4 mb-3"),
                create_error_monitoring_dashboard()
            ],
            title="系统状态 - 性能与错误监控"
        )
    
    def run(self, debug=True, host="0.0.0.0", port=8056):
        """运行应用"""
        logger.info("🚀 启动A股数据可视化平台 - 完整版...")
        logger.info(f"📍 访问地址: http://localhost:{port}")
        logger.info("✅ 完整版功能已启用！")
        logger.info("🎯 集成功能:")
        logger.info("   • 实时数据更新机制")
        logger.info("   • 智能错误处理系统")
        logger.info("   • 性能优化和缓存")
        logger.info("   • 系统状态监控")
        logger.info("   • 用户体验优化")
        logger.info("🏆 这是最完整、最稳定的版本！")
        
        self.app.run(debug=debug, host=host, port=port)

def main():
    """主函数"""
    app = FinalWebApp()
    app.run()

if __name__ == "__main__":
    main()
