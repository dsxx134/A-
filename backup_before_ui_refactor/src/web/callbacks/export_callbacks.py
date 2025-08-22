# -*- coding: utf-8 -*-
"""
导出回调函数 - 处理导出相关的用户交互和数据处理
"""

import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
import pandas as pd
import json

from dash import callback, Input, Output, State, no_update, ctx
import dash_bootstrap_components as dbc
from dash import html

from ...features.data_export import (
    DataExporter, 
    ExportFormat, 
    ExportConfig, 
    ExportResult,
    ExportProgress,
    ExportStatus
)
from ..utils.export_utils import WebDataExporter
from ..components.export_components import ExportComponentManager

logger = logging.getLogger(__name__)

# 全局导出器实例
web_exporter = WebDataExporter()
component_manager = ExportComponentManager()

def register_export_callbacks(app):
    """
    注册所有导出相关的回调函数
    
    Args:
        app: Dash应用实例
    """
    
    @app.callback(
        [Output('export-modal', 'is_open'),
         Output('batch-modal', 'is_open')],
        [Input('advanced-export', 'n_clicks'),
         Input('batch-export', 'n_clicks'),
         Input('modal-close', 'n_clicks'),
         Input('modal-cancel', 'n_clicks'),
         Input('batch-modal-close', 'n_clicks'),
         Input('batch-cancel', 'n_clicks')],
        [State('export-modal', 'is_open'),
         State('batch-modal', 'is_open')]
    )
    def toggle_modals(advanced_clicks, batch_clicks, close_clicks, cancel_clicks,
                     batch_close_clicks, batch_cancel_clicks, 
                     export_modal_open, batch_modal_open):
        """切换模态框显示状态"""
        if not ctx.triggered:
            return False, False
        
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        if button_id == 'advanced-export':
            return True, False
        elif button_id == 'batch-export':
            return False, True
        elif button_id in ['modal-close', 'modal-cancel']:
            return False, batch_modal_open
        elif button_id in ['batch-modal-close', 'batch-cancel']:
            return export_modal_open, False
        
        return export_modal_open, batch_modal_open
    
    @app.callback(
        [Output('progress-panel', 'style'),
         Output('progress-content', 'children')],
        [Input('modal-export', 'n_clicks'),
         Input('progress-interval', 'n_intervals'),
         Input('cancel-export', 'n_clicks'),
         Input('progress-close', 'n_clicks')],
        [State('modal-type', 'value'),
         State('modal-format', 'value'),
         State('modal-filename', 'value'),
         State('modal-max-rows', 'value'),
         State('modal-options', 'value'),
         State('modal-encoding', 'value'),
         State('modal-decimal', 'value'),
         State('current-data', 'data'),
         State('task-id', 'data')]
    )
    def handle_export_process(export_clicks, interval_clicks, cancel_clicks, close_clicks,
                            export_type, export_format, filename, max_rows, options,
                            encoding, decimal_places, current_data, task_id):
        """处理导出过程"""
        if not ctx.triggered:
            return {"display": "none"}, []
        
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # 关闭进度面板
        if button_id == 'progress-close':
            return {"display": "none"}, []
        
        # 取消导出
        if button_id == 'cancel-export' and task_id:
            web_exporter.data_exporter.cancel_export(task_id)
            return {"display": "none"}, []
        
        # 开始导出
        if button_id == 'modal-export' and current_data:
            try:
                # 构建导出配置
                config = ExportConfig(
                    format=ExportFormat(export_format),
                    filename=filename if filename else None,
                    include_charts='include_charts' in (options or []),
                    include_metadata='include_metadata' in (options or []),
                    compress='compress' in (options or []),
                    encoding=encoding or 'utf-8-sig',
                    decimal_places=int(decimal_places) if decimal_places else 4,
                    max_rows=int(max_rows) if max_rows else None
                )
                
                # 转换数据
                data = pd.DataFrame(current_data) if current_data else pd.DataFrame()
                
                # 启动异步导出
                new_task_id = web_exporter.export_data_async(
                    data, export_type, config
                )
                
                # 显示进度面板
                progress_content = create_progress_display(new_task_id, "正在准备导出...")
                return {"display": "block"}, progress_content
                
            except Exception as e:
                logger.error(f"导出启动失败: {e}")
                error_content = create_error_display(str(e))
                return {"display": "block"}, error_content
        
        # 更新进度
        if button_id == 'progress-interval' and task_id:
            progress = web_exporter.get_task_progress(task_id)
            if progress:
                progress_content = create_progress_display(task_id, progress.message, progress.progress, progress.status)
                
                # 如果完成，添加下载链接
                if progress.status == ExportStatus.COMPLETED:
                    result = web_exporter.get_export_result(task_id)
                    if result:
                        download_content = create_download_display(result)
                        progress_content.append(download_content)
                
                return {"display": "block"}, progress_content
        
        return no_update, no_update
    
    @app.callback(
        Output('download-list', 'children'),
        [Input('download-manager-interval', 'n_intervals'),
         Input('clear-downloads', 'n_clicks')],
        [State('download-history', 'data')]
    )
    def update_download_list(interval_clicks, clear_clicks, download_history):
        """更新下载列表"""
        if not ctx.triggered:
            return []
        
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # 清空下载列表
        if button_id == 'clear-downloads':
            return []
        
        # 更新下载列表
        if download_history:
            download_items = []
            for item in download_history:
                download_items.append(create_download_item(item))
            return download_items
        
        return []
    
    @app.callback(
        [Output('batch-preview', 'children'),
         Output('batch-start', 'disabled')],
        [Input('batch-data-sources', 'value'),
         Input('batch-formats', 'value'),
         Input('batch-output-dir', 'value'),
         Input('batch-compression', 'value')]
    )
    def update_batch_preview(data_sources, formats, output_dir, compression):
        """更新批量导出预览"""
        if not data_sources or not formats:
            return [], True
        
        preview_items = []
        
        # 数据源预览
        preview_items.append(
            dbc.Alert([
                html.H6("将要导出的数据："),
                html.Ul([
                    html.Li(component_manager._get_type_label(ds)) 
                    for ds in data_sources
                ])
            ], color="info")
        )
        
        # 格式预览
        preview_items.append(
            dbc.Alert([
                html.H6("导出格式："),
                html.Ul([
                    html.Li(fmt.upper()) 
                    for fmt in formats
                ])
            ], color="success")
        )
        
        # 输出配置预览
        output_name = output_dir or f"批量导出_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        preview_items.append(
            dbc.Alert([
                html.H6("输出配置："),
                html.P(f"目录名: {output_name}"),
                html.P(f"压缩方式: {compression.upper()}")
            ], color="warning")
        )
        
        return preview_items, False
    
    @app.callback(
        Output('export-history-modal', 'is_open'),
        [Input('export-history', 'n_clicks'),
         Input('history-modal-close', 'n_clicks')],
        [State('export-history-modal', 'is_open')]
    )
    def toggle_history_modal(history_clicks, close_clicks, is_open):
        """切换导出历史模态框"""
        if history_clicks or close_clicks:
            return not is_open
        return is_open
    
    @app.callback(
        Output('history-content', 'children'),
        [Input('export-history-modal', 'is_open'),
         Input('refresh-history', 'n_clicks')]
    )
    def update_export_history(is_open, refresh_clicks):
        """更新导出历史"""
        if not is_open:
            return []
        
        try:
            history = web_exporter.data_exporter.get_export_history(limit=20)
            if not history:
                return [dbc.Alert("暂无导出历史", color="info")]
            
            history_items = []
            for record in history:
                history_items.append(create_history_item(record))
            
            return history_items
            
        except Exception as e:
            logger.error(f"获取导出历史失败: {e}")
            return [dbc.Alert(f"获取历史失败: {str(e)}", color="danger")]


def create_progress_display(task_id: str, message: str, progress: float = 0, status: ExportStatus = ExportStatus.PENDING):
    """创建进度显示组件"""
    if status == ExportStatus.PENDING:
        color = "info"
        icon = "clock"
    elif status == ExportStatus.PROCESSING:
        color = "primary"
        icon = "cog fa-spin"
    elif status == ExportStatus.COMPLETED:
        color = "success"
        icon = "check-circle"
    elif status == ExportStatus.FAILED:
        color = "danger"
        icon = "exclamation-triangle"
    else:  # CANCELLED
        color = "warning"
        icon = "times-circle"
    
    return [
        html.Div([
            html.I(className=f"fas fa-{icon} me-2"),
            html.Span(message, className="fw-bold")
        ], className="d-flex align-items-center mb-2"),
        
        dbc.Progress(
            value=progress,
            color=color,
            striped=status == ExportStatus.PROCESSING,
            animated=status == ExportStatus.PROCESSING,
            className="mb-2"
        ),
        
        html.Small([
            f"任务ID: {task_id[:8]}..."
        ], className="text-muted")
    ]


def create_download_display(result: ExportResult):
    """创建下载显示组件"""
    file_size_mb = result.file_size / (1024 * 1024) if result.file_size else 0
    filename = result.metadata.get("filename", "export_file")
    
    return dbc.Card([
        dbc.CardBody([
            html.Div([
                html.H6(filename, className="mb-1"),
                html.Small([
                    f"格式: {result.format.value.upper()} | ",
                    f"大小: {file_size_mb:.2f} MB | ",
                    f"记录数: {result.record_count:,}"
                ], className="text-muted")
            ], className="mb-3"),
            
            dbc.Button(
                [
                    html.I(className="fas fa-download me-2"),
                    "下载文件"
                ],
                color="success",
                size="sm",
                href=f"/download/{result.task_id}",
                external_link=True
            )
        ])
    ], color="success", outline=True, className="mt-2")


def create_error_display(error_message: str):
    """创建错误显示组件"""
    return [
        dbc.Alert([
            html.I(className="fas fa-exclamation-triangle me-2"),
            f"导出失败: {error_message}"
        ], color="danger")
    ]


def create_download_item(download_info: Dict[str, Any]):
    """创建下载项组件"""
    return dbc.ListGroupItem([
        html.Div([
            html.H6(download_info.get("filename", "未知文件"), className="mb-1"),
            html.Small([
                f"导出时间: {download_info.get('export_time', '未知')} | ",
                f"格式: {download_info.get('format', '未知').upper()}"
            ], className="text-muted")
        ], className="d-flex justify-content-between align-items-center"),
        
        html.Div([
            dbc.Button(
                "下载",
                size="sm",
                color="primary",
                outline=True,
                href=download_info.get("download_url", "#"),
                external_link=True,
                className="me-2"
            ),
            dbc.Button(
                "删除",
                size="sm",
                color="danger",
                outline=True
            )
        ], className="mt-2")
    ])


def create_history_item(history_record):
    """创建历史记录项组件"""
    return dbc.ListGroupItem([
        html.Div([
            html.H6(history_record.filename, className="mb-1"),
            html.Small([
                f"导出时间: {history_record.export_time.strftime('%Y-%m-%d %H:%M:%S')} | ",
                f"格式: {history_record.format.value.upper()} | ",
                f"大小: {history_record.file_size / (1024 * 1024):.2f} MB"
            ], className="text-muted")
        ])
    ])


# 快速导出回调函数
def register_quick_export_callbacks(app, component_id: str):
    """
    注册快速导出回调函数
    
    Args:
        app: Dash应用实例
        component_id: 组件ID前缀
    """
    
    @app.callback(
        Output(f'{component_id}-quick-export-result', 'children'),
        [Input(f'{component_id}-quick-excel', 'n_clicks'),
         Input(f'{component_id}-quick-csv', 'n_clicks'),
         Input(f'{component_id}-quick-json', 'n_clicks'),
         Input(f'{component_id}-quick-pdf', 'n_clicks')],
        [State(f'{component_id}-current-data', 'data')]
    )
    def handle_quick_export(excel_clicks, csv_clicks, json_clicks, pdf_clicks, current_data):
        """处理快速导出"""
        if not ctx.triggered or not current_data:
            return no_update
        
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # 确定导出格式
        if 'excel' in button_id:
            export_format = ExportFormat.EXCEL
        elif 'csv' in button_id:
            export_format = ExportFormat.CSV
        elif 'json' in button_id:
            export_format = ExportFormat.JSON
        elif 'pdf' in button_id:
            export_format = ExportFormat.PDF
        else:
            return no_update
        
        try:
            # 使用默认配置进行快速导出
            config = ExportConfig(format=export_format)
            data = pd.DataFrame(current_data)
            
            # 启动导出
            task_id = web_exporter.export_data_async(data, "stock_data", config)
            
            return dbc.Alert(
                f"正在导出 {export_format.value.upper()} 格式文件，任务ID: {task_id[:8]}...",
                color="info",
                dismissable=True
            )
            
        except Exception as e:
            logger.error(f"快速导出失败: {e}")
            return dbc.Alert(
                f"导出失败: {str(e)}",
                color="danger",
                dismissable=True
            )
