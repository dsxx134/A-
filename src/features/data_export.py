# -*- coding: utf-8 -*-
"""
数据导出模块 - 支持多种格式的数据导出功能
实现Excel、CSV、JSON、PDF等格式的数据导出，满足PRD v1.2要求
"""

import logging
import os
import json
import uuid
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

class ExportFormat(Enum):
    """导出格式枚举"""
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"
    PDF = "pdf"

class ExportStatus(Enum):
    """导出状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class ExportConfig:
    """导出配置"""
    format: ExportFormat
    filename: Optional[str] = None
    include_charts: bool = True
    include_metadata: bool = True
    compress: bool = False
    encoding: str = "utf-8"
    date_format: str = "%Y-%m-%d"
    decimal_places: int = 4
    max_rows: Optional[int] = None
    custom_options: Dict[str, Any] = None

    def __post_init__(self):
        if self.custom_options is None:
            self.custom_options = {}

@dataclass
class ExportProgress:
    """导出进度"""
    task_id: str
    status: ExportStatus
    progress: float  # 0-100
    message: str
    start_time: datetime
    end_time: Optional[datetime] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    error_message: Optional[str] = None

@dataclass
class ExportResult:
    """导出结果"""
    success: bool
    task_id: str
    file_path: Optional[str]
    file_size: Optional[int]
    export_time: float
    record_count: int
    format: ExportFormat
    metadata: Dict[str, Any]
    error_message: Optional[str] = None

@dataclass
class ExportHistory:
    """导出历史记录"""
    task_id: str
    export_type: str
    format: ExportFormat
    filename: str
    file_path: str
    file_size: int
    record_count: int
    export_time: datetime
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = None

class DataExporter:
    """数据导出器 - 支持多种格式导出"""
    
    # 支持的导出格式配置
    EXPORT_FORMATS = {
        ExportFormat.EXCEL: {
            "extension": ".xlsx",
            "mime_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "features": ["多工作表", "图表嵌入", "格式化"],
            "max_size_mb": 100
        },
        ExportFormat.CSV: {
            "extension": ".csv",
            "mime_type": "text/csv",
            "features": ["轻量级", "通用兼容"],
            "max_size_mb": 50
        },
        ExportFormat.JSON: {
            "extension": ".json",
            "mime_type": "application/json",
            "features": ["结构化", "API友好"],
            "max_size_mb": 50
        },
        ExportFormat.PDF: {
            "extension": ".pdf",
            "mime_type": "application/pdf",
            "features": ["报告格式", "图表包含"],
            "max_size_mb": 20
        }
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化数据导出器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 导出目录配置
        self.export_dir = Path(self.config.get("export_dir", "exports"))
        self.export_dir.mkdir(exist_ok=True)
        
        # 临时目录
        self.temp_dir = self.export_dir / "temp"
        self.temp_dir.mkdir(exist_ok=True)
        
        # 进度跟踪
        self.progress_tracker: Dict[str, ExportProgress] = {}
        
        # 导出历史
        self.export_history: List[ExportHistory] = []
        
        # 格式处理器注册
        self.format_handlers = {
            ExportFormat.EXCEL: self._export_excel,
            ExportFormat.CSV: self._export_csv,
            ExportFormat.JSON: self._export_json,
            ExportFormat.PDF: self._export_pdf
        }
        
        # 性能配置
        self.max_concurrent_exports = self.config.get("max_concurrent_exports", 3)
        self.chunk_size = self.config.get("chunk_size", 10000)
        
        logger.info("数据导出器初始化完成")
    
    def register_format_handler(self, format_type: ExportFormat, handler_func):
        """
        注册自定义格式处理器
        
        Args:
            format_type: 导出格式
            handler_func: 处理函数
        """
        self.format_handlers[format_type] = handler_func
        logger.info(f"注册自定义格式处理器: {format_type.value}")
    
    def create_export_task(
        self,
        data: Union[pd.DataFrame, Dict, List],
        export_type: str,
        config: ExportConfig,
        user_id: Optional[str] = None
    ) -> str:
        """
        创建导出任务
        
        Args:
            data: 要导出的数据
            export_type: 导出类型（如：stock_data, analysis_report等）
            config: 导出配置
            user_id: 用户ID
            
        Returns:
            任务ID
        """
        task_id = str(uuid.uuid4())
        
        # 创建进度跟踪
        progress = ExportProgress(
            task_id=task_id,
            status=ExportStatus.PENDING,
            progress=0.0,
            message="任务已创建，等待处理",
            start_time=datetime.now()
        )
        
        self.progress_tracker[task_id] = progress
        
        logger.info(f"创建导出任务: {task_id}, 类型: {export_type}, 格式: {config.format.value}")
        
        return task_id
    
    async def export_data_async(
        self,
        data: Union[pd.DataFrame, Dict, List],
        export_type: str,
        config: ExportConfig,
        user_id: Optional[str] = None
    ) -> ExportResult:
        """
        异步导出数据
        
        Args:
            data: 要导出的数据
            export_type: 导出类型
            config: 导出配置
            user_id: 用户ID
            
        Returns:
            导出结果
        """
        task_id = self.create_export_task(data, export_type, config, user_id)
        
        try:
            # 更新状态为处理中
            self._update_progress(task_id, ExportStatus.PROCESSING, 10.0, "开始处理数据")
            
            # 数据预处理
            processed_data = await self._preprocess_data(data, config, task_id)
            self._update_progress(task_id, ExportStatus.PROCESSING, 30.0, "数据预处理完成")
            
            # 执行导出
            result = await self._execute_export(processed_data, export_type, config, task_id)
            
            # 更新完成状态
            self._update_progress(task_id, ExportStatus.COMPLETED, 100.0, "导出完成")
            
            # 记录历史
            self._record_export_history(result, export_type, user_id)
            
            return result
            
        except Exception as e:
            error_msg = f"导出失败: {str(e)}"
            logger.error(f"任务 {task_id} 导出失败: {e}")
            
            self._update_progress(task_id, ExportStatus.FAILED, 0.0, error_msg, str(e))
            
            return ExportResult(
                success=False,
                task_id=task_id,
                file_path=None,
                file_size=None,
                export_time=0.0,
                record_count=0,
                format=config.format,
                metadata={},
                error_message=error_msg
            )
    
    def export_data(
        self,
        data: Union[pd.DataFrame, Dict, List],
        export_type: str,
        config: ExportConfig,
        user_id: Optional[str] = None
    ) -> ExportResult:
        """
        同步导出数据
        
        Args:
            data: 要导出的数据
            export_type: 导出类型
            config: 导出配置
            user_id: 用户ID
            
        Returns:
            导出结果
        """
        # 在新的事件循环中运行异步方法
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(
            self.export_data_async(data, export_type, config, user_id)
        )
    
    def get_progress(self, task_id: str) -> Optional[ExportProgress]:
        """
        获取导出进度
        
        Args:
            task_id: 任务ID
            
        Returns:
            导出进度
        """
        return self.progress_tracker.get(task_id)
    
    def cancel_export(self, task_id: str) -> bool:
        """
        取消导出任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功取消
        """
        if task_id in self.progress_tracker:
            progress = self.progress_tracker[task_id]
            if progress.status in [ExportStatus.PENDING, ExportStatus.PROCESSING]:
                self._update_progress(task_id, ExportStatus.CANCELLED, 0.0, "任务已取消")
                return True
        return False
    
    def get_export_history(
        self,
        user_id: Optional[str] = None,
        limit: int = 50
    ) -> List[ExportHistory]:
        """
        获取导出历史
        
        Args:
            user_id: 用户ID，None表示获取所有用户的历史
            limit: 返回记录数限制
            
        Returns:
            导出历史列表
        """
        history = self.export_history
        
        if user_id:
            history = [h for h in history if h.user_id == user_id]
        
        # 按时间倒序排列
        history.sort(key=lambda x: x.export_time, reverse=True)
        
        return history[:limit]
    
    def cleanup_old_files(self, days: int = 7):
        """
        清理旧的导出文件
        
        Args:
            days: 保留天数
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for export_record in self.export_history[:]:
            if export_record.export_time < cutoff_date:
                try:
                    file_path = Path(export_record.file_path)
                    if file_path.exists():
                        file_path.unlink()
                        logger.info(f"删除过期文件: {file_path}")
                    
                    self.export_history.remove(export_record)
                except Exception as e:
                    logger.error(f"删除文件失败 {export_record.file_path}: {e}")
    
    def _update_progress(
        self,
        task_id: str,
        status: ExportStatus,
        progress: float,
        message: str,
        error_message: Optional[str] = None
    ):
        """更新导出进度"""
        if task_id in self.progress_tracker:
            progress_obj = self.progress_tracker[task_id]
            progress_obj.status = status
            progress_obj.progress = progress
            progress_obj.message = message
            
            if error_message:
                progress_obj.error_message = error_message
            
            if status in [ExportStatus.COMPLETED, ExportStatus.FAILED, ExportStatus.CANCELLED]:
                progress_obj.end_time = datetime.now()
    
    async def _preprocess_data(
        self,
        data: Union[pd.DataFrame, Dict, List],
        config: ExportConfig,
        task_id: str
    ) -> pd.DataFrame:
        """预处理数据"""
        # 转换为DataFrame
        if isinstance(data, pd.DataFrame):
            df = data.copy()
        elif isinstance(data, dict):
            df = pd.DataFrame([data])
        elif isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            raise ValueError(f"不支持的数据类型: {type(data)}")
        
        # 限制行数
        if config.max_rows and len(df) > config.max_rows:
            df = df.head(config.max_rows)
            logger.warning(f"数据行数超过限制，截取前 {config.max_rows} 行")
        
        # 数据清洗
        df = self._clean_data_for_export(df, config)
        
        return df
    
    def _clean_data_for_export(self, df: pd.DataFrame, config: ExportConfig) -> pd.DataFrame:
        """清洗导出数据"""
        # 处理无穷大和NaN值
        df = df.replace([np.inf, -np.inf], np.nan)
        
        # 数值精度处理
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            if df[col].dtype in ['float64', 'float32']:
                df[col] = df[col].round(config.decimal_places)
        
        # 日期格式处理
        date_columns = df.select_dtypes(include=['datetime64']).columns
        for col in date_columns:
            df[col] = df[col].dt.strftime(config.date_format)
        
        return df

    async def _execute_export(
        self,
        data: pd.DataFrame,
        export_type: str,
        config: ExportConfig,
        task_id: str
    ) -> ExportResult:
        """执行导出"""
        start_time = datetime.now()

        # 生成文件名
        filename = self._generate_filename(export_type, config)
        file_path = self.export_dir / filename

        # 获取格式处理器
        handler = self.format_handlers.get(config.format)
        if not handler:
            raise ValueError(f"不支持的导出格式: {config.format}")

        # 执行导出
        await handler(data, file_path, config, task_id)

        # 计算文件大小
        file_size = file_path.stat().st_size if file_path.exists() else 0
        export_time = (datetime.now() - start_time).total_seconds()

        # 更新进度
        progress = self.progress_tracker[task_id]
        progress.file_path = str(file_path)
        progress.file_size = file_size

        return ExportResult(
            success=True,
            task_id=task_id,
            file_path=str(file_path),
            file_size=file_size,
            export_time=export_time,
            record_count=len(data),
            format=config.format,
            metadata={
                "export_type": export_type,
                "filename": filename,
                "columns": list(data.columns),
                "shape": data.shape,
                "timestamp": datetime.now().isoformat()
            }
        )

    def _generate_filename(self, export_type: str, config: ExportConfig) -> str:
        """生成文件名"""
        if config.filename:
            base_name = config.filename
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"{export_type}_{timestamp}"

        # 确保有正确的扩展名
        extension = self.EXPORT_FORMATS[config.format]["extension"]
        if not base_name.endswith(extension):
            base_name += extension

        return base_name

    async def _export_excel(
        self,
        data: pd.DataFrame,
        file_path: Path,
        config: ExportConfig,
        task_id: str
    ):
        """导出Excel格式"""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.chart import LineChart, Reference
        except ImportError:
            raise ImportError("需要安装 openpyxl 库: pip install openpyxl")

        self._update_progress(task_id, ExportStatus.PROCESSING, 50.0, "正在生成Excel文件")

        # 创建Excel写入器
        with pd.ExcelWriter(str(file_path), engine='openpyxl') as writer:
            # 写入主数据
            data.to_excel(writer, sheet_name='数据', index=False)

            # 获取工作簿和工作表
            workbook = writer.book
            worksheet = workbook['数据']

            # 设置样式
            self._apply_excel_styles(worksheet, data)

            # 添加图表（如果配置允许）
            if config.include_charts and self._can_create_charts(data):
                self._add_excel_charts(workbook, worksheet, data)

            # 添加元数据工作表
            if config.include_metadata:
                self._add_metadata_sheet(writer, data, config)

        self._update_progress(task_id, ExportStatus.PROCESSING, 80.0, "Excel文件生成完成")

    async def _export_csv(
        self,
        data: pd.DataFrame,
        file_path: Path,
        config: ExportConfig,
        task_id: str
    ):
        """导出CSV格式"""
        self._update_progress(task_id, ExportStatus.PROCESSING, 50.0, "正在生成CSV文件")

        # CSV导出参数
        csv_params = {
            'index': False,
            'encoding': config.encoding,
            'float_format': f'%.{config.decimal_places}f'
        }

        # 添加自定义选项
        csv_params.update(config.custom_options.get('csv', {}))

        # 分块写入大文件
        if len(data) > self.chunk_size:
            await self._export_csv_chunked(data, file_path, csv_params, task_id)
        else:
            data.to_csv(str(file_path), **csv_params)

        self._update_progress(task_id, ExportStatus.PROCESSING, 80.0, "CSV文件生成完成")

    async def _export_json(
        self,
        data: pd.DataFrame,
        file_path: Path,
        config: ExportConfig,
        task_id: str
    ):
        """导出JSON格式"""
        self._update_progress(task_id, ExportStatus.PROCESSING, 50.0, "正在生成JSON文件")

        # 转换为JSON格式
        json_data = {
            "metadata": {
                "export_time": datetime.now().isoformat(),
                "record_count": len(data),
                "columns": list(data.columns),
                "data_types": {col: str(dtype) for col, dtype in data.dtypes.items()}
            } if config.include_metadata else {},
            "data": data.to_dict('records')
        }

        # JSON导出参数
        json_params = {
            'ensure_ascii': False,
            'indent': 2 if not config.compress else None,
            'default': str  # 处理不可序列化的对象
        }

        # 添加自定义选项
        json_params.update(config.custom_options.get('json', {}))

        # 写入文件
        with open(file_path, 'w', encoding=config.encoding) as f:
            json.dump(json_data, f, **json_params)

        self._update_progress(task_id, ExportStatus.PROCESSING, 80.0, "JSON文件生成完成")

    async def _export_pdf(
        self,
        data: pd.DataFrame,
        file_path: Path,
        config: ExportConfig,
        task_id: str
    ):
        """导出PDF格式"""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
        except ImportError:
            raise ImportError("需要安装 reportlab 库: pip install reportlab")

        self._update_progress(task_id, ExportStatus.PROCESSING, 50.0, "正在生成PDF报告")

        # 创建PDF文档
        doc = SimpleDocTemplate(str(file_path), pagesize=A4)
        story = []

        # 获取样式
        styles = getSampleStyleSheet()

        # 添加标题
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # 居中
        )

        title = Paragraph("数据导出报告", title_style)
        story.append(title)
        story.append(Spacer(1, 20))

        # 添加元数据
        if config.include_metadata:
            self._add_pdf_metadata(story, data, styles)

        # 添加数据表格
        self._add_pdf_table(story, data, config)

        # 生成PDF
        doc.build(story)

        self._update_progress(task_id, ExportStatus.PROCESSING, 80.0, "PDF报告生成完成")

    async def _export_csv_chunked(
        self,
        data: pd.DataFrame,
        file_path: Path,
        csv_params: Dict[str, Any],
        task_id: str
    ):
        """分块导出大CSV文件"""
        total_chunks = (len(data) + self.chunk_size - 1) // self.chunk_size

        # 写入第一块（包含标题）
        first_chunk = data.iloc[:self.chunk_size]
        first_chunk.to_csv(str(file_path), **csv_params)

        # 写入剩余块（不包含标题）
        for i in range(1, total_chunks):
            start_idx = i * self.chunk_size
            end_idx = min((i + 1) * self.chunk_size, len(data))
            chunk = data.iloc[start_idx:end_idx]

            # 追加模式，不包含标题
            chunk_params = csv_params.copy()
            chunk_params['header'] = False
            chunk_params['mode'] = 'a'

            chunk.to_csv(str(file_path), **chunk_params)

            # 更新进度
            progress = 50.0 + (i / total_chunks) * 30.0
            self._update_progress(task_id, ExportStatus.PROCESSING, progress, f"正在写入第 {i+1}/{total_chunks} 块数据")

    def _apply_excel_styles(self, worksheet, data: pd.DataFrame):
        """应用Excel样式"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment

            # 标题行样式
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")

            # 应用标题样式
            for col_num, column_title in enumerate(data.columns, 1):
                cell = worksheet.cell(row=1, column=col_num)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment

            # 自动调整列宽
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter

                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass

                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

        except Exception as e:
            logger.warning(f"应用Excel样式失败: {e}")

    def _can_create_charts(self, data: pd.DataFrame) -> bool:
        """检查是否可以创建图表"""
        # 需要有数值列和合适的数据量
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        return len(numeric_columns) > 0 and len(data) > 1 and len(data) <= 1000

    def _add_excel_charts(self, workbook, worksheet, data: pd.DataFrame):
        """添加Excel图表"""
        try:
            from openpyxl.chart import LineChart, Reference

            numeric_columns = data.select_dtypes(include=[np.number]).columns
            if len(numeric_columns) == 0:
                return

            # 创建折线图
            chart = LineChart()
            chart.title = "数据趋势图"
            chart.style = 13
            chart.x_axis.title = "序号"
            chart.y_axis.title = "数值"

            # 添加数据系列（最多5个）
            for i, col in enumerate(numeric_columns[:5]):
                col_idx = data.columns.get_loc(col) + 1
                data_ref = Reference(
                    worksheet,
                    min_col=col_idx,
                    min_row=2,
                    max_row=min(len(data) + 1, 100)  # 限制数据点数量
                )
                chart.add_data(data_ref, titles_from_data=False)
                chart.series[i].title = col

            # 添加图表到工作表
            worksheet.add_chart(chart, "H2")

        except Exception as e:
            logger.warning(f"添加Excel图表失败: {e}")

    def _add_metadata_sheet(self, writer, data: pd.DataFrame, config: ExportConfig):
        """添加元数据工作表"""
        metadata_info = {
            "导出时间": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
            "数据行数": [len(data)],
            "数据列数": [len(data.columns)],
            "导出格式": [config.format.value],
            "文件编码": [config.encoding],
            "小数位数": [config.decimal_places]
        }

        # 列信息
        column_info = pd.DataFrame({
            "列名": data.columns,
            "数据类型": [str(dtype) for dtype in data.dtypes],
            "非空值数量": [data[col].count() for col in data.columns],
            "缺失值数量": [data[col].isnull().sum() for col in data.columns]
        })

        # 写入元数据
        pd.DataFrame(metadata_info).to_excel(writer, sheet_name='导出信息', index=False)
        column_info.to_excel(writer, sheet_name='列信息', index=False)

    def _add_pdf_metadata(self, story, data: pd.DataFrame, styles):
        """添加PDF元数据"""
        from reportlab.platypus import Paragraph, Spacer

        metadata_text = f"""
        <b>导出信息</b><br/>
        导出时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}<br/>
        数据行数: {len(data)}<br/>
        数据列数: {len(data.columns)}<br/>
        数据列: {', '.join(data.columns[:10])}{'...' if len(data.columns) > 10 else ''}
        """

        metadata_para = Paragraph(metadata_text, styles['Normal'])
        story.append(metadata_para)
        story.append(Spacer(1, 20))

    def _add_pdf_table(self, story, data: pd.DataFrame, config: ExportConfig):
        """添加PDF数据表格"""
        from reportlab.platypus import Table, TableStyle
        from reportlab.lib import colors

        # 限制显示的行数和列数
        max_rows = min(len(data), 50)
        max_cols = min(len(data.columns), 8)

        # 准备表格数据
        table_data = []

        # 添加标题行
        headers = list(data.columns[:max_cols])
        if len(data.columns) > max_cols:
            headers.append("...")
        table_data.append(headers)

        # 添加数据行
        for i in range(max_rows):
            row = []
            for j in range(max_cols):
                value = data.iloc[i, j]
                # 格式化数值
                if pd.isna(value):
                    row.append("")
                elif isinstance(value, (int, float)):
                    row.append(f"{value:.{config.decimal_places}f}")
                else:
                    row.append(str(value)[:20])  # 限制字符长度

            if len(data.columns) > max_cols:
                row.append("...")
            table_data.append(row)

        # 如果有更多行，添加省略号
        if len(data) > max_rows:
            ellipsis_row = ["..."] * len(headers)
            table_data.append(ellipsis_row)

        # 创建表格
        table = Table(table_data)

        # 设置表格样式
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        story.append(table)

    def _record_export_history(
        self,
        result: ExportResult,
        export_type: str,
        user_id: Optional[str]
    ):
        """记录导出历史"""
        if result.success and result.file_path:
            history_record = ExportHistory(
                task_id=result.task_id,
                export_type=export_type,
                format=result.format,
                filename=os.path.basename(result.file_path),
                file_path=result.file_path,
                file_size=result.file_size or 0,
                record_count=result.record_count,
                export_time=datetime.now(),
                user_id=user_id,
                metadata=result.metadata
            )

            self.export_history.append(history_record)

            # 限制历史记录数量
            max_history = self.config.get("max_history_records", 1000)
            if len(self.export_history) > max_history:
                self.export_history = self.export_history[-max_history:]

            logger.info(f"记录导出历史: {result.task_id}")


# 便捷导出函数
def export_stock_data(
    data: Union[pd.DataFrame, Dict, List],
    format: ExportFormat = ExportFormat.EXCEL,
    filename: Optional[str] = None,
    **kwargs
) -> ExportResult:
    """
    便捷的股票数据导出函数

    Args:
        data: 股票数据
        format: 导出格式
        filename: 文件名
        **kwargs: 其他配置参数

    Returns:
        导出结果
    """
    exporter = DataExporter()
    config = ExportConfig(format=format, filename=filename, **kwargs)
    return exporter.export_data(data, "stock_data", config)


def export_analysis_report(
    analysis_result: Dict[str, Any],
    format: ExportFormat = ExportFormat.PDF,
    filename: Optional[str] = None,
    **kwargs
) -> ExportResult:
    """
    便捷的分析报告导出函数

    Args:
        analysis_result: 分析结果
        format: 导出格式
        filename: 文件名
        **kwargs: 其他配置参数

    Returns:
        导出结果
    """
    exporter = DataExporter()
    config = ExportConfig(format=format, filename=filename, **kwargs)
    return exporter.export_data(analysis_result, "analysis_report", config)


def export_comparison_result(
    comparison_data: Union[pd.DataFrame, Dict, List],
    format: ExportFormat = ExportFormat.EXCEL,
    filename: Optional[str] = None,
    **kwargs
) -> ExportResult:
    """
    便捷的对比结果导出函数

    Args:
        comparison_data: 对比数据
        format: 导出格式
        filename: 文件名
        **kwargs: 其他配置参数

    Returns:
        导出结果
    """
    exporter = DataExporter()
    config = ExportConfig(format=format, filename=filename, **kwargs)
    return exporter.export_data(comparison_data, "comparison_result", config)
