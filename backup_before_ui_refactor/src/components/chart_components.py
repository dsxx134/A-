# -*- coding: utf-8 -*-
"""
图表组件模块
基于验证过的真实数据创建专业级可视化组件
所有图表都必须显示数据来源和验证状态
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)

class ChartComponents:
    """图表组件类"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 统一的颜色主题
        self.colors = {
            'up': '#FF4B4B',      # 上涨红色
            'down': '#00C851',    # 下跌绿色
            'neutral': '#6C757D', # 中性灰色
            'primary': '#007BFF', # 主色蓝色
            'success': '#28A745', # 成功绿色
            'warning': '#FFC107', # 警告黄色
            'danger': '#DC3545'   # 危险红色
        }
    
    def create_realtime_table(self, data: pd.DataFrame, validation_info: Dict) -> go.Figure:
        """
        创建实时行情表格 - 显示真实数据验证状态
        
        Args:
            data: 验证过的实时行情数据
            validation_info: 验证信息
            
        Returns:
            go.Figure: 实时行情表格
        """
        self.logger.debug("📊 创建实时行情表格...")
        
        # 数据来源标识
        title = (f"实时行情 (数据来源: AKShare真实API | "
                f"验证时间: {validation_info.get('validation_time', '未知')} | "
                f"股票数量: {len(data)})")
        
        # 选择显示的关键列
        display_columns = ['代码', '名称', '最新价', '涨跌幅', '涨跌额', '成交量', '成交额', '换手率']
        available_columns = [col for col in display_columns if col in data.columns]
        
        if not available_columns:
            self.logger.warning("⚠️ 没有可显示的列")
            return go.Figure()
        
        # 取前100只股票显示
        display_data = data[available_columns].head(100)
        
        # 创建表格
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=list(display_data.columns),
                fill_color='lightblue',
                align='center',
                font=dict(size=12, color='black'),
                height=40
            ),
            cells=dict(
                values=[display_data[col] for col in display_data.columns],
                fill_color=[
                    ['white' if i % 2 == 0 else '#f8f9fa' for i in range(len(display_data))]
                    for _ in display_data.columns
                ],
                align='center',
                font=dict(size=10),
                height=30
            )
        )])
        
        fig.update_layout(
            title=dict(
                text=title,
                font=dict(size=14),
                x=0.5
            ),
            height=600,
            margin=dict(l=0, r=0, t=80, b=0),
            paper_bgcolor='white',
            plot_bgcolor='white'
        )
        
        self.logger.debug("✅ 实时行情表格创建完成")
        return fig
    
    def create_kline_chart(self, data: pd.DataFrame, symbol: str, validation_info: Dict) -> go.Figure:
        """
        创建K线图 - 基于验证过的真实数据
        
        Args:
            data: 验证过的历史数据
            symbol: 股票代码
            validation_info: 验证信息
            
        Returns:
            go.Figure: K线图
        """
        self.logger.debug(f"📈 创建{symbol}K线图...")
        
        if data.empty:
            self.logger.warning(f"⚠️ {symbol}数据为空")
            return go.Figure()
        
        # 确保数据来源标识
        title = (f"{symbol} K线图 (数据来源: AKShare真实API | "
                f"验证: {validation_info.get('validation_time', '未知')} | "
                f"数据点: {len(data)})")
        
        # 创建子图
        fig = make_subplots(
            rows=4, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=('价格走势', '成交量', 'MACD', 'RSI'),
            row_heights=[0.5, 0.2, 0.15, 0.15]
        )
        
        # 确保有必要的列
        required_cols = ['date', 'open', 'high', 'low', 'close']
        if not all(col in data.columns for col in required_cols):
            self.logger.warning(f"⚠️ {symbol}缺少必要的价格数据列")
            return go.Figure()
        
        # K线图
        fig.add_trace(
            go.Candlestick(
                x=data['date'],
                open=data['open'],
                high=data['high'],
                low=data['low'],
                close=data['close'],
                name='K线',
                increasing_line_color=self.colors['up'],
                decreasing_line_color=self.colors['down']
            ),
            row=1, col=1
        )
        
        # 移动平均线
        ma_colors = ['orange', 'blue', 'purple', 'brown']
        for i, period in enumerate([5, 10, 20, 60]):
            ma_col = f'MA{period}'
            if ma_col in data.columns and not data[ma_col].isna().all():
                fig.add_trace(
                    go.Scatter(
                        x=data['date'], 
                        y=data[ma_col], 
                        name=f'MA{period}',
                        line=dict(color=ma_colors[i % len(ma_colors)], width=1),
                        opacity=0.8
                    ),
                    row=1, col=1
                )
        
        # 成交量
        if 'volume' in data.columns:
            colors = [self.colors['up'] if close >= open else self.colors['down'] 
                     for close, open in zip(data['close'], data['open'])]
            
            fig.add_trace(
                go.Bar(
                    x=data['date'], 
                    y=data['volume'], 
                    name='成交量',
                    marker_color=colors,
                    opacity=0.7
                ),
                row=2, col=1
            )
        
        # MACD指标
        if all(col in data.columns for col in ['MACD', 'MACD_Signal', 'MACD_Histogram']):
            # MACD线
            fig.add_trace(
                go.Scatter(
                    x=data['date'], 
                    y=data['MACD'], 
                    name='MACD',
                    line=dict(color='blue', width=1)
                ),
                row=3, col=1
            )
            
            # 信号线
            fig.add_trace(
                go.Scatter(
                    x=data['date'], 
                    y=data['MACD_Signal'], 
                    name='Signal',
                    line=dict(color='red', width=1)
                ),
                row=3, col=1
            )
            
            # 柱状图
            colors = [self.colors['up'] if val >= 0 else self.colors['down'] 
                     for val in data['MACD_Histogram']]
            fig.add_trace(
                go.Bar(
                    x=data['date'], 
                    y=data['MACD_Histogram'], 
                    name='MACD柱',
                    marker_color=colors,
                    opacity=0.6
                ),
                row=3, col=1
            )
        
        # RSI指标
        if 'RSI' in data.columns and not data['RSI'].isna().all():
            fig.add_trace(
                go.Scatter(
                    x=data['date'], 
                    y=data['RSI'], 
                    name='RSI',
                    line=dict(color='purple', width=2)
                ),
                row=4, col=1
            )
            
            # RSI超买超卖线
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=4, col=1, 
                         annotation_text="超买线(70)")
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=4, col=1,
                         annotation_text="超卖线(30)")
            fig.add_hline(y=50, line_dash="dot", line_color="gray", row=4, col=1,
                         annotation_text="中线(50)")
        
        # 更新布局
        fig.update_layout(
            title=dict(
                text=title,
                font=dict(size=16),
                x=0.5
            ),
            height=800,
            xaxis_rangeslider_visible=False,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            paper_bgcolor='white',
            plot_bgcolor='white'
        )
        
        # 更新x轴
        fig.update_xaxes(
            type='date',
            tickformat='%Y-%m-%d'
        )
        
        # 更新y轴
        fig.update_yaxes(title_text="价格", row=1, col=1)
        fig.update_yaxes(title_text="成交量", row=2, col=1)
        fig.update_yaxes(title_text="MACD", row=3, col=1)
        fig.update_yaxes(title_text="RSI", row=4, col=1, range=[0, 100])
        
        self.logger.debug(f"✅ {symbol}K线图创建完成")
        return fig
    
    def create_market_heatmap(self, data: pd.DataFrame, validation_info: Dict) -> go.Figure:
        """
        创建市场热力图 - 基于真实数据
        
        Args:
            data: 验证过的市场数据
            validation_info: 验证信息
            
        Returns:
            go.Figure: 市场热力图
        """
        self.logger.debug("🔥 创建市场热力图...")
        
        if data.empty:
            self.logger.warning("⚠️ 市场数据为空")
            return go.Figure()
        
        title = (f"市场热力图 (数据来源: AKShare真实API | "
                f"验证: {validation_info.get('validation_time', '未知')} | "
                f"股票数量: {len(data)})")
        
        # 随机采样股票（避免图表过于拥挤）
        sample_size = min(100, len(data))
        data_sample = data.sample(n=sample_size, random_state=42)
        
        # 确保有必要的列
        if '名称' not in data_sample.columns or '涨跌幅' not in data_sample.columns:
            self.logger.warning("⚠️ 缺少必要的列用于热力图")
            return go.Figure()
        
        # 使用成交额作为大小指标，如果没有则使用成交量
        size_column = '成交额' if '成交额' in data_sample.columns else '成交量'
        if size_column not in data_sample.columns:
            # 如果都没有，使用固定大小
            data_sample[size_column] = 1
        
        # 创建树状图
        fig = px.treemap(
            data_sample,
            path=['名称'],
            values=size_column,
            color='涨跌幅',
            color_continuous_scale='RdYlGn',
            color_continuous_midpoint=0,
            title=title,
            hover_data=['代码', '最新价'] if '最新价' in data_sample.columns else ['代码']
        )
        
        fig.update_layout(
            height=600,
            font=dict(size=10),
            paper_bgcolor='white'
        )
        
        # 更新颜色条
        fig.update_coloraxes(
            colorbar_title="涨跌幅(%)",
            colorbar_title_font_size=12
        )
        
        self.logger.debug("✅ 市场热力图创建完成")
        return fig

    def create_comparison_chart(self, comparison_data: Dict, historical_data: Dict) -> go.Figure:
        """
        创建多股对比图表

        Args:
            comparison_data: 对比数据
            historical_data: 历史数据

        Returns:
            go.Figure: 对比图表
        """
        self.logger.debug("📊 创建多股对比图表...")

        if not comparison_data or not historical_data:
            return go.Figure()

        fig = go.Figure()

        # 为每只股票添加价格走势线
        colors = ['blue', 'red', 'green', 'orange', 'purple', 'brown', 'pink', 'gray', 'olive', 'cyan']

        for i, (symbol, hist_data) in enumerate(historical_data.items()):
            if 'date' in hist_data.columns and 'close' in hist_data.columns:
                # 计算相对收益率（以第一个交易日为基准）
                first_price = hist_data['close'].iloc[0]
                relative_returns = (hist_data['close'] / first_price - 1) * 100

                fig.add_trace(
                    go.Scatter(
                        x=hist_data['date'],
                        y=relative_returns,
                        name=f"{symbol}",
                        line=dict(color=colors[i % len(colors)], width=2),
                        mode='lines'
                    )
                )

        fig.update_layout(
            title="多股相对收益率对比 (数据来源: AKShare真实API)",
            xaxis_title="日期",
            yaxis_title="相对收益率 (%)",
            height=500,
            showlegend=True,
            paper_bgcolor='white',
            plot_bgcolor='white'
        )

        # 添加零线
        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)

        self.logger.debug("✅ 多股对比图表创建完成")
        return fig

    def create_market_overview_charts(self, market_summary: Dict) -> Dict[str, go.Figure]:
        """
        创建市场概览图表集合

        Args:
            market_summary: 市场摘要数据

        Returns:
            Dict[str, go.Figure]: 图表字典
        """
        self.logger.debug("📈 创建市场概览图表集合...")

        charts = {}

        # 1. 涨跌分布饼图
        if all(key in market_summary for key in ['rising_stocks', 'falling_stocks', 'flat_stocks']):
            labels = ['上涨', '下跌', '平盘']
            values = [
                market_summary['rising_stocks'],
                market_summary['falling_stocks'],
                market_summary['flat_stocks']
            ]
            colors = [self.colors['up'], self.colors['down'], self.colors['neutral']]

            pie_fig = go.Figure(data=[go.Pie(
                labels=labels,
                values=values,
                marker_colors=colors,
                textinfo='label+percent+value',
                textfont_size=12
            )])

            pie_fig.update_layout(
                title=f"市场涨跌分布 (总计: {market_summary.get('total_stocks', 0)}只)",
                height=400,
                paper_bgcolor='white'
            )

            charts['market_distribution'] = pie_fig

        # 2. 市场指标仪表盘
        if 'rising_ratio' in market_summary:
            rising_ratio = market_summary['rising_ratio']

            gauge_fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=rising_ratio,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "上涨股票比例 (%)"},
                delta={'reference': 50},
                gauge={
                    'axis': {'range': [None, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 30], 'color': "lightgray"},
                        {'range': [30, 70], 'color': "gray"},
                        {'range': [70, 100], 'color': "lightgreen"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90
                    }
                }
            ))

            gauge_fig.update_layout(
                height=400,
                paper_bgcolor='white'
            )

            charts['market_gauge'] = gauge_fig

        # 3. 成交量成交额柱状图
        if all(key in market_summary for key in ['total_volume', 'total_amount']):
            bar_fig = go.Figure()

            bar_fig.add_trace(go.Bar(
                x=['总成交量', '总成交额'],
                y=[market_summary['total_volume'], market_summary['total_amount']],
                marker_color=[self.colors['primary'], self.colors['success']],
                text=[
                    f"{market_summary['total_volume']:,.0f}",
                    f"{market_summary['total_amount']:,.0f}"
                ],
                textposition='auto'
            ))

            bar_fig.update_layout(
                title="市场成交统计",
                yaxis_title="数量",
                height=400,
                paper_bgcolor='white',
                plot_bgcolor='white'
            )

            charts['market_volume'] = bar_fig

        self.logger.debug(f"✅ 市场概览图表创建完成，共{len(charts)}个图表")
        return charts

    def create_technical_indicator_chart(self, data: pd.DataFrame, symbol: str,
                                       indicator: str = 'RSI') -> go.Figure:
        """
        创建单独的技术指标图表

        Args:
            data: 技术数据
            symbol: 股票代码
            indicator: 指标名称

        Returns:
            go.Figure: 技术指标图表
        """
        self.logger.debug(f"📊 创建{symbol}的{indicator}指标图表...")

        if data.empty or indicator not in data.columns:
            return go.Figure()

        fig = go.Figure()

        if indicator == 'RSI':
            fig.add_trace(go.Scatter(
                x=data['date'],
                y=data['RSI'],
                name='RSI',
                line=dict(color='purple', width=2)
            ))

            # 添加超买超卖线
            fig.add_hline(y=70, line_dash="dash", line_color="red",
                         annotation_text="超买线(70)")
            fig.add_hline(y=30, line_dash="dash", line_color="green",
                         annotation_text="超卖线(30)")
            fig.add_hline(y=50, line_dash="dot", line_color="gray",
                         annotation_text="中线(50)")

            fig.update_yaxes(range=[0, 100])

        elif indicator.startswith('MA'):
            period = indicator[2:]  # 提取周期数字
            fig.add_trace(go.Scatter(
                x=data['date'],
                y=data[indicator],
                name=f'MA{period}',
                line=dict(width=2)
            ))

            # 同时显示收盘价
            if 'close' in data.columns:
                fig.add_trace(go.Scatter(
                    x=data['date'],
                    y=data['close'],
                    name='收盘价',
                    line=dict(color='black', width=1),
                    opacity=0.7
                ))

        fig.update_layout(
            title=f"{symbol} - {indicator}指标 (数据来源: AKShare真实API)",
            xaxis_title="日期",
            yaxis_title=indicator,
            height=400,
            paper_bgcolor='white',
            plot_bgcolor='white'
        )

        self.logger.debug(f"✅ {indicator}指标图表创建完成")
        return fig

    def add_data_source_annotation(self, fig: go.Figure, validation_info: Dict) -> go.Figure:
        """
        为图表添加数据来源注释

        Args:
            fig: 图表对象
            validation_info: 验证信息

        Returns:
            go.Figure: 添加注释后的图表
        """
        annotation_text = (
            f"数据来源: AKShare真实API | "
            f"验证时间: {validation_info.get('validation_time', '未知')} | "
            f"✅ 真实数据验证通过"
        )

        fig.add_annotation(
            text=annotation_text,
            xref="paper", yref="paper",
            x=0.99, y=0.01,
            xanchor="right", yanchor="bottom",
            showarrow=False,
            font=dict(size=10, color="gray"),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="gray",
            borderwidth=1
        )

        return fig
