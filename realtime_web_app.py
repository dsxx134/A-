#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时Web应用启动器 - 带实时数据更新功能的A股数据可视化平台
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
    create_realtime_market_page_with_updates,
    register_realtime_callbacks
)
from src.web.pages.stock import create_stock_page
from src.web.pages.sector import create_sector_page
from src.web.pages.monitor import create_monitor_page

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealtimeWebApp:
    """带实时更新功能的Web应用"""
    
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
        
        self.app.title = "A股数据可视化平台 - 实时版"
        self.setup_layout()
        self.setup_callbacks()
        
        # 注册实时更新回调
        register_realtime_callbacks(self.app)
    
    def setup_layout(self):
        """设置应用布局"""
        # 创建导航栏
        navbar = create_navbar(
            brand_text="A股数据可视化平台 - 实时版",
            nav_items=[
                {"text": "首页", "href": "/", "icon": "fas fa-home"},
                {"text": "市场", "href": "/market", "icon": "fas fa-chart-line"},
                {"text": "股票", "href": "/stock", "icon": "fas fa-search"},
                {"text": "板块", "href": "/sector", "icon": "fas fa-layer-group"},
                {"text": "监控", "href": "/monitor", "icon": "fas fa-bell"}
            ]
        )
        
        # 主布局
        self.app.layout = html.Div([
            dcc.Location(id='url', refresh=False),
            navbar,
            html.Div(id='page-content')
        ])
    
    def setup_callbacks(self):
        """设置回调函数"""
        @self.app.callback(
            Output('page-content', 'children'),
            Input('url', 'pathname')
        )
        def display_page(pathname):
            """根据URL显示不同页面"""
            try:
                if pathname == '/market':
                    return self.create_realtime_market_page()
                elif pathname == '/stock':
                    return self.create_stock_page()
                elif pathname == '/sector':
                    return self.create_sector_page()
                elif pathname == '/monitor':
                    return self.create_monitor_page()
                else:
                    return self.create_home_page()
            except Exception as e:
                logger.error(f"页面加载失败: {e}")
                return self.create_error_page(str(e))
    
    def create_home_page(self):
        """创建首页"""
        # 实时更新功能介绍
        feature_alert = dbc.Alert([
            html.H4([
                html.I(className="fas fa-rocket me-2"),
                "🚀 实时数据更新功能已启用！"
            ]),
            html.P("本版本新增了实时数据更新功能，为您提供最新的市场信息。", className="mb-2"),
            html.Hr(),
            html.P([
                "✅ 自动数据刷新（可控制开启/暂停）  ",
                html.Br(),
                "✅ 手动刷新按钮  ",
                html.Br(), 
                "✅ 实时更新时间显示  ",
                html.Br(),
                "✅ 数据新鲜度监控  ",
                html.Br(),
                "✅ 不同数据类型的智能更新频率"
            ], className="mb-0")
        ], color="info")
        
        # 功能特性卡片
        feature_cards = dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-sync-alt me-2"),
                            "实时更新"
                        ], className="card-title"),
                        html.P("市场数据每30秒自动更新，股票数据每10秒更新，指数数据每5秒更新", className="card-text"),
                        dbc.Badge("智能频率", color="success")
                    ])
                ], className="h-100")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-play-circle me-2"),
                            "用户控制"
                        ], className="card-title"),
                        html.P("用户可以随时开启、暂停自动更新，或手动刷新数据", className="card-text"),
                        dbc.Badge("灵活控制", color="primary")
                    ])
                ], className="h-100")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H5([
                            html.I(className="fas fa-clock me-2"),
                            "时间监控"
                        ], className="card-title"),
                        html.P("显示最后更新时间和数据新鲜度，确保信息的时效性", className="card-text"),
                        dbc.Badge("时效保证", color="warning")
                    ])
                ], className="h-100")
            ], md=4)
        ], className="mb-4")
        
        # 使用说明
        usage_card = dbc.Card([
            dbc.CardHeader([
                html.H5([
                    html.I(className="fas fa-info-circle me-2"),
                    "使用说明"
                ], className="mb-0")
            ]),
            dbc.CardBody([
                html.Ol([
                    html.Li("访问市场页面体验实时更新功能"),
                    html.Li("使用页面顶部的控制按钮管理自动更新"),
                    html.Li("观察页面右上角的更新时间显示"),
                    html.Li("注意数据新鲜度指示器的状态变化"),
                    html.Li("可随时手动刷新获取最新数据")
                ])
            ])
        ])
        
        return create_page_layout(
            content=[
                feature_alert,
                feature_cards,
                usage_card
            ],
            title="A股数据可视化平台 - 实时版首页"
        )
    
    def create_realtime_market_page(self):
        """创建实时市场页面"""
        return create_realtime_market_page_with_updates(self)
    
    def create_stock_page(self):
        """创建股票页面"""
        return create_stock_page(self)
    
    def create_sector_page(self):
        """创建板块页面"""
        return create_sector_page(self)
    
    def create_monitor_page(self):
        """创建监控页面"""
        return create_monitor_page(self)
    
    def create_error_page(self, error_message):
        """创建错误页面"""
        return create_page_layout(
            content=[
                dbc.Alert([
                    html.H4([
                        html.I(className="fas fa-exclamation-triangle me-2"),
                        "页面加载失败"
                    ]),
                    html.P(f"错误信息: {error_message}"),
                    html.Hr(),
                    html.P("请刷新页面重试，或联系技术支持。", className="mb-0")
                ], color="danger")
            ],
            title="错误页面"
        )
    
    def run(self, debug=True, host="0.0.0.0", port=8054):
        """运行应用"""
        logger.info("🚀 启动A股数据可视化平台 - 实时版...")
        logger.info(f"📍 访问地址: http://localhost:{port}")
        logger.info("✅ 实时数据更新功能已启用！")
        logger.info("🎯 新功能:")
        logger.info("   • 自动数据刷新（可控制）")
        logger.info("   • 手动刷新按钮")
        logger.info("   • 实时更新时间显示")
        logger.info("   • 数据新鲜度监控")
        
        self.app.run(debug=debug, host=host, port=port)

def main():
    """主函数"""
    app = RealtimeWebApp()
    app.run()

if __name__ == "__main__":
    main()
