#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vercel部署专用入口文件
A股数据可视化平台 - 生产环境版本
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 设置环境变量
os.environ['DASH_ENV'] = 'production'
os.environ['PYTHONPATH'] = str(PROJECT_ROOT)

# 导入主应用
try:
    from dmc_web_app import DMCWebApp
    
    # 创建应用实例
    web_app = DMCWebApp()
    app = web_app.app
    
    # Vercel需要的server对象
    server = app.server
    
    # 配置生产环境
    app.config.suppress_callback_exceptions = True
    server.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'a-stock-visualization-platform-2025')
    
    print("✅ Vercel应用初始化成功")
    
except Exception as e:
    print(f"❌ Vercel应用初始化失败: {e}")
    import traceback
    traceback.print_exc()
    
    # 创建一个简单的回退应用
    import dash
    from dash import html, dcc
    import dash_bootstrap_components as dbc
    
    app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
    server = app.server
    
    app.layout = dbc.Container([
        dbc.Row([
            dbc.Col([
                html.H1("🚀 A股数据可视化平台", className="text-center mb-4"),
                dbc.Alert([
                    html.H4("应用正在初始化中...", className="alert-heading"),
                    html.P("请稍后刷新页面，或联系管理员。"),
                    html.Hr(),
                    html.P(f"错误信息: {str(e)}", className="mb-0 small text-muted")
                ], color="warning"),
                
                dbc.Card([
                    dbc.CardHeader("🔧 系统状态"),
                    dbc.CardBody([
                        html.P(f"🐍 Python版本: {sys.version}"),
                        html.P(f"📁 工作目录: {os.getcwd()}"),
                        html.P(f"🌐 环境: {os.environ.get('DASH_ENV', 'unknown')}"),
                        html.P(f"⏰ 启动时间: {os.environ.get('VERCEL_DEPLOYMENT_ID', 'local')}")
                    ])
                ], className="mt-4")
            ], width=8, offset=2)
        ])
    ], fluid=True, className="py-5")

# 本地开发时的运行入口
if __name__ == '__main__':
    app.run_server(
        debug=False,
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 8080))
    )
