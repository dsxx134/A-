# -*- coding: utf-8 -*-
"""
Excel导出器增强模块 - 专门处理Excel格式的高级导出功能
支持多工作表、图表嵌入、高级格式化等功能
"""

import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

class ExcelExporter:
    """Excel导出器 - 专门处理Excel格式的高级导出功能"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化Excel导出器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 检查依赖
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.chart import LineChart, BarChart, PieChart, ScatterChart, Reference
            from openpyxl.chart.axis import DateAxis, ValuesAxis
            from openpyxl.chart.layout import Layout, ManualLayout
            from openpyxl.drawing.image import Image
            self.openpyxl = openpyxl
            self.styles = {
                'Font': Font,
                'PatternFill': PatternFill,
                'Alignment': Alignment,
                'Border': Border,
                'Side': Side
            }
            self.charts = {
                'LineChart': LineChart,
                'BarChart': BarChart,
                'PieChart': PieChart,
                'ScatterChart': ScatterChart,
                'Reference': Reference,
                'DateAxis': DateAxis,
                'ValuesAxis': ValuesAxis,
                'Layout': Layout,
                'ManualLayout': ManualLayout
            }
            self.Image = Image
        except ImportError as e:
            raise ImportError(f"需要安装 openpyxl 库: pip install openpyxl. 错误: {e}")
        
        logger.info("Excel导出器初始化完成")
    
    def export_multi_sheet_workbook(
        self,
        data_sheets: Dict[str, pd.DataFrame],
        file_path: Path,
        include_charts: bool = True,
        include_summary: bool = True,
        chart_configs: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        导出多工作表Excel文件
        
        Args:
            data_sheets: 工作表数据字典 {sheet_name: dataframe}
            file_path: 输出文件路径
            include_charts: 是否包含图表
            include_summary: 是否包含汇总工作表
            chart_configs: 图表配置字典
            
        Returns:
            导出结果信息
        """
        chart_configs = chart_configs or {}
        
        with pd.ExcelWriter(str(file_path), engine='openpyxl') as writer:
            workbook = writer.book
            
            # 创建汇总工作表
            if include_summary:
                self._create_summary_sheet(writer, data_sheets)
            
            # 处理每个数据工作表
            for sheet_name, df in data_sheets.items():
                # 写入数据
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                worksheet = workbook[sheet_name]
                
                # 应用样式
                self._apply_advanced_styles(worksheet, df)
                
                # 添加图表
                if include_charts and sheet_name in chart_configs:
                    self._add_advanced_charts(
                        worksheet, 
                        df, 
                        chart_configs[sheet_name]
                    )
                elif include_charts:
                    # 使用默认图表配置
                    self._add_default_charts(worksheet, df)
                
                # 添加数据验证和条件格式
                self._add_data_validation(worksheet, df)
                self._add_conditional_formatting(worksheet, df)
            
            # 设置工作簿属性
            self._set_workbook_properties(workbook)
        
        return {
            "file_path": str(file_path),
            "sheets_count": len(data_sheets) + (1 if include_summary else 0),
            "total_records": sum(len(df) for df in data_sheets.values()),
            "file_size": file_path.stat().st_size if file_path.exists() else 0
        }
    
    def _create_summary_sheet(
        self,
        writer: pd.ExcelWriter,
        data_sheets: Dict[str, pd.DataFrame]
    ):
        """创建汇总工作表"""
        summary_data = []
        
        for sheet_name, df in data_sheets.items():
            summary_info = {
                "工作表名称": sheet_name,
                "数据行数": len(df),
                "数据列数": len(df.columns),
                "数值列数": len(df.select_dtypes(include=[np.number]).columns),
                "缺失值总数": df.isnull().sum().sum(),
                "最后更新": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            summary_data.append(summary_info)
        
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='汇总信息', index=False)
        
        # 获取汇总工作表并应用样式
        workbook = writer.book
        summary_sheet = workbook['汇总信息']
        self._apply_summary_styles(summary_sheet, summary_df)
    
    def _apply_advanced_styles(self, worksheet, df: pd.DataFrame):
        """应用高级样式"""
        Font = self.styles['Font']
        PatternFill = self.styles['PatternFill']
        Alignment = self.styles['Alignment']
        Border = self.styles['Border']
        Side = self.styles['Side']
        
        # 定义样式
        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        data_font = Font(size=10)
        data_alignment = Alignment(horizontal="left", vertical="center")
        
        # 边框样式
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 应用标题行样式
        for col_num, column_title in enumerate(df.columns, 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # 应用数据行样式
        for row_num in range(2, len(df) + 2):
            for col_num in range(1, len(df.columns) + 1):
                cell = worksheet.cell(row=row_num, column=col_num)
                cell.font = data_font
                cell.alignment = data_alignment
                cell.border = thin_border
                
                # 数值格式化
                if col_num <= len(df.columns):
                    col_name = df.columns[col_num - 1]
                    if df[col_name].dtype in ['float64', 'float32']:
                        cell.number_format = '#,##0.00'
                    elif df[col_name].dtype in ['int64', 'int32']:
                        cell.number_format = '#,##0'
        
        # 自动调整列宽
        self._auto_adjust_column_width(worksheet, df)
        
        # 冻结首行
        worksheet.freeze_panes = 'A2'
    
    def _apply_summary_styles(self, worksheet, df: pd.DataFrame):
        """应用汇总表样式"""
        Font = self.styles['Font']
        PatternFill = self.styles['PatternFill']
        Alignment = self.styles['Alignment']
        
        # 标题样式
        title_font = Font(bold=True, color="FFFFFF", size=14)
        title_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        title_alignment = Alignment(horizontal="center", vertical="center")
        
        # 应用标题样式
        for col_num in range(1, len(df.columns) + 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.font = title_font
            cell.fill = title_fill
            cell.alignment = title_alignment
        
        # 自动调整列宽
        self._auto_adjust_column_width(worksheet, df)
    
    def _auto_adjust_column_width(self, worksheet, df: pd.DataFrame):
        """自动调整列宽"""
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            # 设置列宽，最小10，最大50
            adjusted_width = min(max(max_length + 2, 10), 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    def _add_default_charts(self, worksheet, df: pd.DataFrame):
        """添加默认图表"""
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_columns) == 0 or len(df) == 0:
            return
        
        # 限制数据量以提高性能
        chart_data = df.head(100) if len(df) > 100 else df
        
        try:
            # 创建折线图
            if len(numeric_columns) >= 1:
                self._create_line_chart(worksheet, chart_data, numeric_columns[:3])
            
            # 创建柱状图
            if len(numeric_columns) >= 2:
                self._create_bar_chart(worksheet, chart_data, numeric_columns[:3])
                
        except Exception as e:
            logger.warning(f"添加默认图表失败: {e}")
    
    def _add_advanced_charts(
        self,
        worksheet,
        df: pd.DataFrame,
        chart_config: Dict[str, Any]
    ):
        """添加高级图表"""
        chart_type = chart_config.get("type", "line")
        columns = chart_config.get("columns", [])
        title = chart_config.get("title", "数据图表")
        position = chart_config.get("position", "H2")
        
        if not columns:
            return
        
        try:
            if chart_type == "line":
                self._create_line_chart(worksheet, df, columns, title, position)
            elif chart_type == "bar":
                self._create_bar_chart(worksheet, df, columns, title, position)
            elif chart_type == "pie":
                self._create_pie_chart(worksheet, df, columns, title, position)
            elif chart_type == "scatter":
                self._create_scatter_chart(worksheet, df, columns, title, position)
                
        except Exception as e:
            logger.warning(f"添加高级图表失败: {e}")
    
    def _create_line_chart(
        self,
        worksheet,
        df: pd.DataFrame,
        columns: List[str],
        title: str = "趋势图",
        position: str = "H2"
    ):
        """创建折线图"""
        LineChart = self.charts['LineChart']
        Reference = self.charts['Reference']
        
        chart = LineChart()
        chart.title = title
        chart.style = 13
        chart.x_axis.title = "序号"
        chart.y_axis.title = "数值"
        chart.width = 15
        chart.height = 10
        
        # 添加数据系列
        for col in columns[:5]:  # 最多5个系列
            if col in df.columns:
                col_idx = df.columns.get_loc(col) + 1
                data_ref = Reference(
                    worksheet,
                    min_col=col_idx,
                    min_row=2,
                    max_row=min(len(df) + 1, 101)  # 最多100个数据点
                )
                chart.add_data(data_ref, titles_from_data=False)
                if chart.series:
                    chart.series[-1].title = col
        
        worksheet.add_chart(chart, position)
    
    def _create_bar_chart(
        self,
        worksheet,
        df: pd.DataFrame,
        columns: List[str],
        title: str = "柱状图",
        position: str = "H20"
    ):
        """创建柱状图"""
        BarChart = self.charts['BarChart']
        Reference = self.charts['Reference']
        
        chart = BarChart()
        chart.title = title
        chart.style = 10
        chart.x_axis.title = "类别"
        chart.y_axis.title = "数值"
        chart.width = 15
        chart.height = 10
        
        # 添加数据系列
        for col in columns[:3]:  # 最多3个系列
            if col in df.columns:
                col_idx = df.columns.get_loc(col) + 1
                data_ref = Reference(
                    worksheet,
                    min_col=col_idx,
                    min_row=2,
                    max_row=min(len(df) + 1, 51)  # 最多50个数据点
                )
                chart.add_data(data_ref, titles_from_data=False)
                if chart.series:
                    chart.series[-1].title = col
        
        worksheet.add_chart(chart, position)
    
    def _create_pie_chart(
        self,
        worksheet,
        df: pd.DataFrame,
        columns: List[str],
        title: str = "饼图",
        position: str = "P2"
    ):
        """创建饼图"""
        PieChart = self.charts['PieChart']
        Reference = self.charts['Reference']
        
        if len(columns) < 1:
            return
        
        chart = PieChart()
        chart.title = title
        chart.width = 12
        chart.height = 10
        
        # 使用第一列数据
        col = columns[0]
        if col in df.columns:
            col_idx = df.columns.get_loc(col) + 1
            data_ref = Reference(
                worksheet,
                min_col=col_idx,
                min_row=2,
                max_row=min(len(df) + 1, 21)  # 最多20个数据点
            )
            chart.add_data(data_ref, titles_from_data=False)
        
        worksheet.add_chart(chart, position)
    
    def _create_scatter_chart(
        self,
        worksheet,
        df: pd.DataFrame,
        columns: List[str],
        title: str = "散点图",
        position: str = "P20"
    ):
        """创建散点图"""
        ScatterChart = self.charts['ScatterChart']
        Reference = self.charts['Reference']
        
        if len(columns) < 2:
            return
        
        chart = ScatterChart()
        chart.title = title
        chart.style = 13
        chart.x_axis.title = columns[0]
        chart.y_axis.title = columns[1]
        chart.width = 12
        chart.height = 10
        
        # X轴数据
        x_col_idx = df.columns.get_loc(columns[0]) + 1
        x_ref = Reference(
            worksheet,
            min_col=x_col_idx,
            min_row=2,
            max_row=min(len(df) + 1, 101)
        )
        
        # Y轴数据
        y_col_idx = df.columns.get_loc(columns[1]) + 1
        y_ref = Reference(
            worksheet,
            min_col=y_col_idx,
            min_row=2,
            max_row=min(len(df) + 1, 101)
        )
        
        chart.add_data(y_ref, titles_from_data=False)
        chart.series[0].xvalues = x_ref
        chart.series[0].title = f"{columns[1]} vs {columns[0]}"
        
        worksheet.add_chart(chart, position)

    def _add_data_validation(self, worksheet, df: pd.DataFrame):
        """添加数据验证"""
        try:
            from openpyxl.worksheet.datavalidation import DataValidation

            # 为数值列添加范围验证
            numeric_columns = df.select_dtypes(include=[np.number]).columns

            for col in numeric_columns:
                col_idx = df.columns.get_loc(col) + 1
                col_letter = worksheet.cell(row=1, column=col_idx).column_letter

                # 计算合理范围
                col_data = df[col].dropna()
                if len(col_data) > 0:
                    min_val = col_data.min()
                    max_val = col_data.max()

                    # 扩展范围以允许合理的输入
                    range_extend = (max_val - min_val) * 0.2
                    min_val -= range_extend
                    max_val += range_extend

                    # 创建数据验证规则
                    dv = DataValidation(
                        type="decimal",
                        operator="between",
                        formula1=min_val,
                        formula2=max_val,
                        showErrorMessage=True,
                        errorTitle="数值超出范围",
                        error=f"请输入 {min_val:.2f} 到 {max_val:.2f} 之间的数值"
                    )

                    # 应用到整列（除标题行）
                    dv.add(f"{col_letter}2:{col_letter}1000")
                    worksheet.add_data_validation(dv)

        except Exception as e:
            logger.warning(f"添加数据验证失败: {e}")

    def _add_conditional_formatting(self, worksheet, df: pd.DataFrame):
        """添加条件格式"""
        try:
            from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, IconSetRule

            numeric_columns = df.select_dtypes(include=[np.number]).columns

            for col in numeric_columns[:3]:  # 限制处理的列数
                col_idx = df.columns.get_loc(col) + 1
                col_letter = worksheet.cell(row=1, column=col_idx).column_letter

                # 数据范围
                data_range = f"{col_letter}2:{col_letter}{len(df) + 1}"

                # 添加颜色刻度（绿-黄-红）
                color_scale = ColorScaleRule(
                    start_type='min',
                    start_color='63BE7B',  # 绿色
                    mid_type='percentile',
                    mid_value=50,
                    mid_color='FFEB84',    # 黄色
                    end_type='max',
                    end_color='F8696B'     # 红色
                )
                worksheet.conditional_formatting.add(data_range, color_scale)

        except Exception as e:
            logger.warning(f"添加条件格式失败: {e}")

    def _set_workbook_properties(self, workbook):
        """设置工作簿属性"""
        try:
            props = workbook.properties
            props.title = "A股数据分析报告"
            props.subject = "股票数据导出"
            props.creator = "A股数据可视化平台"
            props.description = f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            props.keywords = "股票,数据分析,技术指标"
            props.category = "金融数据"

        except Exception as e:
            logger.warning(f"设置工作簿属性失败: {e}")

    def create_stock_analysis_workbook(
        self,
        stock_data: pd.DataFrame,
        technical_indicators: Dict[str, pd.DataFrame],
        analysis_results: Dict[str, Any],
        file_path: Path
    ) -> Dict[str, Any]:
        """
        创建股票分析专用工作簿

        Args:
            stock_data: 股票基础数据
            technical_indicators: 技术指标数据
            analysis_results: 分析结果
            file_path: 输出文件路径

        Returns:
            导出结果信息
        """
        data_sheets = {}
        chart_configs = {}

        # 基础数据工作表
        if not stock_data.empty:
            data_sheets["股票数据"] = stock_data
            chart_configs["股票数据"] = {
                "type": "line",
                "columns": ["close", "volume"],
                "title": "价格和成交量趋势",
                "position": "H2"
            }

        # 技术指标工作表
        for indicator_name, indicator_data in technical_indicators.items():
            if not indicator_data.empty:
                sheet_name = f"技术指标_{indicator_name}"
                data_sheets[sheet_name] = indicator_data

                # 根据指标类型配置图表
                if indicator_name.upper() in ["MACD", "RSI", "KDJ"]:
                    chart_configs[sheet_name] = {
                        "type": "line",
                        "columns": list(indicator_data.select_dtypes(include=[np.number]).columns)[:3],
                        "title": f"{indicator_name}指标趋势",
                        "position": "H2"
                    }

        # 分析结果工作表
        if analysis_results:
            analysis_df = self._convert_analysis_to_dataframe(analysis_results)
            data_sheets["分析结果"] = analysis_df

        return self.export_multi_sheet_workbook(
            data_sheets=data_sheets,
            file_path=file_path,
            include_charts=True,
            include_summary=True,
            chart_configs=chart_configs
        )

    def _convert_analysis_to_dataframe(self, analysis_results: Dict[str, Any]) -> pd.DataFrame:
        """将分析结果转换为DataFrame"""
        rows = []

        for key, value in analysis_results.items():
            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    rows.append({
                        "分析类型": key,
                        "指标名称": sub_key,
                        "数值": sub_value if isinstance(sub_value, (int, float)) else str(sub_value),
                        "说明": f"{key}的{sub_key}分析结果"
                    })
            else:
                rows.append({
                    "分析类型": key,
                    "指标名称": key,
                    "数值": value if isinstance(value, (int, float)) else str(value),
                    "说明": f"{key}分析结果"
                })

        return pd.DataFrame(rows)


# 便捷函数
def export_stock_analysis_excel(
    stock_data: pd.DataFrame,
    technical_indicators: Dict[str, pd.DataFrame],
    analysis_results: Dict[str, Any],
    file_path: Path
) -> Dict[str, Any]:
    """
    便捷的股票分析Excel导出函数

    Args:
        stock_data: 股票基础数据
        technical_indicators: 技术指标数据
        analysis_results: 分析结果
        file_path: 输出文件路径

    Returns:
        导出结果信息
    """
    exporter = ExcelExporter()
    return exporter.create_stock_analysis_workbook(
        stock_data, technical_indicators, analysis_results, file_path
    )


def export_comparison_excel(
    comparison_data: Dict[str, pd.DataFrame],
    correlation_matrix: pd.DataFrame,
    performance_summary: pd.DataFrame,
    file_path: Path
) -> Dict[str, Any]:
    """
    便捷的股票对比Excel导出函数

    Args:
        comparison_data: 对比数据
        correlation_matrix: 相关性矩阵
        performance_summary: 表现汇总
        file_path: 输出文件路径

    Returns:
        导出结果信息
    """
    exporter = ExcelExporter()
    return exporter.create_comparison_workbook(
        comparison_data, correlation_matrix, performance_summary, file_path
    )
