# -*- coding: utf-8 -*-
"""
PDF报告生成器 - 专门处理PDF格式的高级报告生成功能
支持图表嵌入、模板设计、中文字体等功能
"""

import logging
import io
import base64
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import seaborn as sns

logger = logging.getLogger(__name__)

class PDFReportGenerator:
    """PDF报告生成器 - 专门处理PDF格式的高级报告生成功能"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化PDF报告生成器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 检查依赖
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter, A4, A3
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
                Image, PageBreak, KeepTogether, FrameBreak
            )
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch, cm
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.graphics.shapes import Drawing
            from reportlab.graphics.charts.linecharts import HorizontalLineChart
            from reportlab.graphics.charts.barcharts import VerticalBarChart
            from reportlab.graphics.charts.piecharts import Pie
            
            self.reportlab = {
                'colors': colors,
                'pagesizes': {'letter': letter, 'A4': A4, 'A3': A3},
                'platypus': {
                    'SimpleDocTemplate': SimpleDocTemplate,
                    'Table': Table,
                    'TableStyle': TableStyle,
                    'Paragraph': Paragraph,
                    'Spacer': Spacer,
                    'Image': Image,
                    'PageBreak': PageBreak,
                    'KeepTogether': KeepTogether,
                    'FrameBreak': FrameBreak
                },
                'styles': {
                    'getSampleStyleSheet': getSampleStyleSheet,
                    'ParagraphStyle': ParagraphStyle
                },
                'units': {'inch': inch, 'cm': cm},
                'pdfmetrics': pdfmetrics,
                'TTFont': TTFont,
                'charts': {
                    'Drawing': Drawing,
                    'HorizontalLineChart': HorizontalLineChart,
                    'VerticalBarChart': VerticalBarChart,
                    'Pie': Pie
                }
            }
        except ImportError as e:
            raise ImportError(f"需要安装 reportlab 库: pip install reportlab. 错误: {e}")
        
        # 设置中文字体
        self._setup_chinese_fonts()
        
        # 设置matplotlib中文字体
        self._setup_matplotlib_fonts()
        
        logger.info("PDF报告生成器初始化完成")
    
    def _setup_chinese_fonts(self):
        """设置中文字体"""
        try:
            # 尝试注册常见的中文字体
            font_paths = [
                "C:/Windows/Fonts/simsun.ttc",  # 宋体
                "C:/Windows/Fonts/simhei.ttf",  # 黑体
                "C:/Windows/Fonts/msyh.ttc",    # 微软雅黑
                "/System/Library/Fonts/PingFang.ttc",  # macOS
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"  # Linux
            ]
            
            self.available_fonts = {}
            
            for font_path in font_paths:
                if Path(font_path).exists():
                    try:
                        if font_path.endswith('simsun.ttc'):
                            self.reportlab['pdfmetrics'].registerFont(
                                self.reportlab['TTFont']('SimSun', font_path)
                            )
                            self.available_fonts['SimSun'] = font_path
                        elif font_path.endswith('simhei.ttf'):
                            self.reportlab['pdfmetrics'].registerFont(
                                self.reportlab['TTFont']('SimHei', font_path)
                            )
                            self.available_fonts['SimHei'] = font_path
                        elif font_path.endswith('msyh.ttc'):
                            self.reportlab['pdfmetrics'].registerFont(
                                self.reportlab['TTFont']('Microsoft YaHei', font_path)
                            )
                            self.available_fonts['Microsoft YaHei'] = font_path
                    except Exception as e:
                        logger.warning(f"注册字体失败 {font_path}: {e}")
            
            # 设置默认字体
            if 'Microsoft YaHei' in self.available_fonts:
                self.default_font = 'Microsoft YaHei'
            elif 'SimHei' in self.available_fonts:
                self.default_font = 'SimHei'
            elif 'SimSun' in self.available_fonts:
                self.default_font = 'SimSun'
            else:
                self.default_font = 'Helvetica'
                logger.warning("未找到中文字体，使用默认字体")
                
        except Exception as e:
            logger.warning(f"设置中文字体失败: {e}")
            self.default_font = 'Helvetica'
            self.available_fonts = {}
    
    def _setup_matplotlib_fonts(self):
        """设置matplotlib中文字体"""
        try:
            # 设置matplotlib支持中文
            plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False
            
            # 设置seaborn样式
            sns.set_style("whitegrid")
            sns.set_palette("husl")
            
        except Exception as e:
            logger.warning(f"设置matplotlib中文字体失败: {e}")
    
    def generate_stock_analysis_report(
        self,
        stock_data: pd.DataFrame,
        technical_indicators: Dict[str, pd.DataFrame],
        analysis_results: Dict[str, Any],
        file_path: Path,
        report_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成股票分析报告
        
        Args:
            stock_data: 股票基础数据
            technical_indicators: 技术指标数据
            analysis_results: 分析结果
            file_path: 输出文件路径
            report_config: 报告配置
            
        Returns:
            报告生成结果
        """
        start_time = datetime.now()
        report_config = report_config or {}
        
        # 创建PDF文档
        doc = self.reportlab['platypus']['SimpleDocTemplate'](
            str(file_path),
            pagesize=self.reportlab['pagesizes']['A4'],
            rightMargin=2*self.reportlab['units']['cm'],
            leftMargin=2*self.reportlab['units']['cm'],
            topMargin=2*self.reportlab['units']['cm'],
            bottomMargin=2*self.reportlab['units']['cm']
        )
        
        # 构建报告内容
        story = []
        
        # 添加封面
        self._add_cover_page(story, stock_data, report_config)
        
        # 添加目录
        self._add_table_of_contents(story)
        
        # 添加执行摘要
        self._add_executive_summary(story, analysis_results)
        
        # 添加股票基础信息
        self._add_stock_basic_info(story, stock_data)
        
        # 添加价格走势分析
        self._add_price_trend_analysis(story, stock_data)
        
        # 添加技术指标分析
        self._add_technical_indicators_analysis(story, technical_indicators)
        
        # 添加风险分析
        self._add_risk_analysis(story, analysis_results)
        
        # 添加投资建议
        self._add_investment_recommendation(story, analysis_results)
        
        # 添加附录
        self._add_appendix(story, stock_data, technical_indicators)
        
        # 生成PDF
        doc.build(story)
        
        # 计算结果
        export_time = (datetime.now() - start_time).total_seconds()
        file_size = file_path.stat().st_size if file_path.exists() else 0
        
        return {
            "success": True,
            "file_path": str(file_path),
            "file_size": file_size,
            "page_count": self._estimate_page_count(story),
            "export_time": export_time,
            "report_type": "stock_analysis"
        }
    
    def generate_comparison_report(
        self,
        comparison_data: Dict[str, pd.DataFrame],
        correlation_matrix: pd.DataFrame,
        performance_summary: pd.DataFrame,
        file_path: Path,
        report_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成股票对比报告
        
        Args:
            comparison_data: 对比数据
            correlation_matrix: 相关性矩阵
            performance_summary: 表现汇总
            file_path: 输出文件路径
            report_config: 报告配置
            
        Returns:
            报告生成结果
        """
        start_time = datetime.now()
        report_config = report_config or {}
        
        # 创建PDF文档
        doc = self.reportlab['platypus']['SimpleDocTemplate'](
            str(file_path),
            pagesize=self.reportlab['pagesizes']['A4']
        )
        
        story = []
        
        # 添加封面
        self._add_comparison_cover_page(story, comparison_data, report_config)
        
        # 添加对比摘要
        self._add_comparison_summary(story, performance_summary)
        
        # 添加相关性分析
        self._add_correlation_analysis(story, correlation_matrix)
        
        # 添加个股详细对比
        self._add_detailed_comparison(story, comparison_data)
        
        # 添加投资建议
        self._add_comparison_recommendation(story, performance_summary)
        
        # 生成PDF
        doc.build(story)
        
        # 计算结果
        export_time = (datetime.now() - start_time).total_seconds()
        file_size = file_path.stat().st_size if file_path.exists() else 0
        
        return {
            "success": True,
            "file_path": str(file_path),
            "file_size": file_size,
            "page_count": self._estimate_page_count(story),
            "export_time": export_time,
            "report_type": "comparison"
        }
    
    def _add_cover_page(
        self,
        story: List,
        stock_data: pd.DataFrame,
        report_config: Dict[str, Any]
    ):
        """添加封面页"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']
        
        styles = getSampleStyleSheet()
        
        # 标题样式
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=1,  # 居中
            fontName=self.default_font
        )
        
        # 副标题样式
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=20,
            alignment=1,
            fontName=self.default_font
        )
        
        # 信息样式
        info_style = ParagraphStyle(
            'CustomInfo',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=10,
            alignment=1,
            fontName=self.default_font
        )
        
        # 添加标题
        title = report_config.get('title', 'A股数据分析报告')
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 20))
        
        # 添加股票信息
        if not stock_data.empty and 'symbol' in stock_data.columns:
            symbol = stock_data['symbol'].iloc[0] if len(stock_data) > 0 else '未知'
            story.append(Paragraph(f"股票代码: {symbol}", subtitle_style))
        
        # 添加报告日期
        report_date = datetime.now().strftime("%Y年%m月%d日")
        story.append(Paragraph(f"报告日期: {report_date}", info_style))
        
        # 添加数据期间
        if not stock_data.empty and 'date' in stock_data.columns:
            start_date = stock_data['date'].min().strftime("%Y-%m-%d")
            end_date = stock_data['date'].max().strftime("%Y-%m-%d")
            story.append(Paragraph(f"数据期间: {start_date} 至 {end_date}", info_style))
        
        story.append(Spacer(1, 50))
        
        # 添加免责声明
        disclaimer = """
        <b>免责声明</b><br/>
        本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。
        报告中的数据和分析基于历史信息，不保证未来表现。
        """
        story.append(Paragraph(disclaimer, info_style))
        
        # 添加分页符
        story.append(self.reportlab['platypus']['PageBreak']())
    
    def _add_table_of_contents(self, story: List):
        """添加目录"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']
        
        styles = getSampleStyleSheet()
        
        # 目录标题样式
        toc_title_style = ParagraphStyle(
            'TOCTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
            fontName=self.default_font
        )
        
        # 目录项样式
        toc_item_style = ParagraphStyle(
            'TOCItem',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=8,
            leftIndent=20,
            fontName=self.default_font
        )
        
        story.append(Paragraph("目录", toc_title_style))
        story.append(Spacer(1, 20))
        
        # 目录项
        toc_items = [
            "1. 执行摘要",
            "2. 股票基础信息",
            "3. 价格走势分析",
            "4. 技术指标分析",
            "5. 风险分析",
            "6. 投资建议",
            "7. 附录"
        ]
        
        for item in toc_items:
            story.append(Paragraph(item, toc_item_style))
        
        story.append(self.reportlab['platypus']['PageBreak']())

    def _add_executive_summary(self, story: List, analysis_results: Dict[str, Any]):
        """添加执行摘要"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        # 章节标题样式
        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        # 正文样式
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=10,
            fontName=self.default_font,
            leading=14
        )

        story.append(Paragraph("1. 执行摘要", section_style))

        # 生成摘要内容
        summary_text = self._generate_executive_summary_text(analysis_results)
        story.append(Paragraph(summary_text, body_style))

        story.append(Spacer(1, 20))

    def _add_stock_basic_info(self, story: List, stock_data: pd.DataFrame):
        """添加股票基础信息"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        Table = self.reportlab['platypus']['Table']
        TableStyle = self.reportlab['platypus']['TableStyle']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']
        colors = self.reportlab['colors']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        story.append(Paragraph("2. 股票基础信息", section_style))

        if not stock_data.empty:
            # 创建基础信息表格
            basic_info = self._extract_basic_info(stock_data)

            table_data = []
            for key, value in basic_info.items():
                table_data.append([key, str(value)])

            table = Table(table_data, colWidths=[4*self.reportlab['units']['cm'], 6*self.reportlab['units']['cm']])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), self.default_font),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))

            story.append(table)

        story.append(Spacer(1, 20))

    def _add_price_trend_analysis(self, story: List, stock_data: pd.DataFrame):
        """添加价格走势分析"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        Image = self.reportlab['platypus']['Image']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        story.append(Paragraph("3. 价格走势分析", section_style))

        if not stock_data.empty:
            # 生成价格走势图
            chart_image = self._create_price_trend_chart(stock_data)
            if chart_image:
                story.append(chart_image)
                story.append(Spacer(1, 10))

            # 添加走势分析文本
            trend_analysis = self._analyze_price_trend(stock_data)
            body_style = ParagraphStyle(
                'Body',
                parent=styles['Normal'],
                fontSize=11,
                spaceAfter=10,
                fontName=self.default_font,
                leading=14
            )
            story.append(Paragraph(trend_analysis, body_style))

        story.append(Spacer(1, 20))

    def _add_technical_indicators_analysis(self, story: List, technical_indicators: Dict[str, pd.DataFrame]):
        """添加技术指标分析"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        subsection_style = ParagraphStyle(
            'SubsectionTitle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=10,
            fontName=self.default_font
        )

        story.append(Paragraph("4. 技术指标分析", section_style))

        for indicator_name, indicator_data in technical_indicators.items():
            if not indicator_data.empty:
                story.append(Paragraph(f"4.{len([x for x in story if hasattr(x, 'text') and x.text.startswith('4.')])} {indicator_name}指标", subsection_style))

                # 生成指标图表
                chart_image = self._create_indicator_chart(indicator_data, indicator_name)
                if chart_image:
                    story.append(chart_image)
                    story.append(Spacer(1, 10))

                # 添加指标分析
                indicator_analysis = self._analyze_technical_indicator(indicator_data, indicator_name)
                body_style = ParagraphStyle(
                    'Body',
                    parent=styles['Normal'],
                    fontSize=11,
                    spaceAfter=10,
                    fontName=self.default_font,
                    leading=14
                )
                story.append(Paragraph(indicator_analysis, body_style))
                story.append(Spacer(1, 15))

        story.append(Spacer(1, 20))

    def _create_price_trend_chart(self, stock_data: pd.DataFrame):
        """创建价格走势图"""
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            # 绘制收盘价
            if 'close' in stock_data.columns and 'date' in stock_data.columns:
                ax.plot(stock_data['date'], stock_data['close'], label='收盘价', linewidth=2)

            # 绘制成交量（副坐标轴）
            if 'volume' in stock_data.columns:
                ax2 = ax.twinx()
                ax2.bar(stock_data['date'], stock_data['volume'], alpha=0.3, color='gray', label='成交量')
                ax2.set_ylabel('成交量')
                ax2.legend(loc='upper right')

            ax.set_title('股价走势图', fontsize=14, fontweight='bold')
            ax.set_xlabel('日期')
            ax.set_ylabel('价格')
            ax.legend(loc='upper left')
            ax.grid(True, alpha=0.3)

            # 旋转日期标签
            plt.xticks(rotation=45)
            plt.tight_layout()

            # 保存为图像
            img_buffer = io.BytesIO()
            plt.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
            img_buffer.seek(0)
            plt.close()

            # 创建ReportLab图像对象
            image = self.reportlab['platypus']['Image'](img_buffer, width=15*self.reportlab['units']['cm'], height=9*self.reportlab['units']['cm'])
            return image

        except Exception as e:
            logger.error(f"创建价格走势图失败: {e}")
            return None

    def _create_indicator_chart(self, indicator_data: pd.DataFrame, indicator_name: str):
        """创建技术指标图表"""
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            # 根据指标类型绘制不同的图表
            numeric_columns = indicator_data.select_dtypes(include=[np.number]).columns

            for i, col in enumerate(numeric_columns[:3]):  # 最多显示3个系列
                if 'date' in indicator_data.columns:
                    ax.plot(indicator_data['date'], indicator_data[col], label=col, linewidth=2)
                else:
                    ax.plot(indicator_data.index, indicator_data[col], label=col, linewidth=2)

            ax.set_title(f'{indicator_name}指标图', fontsize=14, fontweight='bold')
            ax.set_xlabel('日期' if 'date' in indicator_data.columns else '序号')
            ax.set_ylabel('数值')
            ax.legend()
            ax.grid(True, alpha=0.3)

            if 'date' in indicator_data.columns:
                plt.xticks(rotation=45)
            plt.tight_layout()

            # 保存为图像
            img_buffer = io.BytesIO()
            plt.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
            img_buffer.seek(0)
            plt.close()

            # 创建ReportLab图像对象
            image = self.reportlab['platypus']['Image'](img_buffer, width=15*self.reportlab['units']['cm'], height=9*self.reportlab['units']['cm'])
            return image

        except Exception as e:
            logger.error(f"创建{indicator_name}指标图失败: {e}")
            return None

    def _extract_basic_info(self, stock_data: pd.DataFrame) -> Dict[str, Any]:
        """提取股票基础信息"""
        basic_info = {}

        if not stock_data.empty:
            # 股票代码
            if 'symbol' in stock_data.columns:
                basic_info['股票代码'] = stock_data['symbol'].iloc[0]

            # 数据期间
            if 'date' in stock_data.columns:
                basic_info['数据开始日期'] = stock_data['date'].min().strftime('%Y-%m-%d')
                basic_info['数据结束日期'] = stock_data['date'].max().strftime('%Y-%m-%d')
                basic_info['数据天数'] = len(stock_data)

            # 价格信息
            if 'close' in stock_data.columns:
                basic_info['最新收盘价'] = f"{stock_data['close'].iloc[-1]:.2f}"
                basic_info['期间最高价'] = f"{stock_data['close'].max():.2f}"
                basic_info['期间最低价'] = f"{stock_data['close'].min():.2f}"
                basic_info['期间涨跌幅'] = f"{((stock_data['close'].iloc[-1] / stock_data['close'].iloc[0] - 1) * 100):.2f}%"

            # 成交量信息
            if 'volume' in stock_data.columns:
                basic_info['平均成交量'] = f"{stock_data['volume'].mean():.0f}"
                basic_info['最大成交量'] = f"{stock_data['volume'].max():.0f}"

        return basic_info

    def _generate_executive_summary_text(self, analysis_results: Dict[str, Any]) -> str:
        """生成执行摘要文本"""
        summary_parts = []

        summary_parts.append("本报告基于历史股价数据和技术指标分析，为投资者提供全面的股票分析视角。")

        # 根据分析结果生成摘要
        if analysis_results:
            if 'trend' in analysis_results:
                trend = analysis_results['trend']
                summary_parts.append(f"技术分析显示当前趋势为{trend}。")

            if 'risk_level' in analysis_results:
                risk = analysis_results['risk_level']
                summary_parts.append(f"风险评估等级为{risk}。")

            if 'recommendation' in analysis_results:
                rec = analysis_results['recommendation']
                summary_parts.append(f"投资建议：{rec}。")

        summary_parts.append("投资者应结合自身风险承受能力和投资目标，谨慎做出投资决策。")

        return "<br/>".join(summary_parts)

    def _analyze_price_trend(self, stock_data: pd.DataFrame) -> str:
        """分析价格走势"""
        analysis_parts = []

        if not stock_data.empty and 'close' in stock_data.columns:
            # 计算基本统计
            close_prices = stock_data['close']
            start_price = close_prices.iloc[0]
            end_price = close_prices.iloc[-1]
            max_price = close_prices.max()
            min_price = close_prices.min()

            # 涨跌幅
            change_pct = ((end_price / start_price) - 1) * 100

            analysis_parts.append(f"在分析期间内，股价从{start_price:.2f}变动至{end_price:.2f}，")

            if change_pct > 0:
                analysis_parts.append(f"累计上涨{change_pct:.2f}%。")
            else:
                analysis_parts.append(f"累计下跌{abs(change_pct):.2f}%。")

            analysis_parts.append(f"期间最高价为{max_price:.2f}，最低价为{min_price:.2f}。")

            # 波动性分析
            volatility = close_prices.pct_change().std() * 100
            if volatility > 3:
                analysis_parts.append("股价波动较大，投资风险相对较高。")
            elif volatility > 1.5:
                analysis_parts.append("股价波动适中。")
            else:
                analysis_parts.append("股价相对稳定，波动较小。")

        return "<br/>".join(analysis_parts)

    def _analyze_technical_indicator(self, indicator_data: pd.DataFrame, indicator_name: str) -> str:
        """分析技术指标"""
        analysis_parts = []

        if not indicator_data.empty:
            numeric_columns = indicator_data.select_dtypes(include=[np.number]).columns

            if len(numeric_columns) > 0:
                latest_values = {}
                for col in numeric_columns:
                    latest_values[col] = indicator_data[col].iloc[-1]

                analysis_parts.append(f"{indicator_name}指标的最新数值：")
                for col, value in latest_values.items():
                    analysis_parts.append(f"{col}: {value:.4f}")

                # 根据指标类型提供简单分析
                if indicator_name.upper() == 'RSI':
                    rsi_value = list(latest_values.values())[0]
                    if rsi_value > 70:
                        analysis_parts.append("RSI指标显示股票可能处于超买状态。")
                    elif rsi_value < 30:
                        analysis_parts.append("RSI指标显示股票可能处于超卖状态。")
                    else:
                        analysis_parts.append("RSI指标显示股票处于正常波动区间。")

                elif indicator_name.upper() == 'MACD':
                    analysis_parts.append("MACD指标反映了股价的动量变化趋势。")

                else:
                    analysis_parts.append(f"{indicator_name}指标提供了股票技术面的重要参考信息。")

        return "<br/>".join(analysis_parts)

    def _add_risk_analysis(self, story: List, analysis_results: Dict[str, Any]):
        """添加风险分析"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=10,
            fontName=self.default_font,
            leading=14
        )

        story.append(Paragraph("5. 风险分析", section_style))

        risk_text = self._generate_risk_analysis_text(analysis_results)
        story.append(Paragraph(risk_text, body_style))

        story.append(Spacer(1, 20))

    def _add_investment_recommendation(self, story: List, analysis_results: Dict[str, Any]):
        """添加投资建议"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=10,
            fontName=self.default_font,
            leading=14
        )

        story.append(Paragraph("6. 投资建议", section_style))

        recommendation_text = self._generate_recommendation_text(analysis_results)
        story.append(Paragraph(recommendation_text, body_style))

        story.append(Spacer(1, 20))

    def _add_appendix(self, story: List, stock_data: pd.DataFrame, technical_indicators: Dict[str, pd.DataFrame]):
        """添加附录"""
        Paragraph = self.reportlab['platypus']['Paragraph']
        Spacer = self.reportlab['platypus']['Spacer']
        ParagraphStyle = self.reportlab['styles']['ParagraphStyle']
        getSampleStyleSheet = self.reportlab['styles']['getSampleStyleSheet']

        styles = getSampleStyleSheet()

        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=15,
            fontName=self.default_font
        )

        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=10,
            fontName=self.default_font,
            leading=14
        )

        story.append(Paragraph("7. 附录", section_style))

        # 添加数据说明
        appendix_text = """
        <b>数据说明：</b><br/>
        本报告使用的股票数据包括开盘价、收盘价、最高价、最低价、成交量等基础数据。<br/>
        技术指标计算基于标准的金融分析方法。<br/><br/>

        <b>技术指标说明：</b><br/>
        RSI: 相对强弱指数，用于判断股票的超买超卖状态<br/>
        MACD: 移动平均收敛发散指标，用于判断趋势变化<br/>
        MA: 移动平均线，用于平滑价格波动<br/><br/>

        <b>风险提示：</b><br/>
        股票投资存在风险，历史表现不代表未来收益。<br/>
        投资者应根据自身情况谨慎决策。
        """

        story.append(Paragraph(appendix_text, body_style))
        story.append(Spacer(1, 20))

    def _generate_risk_analysis_text(self, analysis_results: Dict[str, Any]) -> str:
        """生成风险分析文本"""
        risk_parts = []

        risk_parts.append("<b>市场风险：</b>股票价格受市场整体走势影响，存在系统性风险。<br/>")
        risk_parts.append("<b>流动性风险：</b>在市场波动较大时，可能面临买卖困难的情况。<br/>")
        risk_parts.append("<b>信用风险：</b>上市公司经营状况变化可能影响股票价值。<br/>")

        # 根据分析结果添加具体风险评估
        if analysis_results and 'volatility' in analysis_results:
            volatility = analysis_results['volatility']
            if volatility > 0.03:
                risk_parts.append("<b>波动性风险：</b>该股票历史波动较大，投资风险相对较高。<br/>")
            else:
                risk_parts.append("<b>波动性风险：</b>该股票历史波动相对稳定。<br/>")

        risk_parts.append("<br/><b>风险控制建议：</b><br/>")
        risk_parts.append("1. 合理控制仓位，避免过度集中投资<br/>")
        risk_parts.append("2. 设置止损点，控制下行风险<br/>")
        risk_parts.append("3. 关注市场动态，及时调整投资策略<br/>")

        return "".join(risk_parts)

    def _generate_recommendation_text(self, analysis_results: Dict[str, Any]) -> str:
        """生成投资建议文本"""
        rec_parts = []

        rec_parts.append("基于技术分析和历史数据，我们提供以下投资建议：<br/><br/>")

        # 根据分析结果生成具体建议
        if analysis_results:
            if 'recommendation' in analysis_results:
                recommendation = analysis_results['recommendation']
                rec_parts.append(f"<b>投资评级：</b>{recommendation}<br/><br/>")

            if 'target_price' in analysis_results:
                target_price = analysis_results['target_price']
                rec_parts.append(f"<b>目标价位：</b>{target_price}<br/><br/>")

        rec_parts.append("<b>投资策略建议：</b><br/>")
        rec_parts.append("1. 短期投资者可关注技术指标信号，把握交易时机<br/>")
        rec_parts.append("2. 长期投资者应关注公司基本面和行业发展趋势<br/>")
        rec_parts.append("3. 建议分批建仓，降低平均成本<br/>")
        rec_parts.append("4. 密切关注市场变化，适时调整投资组合<br/><br/>")

        rec_parts.append("<b>注意事项：</b><br/>")
        rec_parts.append("本建议仅供参考，不构成具体的投资指导。投资者应结合自身情况做出决策。")

        return "".join(rec_parts)

    def _estimate_page_count(self, story: List) -> int:
        """估算页面数量"""
        # 简单估算，每个元素大约占用的空间
        estimated_height = 0
        page_height = 25 * self.reportlab['units']['cm']  # A4页面高度减去边距

        for element in story:
            if hasattr(element, '__class__'):
                class_name = element.__class__.__name__
                if class_name == 'Paragraph':
                    estimated_height += 1 * self.reportlab['units']['cm']
                elif class_name == 'Table':
                    estimated_height += 3 * self.reportlab['units']['cm']
                elif class_name == 'Image':
                    estimated_height += 10 * self.reportlab['units']['cm']
                elif class_name == 'Spacer':
                    estimated_height += 0.5 * self.reportlab['units']['cm']
                elif class_name == 'PageBreak':
                    estimated_height = ((estimated_height // page_height) + 1) * page_height

        return max(1, int(estimated_height // page_height) + 1)

    # 对比报告相关方法的简化实现
    def _add_comparison_cover_page(self, story: List, comparison_data: Dict[str, pd.DataFrame], report_config: Dict[str, Any]):
        """添加对比报告封面"""
        # 简化实现，类似于股票分析报告的封面
        self._add_cover_page(story, list(comparison_data.values())[0] if comparison_data else pd.DataFrame(), report_config)

    def _add_comparison_summary(self, story: List, performance_summary: pd.DataFrame):
        """添加对比摘要"""
        # 简化实现
        pass

    def _add_correlation_analysis(self, story: List, correlation_matrix: pd.DataFrame):
        """添加相关性分析"""
        # 简化实现
        pass

    def _add_detailed_comparison(self, story: List, comparison_data: Dict[str, pd.DataFrame]):
        """添加详细对比"""
        # 简化实现
        pass

    def _add_comparison_recommendation(self, story: List, performance_summary: pd.DataFrame):
        """添加对比建议"""
        # 简化实现
        pass


# 便捷函数
def generate_stock_analysis_pdf(
    stock_data: pd.DataFrame,
    technical_indicators: Dict[str, pd.DataFrame],
    analysis_results: Dict[str, Any],
    file_path: Path,
    **kwargs
) -> Dict[str, Any]:
    """
    便捷的股票分析PDF生成函数

    Args:
        stock_data: 股票基础数据
        technical_indicators: 技术指标数据
        analysis_results: 分析结果
        file_path: 输出文件路径
        **kwargs: 其他参数

    Returns:
        报告生成结果
    """
    generator = PDFReportGenerator()
    return generator.generate_stock_analysis_report(
        stock_data, technical_indicators, analysis_results, file_path, **kwargs
    )


def generate_comparison_pdf(
    comparison_data: Dict[str, pd.DataFrame],
    correlation_matrix: pd.DataFrame,
    performance_summary: pd.DataFrame,
    file_path: Path,
    **kwargs
) -> Dict[str, Any]:
    """
    便捷的股票对比PDF生成函数

    Args:
        comparison_data: 对比数据
        correlation_matrix: 相关性矩阵
        performance_summary: 表现汇总
        file_path: 输出文件路径
        **kwargs: 其他参数

    Returns:
        报告生成结果
    """
    generator = PDFReportGenerator()
    return generator.generate_comparison_report(
        comparison_data, correlation_matrix, performance_summary, file_path, **kwargs
    )
