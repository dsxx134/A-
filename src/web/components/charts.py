# -*- coding: utf-8 -*-
"""
图表组件 - 数据可视化图表组件
提供K线图、趋势图、热力图等专业的股票数据可视化图表
"""

import logging
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dash import dcc, html
import dash_bootstrap_components as dbc

logger = logging.getLogger(__name__)

class ChartComponents:
    """图表组件管理器"""
    
    def __init__(self, theme: str = "light"):
        """
        初始化图表组件
        
        Args:
            theme: 主题模式 (light/dark)
        """
        self.theme = theme
        self.colors = self._get_theme_colors()
        
        # 默认图表配置
        self.default_config = {
            "displayModeBar": True,
            "displaylogo": False,
            "modeBarButtonsToRemove": [
                "pan2d", "select2d", "lasso2d", "resetScale2d"
            ],
            "toImageButtonOptions": {
                "format": "png",
                "filename": "chart",
                "height": 600,
                "width": 1000,
                "scale": 2
            }
        }
        
        # 默认布局配置
        self.default_layout = {
            "template": "plotly_white" if theme == "light" else "plotly_dark",
            "font": {"family": "Inter, sans-serif", "size": 12},
            "margin": {"l": 50, "r": 50, "t": 50, "b": 50},
            "hovermode": "x unified",
            "showlegend": True,
            "legend": {"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1}
        }
    
    def _get_theme_colors(self) -> Dict[str, str]:
        """获取主题颜色配置"""
        if self.theme == "dark":
            return {
                "background": "#1e1e1e",
                "paper": "#2d2d2d",
                "text": "#ffffff",
                "grid": "#404040",
                "up": "#00ff88",
                "down": "#ff4444",
                "volume": "#888888"
            }
        else:
            return {
                "background": "#ffffff",
                "paper": "#ffffff",
                "text": "#333333",
                "grid": "#e0e0e0",
                "up": "#ff4444",
                "down": "#00aa00",
                "volume": "#888888"
            }

class KLineChart(ChartComponents):
    """K线图组件"""
    
    def create_kline_chart(
        self,
        data: List[Dict[str, Any]],
        symbol: str = "",
        show_volume: bool = True,
        show_ma: bool = True,
        ma_periods: List[int] = [5, 10, 20],
        height: int = 600
    ) -> dcc.Graph:
        """
        创建K线图
        
        Args:
            data: K线数据
            symbol: 股票代码
            show_volume: 是否显示成交量
            show_ma: 是否显示移动平均线
            ma_periods: 移动平均线周期
            height: 图表高度
            
        Returns:
            K线图组件
        """
        if not data:
            return self._create_empty_chart("暂无K线数据")
        
        try:
            # 转换数据
            df = pd.DataFrame(data)
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")
            
            # 创建子图
            if show_volume:
                fig = make_subplots(
                    rows=2, cols=1,
                    shared_xaxes=True,
                    vertical_spacing=0.03,
                    subplot_titles=("价格", "成交量"),
                    row_width=[0.7, 0.3]
                )
            else:
                fig = go.Figure()
            
            # 添加K线
            candlestick = go.Candlestick(
                x=df["date"],
                open=df["open"],
                high=df["high"],
                low=df["low"],
                close=df["close"],
                name="K线",
                increasing_line_color=self.colors["up"],
                decreasing_line_color=self.colors["down"],
                increasing_fillcolor=self.colors["up"],
                decreasing_fillcolor=self.colors["down"]
            )
            
            if show_volume:
                fig.add_trace(candlestick, row=1, col=1)
            else:
                fig.add_trace(candlestick)
            
            # 添加移动平均线
            if show_ma:
                for period in ma_periods:
                    if len(df) >= period:
                        ma_values = df["close"].rolling(window=period).mean()
                        ma_trace = go.Scatter(
                            x=df["date"],
                            y=ma_values,
                            mode="lines",
                            name=f"MA{period}",
                            line=dict(width=1.5),
                            opacity=0.8
                        )
                        
                        if show_volume:
                            fig.add_trace(ma_trace, row=1, col=1)
                        else:
                            fig.add_trace(ma_trace)
            
            # 添加成交量
            if show_volume:
                # 成交量颜色根据涨跌确定
                colors = []
                for i in range(len(df)):
                    if i == 0:
                        colors.append(self.colors["volume"])
                    else:
                        if df.iloc[i]["close"] >= df.iloc[i-1]["close"]:
                            colors.append(self.colors["up"])
                        else:
                            colors.append(self.colors["down"])
                
                volume_trace = go.Bar(
                    x=df["date"],
                    y=df["volume"],
                    name="成交量",
                    marker_color=colors,
                    opacity=0.7
                )
                fig.add_trace(volume_trace, row=2, col=1)
            
            # 更新布局
            layout_update = {
                **self.default_layout,
                "title": f"{symbol} K线图" if symbol else "K线图",
                "height": height,
                "xaxis": {"rangeslider": {"visible": False}},
                "yaxis": {"title": "价格"},
            }
            
            if show_volume:
                layout_update["yaxis2"] = {"title": "成交量"}
                layout_update["xaxis2"] = {"title": "日期"}
            else:
                layout_update["xaxis"]["title"] = "日期"
            
            fig.update_layout(**layout_update)
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="kline-chart"
            )
            
        except Exception as e:
            logger.error(f"创建K线图失败: {e}")
            return self._create_error_chart(f"K线图创建失败: {e}")
    
    def create_technical_indicators_chart(
        self,
        data: List[Dict[str, Any]],
        indicators: Dict[str, List[float]],
        symbol: str = "",
        height: int = 400
    ) -> dcc.Graph:
        """
        创建技术指标图
        
        Args:
            data: 价格数据
            indicators: 技术指标数据
            symbol: 股票代码
            height: 图表高度
            
        Returns:
            技术指标图组件
        """
        if not data or not indicators:
            return self._create_empty_chart("暂无技术指标数据")
        
        try:
            df = pd.DataFrame(data)
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")
            
            fig = go.Figure()
            
            # 添加各种技术指标
            for indicator_name, values in indicators.items():
                if len(values) == len(df):
                    fig.add_trace(go.Scatter(
                        x=df["date"],
                        y=values,
                        mode="lines",
                        name=indicator_name,
                        line=dict(width=2)
                    ))
            
            # 更新布局
            fig.update_layout(
                **self.default_layout,
                title=f"{symbol} 技术指标" if symbol else "技术指标",
                height=height,
                xaxis_title="日期",
                yaxis_title="指标值"
            )
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="technical-indicators-chart"
            )
            
        except Exception as e:
            logger.error(f"创建技术指标图失败: {e}")
            return self._create_error_chart(f"技术指标图创建失败: {e}")

class TrendChart(ChartComponents):
    """趋势图组件"""
    
    def create_price_trend_chart(
        self,
        data: Dict[str, List[Dict[str, Any]]],
        title: str = "价格趋势对比",
        height: int = 500
    ) -> dcc.Graph:
        """
        创建价格趋势对比图
        
        Args:
            data: 多股票数据字典
            title: 图表标题
            height: 图表高度
            
        Returns:
            趋势图组件
        """
        if not data:
            return self._create_empty_chart("暂无趋势数据")
        
        try:
            fig = go.Figure()
            
            for symbol, stock_data in data.items():
                if stock_data:
                    df = pd.DataFrame(stock_data)
                    df["date"] = pd.to_datetime(df["date"])
                    df = df.sort_values("date")
                    
                    # 计算相对收益率（以第一个价格为基准）
                    base_price = df["close"].iloc[0]
                    relative_returns = (df["close"] / base_price - 1) * 100
                    
                    fig.add_trace(go.Scatter(
                        x=df["date"],
                        y=relative_returns,
                        mode="lines",
                        name=symbol,
                        line=dict(width=2),
                        hovertemplate=f"{symbol}<br>日期: %{{x}}<br>收益率: %{{y:.2f}}%<extra></extra>"
                    ))
            
            # 添加零轴线
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            
            # 更新布局
            fig.update_layout(
                **self.default_layout,
                title=title,
                height=height,
                xaxis_title="日期",
                yaxis_title="相对收益率 (%)"
            )
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="trend-chart"
            )
            
        except Exception as e:
            logger.error(f"创建趋势图失败: {e}")
            return self._create_error_chart(f"趋势图创建失败: {e}")
    
    def create_volume_trend_chart(
        self,
        data: Dict[str, List[Dict[str, Any]]],
        title: str = "成交量趋势对比",
        height: int = 400
    ) -> dcc.Graph:
        """
        创建成交量趋势图
        
        Args:
            data: 多股票数据字典
            title: 图表标题
            height: 图表高度
            
        Returns:
            成交量趋势图组件
        """
        if not data:
            return self._create_empty_chart("暂无成交量数据")
        
        try:
            fig = go.Figure()
            
            for symbol, stock_data in data.items():
                if stock_data:
                    df = pd.DataFrame(stock_data)
                    df["date"] = pd.to_datetime(df["date"])
                    df = df.sort_values("date")
                    
                    # 计算成交量移动平均
                    volume_ma = df["volume"].rolling(window=5).mean()
                    
                    fig.add_trace(go.Scatter(
                        x=df["date"],
                        y=volume_ma,
                        mode="lines",
                        name=f"{symbol} 成交量(5日均)",
                        line=dict(width=2),
                        hovertemplate=f"{symbol}<br>日期: %{{x}}<br>成交量: %{{y:,.0f}}<extra></extra>"
                    ))
            
            # 更新布局
            fig.update_layout(
                **self.default_layout,
                title=title,
                height=height,
                xaxis_title="日期",
                yaxis_title="成交量"
            )
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="volume-trend-chart"
            )
            
        except Exception as e:
            logger.error(f"创建成交量趋势图失败: {e}")
            return self._create_error_chart(f"成交量趋势图创建失败: {e}")

class HeatmapChart(ChartComponents):
    """热力图组件"""
    
    def create_sector_heatmap(
        self,
        data: List[Dict[str, Any]],
        title: str = "板块热力图",
        height: int = 600
    ) -> dcc.Graph:
        """
        创建板块热力图
        
        Args:
            data: 板块数据
            title: 图表标题
            height: 图表高度
            
        Returns:
            热力图组件
        """
        if not data:
            return self._create_empty_chart("暂无板块数据")
        
        try:
            # 准备数据
            names = [item.get("name", "") for item in data]
            values = [item.get("change_pct", 0) for item in data]
            sizes = [item.get("stocks_count", 1) for item in data]
            
            # 创建树状图
            fig = go.Figure(go.Treemap(
                labels=names,
                values=sizes,
                parents=[""] * len(names),
                textinfo="label+value+percent parent",
                textfont_size=12,
                marker=dict(
                    colorscale="RdYlGn",
                    cmid=0,
                    colorbar=dict(title="涨跌幅 (%)"),
                    line=dict(width=2)
                ),
                hovertemplate="<b>%{label}</b><br>涨跌幅: %{color:.2f}%<br>股票数: %{value}<extra></extra>",
                maxdepth=2
            ))
            
            # 设置颜色值
            fig.data[0].marker.color = values
            
            # 更新布局
            fig.update_layout(
                **self.default_layout,
                title=title,
                height=height,
                font_size=12
            )
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="heatmap-chart"
            )
            
        except Exception as e:
            logger.error(f"创建热力图失败: {e}")
            return self._create_error_chart(f"热力图创建失败: {e}")
    
    def create_correlation_heatmap(
        self,
        correlation_matrix: List[List[float]],
        symbols: List[str],
        title: str = "相关性热力图",
        height: int = 500
    ) -> dcc.Graph:
        """
        创建相关性热力图
        
        Args:
            correlation_matrix: 相关性矩阵
            symbols: 股票代码列表
            title: 图表标题
            height: 图表高度
            
        Returns:
            相关性热力图组件
        """
        if not correlation_matrix or not symbols:
            return self._create_empty_chart("暂无相关性数据")
        
        try:
            fig = go.Figure(data=go.Heatmap(
                z=correlation_matrix,
                x=symbols,
                y=symbols,
                colorscale="RdBu",
                zmid=0,
                text=np.round(correlation_matrix, 3),
                texttemplate="%{text}",
                textfont={"size": 10},
                hovertemplate="X: %{x}<br>Y: %{y}<br>相关性: %{z:.3f}<extra></extra>",
                colorbar=dict(title="相关系数")
            ))
            
            # 更新布局
            fig.update_layout(
                **self.default_layout,
                title=title,
                height=height,
                xaxis_title="股票代码",
                yaxis_title="股票代码"
            )
            
            return dcc.Graph(
                figure=fig,
                config=self.default_config,
                className="correlation-heatmap"
            )
            
        except Exception as e:
            logger.error(f"创建相关性热力图失败: {e}")
            return self._create_error_chart(f"相关性热力图创建失败: {e}")
    
    def _create_empty_chart(self, message: str) -> dcc.Graph:
        """创建空图表"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            xanchor="center", yanchor="middle",
            showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(
            **self.default_layout,
            height=400,
            showlegend=False
        )
        
        return dcc.Graph(
            figure=fig,
            config=self.default_config,
            className="empty-chart"
        )
    
    def _create_error_chart(self, error_message: str) -> dcc.Graph:
        """创建错误图表"""
        fig = go.Figure()
        fig.add_annotation(
            text=f"❌ {error_message}",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            xanchor="center", yanchor="middle",
            showarrow=False,
            font=dict(size=14, color="red")
        )
        fig.update_layout(
            **self.default_layout,
            height=400,
            showlegend=False
        )
        
        return dcc.Graph(
            figure=fig,
            config=self.default_config,
            className="error-chart"
        )
