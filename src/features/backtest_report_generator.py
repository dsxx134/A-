# -*- coding: utf-8 -*-
"""
回测报告生成器 - 生成专业的回测分析报告
包括收益曲线图、交易记录表、风险指标展示、PDF报告导出等
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import io
import base64
from pathlib import Path

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.io as pio

# PDF生成相关
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

from .backtest_analyzer import BacktestAnalyzer, PerformanceMetrics, TradeAnalysis
from .risk_management import RiskMetrics

logger = logging.getLogger(__name__)

class BacktestReportGenerator:
    """回测报告生成器"""
    
    def __init__(self):
        """初始化报告生成器"""
        self.analyzer = BacktestAnalyzer()
        
        # 设置中文字体
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            
            # 尝试注册中文字体
            font_paths = [
                "C:/Windows/Fonts/simhei.ttf",  # Windows
                "/System/Library/Fonts/PingFang.ttc",  # macOS
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"  # Linux
            ]
            
            for font_path in font_paths:
                if Path(font_path).exists():
                    pdfmetrics.registerFont(TTFont('SimHei', font_path))
                    break
        except Exception as e:
            logger.warning(f"中文字体注册失败: {e}")
        
        logger.info("回测报告生成器初始化完成")
    
    def generate_equity_curve_chart(
        self,
        portfolio_values: List[float],
        dates: List[datetime],
        benchmark_values: Optional[List[float]] = None,
        title: str = "投资组合资金曲线"
    ) -> go.Figure:
        """
        生成资金曲线图
        
        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列
            benchmark_values: 基准价值序列
            title: 图表标题
            
        Returns:
            Plotly图表对象
        """
        fig = go.Figure()
        
        # 添加投资组合曲线
        fig.add_trace(go.Scatter(
            x=dates,
            y=portfolio_values,
            mode='lines',
            name='投资组合',
            line=dict(color='blue', width=2),
            hovertemplate='日期: %{x}<br>价值: ¥%{y:,.2f}<extra></extra>'
        ))
        
        # 添加基准曲线
        if benchmark_values:
            fig.add_trace(go.Scatter(
                x=dates,
                y=benchmark_values,
                mode='lines',
                name='基准',
                line=dict(color='gray', width=1, dash='dash'),
                hovertemplate='日期: %{x}<br>基准: ¥%{y:,.2f}<extra></extra>'
            ))
        
        # 添加初始资金线
        if portfolio_values:
            initial_value = portfolio_values[0]
            fig.add_hline(
                y=initial_value,
                line_dash="dot",
                line_color="red",
                annotation_text="初始资金",
                annotation_position="bottom right"
            )
        
        fig.update_layout(
            title=title,
            xaxis_title="时间",
            yaxis_title="资金价值 (¥)",
            hovermode='x unified',
            height=400,
            showlegend=True,
            legend=dict(x=0, y=1),
            template="plotly_white"
        )
        
        return fig
    
    def generate_drawdown_chart(
        self,
        drawdown_series: List[float],
        dates: List[datetime],
        title: str = "回撤分析"
    ) -> go.Figure:
        """
        生成回撤图
        
        Args:
            drawdown_series: 回撤序列
            dates: 日期序列
            title: 图表标题
            
        Returns:
            Plotly图表对象
        """
        fig = go.Figure()
        
        # 转换为百分比
        drawdown_pct = [dd * 100 for dd in drawdown_series]
        
        # 添加回撤曲线
        fig.add_trace(go.Scatter(
            x=dates,
            y=drawdown_pct,
            mode='lines',
            name='回撤',
            fill='tonexty',
            line=dict(color='red', width=1),
            fillcolor='rgba(255, 0, 0, 0.3)',
            hovertemplate='日期: %{x}<br>回撤: %{y:.2f}%<extra></extra>'
        ))
        
        # 添加零线
        fig.add_hline(y=0, line_color="black", line_width=1)
        
        # 标记最大回撤点
        if drawdown_pct:
            max_dd_idx = np.argmin(drawdown_pct)
            max_dd_value = drawdown_pct[max_dd_idx]
            max_dd_date = dates[max_dd_idx]
            
            fig.add_trace(go.Scatter(
                x=[max_dd_date],
                y=[max_dd_value],
                mode='markers',
                name='最大回撤',
                marker=dict(color='red', size=10, symbol='circle'),
                hovertemplate=f'最大回撤: {max_dd_value:.2f}%<br>日期: {max_dd_date}<extra></extra>'
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="时间",
            yaxis_title="回撤 (%)",
            hovermode='x unified',
            height=300,
            showlegend=True,
            template="plotly_white"
        )
        
        return fig
    
    def generate_returns_distribution_chart(
        self,
        returns: List[float],
        title: str = "收益率分布"
    ) -> go.Figure:
        """
        生成收益率分布图
        
        Args:
            returns: 收益率序列
            title: 图表标题
            
        Returns:
            Plotly图表对象
        """
        fig = go.Figure()
        
        # 转换为百分比
        returns_pct = [r * 100 for r in returns]
        
        # 添加直方图
        fig.add_trace(go.Histogram(
            x=returns_pct,
            nbinsx=50,
            name='收益率分布',
            marker_color='lightblue',
            opacity=0.7
        ))
        
        # 添加正态分布拟合曲线
        if returns_pct:
            mean_return = np.mean(returns_pct)
            std_return = np.std(returns_pct)
            
            x_range = np.linspace(min(returns_pct), max(returns_pct), 100)
            normal_dist = (1 / (std_return * np.sqrt(2 * np.pi))) * \
                         np.exp(-0.5 * ((x_range - mean_return) / std_return) ** 2)
            
            # 缩放到直方图的尺度
            normal_dist = normal_dist * len(returns_pct) * (max(returns_pct) - min(returns_pct)) / 50
            
            fig.add_trace(go.Scatter(
                x=x_range,
                y=normal_dist,
                mode='lines',
                name='正态分布拟合',
                line=dict(color='red', width=2)
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="日收益率 (%)",
            yaxis_title="频次",
            height=300,
            showlegend=True,
            template="plotly_white"
        )
        
        return fig
    
    def generate_monthly_returns_heatmap(
        self,
        portfolio_values: List[float],
        dates: List[datetime],
        title: str = "月度收益率热力图"
    ) -> go.Figure:
        """
        生成月度收益率热力图
        
        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列
            title: 图表标题
            
        Returns:
            Plotly图表对象
        """
        # 创建时间序列
        ts = pd.Series(portfolio_values, index=pd.to_datetime(dates))
        
        # 计算月度收益率
        monthly_returns = ts.resample('M').last().pct_change().dropna()
        
        # 创建年月矩阵
        monthly_data = []
        years = []
        months = ['1月', '2月', '3月', '4月', '5月', '6月',
                 '7月', '8月', '9月', '10月', '11月', '12月']
        
        for year in range(monthly_returns.index.year.min(), monthly_returns.index.year.max() + 1):
            year_data = []
            years.append(str(year))
            
            for month in range(1, 13):
                try:
                    value = monthly_returns[f"{year}-{month:02d}"]
                    year_data.append(value * 100)  # 转换为百分比
                except KeyError:
                    year_data.append(np.nan)
            
            monthly_data.append(year_data)
        
        fig = go.Figure(data=go.Heatmap(
            z=monthly_data,
            x=months,
            y=years,
            colorscale='RdYlGn',
            zmid=0,
            hovertemplate='年份: %{y}<br>月份: %{x}<br>收益率: %{z:.2f}%<extra></extra>',
            colorbar=dict(title="收益率 (%)")
        ))
        
        fig.update_layout(
            title=title,
            height=400,
            template="plotly_white"
        )
        
        return fig
    
    def generate_rolling_metrics_chart(
        self,
        portfolio_values: List[float],
        dates: List[datetime],
        window: int = 252,
        title: str = "滚动指标分析"
    ) -> go.Figure:
        """
        生成滚动指标图
        
        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列
            window: 滚动窗口大小
            title: 图表标题
            
        Returns:
            Plotly图表对象
        """
        if len(portfolio_values) < window:
            return go.Figure()
        
        # 计算收益率
        returns = pd.Series(portfolio_values).pct_change().dropna()
        
        # 计算滚动指标
        rolling_sharpe = returns.rolling(window).apply(
            lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0
        )
        rolling_volatility = returns.rolling(window).std() * np.sqrt(252)
        
        # 创建子图
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('滚动夏普比率', '滚动波动率'),
            vertical_spacing=0.1
        )
        
        # 添加滚动夏普比率
        fig.add_trace(
            go.Scatter(
                x=dates[window:],
                y=rolling_sharpe.dropna(),
                mode='lines',
                name='夏普比率',
                line=dict(color='blue')
            ),
            row=1, col=1
        )
        
        # 添加滚动波动率
        fig.add_trace(
            go.Scatter(
                x=dates[window:],
                y=rolling_volatility.dropna() * 100,  # 转换为百分比
                mode='lines',
                name='波动率',
                line=dict(color='red')
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title=title,
            height=500,
            showlegend=False,
            template="plotly_white"
        )
        
        fig.update_yaxes(title_text="夏普比率", row=1, col=1)
        fig.update_yaxes(title_text="波动率 (%)", row=2, col=1)
        fig.update_xaxes(title_text="时间", row=2, col=1)
        
        return fig
    
    def create_performance_summary_table(self, metrics: PerformanceMetrics) -> pd.DataFrame:
        """
        创建绩效摘要表
        
        Args:
            metrics: 绩效指标
            
        Returns:
            绩效摘要DataFrame
        """
        data = [
            ["总收益率", f"{metrics.total_return:.2%}"],
            ["年化收益率", f"{metrics.annual_return:.2%}"],
            ["累计收益率", f"{metrics.cumulative_return:.2%}"],
            ["波动率", f"{metrics.volatility:.2%}"],
            ["夏普比率", f"{metrics.sharpe_ratio:.2f}"],
            ["索提诺比率", f"{metrics.sortino_ratio:.2f}"],
            ["卡玛比率", f"{metrics.calmar_ratio:.2f}"],
            ["最大回撤", f"{metrics.max_drawdown:.2%}"],
            ["VaR(95%)", f"{metrics.var_95:.2%}"],
            ["CVaR(95%)", f"{metrics.cvar_95:.2%}"],
            ["总交易次数", f"{metrics.total_trades}"],
            ["胜率", f"{metrics.win_rate:.1%}"],
            ["盈利因子", f"{metrics.profit_factor:.2f}"],
            ["平均持仓天数", f"{metrics.avg_holding_period:.1f}"]
        ]
        
        return pd.DataFrame(data, columns=["指标", "数值"])
    
    def create_trade_summary_table(self, trades: List[TradeAnalysis]) -> pd.DataFrame:
        """
        创建交易摘要表
        
        Args:
            trades: 交易分析列表
            
        Returns:
            交易摘要DataFrame
        """
        if not trades:
            return pd.DataFrame()
        
        data = []
        for trade in trades[:20]:  # 只显示前20笔交易
            data.append([
                trade.symbol,
                trade.entry_date.strftime("%Y-%m-%d"),
                trade.exit_date.strftime("%Y-%m-%d") if trade.exit_date else "持有中",
                f"{trade.entry_price:.2f}",
                f"{trade.exit_price:.2f}" if trade.exit_price else "N/A",
                f"{trade.quantity:,.0f}",
                f"{trade.pnl:.2f}",
                f"{trade.pnl_percent:.2%}",
                f"{trade.holding_period}天"
            ])
        
        columns = ["股票代码", "买入日期", "卖出日期", "买入价", "卖出价", 
                  "数量", "盈亏", "收益率", "持仓天数"]
        
        return pd.DataFrame(data, columns=columns)
    
    def generate_comprehensive_report(
        self,
        analysis_results: Dict[str, Any],
        strategy_name: str = "策略回测",
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成综合回测报告
        
        Args:
            analysis_results: 分析结果
            strategy_name: 策略名称
            output_path: 输出路径
            
        Returns:
            报告生成结果
        """
        try:
            # 提取数据
            portfolio_values = analysis_results.get("portfolio_values", [])
            dates = analysis_results.get("dates", [])
            performance_metrics = analysis_results.get("performance_metrics")
            trade_analysis = analysis_results.get("trade_analysis", {})
            
            if not portfolio_values or not performance_metrics:
                raise ValueError("数据不完整，无法生成报告")
            
            # 生成图表
            charts = {
                "equity_curve": self.generate_equity_curve_chart(portfolio_values, dates),
                "drawdown": self.generate_drawdown_chart(
                    analysis_results.get("drawdown_analysis", {}).get("drawdown_series", []),
                    dates
                ),
                "returns_distribution": self.generate_returns_distribution_chart(
                    pd.Series(portfolio_values).pct_change().dropna().tolist()
                ),
                "monthly_heatmap": self.generate_monthly_returns_heatmap(portfolio_values, dates),
                "rolling_metrics": self.generate_rolling_metrics_chart(portfolio_values, dates)
            }
            
            # 生成表格
            tables = {
                "performance_summary": self.create_performance_summary_table(performance_metrics),
                "trade_summary": self.create_trade_summary_table(
                    trade_analysis.get("trade_details", [])
                )
            }
            
            # 生成HTML报告
            html_report = self._generate_html_report(
                strategy_name, charts, tables, performance_metrics
            )
            
            # 生成PDF报告（如果需要）
            pdf_report = None
            if output_path and output_path.endswith('.pdf'):
                pdf_report = self._generate_pdf_report(
                    strategy_name, charts, tables, performance_metrics, output_path
                )
            
            return {
                "success": True,
                "html_report": html_report,
                "pdf_report": pdf_report,
                "charts": charts,
                "tables": tables,
                "generated_at": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "generated_at": datetime.now()
            }

    def _generate_html_report(
        self,
        strategy_name: str,
        charts: Dict[str, go.Figure],
        tables: Dict[str, pd.DataFrame],
        metrics: PerformanceMetrics
    ) -> str:
        """
        生成HTML报告

        Args:
            strategy_name: 策略名称
            charts: 图表字典
            tables: 表格字典
            metrics: 绩效指标

        Returns:
            HTML报告字符串
        """
        # 将图表转换为HTML
        chart_htmls = {}
        for name, fig in charts.items():
            chart_htmls[name] = pio.to_html(fig, include_plotlyjs='cdn', div_id=f"chart-{name}")

        # 将表格转换为HTML
        table_htmls = {}
        for name, df in tables.items():
            if not df.empty:
                table_htmls[name] = df.to_html(classes="table table-striped", table_id=f"table-{name}")
            else:
                table_htmls[name] = "<p>暂无数据</p>"

        # 生成HTML模板
        html_template = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{strategy_name} - 回测报告</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                .metric-card {{
                    background: #f8f9fa;
                    border-left: 4px solid #007bff;
                    padding: 15px;
                    margin-bottom: 15px;
                }}
                .chart-container {{
                    margin-bottom: 30px;
                }}
                .table-container {{
                    margin-bottom: 30px;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px 0;
                    margin-bottom: 30px;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <div class="container">
                    <h1>{strategy_name}</h1>
                    <p class="lead">回测分析报告</p>
                    <small>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</small>
                </div>
            </div>

            <div class="container">
                <!-- 绩效摘要 -->
                <div class="row mb-4">
                    <div class="col-12">
                        <h2>绩效摘要</h2>
                    </div>
                    <div class="col-md-3">
                        <div class="metric-card">
                            <h5>总收益率</h5>
                            <h3 class="{'text-success' if metrics.total_return > 0 else 'text-danger'}">{metrics.total_return:.2%}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="metric-card">
                            <h5>年化收益率</h5>
                            <h3 class="text-info">{metrics.annual_return:.2%}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="metric-card">
                            <h5>夏普比率</h5>
                            <h3 class="text-primary">{metrics.sharpe_ratio:.2f}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="metric-card">
                            <h5>最大回撤</h5>
                            <h3 class="text-warning">{metrics.max_drawdown:.2%}</h3>
                        </div>
                    </div>
                </div>

                <!-- 资金曲线 -->
                <div class="chart-container">
                    <h3>资金曲线</h3>
                    {chart_htmls.get('equity_curve', '')}
                </div>

                <!-- 回撤分析 -->
                <div class="chart-container">
                    <h3>回撤分析</h3>
                    {chart_htmls.get('drawdown', '')}
                </div>

                <!-- 收益率分布 -->
                <div class="chart-container">
                    <h3>收益率分布</h3>
                    {chart_htmls.get('returns_distribution', '')}
                </div>

                <!-- 月度收益热力图 -->
                <div class="chart-container">
                    <h3>月度收益热力图</h3>
                    {chart_htmls.get('monthly_heatmap', '')}
                </div>

                <!-- 滚动指标 -->
                <div class="chart-container">
                    <h3>滚动指标分析</h3>
                    {chart_htmls.get('rolling_metrics', '')}
                </div>

                <!-- 详细指标表 -->
                <div class="table-container">
                    <h3>详细绩效指标</h3>
                    {table_htmls.get('performance_summary', '')}
                </div>

                <!-- 交易记录 -->
                <div class="table-container">
                    <h3>交易记录（前20笔）</h3>
                    {table_htmls.get('trade_summary', '')}
                </div>

                <!-- 风险提示 -->
                <div class="alert alert-warning mt-4">
                    <h5>风险提示</h5>
                    <p>本报告仅供参考，不构成投资建议。历史表现不代表未来收益，投资有风险，入市需谨慎。</p>
                </div>
            </div>

            <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
        </body>
        </html>
        """

        return html_template

    def _generate_pdf_report(
        self,
        strategy_name: str,
        charts: Dict[str, go.Figure],
        tables: Dict[str, pd.DataFrame],
        metrics: PerformanceMetrics,
        output_path: str
    ) -> str:
        """
        生成PDF报告

        Args:
            strategy_name: 策略名称
            charts: 图表字典
            tables: 表格字典
            metrics: 绩效指标
            output_path: 输出路径

        Returns:
            PDF文件路径
        """
        try:
            # 创建PDF文档
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            styles = getSampleStyleSheet()

            # 自定义样式
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=1  # 居中
            )

            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=12,
                textColor=colors.darkblue
            )

            # 标题
            story.append(Paragraph(strategy_name, title_style))
            story.append(Paragraph("回测分析报告", styles['Normal']))
            story.append(Paragraph(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            story.append(Spacer(1, 20))

            # 绩效摘要
            story.append(Paragraph("绩效摘要", heading_style))

            summary_data = [
                ['指标', '数值'],
                ['总收益率', f"{metrics.total_return:.2%}"],
                ['年化收益率', f"{metrics.annual_return:.2%}"],
                ['夏普比率', f"{metrics.sharpe_ratio:.2f}"],
                ['最大回撤', f"{metrics.max_drawdown:.2%}"],
                ['波动率', f"{metrics.volatility:.2%}"],
                ['胜率', f"{metrics.win_rate:.1%}"],
                ['总交易次数', f"{metrics.total_trades}"]
            ]

            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))

            story.append(summary_table)
            story.append(Spacer(1, 20))

            # 添加图表（转换为图片）
            for chart_name, fig in charts.items():
                if fig.data:  # 确保图表有数据
                    story.append(Paragraph(f"{chart_name.replace('_', ' ').title()}", heading_style))

                    # 将Plotly图表转换为图片
                    img_bytes = pio.to_image(fig, format="png", width=600, height=400)
                    img = ImageReader(io.BytesIO(img_bytes))
                    story.append(Image(img, width=6*inch, height=4*inch))
                    story.append(Spacer(1, 20))

            # 详细指标表
            if 'performance_summary' in tables and not tables['performance_summary'].empty:
                story.append(Paragraph("详细绩效指标", heading_style))

                perf_data = [['指标', '数值']]
                for _, row in tables['performance_summary'].iterrows():
                    perf_data.append([row['指标'], row['数值']])

                perf_table = Table(perf_data)
                perf_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))

                story.append(perf_table)
                story.append(Spacer(1, 20))

            # 风险提示
            story.append(Paragraph("风险提示", heading_style))
            story.append(Paragraph(
                "本报告仅供参考，不构成投资建议。历史表现不代表未来收益，投资有风险，入市需谨慎。",
                styles['Normal']
            ))

            # 构建PDF
            doc.build(story)

            logger.info(f"PDF报告生成成功: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"PDF报告生成失败: {e}")
            raise


# 便捷函数
def generate_backtest_report(
    analysis_results: Dict[str, Any],
    strategy_name: str = "策略回测",
    output_format: str = "html",
    output_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    生成回测报告的便捷函数

    Args:
        analysis_results: 分析结果
        strategy_name: 策略名称
        output_format: 输出格式 ('html', 'pdf', 'both')
        output_path: 输出路径

    Returns:
        报告生成结果
    """
    generator = BacktestReportGenerator()

    if output_format == "pdf" and output_path:
        return generator.generate_comprehensive_report(
            analysis_results, strategy_name, output_path
        )
    else:
        return generator.generate_comprehensive_report(
            analysis_results, strategy_name
        )


def create_quick_performance_chart(
    portfolio_values: List[float],
    dates: List[datetime],
    title: str = "投资组合表现"
) -> go.Figure:
    """
    快速创建绩效图表的便捷函数

    Args:
        portfolio_values: 投资组合价值序列
        dates: 日期序列
        title: 图表标题

    Returns:
        Plotly图表对象
    """
    generator = BacktestReportGenerator()
    return generator.generate_equity_curve_chart(portfolio_values, dates, title=title)
