# -*- coding: utf-8 -*-
"""
Web导出工具 - 为Web界面提供数据导出功能
集成数据导出器到Dash应用中，提供用户友好的导出界面
"""

import logging
import base64
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import pandas as pd

from dash import html, dcc, callback, Input, Output, State, no_update
import dash_bootstrap_components as dbc

from ...features.data_export import (
    DataExporter, 
    ExportFormat, 
    ExportConfig, 
    ExportResult,
    ExportProgress,
    ExportStatus
)

logger = logging.getLogger(__name__)

class WebDataExporter:
    """Web数据导出器 - 为Dash应用提供导出功能"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化Web数据导出器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.data_exporter = DataExporter(config)
        
        # 导出任务缓存
        self.active_tasks: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Web数据导出器初始化完成")
    
    def create_export_controls(
        self,
        component_id: str,
        export_types: List[str] = None,
        formats: List[ExportFormat] = None
    ) -> html.Div:
        """
        创建导出控制组件
        
        Args:
            component_id: 组件ID前缀
            export_types: 支持的导出类型
            formats: 支持的导出格式
            
        Returns:
            导出控制组件
        """
        export_types = export_types or ["stock_data", "analysis_report", "comparison_result"]
        formats = formats or [ExportFormat.EXCEL, ExportFormat.CSV, ExportFormat.JSON, ExportFormat.PDF]
        
        # 格式选择选项
        format_options = [
            {"label": self._get_format_label(fmt), "value": fmt.value}
            for fmt in formats
        ]
        
        # 导出类型选择选项
        type_options = [
            {"label": self._get_type_label(export_type), "value": export_type}
            for export_type in export_types
        ]
        
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("数据导出", className="mb-0"),
                    html.Small("选择导出格式和配置", className="text-muted")
                ]),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("导出类型"),
                            dcc.Dropdown(
                                id=f"{component_id}-export-type",
                                options=type_options,
                                value=export_types[0],
                                clearable=False
                            )
                        ], width=6),
                        dbc.Col([
                            dbc.Label("导出格式"),
                            dcc.Dropdown(
                                id=f"{component_id}-export-format",
                                options=format_options,
                                value=formats[0].value,
                                clearable=False
                            )
                        ], width=6)
                    ], className="mb-3"),
                    
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("文件名（可选）"),
                            dbc.Input(
                                id=f"{component_id}-filename",
                                placeholder="留空自动生成",
                                type="text"
                            )
                        ], width=6),
                        dbc.Col([
                            dbc.Label("最大行数（可选）"),
                            dbc.Input(
                                id=f"{component_id}-max-rows",
                                placeholder="留空导出全部",
                                type="number",
                                min=1
                            )
                        ], width=6)
                    ], className="mb-3"),
                    
                    dbc.Row([
                        dbc.Col([
                            dbc.Checklist(
                                id=f"{component_id}-options",
                                options=[
                                    {"label": "包含图表", "value": "include_charts"},
                                    {"label": "包含元数据", "value": "include_metadata"},
                                    {"label": "压缩文件", "value": "compress"}
                                ],
                                value=["include_charts", "include_metadata"],
                                inline=True
                            )
                        ], width=12)
                    ], className="mb-3"),
                    
                    dbc.Row([
                        dbc.Col([
                            dbc.Button(
                                "开始导出",
                                id=f"{component_id}-export-btn",
                                color="primary",
                                size="lg",
                                className="w-100"
                            )
                        ], width=12)
                    ])
                ])
            ], className="mb-3"),
            
            # 进度显示区域
            html.Div(id=f"{component_id}-progress-area"),
            
            # 下载区域
            html.Div(id=f"{component_id}-download-area"),
            
            # 存储组件
            dcc.Store(id=f"{component_id}-export-data"),
            dcc.Store(id=f"{component_id}-task-id"),
            
            # 定时器用于更新进度
            dcc.Interval(
                id=f"{component_id}-progress-interval",
                interval=1000,  # 1秒更新一次
                disabled=True,
                n_intervals=0
            )
        ])
    
    def create_progress_display(self, progress: ExportProgress) -> html.Div:
        """
        创建进度显示组件
        
        Args:
            progress: 导出进度
            
        Returns:
            进度显示组件
        """
        if progress.status == ExportStatus.PENDING:
            color = "info"
            icon = "clock"
        elif progress.status == ExportStatus.PROCESSING:
            color = "primary"
            icon = "cog"
        elif progress.status == ExportStatus.COMPLETED:
            color = "success"
            icon = "check-circle"
        elif progress.status == ExportStatus.FAILED:
            color = "danger"
            icon = "exclamation-triangle"
        else:  # CANCELLED
            color = "warning"
            icon = "times-circle"
        
        return dbc.Card([
            dbc.CardBody([
                html.Div([
                    html.I(className=f"fas fa-{icon} me-2"),
                    html.Span(progress.message, className="fw-bold")
                ], className="d-flex align-items-center mb-2"),
                
                dbc.Progress(
                    value=progress.progress,
                    color=color,
                    striped=progress.status == ExportStatus.PROCESSING,
                    animated=progress.status == ExportStatus.PROCESSING,
                    className="mb-2"
                ),
                
                html.Small([
                    f"任务ID: {progress.task_id[:8]}... | ",
                    f"开始时间: {progress.start_time.strftime('%H:%M:%S')}"
                ], className="text-muted")
            ])
        ], color=color, outline=True)
    
    def create_download_link(self, result: ExportResult) -> html.Div:
        """
        创建下载链接组件
        
        Args:
            result: 导出结果
            
        Returns:
            下载链接组件
        """
        if not result.success or not result.file_path:
            return html.Div()
        
        # 读取文件内容并编码为base64
        try:
            with open(result.file_path, 'rb') as f:
                file_content = f.read()
            
            encoded_content = base64.b64encode(file_content).decode()
            
            # 获取MIME类型
            mime_type = self.data_exporter.EXPORT_FORMATS[result.format]["mime_type"]
            
            # 文件信息
            file_size_mb = result.file_size / (1024 * 1024) if result.file_size else 0
            filename = result.metadata.get("filename", "export_file")
            
            return dbc.Card([
                dbc.CardHeader([
                    html.I(className="fas fa-download me-2"),
                    "下载文件"
                ]),
                dbc.CardBody([
                    html.Div([
                        html.H6(filename, className="mb-1"),
                        html.Small([
                            f"格式: {result.format.value.upper()} | ",
                            f"大小: {file_size_mb:.2f} MB | ",
                            f"记录数: {result.record_count:,}"
                        ], className="text-muted")
                    ], className="mb-3"),
                    
                    html.A(
                        dbc.Button(
                            [
                                html.I(className="fas fa-download me-2"),
                                "下载文件"
                            ],
                            color="success",
                            size="lg",
                            className="w-100"
                        ),
                        href=f"data:{mime_type};base64,{encoded_content}",
                        download=filename,
                        style={"textDecoration": "none"}
                    )
                ])
            ], color="success", outline=True)
            
        except Exception as e:
            logger.error(f"创建下载链接失败: {e}")
            return dbc.Alert(
                f"文件读取失败: {str(e)}",
                color="danger"
            )
    
    def _get_format_label(self, format: ExportFormat) -> str:
        """获取格式标签"""
        labels = {
            ExportFormat.EXCEL: "Excel (.xlsx)",
            ExportFormat.CSV: "CSV (.csv)",
            ExportFormat.JSON: "JSON (.json)",
            ExportFormat.PDF: "PDF (.pdf)"
        }
        return labels.get(format, format.value)
    
    def _get_type_label(self, export_type: str) -> str:
        """获取导出类型标签"""
        labels = {
            "stock_data": "股票数据",
            "analysis_report": "分析报告",
            "comparison_result": "对比结果",
            "market_overview": "市场概览",
            "technical_indicators": "技术指标",
            "backtest_result": "回测结果"
        }
        return labels.get(export_type, export_type)
    
    def export_data_async(
        self,
        data: Union[pd.DataFrame, Dict, List],
        export_type: str,
        config: ExportConfig,
        user_id: Optional[str] = None
    ) -> str:
        """
        异步导出数据并返回任务ID
        
        Args:
            data: 要导出的数据
            export_type: 导出类型
            config: 导出配置
            user_id: 用户ID
            
        Returns:
            任务ID
        """
        # 创建导出任务
        task_id = self.data_exporter.create_export_task(data, export_type, config, user_id)
        
        # 缓存任务信息
        self.active_tasks[task_id] = {
            "data": data,
            "export_type": export_type,
            "config": config,
            "user_id": user_id,
            "start_time": datetime.now()
        }
        
        # 启动异步导出（在实际应用中可能需要使用任务队列）
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # 在后台执行导出
        asyncio.create_task(
            self.data_exporter.export_data_async(data, export_type, config, user_id)
        )
        
        return task_id
    
    def get_task_progress(self, task_id: str) -> Optional[ExportProgress]:
        """
        获取任务进度
        
        Args:
            task_id: 任务ID
            
        Returns:
            导出进度
        """
        return self.data_exporter.get_progress(task_id)
    
    def get_export_result(self, task_id: str) -> Optional[ExportResult]:
        """
        获取导出结果
        
        Args:
            task_id: 任务ID
            
        Returns:
            导出结果（如果完成）
        """
        progress = self.get_task_progress(task_id)
        if progress and progress.status == ExportStatus.COMPLETED:
            # 从进度信息构建结果
            return ExportResult(
                success=True,
                task_id=task_id,
                file_path=progress.file_path,
                file_size=progress.file_size,
                export_time=(progress.end_time - progress.start_time).total_seconds() if progress.end_time else 0,
                record_count=0,  # 需要从缓存的任务信息中获取
                format=self.active_tasks.get(task_id, {}).get("config", ExportConfig(ExportFormat.EXCEL)).format,
                metadata={}
            )
        return None


# 全局Web导出器实例
web_exporter = WebDataExporter()


def create_export_controls(component_id: str, **kwargs) -> html.Div:
    """
    创建导出控制组件的便捷函数
    
    Args:
        component_id: 组件ID前缀
        **kwargs: 其他参数
        
    Returns:
        导出控制组件
    """
    return web_exporter.create_export_controls(component_id, **kwargs)
