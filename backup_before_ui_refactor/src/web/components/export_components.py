# -*- coding: utf-8 -*-
"""
导出组件 - 为Web界面提供完整的数据导出功能组件
包括导出按钮、进度显示、下载管理、批量导出等功能
"""

import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import pandas as pd

from dash import html, dcc, callback, Input, Output, State, no_update, ctx
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px

from ...features.data_export import (
    DataExporter, 
    ExportFormat, 
    ExportConfig, 
    ExportResult,
    ExportProgress,
    ExportStatus
)
from ..utils.export_utils import WebDataExporter

logger = logging.getLogger(__name__)

class ExportComponentManager:
    """导出组件管理器 - 管理所有导出相关的Web组件"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化导出组件管理器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.web_exporter = WebDataExporter(config)
        
        # 组件样式配置
        self.styles = {
            'export_card': {
                'margin': '10px 0',
                'border': '1px solid #dee2e6',
                'border-radius': '8px'
            },
            'progress_bar': {
                'height': '20px',
                'border-radius': '10px'
            },
            'download_button': {
                'margin': '5px',
                'border-radius': '5px'
            }
        }
        
        logger.info("导出组件管理器初始化完成")
    
    def create_export_toolbar(
        self,
        component_id: str,
        show_formats: List[ExportFormat] = None,
        show_batch_export: bool = True,
        show_quick_export: bool = True
    ) -> html.Div:
        """
        创建导出工具栏
        
        Args:
            component_id: 组件ID前缀
            show_formats: 显示的导出格式
            show_batch_export: 是否显示批量导出
            show_quick_export: 是否显示快速导出
            
        Returns:
            导出工具栏组件
        """
        show_formats = show_formats or [ExportFormat.EXCEL, ExportFormat.CSV, ExportFormat.JSON, ExportFormat.PDF]
        
        toolbar_items = []
        
        # 快速导出按钮组
        if show_quick_export:
            quick_buttons = []
            for fmt in show_formats:
                quick_buttons.append(
                    dbc.Button(
                        [
                            html.I(className=f"fas fa-{self._get_format_icon(fmt)} me-2"),
                            fmt.value.upper()
                        ],
                        id=f"{component_id}-quick-{fmt.value}",
                        color=self._get_format_color(fmt),
                        size="sm",
                        outline=True,
                        className="me-2"
                    )
                )
            
            toolbar_items.append(
                dbc.ButtonGroup(
                    quick_buttons,
                    className="me-3"
                )
            )
        
        # 高级导出按钮
        toolbar_items.append(
            dbc.Button(
                [
                    html.I(className="fas fa-cog me-2"),
                    "高级导出"
                ],
                id=f"{component_id}-advanced-export",
                color="primary",
                size="sm",
                className="me-2"
            )
        )
        
        # 批量导出按钮
        if show_batch_export:
            toolbar_items.append(
                dbc.Button(
                    [
                        html.I(className="fas fa-layer-group me-2"),
                        "批量导出"
                    ],
                    id=f"{component_id}-batch-export",
                    color="secondary",
                    size="sm",
                    className="me-2"
                )
            )
        
        # 导出历史按钮
        toolbar_items.append(
            dbc.Button(
                [
                    html.I(className="fas fa-history me-2"),
                    "导出历史"
                ],
                id=f"{component_id}-export-history",
                color="info",
                size="sm",
                outline=True
            )
        )
        
        return html.Div([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.H6("数据导出", className="mb-2"),
                        html.Div(toolbar_items, className="d-flex flex-wrap align-items-center")
                    ])
                ], className="py-2")
            ], style=self.styles['export_card'])
        ])
    
    def create_export_modal(
        self,
        component_id: str,
        export_types: List[str] = None,
        formats: List[ExportFormat] = None
    ) -> dbc.Modal:
        """
        创建导出模态框
        
        Args:
            component_id: 组件ID前缀
            export_types: 支持的导出类型
            formats: 支持的导出格式
            
        Returns:
            导出模态框组件
        """
        export_types = export_types or ["stock_data", "analysis_report", "comparison_result"]
        formats = formats or [ExportFormat.EXCEL, ExportFormat.CSV, ExportFormat.JSON, ExportFormat.PDF]
        
        return dbc.Modal([
            dbc.ModalHeader([
                dbc.ModalTitle("数据导出配置"),
                dbc.Button(
                    "×",
                    id=f"{component_id}-modal-close",
                    className="btn-close",
                    n_clicks=0
                )
            ]),
            dbc.ModalBody([
                # 基本配置
                dbc.Row([
                    dbc.Col([
                        dbc.Label("导出类型"),
                        dcc.Dropdown(
                            id=f"{component_id}-modal-type",
                            options=[
                                {"label": self._get_type_label(t), "value": t}
                                for t in export_types
                            ],
                            value=export_types[0],
                            clearable=False
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("导出格式"),
                        dcc.Dropdown(
                            id=f"{component_id}-modal-format",
                            options=[
                                {"label": self._get_format_label(f), "value": f.value}
                                for f in formats
                            ],
                            value=formats[0].value,
                            clearable=False
                        )
                    ], width=6)
                ], className="mb-3"),
                
                # 文件配置
                dbc.Row([
                    dbc.Col([
                        dbc.Label("文件名（可选）"),
                        dbc.Input(
                            id=f"{component_id}-modal-filename",
                            placeholder="留空自动生成",
                            type="text"
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("最大行数"),
                        dbc.Input(
                            id=f"{component_id}-modal-max-rows",
                            placeholder="留空导出全部",
                            type="number",
                            min=1
                        )
                    ], width=6)
                ], className="mb-3"),
                
                # 高级选项
                dbc.Row([
                    dbc.Col([
                        dbc.Label("高级选项"),
                        dbc.Checklist(
                            id=f"{component_id}-modal-options",
                            options=[
                                {"label": "包含图表", "value": "include_charts"},
                                {"label": "包含元数据", "value": "include_metadata"},
                                {"label": "压缩文件", "value": "compress"},
                                {"label": "高质量图片", "value": "high_quality"}
                            ],
                            value=["include_charts", "include_metadata"],
                            inline=False
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("编码格式"),
                        dcc.Dropdown(
                            id=f"{component_id}-modal-encoding",
                            options=[
                                {"label": "UTF-8", "value": "utf-8"},
                                {"label": "UTF-8 BOM", "value": "utf-8-sig"},
                                {"label": "GBK", "value": "gbk"},
                                {"label": "GB2312", "value": "gb2312"}
                            ],
                            value="utf-8-sig",
                            clearable=False
                        ),
                        html.Br(),
                        dbc.Label("小数位数"),
                        dbc.Input(
                            id=f"{component_id}-modal-decimal",
                            type="number",
                            min=0,
                            max=10,
                            value=4
                        )
                    ], width=6)
                ], className="mb-3"),
                
                # 预览区域
                html.Div(id=f"{component_id}-modal-preview", className="mb-3")
            ]),
            dbc.ModalFooter([
                dbc.Button(
                    "取消",
                    id=f"{component_id}-modal-cancel",
                    color="secondary",
                    className="me-2"
                ),
                dbc.Button(
                    [
                        html.I(className="fas fa-download me-2"),
                        "开始导出"
                    ],
                    id=f"{component_id}-modal-export",
                    color="primary"
                )
            ])
        ], id=f"{component_id}-export-modal", size="lg", is_open=False)
    
    def create_progress_panel(self, component_id: str) -> html.Div:
        """
        创建进度面板
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            进度面板组件
        """
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H6("导出进度", className="mb-0"),
                    dbc.Button(
                        "×",
                        id=f"{component_id}-progress-close",
                        size="sm",
                        color="light",
                        className="btn-close float-end"
                    )
                ]),
                dbc.CardBody([
                    html.Div(id=f"{component_id}-progress-content"),
                    html.Hr(),
                    html.Div([
                        dbc.Button(
                            "取消导出",
                            id=f"{component_id}-cancel-export",
                            color="danger",
                            size="sm",
                            outline=True,
                            className="me-2"
                        ),
                        dbc.Button(
                            "刷新状态",
                            id=f"{component_id}-refresh-progress",
                            color="info",
                            size="sm",
                            outline=True
                        )
                    ], className="d-flex justify-content-end")
                ])
            ], style=self.styles['export_card'])
        ], id=f"{component_id}-progress-panel", style={"display": "none"})
    
    def create_download_manager(self, component_id: str) -> html.Div:
        """
        创建下载管理器
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            下载管理器组件
        """
        return html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H6("下载管理", className="mb-0"),
                    dbc.Button(
                        "清空列表",
                        id=f"{component_id}-clear-downloads",
                        size="sm",
                        color="warning",
                        outline=True,
                        className="float-end"
                    )
                ]),
                dbc.CardBody([
                    html.Div(id=f"{component_id}-download-list"),
                    html.Hr(),
                    html.Div([
                        dbc.Button(
                            "全部下载",
                            id=f"{component_id}-download-all",
                            color="success",
                            size="sm",
                            className="me-2"
                        ),
                        dbc.Button(
                            "打包下载",
                            id=f"{component_id}-download-package",
                            color="primary",
                            size="sm"
                        )
                    ], className="d-flex justify-content-end")
                ])
            ], style=self.styles['export_card'])
        ], id=f"{component_id}-download-manager")
    
    def create_batch_export_modal(self, component_id: str) -> dbc.Modal:
        """
        创建批量导出模态框
        
        Args:
            component_id: 组件ID前缀
            
        Returns:
            批量导出模态框组件
        """
        return dbc.Modal([
            dbc.ModalHeader([
                dbc.ModalTitle("批量导出配置"),
                dbc.Button(
                    "×",
                    id=f"{component_id}-batch-modal-close",
                    className="btn-close",
                    n_clicks=0
                )
            ]),
            dbc.ModalBody([
                # 数据选择
                dbc.Row([
                    dbc.Col([
                        dbc.Label("选择数据源"),
                        dbc.Checklist(
                            id=f"{component_id}-batch-data-sources",
                            options=[
                                {"label": "股票基础数据", "value": "stock_data"},
                                {"label": "技术指标数据", "value": "technical_indicators"},
                                {"label": "分析结果", "value": "analysis_results"},
                                {"label": "对比数据", "value": "comparison_data"}
                            ],
                            value=["stock_data"],
                            inline=False
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("导出格式"),
                        dbc.Checklist(
                            id=f"{component_id}-batch-formats",
                            options=[
                                {"label": "Excel", "value": "excel"},
                                {"label": "CSV", "value": "csv"},
                                {"label": "JSON", "value": "json"},
                                {"label": "PDF", "value": "pdf"}
                            ],
                            value=["excel", "csv"],
                            inline=False
                        )
                    ], width=6)
                ], className="mb-3"),
                
                # 批量配置
                dbc.Row([
                    dbc.Col([
                        dbc.Label("输出目录名"),
                        dbc.Input(
                            id=f"{component_id}-batch-output-dir",
                            placeholder="批量导出_" + datetime.now().strftime("%Y%m%d_%H%M%S"),
                            type="text"
                        )
                    ], width=6),
                    dbc.Col([
                        dbc.Label("压缩方式"),
                        dcc.Dropdown(
                            id=f"{component_id}-batch-compression",
                            options=[
                                {"label": "不压缩", "value": "none"},
                                {"label": "ZIP压缩", "value": "zip"},
                                {"label": "GZIP压缩", "value": "gzip"}
                            ],
                            value="zip",
                            clearable=False
                        )
                    ], width=6)
                ], className="mb-3"),
                
                # 预览
                html.Div(id=f"{component_id}-batch-preview")
            ]),
            dbc.ModalFooter([
                dbc.Button(
                    "取消",
                    id=f"{component_id}-batch-cancel",
                    color="secondary",
                    className="me-2"
                ),
                dbc.Button(
                    [
                        html.I(className="fas fa-layer-group me-2"),
                        "开始批量导出"
                    ],
                    id=f"{component_id}-batch-start",
                    color="primary"
                )
            ])
        ], id=f"{component_id}-batch-modal", size="lg", is_open=False)
    
    def _get_format_icon(self, format: ExportFormat) -> str:
        """获取格式图标"""
        icons = {
            ExportFormat.EXCEL: "file-excel",
            ExportFormat.CSV: "file-csv",
            ExportFormat.JSON: "file-code",
            ExportFormat.PDF: "file-pdf"
        }
        return icons.get(format, "file")
    
    def _get_format_color(self, format: ExportFormat) -> str:
        """获取格式颜色"""
        colors = {
            ExportFormat.EXCEL: "success",
            ExportFormat.CSV: "info",
            ExportFormat.JSON: "warning",
            ExportFormat.PDF: "danger"
        }
        return colors.get(format, "primary")
    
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


# 全局导出组件管理器实例
export_component_manager = ExportComponentManager()


def create_export_toolbar(component_id: str, **kwargs) -> html.Div:
    """
    创建导出工具栏的便捷函数
    
    Args:
        component_id: 组件ID前缀
        **kwargs: 其他参数
        
    Returns:
        导出工具栏组件
    """
    return export_component_manager.create_export_toolbar(component_id, **kwargs)


def create_complete_export_interface(component_id: str, **kwargs) -> html.Div:
    """
    创建完整的导出界面
    
    Args:
        component_id: 组件ID前缀
        **kwargs: 其他参数
        
    Returns:
        完整的导出界面组件
    """
    return html.Div([
        export_component_manager.create_export_toolbar(component_id, **kwargs),
        export_component_manager.create_progress_panel(component_id),
        export_component_manager.create_download_manager(component_id),
        export_component_manager.create_export_modal(component_id, **kwargs),
        export_component_manager.create_batch_export_modal(component_id)
    ])
