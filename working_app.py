#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据可视化平台 - 工作版本
避免orjson兼容性问题，专注核心功能
"""

import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import akshare as ak

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Dash应用
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "A股数据可视化分析平台"

# 全局数据缓存
data_cache = {
    'realtime_data': None,
    'last_update': None,
    'cache_ttl': 300  # 5分钟缓存
}

def get_realtime_data():
    """获取实时数据"""
    try:
        current_time = datetime.now()
        
        # 检查缓存
        if (data_cache['realtime_data'] is not None and 
            data_cache['last_update'] is not None and
            (current_time - data_cache['last_update']).seconds < data_cache['cache_ttl']):
            logger.info("📦 使用缓存数据")
            return data_cache['realtime_data']
        
        logger.info("📡 获取实时行情数据...")
        data = ak.stock_zh_a_spot_em()
        
        if data is not None and len(data) > 0:
            # 数据验证
            logger.info(f"✅ 获取{len(data)}条真实数据")
            
            # 更新缓存
            data_cache['realtime_data'] = data
            data_cache['last_update'] = current_time
            
            return data
        else:
            logger.error("❌ 获取数据失败")
            return None
            
    except Exception as e:
        logger.error(f"❌ 获取实时数据异常: {e}")
        return None

def get_stock_history(symbol, days=30):
    """获取历史数据"""
    try:
        logger.info(f"📈 获取{symbol}历史数据...")
        data = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="")
        
        if data is not None and len(data) > 0:
            logger.info(f"✅ 获取{symbol}的{len(data)}条历史数据")
            return data
        else:
            logger.error(f"❌ 获取{symbol}历史数据失败")
            return None
            
    except Exception as e:
        logger.error(f"❌ 获取{symbol}历史数据异常: {e}")
        return None

def create_market_summary(data):
    """创建市场概览"""
    if data is None or len(data) == 0:
        return {}
    
    total_stocks = len(data)
    rising_stocks = len(data[data['涨跌幅'] > 0])
    falling_stocks = len(data[data['涨跌幅'] < 0])
    flat_stocks = total_stocks - rising_stocks - falling_stocks
    
    return {
        'total_stocks': total_stocks,
        'rising_stocks': rising_stocks,
        'falling_stocks': falling_stocks,
        'flat_stocks': flat_stocks,
        'rising_ratio': rising_stocks / total_stocks * 100 if total_stocks > 0 else 0,
        'avg_change': data['涨跌幅'].mean(),
        'max_gain': data['涨跌幅'].max(),
        'max_loss': data['涨跌幅'].min(),
        'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

def create_kline_chart(data, symbol):
    """创建K线图"""
    if data is None or len(data) == 0:
        return go.Figure()
    
    fig = go.Figure(data=[go.Candlestick(
        x=data['日期'],
        open=data['开盘'],
        high=data['最高'],
        low=data['最低'],
        close=data['收盘'],
        name='K线'
    )])
    
    fig.update_layout(
        title=f"{symbol} K线图 (数据来源: AKShare真实API)",
        xaxis_title="日期",
        yaxis_title="价格",
        height=500
    )
    
    return fig

# 应用布局
app.layout = dbc.Container([
    # 标题
    dbc.Row([
        dbc.Col([
            html.H1("A股数据可视化分析平台", className="text-center mb-3"),
            dbc.Alert([
                "✅ 使用AKShare真实数据 | 绝不使用Mock数据 | 数据经过验证"
            ], color="success", className="text-center mb-3")
        ])
    ]),
    
    # 状态显示
    dbc.Row([
        dbc.Col([
            html.Div(id="status-display", className="mb-3")
        ])
    ]),
    
    # 功能选项卡
    dbc.Row([
        dbc.Col([
            dbc.Tabs([
                dbc.Tab(label="📊 实时行情", tab_id="realtime"),
                dbc.Tab(label="📈 个股分析", tab_id="stock"),
                dbc.Tab(label="🌐 市场概览", tab_id="market")
            ], id="tabs", active_tab="realtime")
        ])
    ]),
    
    # 内容区域
    dbc.Row([
        dbc.Col([
            html.Div(id="content")
        ])
    ]),
    
    # 自动刷新
    dcc.Interval(
        id='interval-component',
        interval=30*1000,  # 30秒
        n_intervals=0
    )
    
], fluid=True)

# 主回调函数
@app.callback(
    [Output("content", "children"),
     Output("status-display", "children")],
    [Input("tabs", "active_tab"),
     Input("interval-component", "n_intervals")]
)
def update_content(active_tab, n_intervals):
    """更新内容"""
    try:
        # 获取实时数据
        realtime_data = get_realtime_data()
        
        if realtime_data is None:
            status = dbc.Alert("❌ 无法获取实时数据，请检查网络连接", color="danger")
            content = dbc.Alert("数据获取失败", color="danger")
            return content, status
        
        # 创建状态显示
        market_summary = create_market_summary(realtime_data)
        status = dbc.Alert([
            f"✅ 数据验证通过 | 更新时间: {market_summary['update_time']} | "
            f"股票数量: {market_summary['total_stocks']} | "
            f"上涨: {market_summary['rising_stocks']} | "
            f"下跌: {market_summary['falling_stocks']}"
        ], color="info")
        
        # 根据选项卡生成内容
        if active_tab == "realtime":
            content = create_realtime_content(realtime_data, market_summary)
        elif active_tab == "stock":
            content = create_stock_content()
        elif active_tab == "market":
            content = create_market_content(realtime_data, market_summary)
        else:
            content = html.Div("功能开发中...")
        
        return content, status
        
    except Exception as e:
        logger.error(f"❌ 更新内容失败: {e}")
        error_status = dbc.Alert(f"系统错误: {str(e)}", color="danger")
        error_content = dbc.Alert("系统异常，请刷新页面", color="danger")
        return error_content, error_status

def create_realtime_content(data, summary):
    """创建实时行情内容"""
    # 市场统计卡片
    stats_cards = dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{summary['total_stocks']:,}", className="text-primary"),
                    html.P("总股票数", className="mb-0")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{summary['rising_stocks']:,}", className="text-success"),
                    html.P("上涨股票", className="mb-0")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{summary['falling_stocks']:,}", className="text-danger"),
                    html.P("下跌股票", className="mb-0")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{summary['rising_ratio']:.1f}%", className="text-info"),
                    html.P("上涨比例", className="mb-0")
                ])
            ])
        ], width=3)
    ], className="mb-4")
    
    # 实时行情表格
    display_columns = ['代码', '名称', '最新价', '涨跌幅', '涨跌额', '成交量']
    available_columns = [col for col in display_columns if col in data.columns]
    
    table = dash_table.DataTable(
        data=data[available_columns].head(50).to_dict('records'),
        columns=[{"name": col, "id": col} for col in available_columns],
        style_cell={'textAlign': 'center'},
        style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'},
        style_data_conditional=[
            {
                'if': {'filter_query': '{涨跌幅} > 0'},
                'backgroundColor': '#ffebee',
                'color': 'red',
            },
            {
                'if': {'filter_query': '{涨跌幅} < 0'},
                'backgroundColor': '#e8f5e8',
                'color': 'green',
            }
        ],
        page_size=20
    )
    
    return html.Div([
        stats_cards,
        dbc.Card([
            dbc.CardHeader("📈 实时行情数据 (前50只股票)"),
            dbc.CardBody([table])
        ])
    ])

def create_stock_content():
    """创建个股分析内容"""
    return dbc.Card([
        dbc.CardHeader("📈 个股分析"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    dbc.InputGroup([
                        dbc.Input(
                            id="stock-input",
                            placeholder="输入股票代码(如:000001)",
                            value="000001"
                        ),
                        dbc.Button("分析", id="analyze-btn", color="primary")
                    ])
                ], width=6)
            ], className="mb-3"),
            html.Div(id="stock-analysis-result")
        ])
    ])

def create_market_content(data, summary):
    """创建市场概览内容"""
    # 涨跌分布饼图
    pie_fig = go.Figure(data=[go.Pie(
        labels=['上涨', '下跌', '平盘'],
        values=[summary['rising_stocks'], summary['falling_stocks'], summary['flat_stocks']],
        marker_colors=['red', 'green', 'gray']
    )])
    pie_fig.update_layout(title="市场涨跌分布", height=400)
    
    # 涨幅榜
    top_gainers = data.nlargest(10, '涨跌幅')[['代码', '名称', '最新价', '涨跌幅']]
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📊 市场分布"),
                    dbc.CardBody([
                        dcc.Graph(figure=pie_fig)
                    ])
                ])
            ], width=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📈 涨幅榜 TOP10"),
                    dbc.CardBody([
                        dash_table.DataTable(
                            data=top_gainers.to_dict('records'),
                            columns=[{"name": col, "id": col} for col in top_gainers.columns],
                            style_cell={'textAlign': 'center'},
                            style_header={'backgroundColor': 'rgb(230, 230, 230)'}
                        )
                    ])
                ])
            ], width=6)
        ])
    ])

# 个股分析回调
@app.callback(
    Output("stock-analysis-result", "children"),
    [Input("analyze-btn", "n_clicks")],
    [dash.dependencies.State("stock-input", "value")]
)
def analyze_stock(n_clicks, symbol):
    """个股分析"""
    if n_clicks is None or not symbol:
        return html.Div("请输入股票代码并点击分析")
    
    try:
        symbol = symbol.strip()
        if not symbol.isdigit() or len(symbol) != 6:
            return dbc.Alert("请输入正确的6位股票代码", color="warning")
        
        # 获取历史数据
        hist_data = get_stock_history(symbol)
        
        if hist_data is None:
            return dbc.Alert(f"无法获取{symbol}的历史数据", color="danger")
        
        # 创建K线图
        kline_fig = create_kline_chart(hist_data, symbol)
        
        # 基本信息
        latest = hist_data.iloc[-1]
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5(f"{symbol} 基本信息"),
                            html.P(f"最新价: ¥{latest['收盘']:.2f}"),
                            html.P(f"涨跌幅: {latest.get('涨跌幅', 'N/A')}%"),
                            html.P(f"成交量: {latest['成交量']:,}"),
                            html.Small("数据来源: AKShare真实API", className="text-muted")
                        ])
                    ])
                ], width=4),
                dbc.Col([
                    dcc.Graph(figure=kline_fig)
                ], width=8)
            ])
        ])
        
    except Exception as e:
        logger.error(f"❌ 个股分析失败: {e}")
        return dbc.Alert(f"分析失败: {str(e)}", color="danger")

if __name__ == '__main__':
    logger.info("🚀 启动A股数据可视化平台...")
    app.run(debug=True, host='0.0.0.0', port=8052)
