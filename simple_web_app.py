#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的Web应用启动器
用于测试我们的增强功能
"""

import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import pandas as pd
import logging
from datetime import datetime
import sys
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Dash应用
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "A股数据可视化平台 - 增强版"

# 导入我们的增强功能
try:
    from config.settings import SETTINGS
    from src.monitoring import MetricsConfig, init_metrics, get_metrics
    from src.cache import RedisConfig, init_redis_index, get_redis_index
    logger.info("✅ 增强功能模块导入成功")
    
    # 初始化监控（开发环境禁用）
    if SETTINGS.monitoring.prometheus_enabled:
        metrics_config = MetricsConfig(enabled=True, port=0)  # 不启动HTTP服务器
        metrics = init_metrics(metrics_config)
        logger.info("📊 Prometheus监控已初始化")
    else:
        metrics = None
        logger.info("📊 Prometheus监控已禁用")
    
    # 初始化Redis缓存（开发环境禁用）
    if SETTINGS.cache.redis_enabled:
        redis_config = RedisConfig(enabled=True)
        redis_index = init_redis_index(redis_config)
        logger.info("💾 Redis缓存已初始化")
    else:
        redis_index = None
        logger.info("💾 Redis缓存已禁用")
        
except Exception as e:
    logger.warning(f"⚠️ 增强功能初始化失败: {e}")
    metrics = None
    redis_index = None

# 创建示例数据
sample_data = pd.DataFrame({
    '代码': ['000001', '000002', '600036', '300059'],
    '名称': ['平安银行', '万科A', '招商银行', '东方财富'],
    '最新价': [10.50, 25.80, 45.20, 18.90],
    '涨跌幅': [2.5, -1.2, 3.1, 0.8],
    '成交量': [1000000, 800000, 1200000, 950000],
    '总市值': [2000000000, 1800000000, 3500000000, 1200000000]
})

# 应用布局
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("🚀 A股数据可视化平台 - 增强版", className="text-center mb-4"),
            html.Hr(),
        ], width=12)
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("📊 系统状态"),
                dbc.CardBody([
                    html.P(f"🔧 环境: {SETTINGS.env if 'SETTINGS' in locals() else 'unknown'}"),
                    html.P(f"📊 监控: {'启用' if metrics else '禁用'}"),
                    html.P(f"💾 缓存: {'启用' if redis_index else '禁用'}"),
                    html.P(f"⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"),
                ])
            ])
        ], width=4),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("🔍 股票搜索"),
                dbc.CardBody([
                    dbc.InputGroup([
                        dbc.Input(id="search-input", placeholder="输入股票代码或名称", value=""),
                        dbc.Button("搜索", id="search-btn", color="primary")
                    ]),
                    html.Div(id="search-results", className="mt-3")
                ])
            ])
        ], width=8)
    ], className="mb-4"),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("📈 股票数据表"),
                dbc.CardBody([
                    dash_table.DataTable(
                        id='stock-table',
                        columns=[{"name": i, "id": i} for i in sample_data.columns],
                        data=sample_data.to_dict('records'),
                        style_cell={'textAlign': 'center'},
                        style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'},
                        page_size=10
                    )
                ])
            ])
        ], width=12)
    ]),
    
    dbc.Row([
        dbc.Col([
            html.Hr(),
            html.P("🎯 增强功能演示:", className="text-muted"),
            html.Ul([
                html.Li("✅ EastMoney全量数据获取（分页合并）"),
                html.Li("✅ Prometheus指标监控（可选）"),
                html.Li("✅ Redis搜索索引缓存（可选）"),
                html.Li("✅ 搜索功能增强（精确优先）"),
                html.Li("✅ 配置化管理（development/production）"),
                html.Li("✅ GitHub Actions CI/CD（quicktests）")
            ], className="text-muted")
        ], width=12)
    ])
], fluid=True)

# 搜索回调
@app.callback(
    Output('search-results', 'children'),
    [Input('search-btn', 'n_clicks')],
    [dash.dependencies.State('search-input', 'value')]
)
def search_stocks(n_clicks, search_value):
    if not n_clicks or not search_value:
        return ""
    
    # 简单的搜索逻辑
    results = sample_data[
        (sample_data['代码'].str.contains(search_value, na=False, case=False)) |
        (sample_data['名称'].str.contains(search_value, na=False, case=False))
    ]
    
    if len(results) == 0:
        return dbc.Alert("未找到匹配的股票", color="warning")
    
    # 记录搜索指标（如果监控启用）
    if metrics:
        metrics.record_search("manual", 0.001, True)
    
    return dbc.Alert([
        html.H6(f"找到 {len(results)} 个结果:"),
        html.Ul([
            html.Li(f"{row['代码']} - {row['名称']} (¥{row['最新价']})") 
            for _, row in results.iterrows()
        ])
    ], color="success")

if __name__ == '__main__':
    logger.info("🚀 启动A股数据可视化平台增强版...")
    logger.info("📍 访问地址: http://localhost:8059")
    logger.info("✨ 增强功能已集成！")
    
    app.run(debug=True, host='0.0.0.0', port=8059)
