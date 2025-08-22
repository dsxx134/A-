# -*- coding: utf-8 -*-
"""
A股数据可视化平台主应用
基于Dash框架，严格确保所有数据来源于真实AKShare API
"""

import dash
from dash import dcc, html, Input, Output, State, callback, dash_table
import dash_bootstrap_components as dbc
import plotly.express as px
from datetime import datetime
import logging
import traceback
import sys
import os

# 添加路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.data_service import DataService
from components.chart_components import ChartComponents
from utils.api_validator import APIValidationError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 初始化Dash应用
app = dash.Dash(
    __name__, 
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

# 设置应用标题
app.title = "A股数据可视化分析平台"

# 初始化服务
try:
    data_service = DataService()
    chart_components = ChartComponents()
    logger.info("✅ 服务初始化成功")
except Exception as e:
    logger.error(f"❌ 服务初始化失败: {e}")
    data_service = None
    chart_components = None

# 应用布局
app.layout = dbc.Container([
    # 页面标题和状态栏
    dbc.Row([
        dbc.Col([
            html.H1(
                "A股数据可视化分析平台", 
                className="text-center mb-3",
                style={'color': '#2c3e50', 'fontWeight': 'bold'}
            ),
            dbc.Alert([
                html.I(className="fas fa-shield-alt me-2"),
                "✅ 使用AKShare真实数据 | 绝不使用Mock数据 | 所有数据经过严格验证"
            ], color="success", className="text-center mb-3")
        ])
    ]),

    # 数据验证状态显示区域
    dbc.Row([
        dbc.Col([
            html.Div(id="validation-status", className="mb-3")
        ])
    ]),

    # 功能导航选项卡
    dbc.Row([
        dbc.Col([
            dbc.Tabs([
                dbc.Tab(
                    label="📊 实时行情", 
                    tab_id="realtime",
                    active_label_style={"color": "#007BFF"}
                ),
                dbc.Tab(
                    label="📈 个股分析", 
                    tab_id="stock",
                    active_label_style={"color": "#007BFF"}
                ),
                dbc.Tab(
                    label="🌐 市场概览", 
                    tab_id="market",
                    active_label_style={"color": "#007BFF"}
                ),
                dbc.Tab(
                    label="🔄 多股对比", 
                    tab_id="compare",
                    active_label_style={"color": "#007BFF"}
                ),
                dbc.Tab(
                    label="⚙️ 系统状态", 
                    tab_id="status",
                    active_label_style={"color": "#007BFF"}
                )
            ], id="main-tabs", active_tab="realtime", className="mb-3")
        ])
    ]),

    # 主内容区域
    dbc.Row([
        dbc.Col([
            html.Div(id="tab-content")
        ])
    ]),

    # 自动刷新组件
    dcc.Interval(
        id='interval-component',
        interval=30*1000,  # 30秒刷新
        n_intervals=0
    ),

    # 存储组件
    dcc.Store(id='realtime-data-store'),
    dcc.Store(id='market-summary-store')

], fluid=True, style={'backgroundColor': '#f8f9fa', 'minHeight': '100vh'})

# 主回调函数：处理标签页切换和数据更新
@app.callback(
    [Output("tab-content", "children"),
     Output("validation-status", "children"),
     Output("realtime-data-store", "data"),
     Output("market-summary-store", "data")],
    [Input("main-tabs", "active_tab"),
     Input("interval-component", "n_intervals")]
)
def update_main_content(active_tab, n_intervals):
    """更新主要内容"""
    try:
        if data_service is None:
            error_content = dbc.Alert([
                html.H4("❌ 系统初始化失败"),
                html.P("数据服务无法启动，请检查网络连接和AKShare服务状态"),
                html.P("需要人工介入解决此问题")
            ], color="danger")
            return error_content, error_content, {}, {}

        validation_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 获取基础数据（所有标签页都需要）
        try:
            market_summary, realtime_data = data_service.get_market_overview()
            
            # 创建验证状态显示
            validation_status = dbc.Alert([
                html.I(className="fas fa-check-circle me-2"),
                html.Strong("数据验证状态: "),
                f"✅ 真实数据验证通过 | 更新时间: {validation_time} | 股票数量: {len(realtime_data)}"
            ], color="info", className="mb-3")
            
            # 存储数据
            realtime_data_dict = realtime_data.to_dict('records')
            
        except APIValidationError as e:
            error_status = dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("⚠️ 数据验证失败: "),
                str(e)
            ], color="danger")
            
            error_content = dbc.Alert([
                html.H4("❌ 无法获取真实数据"),
                html.P(f"错误信息: {str(e)}"),
                html.P("🚨 需要人工介入")
            ], color="danger")
            
            return error_content, error_status, {}, {}

        # 根据活动标签页生成内容
        if active_tab == "realtime":
            content = create_realtime_content(realtime_data, market_summary, validation_time)
        elif active_tab == "stock":
            content = create_stock_analysis_content()
        elif active_tab == "market":
            content = create_market_overview_content(market_summary, realtime_data, validation_time)
        elif active_tab == "compare":
            content = create_comparison_content()
        elif active_tab == "status":
            content = create_status_content()
        else:
            content = html.Div("功能开发中...")

        return content, validation_status, realtime_data_dict, market_summary

    except Exception as e:
        logger.error(f"❌ 更新主内容失败: {e}")
        logger.error(traceback.format_exc())
        
        error_status = dbc.Alert([
            html.Strong("⚠️ 系统错误: "),
            f"发生未预期的错误 - {str(e)} | 需要人工介入"
        ], color="danger")

        error_content = dbc.Alert([
            html.H4("❌ 系统异常"),
            html.P(f"错误详情: {str(e)}"),
            html.P("请联系技术支持")
        ], color="danger")

        return error_content, error_status, {}, {}

def create_realtime_content(realtime_data, market_summary, validation_time):
    """创建实时行情内容"""
    try:
        # 创建实时行情表格
        table_fig = chart_components.create_realtime_table(
            realtime_data, 
            {'validation_time': validation_time}
        )
        
        # 创建市场概览图表
        overview_charts = chart_components.create_market_overview_charts(market_summary)
        
        content = [
            # 市场统计卡片
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("📊 市场概览", className="card-title"),
                            html.P(f"总股票数: {market_summary['total_stocks']:,}"),
                            html.P(f"上涨: {market_summary['rising_stocks']:,} ({market_summary['rising_ratio']:.1f}%)"),
                            html.P(f"下跌: {market_summary['falling_stocks']:,} ({market_summary['falling_ratio']:.1f}%)"),
                            html.Small(f"数据来源: {market_summary['data_source']}", className="text-muted")
                        ])
                    ], color="light")
                ], width=3),
                
                dbc.Col([
                    dcc.Graph(
                        figure=overview_charts.get('market_distribution', {}),
                        style={'height': '300px'}
                    )
                ], width=4),
                
                dbc.Col([
                    dcc.Graph(
                        figure=overview_charts.get('market_gauge', {}),
                        style={'height': '300px'}
                    )
                ], width=5)
            ], className="mb-4"),
            
            # 实时行情表格
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📈 实时行情数据"),
                        dbc.CardBody([
                            dcc.Graph(figure=table_fig, style={'height': '600px'})
                        ])
                    ])
                ])
            ])
        ]
        
        return content
        
    except Exception as e:
        logger.error(f"❌ 创建实时内容失败: {e}")
        return dbc.Alert(f"创建实时内容失败: {str(e)}", color="danger")

def create_stock_analysis_content():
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
                            value="000001",
                            type="text"
                        ),
                        dbc.Button(
                            "分析", 
                            id="analyze-btn", 
                            color="primary",
                            n_clicks=0
                        )
                    ])
                ], width=6),
                dbc.Col([
                    dbc.InputGroup([
                        dbc.InputGroupText("分析天数"),
                        dbc.Input(
                            id="analysis-days", 
                            value=30, 
                            type="number",
                            min=10, 
                            max=365
                        )
                    ])
                ], width=3)
            ], className="mb-3"),
            
            html.Div(id="stock-analysis-content")
        ])
    ])

def create_market_overview_content(market_summary, realtime_data, validation_time):
    """创建市场概览内容"""
    try:
        # 创建热力图
        heatmap_fig = chart_components.create_market_heatmap(
            realtime_data,
            {'validation_time': validation_time}
        )
        
        # 获取涨跌幅排行
        top_data = data_service.get_top_gainers_losers(limit=10)
        
        content = [
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("🔥 市场热力图"),
                        dbc.CardBody([
                            dcc.Graph(figure=heatmap_fig, style={'height': '500px'})
                        ])
                    ])
                ])
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📈 涨幅榜 TOP10"),
                        dbc.CardBody([
                            create_ranking_table(top_data['top_gainers'])
                        ])
                    ])
                ], width=6),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📉 跌幅榜 TOP10"),
                        dbc.CardBody([
                            create_ranking_table(top_data['top_losers'])
                        ])
                    ])
                ], width=6)
            ])
        ]
        
        return content
        
    except Exception as e:
        logger.error(f"❌ 创建市场概览内容失败: {e}")
        return dbc.Alert(f"创建市场概览失败: {str(e)}", color="danger")

def create_comparison_content():
    """创建多股对比内容"""
    return dbc.Card([
        dbc.CardHeader("🔄 多股对比分析"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    dbc.Label("选择股票代码（用逗号分隔，最多10只）:"),
                    dbc.Textarea(
                        id="compare-stocks-input",
                        placeholder="例如: 000001,000002,600036",
                        value="000001,000002,600036",
                        rows=3
                    )
                ], width=8),
                dbc.Col([
                    dbc.Label("对比天数:"),
                    dbc.Input(
                        id="compare-days",
                        value=30,
                        type="number",
                        min=10,
                        max=365
                    ),
                    dbc.Button(
                        "开始对比",
                        id="compare-btn",
                        color="primary",
                        className="mt-2",
                        n_clicks=0
                    )
                ], width=4)
            ], className="mb-3"),
            
            html.Div(id="comparison-content")
        ])
    ])

def create_status_content():
    """创建系统状态内容"""
    try:
        status = data_service.get_service_status()
        
        return dbc.Card([
            dbc.CardHeader("⚙️ 系统状态"),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.H5("服务状态"),
                        html.P(f"状态: {status['service_status']}"),
                        html.P(f"数据源: {status['data_source']}"),
                        html.P(f"最后检查: {status['last_check']}"),
                        html.P(f"验证启用: {'✅' if status['validation_enabled'] else '❌'}"),
                        html.P(f"Mock模式: {'❌ 禁用' if not status['mock_mode'] else '⚠️ 启用'}")
                    ], width=6),
                    
                    dbc.Col([
                        html.H5("缓存统计"),
                        html.P(f"缓存大小: {status['cache_stats']['cache_size']}"),
                        html.P(f"缓存TTL: {status['cache_stats']['cache_ttl']}秒"),
                        html.H6("缓存键:"),
                        html.Ul([
                            html.Li(key) for key in status['cache_stats']['cache_keys'][:10]
                        ])
                    ], width=6)
                ])
            ])
        ])
        
    except Exception as e:
        return dbc.Alert(f"获取系统状态失败: {str(e)}", color="danger")

def create_ranking_table(data):
    """创建排行榜表格"""
    if data.empty:
        return html.P("暂无数据")
    
    display_columns = ['代码', '名称', '最新价', '涨跌幅', '涨跌额']
    available_columns = [col for col in display_columns if col in data.columns]
    
    return dash_table.DataTable(
        data=data[available_columns].head(10).to_dict('records'),
        columns=[{"name": col, "id": col} for col in available_columns],
        style_cell={'textAlign': 'center', 'fontSize': '12px'},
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
        ]
    )

# 个股分析回调函数
@app.callback(
    Output("stock-analysis-content", "children"),
    [Input("analyze-btn", "n_clicks")],
    [State("stock-input", "value"),
     State("analysis-days", "value")]
)
def analyze_stock(n_clicks, symbol, days):
    """个股分析回调"""
    if n_clicks == 0 or not symbol:
        return html.Div("请输入股票代码并点击分析按钮")

    try:
        # 清理股票代码
        symbol = symbol.strip().upper()
        if not symbol.isdigit() or len(symbol) != 6:
            return dbc.Alert("请输入正确的6位股票代码", color="warning")

        days = int(days) if days else 30

        # 获取分析数据
        analysis = data_service.get_stock_analysis(symbol, days)

        # 创建K线图
        kline_fig = chart_components.create_kline_chart(
            analysis['data'],
            symbol,
            analysis['validation_info']
        )

        # 基础信息
        basic_info = analysis['basic_info']
        tech_indicators = analysis['technical_indicators']

        content = [
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5(f"{symbol} 基本信息"),
                            html.P(f"最新价: ¥{basic_info['latest_price']:.2f}"),
                            html.P([
                                "涨跌: ",
                                html.Span(
                                    f"{basic_info['price_change']:+.2f} ({basic_info['price_change_pct']:+.2f}%)",
                                    style={'color': 'red' if basic_info['price_change'] > 0 else 'green'}
                                )
                            ]),
                            html.P(f"成交量: {basic_info['latest_volume']:,}"),
                            html.Small(f"更新时间: {basic_info['update_time']}", className="text-muted")
                        ])
                    ])
                ], width=3),

                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("技术指标"),
                            # MA指标
                            html.H6("移动平均线"),
                            html.Div([
                                html.P(f"MA5: {tech_indicators['ma_analysis'].get('ma5', 'N/A'):.2f}"
                                      if isinstance(tech_indicators['ma_analysis'].get('ma5'), (int, float)) else "MA5: N/A"),
                                html.P(f"MA10: {tech_indicators['ma_analysis'].get('ma10', 'N/A'):.2f}"
                                      if isinstance(tech_indicators['ma_analysis'].get('ma10'), (int, float)) else "MA10: N/A"),
                                html.P(f"MA20: {tech_indicators['ma_analysis'].get('ma20', 'N/A'):.2f}"
                                      if isinstance(tech_indicators['ma_analysis'].get('ma20'), (int, float)) else "MA20: N/A")
                            ]),
                            # RSI指标
                            html.H6("RSI指标"),
                            html.P(f"RSI: {tech_indicators['rsi_analysis'].get('rsi', 'N/A'):.2f}"
                                  if isinstance(tech_indicators['rsi_analysis'].get('rsi'), (int, float)) else "RSI: N/A"),
                            html.P(f"信号: {tech_indicators['rsi_analysis'].get('signal', 'N/A')}")
                        ])
                    ])
                ], width=3),

                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("验证信息"),
                            html.P(f"数据来源: {analysis['validation_info']['data_source']}"),
                            html.P(f"验证时间: {analysis['validation_info']['validation_time']}"),
                            html.P(f"交叉验证: {analysis['validation_info']['cross_validation']}"),
                            html.P(f"数据记录: {analysis['validation_info']['data_records']}条")
                        ])
                    ])
                ], width=6)
            ], className="mb-4"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader(f"{symbol} K线图和技术指标"),
                        dbc.CardBody([
                            dcc.Graph(figure=kline_fig, style={'height': '800px'})
                        ])
                    ])
                ])
            ])
        ]

        return content

    except APIValidationError as e:
        return dbc.Alert([
            html.H5("❌ 数据验证失败"),
            html.P(str(e)),
            html.P("🚨 需要人工介入")
        ], color="danger")
    except Exception as e:
        logger.error(f"❌ 个股分析失败: {e}")
        return dbc.Alert(f"分析失败: {str(e)}", color="danger")

# 多股对比回调函数
@app.callback(
    Output("comparison-content", "children"),
    [Input("compare-btn", "n_clicks")],
    [State("compare-stocks-input", "value"),
     State("compare-days", "value")]
)
def compare_stocks(n_clicks, stocks_input, days):
    """多股对比回调"""
    if n_clicks == 0 or not stocks_input:
        return html.Div("请输入股票代码并点击开始对比")

    try:
        # 解析股票代码
        symbols = [s.strip().upper() for s in stocks_input.split(',') if s.strip()]
        symbols = [s for s in symbols if s.isdigit() and len(s) == 6]

        if not symbols:
            return dbc.Alert("请输入正确的股票代码", color="warning")

        if len(symbols) > 10:
            return dbc.Alert("最多支持10只股票对比", color="warning")

        days = int(days) if days else 30

        # 获取对比数据
        comparison_result = data_service.compare_stocks(symbols, days)

        # 创建对比图表
        comparison_fig = chart_components.create_comparison_chart(
            comparison_result['comparison_data'],
            comparison_result['historical_data']
        )

        # 创建对比表格
        comparison_table_data = []
        for symbol, data in comparison_result['comparison_data'].items():
            comparison_table_data.append({
                '股票代码': symbol,
                '最新价': f"{data['latest_price']:.2f}",
                '涨跌额': f"{data['price_change']:+.2f}",
                '涨跌幅': f"{data['price_change_pct']:+.2f}%",
                '成交量': f"{data['latest_volume']:,}"
            })

        content = [
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📊 对比数据表"),
                        dbc.CardBody([
                            dash_table.DataTable(
                                data=comparison_table_data,
                                columns=[{"name": col, "id": col} for col in comparison_table_data[0].keys()],
                                style_cell={'textAlign': 'center'},
                                style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'}
                            )
                        ])
                    ])
                ])
            ], className="mb-4"),

            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📈 相对收益率对比"),
                        dbc.CardBody([
                            dcc.Graph(figure=comparison_fig, style={'height': '500px'})
                        ])
                    ])
                ])
            ])
        ]

        # 如果有相关性矩阵，添加相关性图表
        if not comparison_result['correlation_matrix'].empty:
            correlation_fig = px.imshow(
                comparison_result['correlation_matrix'],
                text_auto=True,
                aspect="auto",
                title="股票相关性矩阵",
                color_continuous_scale='RdBu'
            )
            correlation_fig.update_layout(height=400)

            content.append(
                dbc.Row([
                    dbc.Col([
                        dbc.Card([
                            dbc.CardHeader("🔗 相关性分析"),
                            dbc.CardBody([
                                dcc.Graph(figure=correlation_fig)
                            ])
                        ])
                    ])
                ], className="mt-4")
            )

        return content

    except APIValidationError as e:
        return dbc.Alert([
            html.H5("❌ 数据验证失败"),
            html.P(str(e)),
            html.P("🚨 需要人工介入")
        ], color="danger")
    except Exception as e:
        logger.error(f"❌ 多股对比失败: {e}")
        return dbc.Alert(f"对比失败: {str(e)}", color="danger")

# 导出应用对象
if __name__ == '__main__':
    logger.info("🚀 启动A股数据可视化平台...")
    app.run(debug=True, host='0.0.0.0', port=8050)
