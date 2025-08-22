# -*- coding: utf-8 -*-
"""
指标组件 - 各种指标显示组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class IndicatorComponents:
    """指标组件管理器"""
    
    def __init__(self):
        """初始化指标组件管理器"""
        self.logger = logger
        
    def create_metric_card(
        self,
        title: str,
        value: Union[str, int, float],
        subtitle: str = "",
        icon: str = "",
        color: str = "primary",
        trend: Optional[Dict] = None,
        className: str = ""
    ) -> dbc.Card:
        """
        创建指标卡片
        
        Args:
            title: 指标标题
            value: 指标值
            subtitle: 副标题
            icon: 图标
            color: 颜色主题
            trend: 趋势信息
            className: 额外CSS类名
            
        Returns:
            指标卡片组件
        """
        card_body = []
        
        # 图标和标题
        header = []
        if icon:
            header.append(html.I(className=f"{icon} text-{color} me-2"))
        header.append(html.H6(title, className="card-title text-muted mb-0"))
        
        card_body.append(
            html.Div(header, className="d-flex align-items-center mb-2")
        )
        
        # 主要数值
        card_body.append(
            html.H3(str(value), className=f"text-{color} mb-1")
        )
        
        # 副标题
        if subtitle:
            card_body.append(
                html.P(subtitle, className="text-muted small mb-2")
            )
        
        # 趋势信息
        if trend:
            trend_color = "success" if trend.get("direction") == "up" else "danger"
            trend_icon = "fa-arrow-up" if trend.get("direction") == "up" else "fa-arrow-down"
            
            card_body.append(
                html.Div([
                    html.I(className=f"fas {trend_icon} me-1"),
                    html.Span(f"{trend.get('value', 0):+.1f}%"),
                    html.Small(f" {trend.get('label', '')}", className="text-muted ms-1")
                ], className=f"text-{trend_color} small")
            )
        
        return dbc.Card(
            dbc.CardBody(card_body),
            className=f"metric-card border-0 shadow-sm {className}"
        )
    
    def create_progress_indicator(
        self,
        label: str,
        value: float,
        max_value: float = 100,
        color: str = "primary",
        show_percentage: bool = True,
        striped: bool = False,
        animated: bool = False,
        className: str = ""
    ) -> html.Div:
        """
        创建进度指示器
        
        Args:
            label: 标签
            value: 当前值
            max_value: 最大值
            color: 颜色主题
            show_percentage: 是否显示百分比
            striped: 是否显示条纹
            animated: 是否动画
            className: 额外CSS类名
            
        Returns:
            进度指示器组件
        """
        percentage = (value / max_value) * 100 if max_value > 0 else 0
        
        components = []
        
        # 标签和数值
        label_row = []
        label_row.append(html.Span(label))
        if show_percentage:
            label_row.append(html.Span(f"{percentage:.1f}%", className="ms-auto"))
        
        components.append(
            html.Div(label_row, className="d-flex justify-content-between mb-1")
        )
        
        # 进度条
        components.append(
            dbc.Progress(
                value=percentage,
                color=color,
                striped=striped,
                animated=animated,
                className="mb-2"
            )
        )
        
        return html.Div(
            components,
            className=f"progress-indicator {className}"
        )
    
    def create_gauge_indicator(
        self,
        title: str,
        value: float,
        min_value: float = 0,
        max_value: float = 100,
        thresholds: Optional[List[Dict]] = None,
        unit: str = "",
        className: str = ""
    ) -> html.Div:
        """
        创建仪表盘指示器
        
        Args:
            title: 标题
            value: 当前值
            min_value: 最小值
            max_value: 最大值
            thresholds: 阈值配置
            unit: 单位
            className: 额外CSS类名
            
        Returns:
            仪表盘指示器组件
        """
        if thresholds is None:
            thresholds = [
                {"min": 0, "max": 30, "color": "danger"},
                {"min": 30, "max": 70, "color": "warning"},
                {"min": 70, "max": 100, "color": "success"}
            ]
        
        # 确定当前值的颜色
        current_color = "primary"
        for threshold in thresholds:
            if threshold["min"] <= value <= threshold["max"]:
                current_color = threshold["color"]
                break
        
        # 计算角度（半圆仪表盘）
        percentage = (value - min_value) / (max_value - min_value) * 100
        angle = (percentage / 100) * 180  # 0-180度
        
        return html.Div([
            html.H6(title, className="text-center mb-3"),
            html.Div([
                # 仪表盘背景
                html.Div(className="gauge-background"),
                # 指针
                html.Div(
                    className="gauge-needle",
                    style={"transform": f"rotate({angle}deg)"}
                ),
                # 中心点
                html.Div(className="gauge-center")
            ], className="gauge-container"),
            html.Div([
                html.H4(f"{value:.1f}", className=f"text-{current_color} mb-0"),
                html.Small(unit, className="text-muted")
            ], className="text-center mt-3")
        ], className=f"gauge-indicator {className}")
    
    def create_status_indicator(
        self,
        status: str,
        label: str = "",
        size: str = "md",
        className: str = ""
    ) -> html.Div:
        """
        创建状态指示器
        
        Args:
            status: 状态 (success, warning, danger, info)
            label: 标签文字
            size: 大小 (sm, md, lg)
            className: 额外CSS类名
            
        Returns:
            状态指示器组件
        """
        status_config = {
            "success": {"color": "success", "icon": "fa-check-circle"},
            "warning": {"color": "warning", "icon": "fa-exclamation-triangle"},
            "danger": {"color": "danger", "icon": "fa-times-circle"},
            "info": {"color": "info", "icon": "fa-info-circle"},
            "loading": {"color": "primary", "icon": "fa-spinner fa-spin"}
        }
        
        config = status_config.get(status, status_config["info"])
        
        size_classes = {
            "sm": "fa-sm",
            "md": "",
            "lg": "fa-lg"
        }
        
        icon_class = f"fas {config['icon']} {size_classes.get(size, '')}"
        
        components = [
            html.I(className=f"{icon_class} text-{config['color']} me-2")
        ]
        
        if label:
            components.append(html.Span(label))
        
        return html.Div(
            components,
            className=f"status-indicator status-{status} {className}"
        )
    
    def create_kpi_grid(
        self,
        kpis: List[Dict[str, Any]],
        columns: int = 4,
        className: str = ""
    ) -> html.Div:
        """
        创建KPI网格
        
        Args:
            kpis: KPI列表
            columns: 列数
            className: 额外CSS类名
            
        Returns:
            KPI网格组件
        """
        col_width = 12 // columns
        rows = []
        
        for i in range(0, len(kpis), columns):
            row_kpis = kpis[i:i + columns]
            cols = []
            
            for kpi in row_kpis:
                cols.append(
                    dbc.Col([
                        self.create_metric_card(
                            title=kpi.get("title", ""),
                            value=kpi.get("value", ""),
                            subtitle=kpi.get("subtitle", ""),
                            icon=kpi.get("icon", ""),
                            color=kpi.get("color", "primary"),
                            trend=kpi.get("trend")
                        )
                    ], width=col_width)
                )
            
            rows.append(
                dbc.Row(cols, className="g-3 mb-3")
            )
        
        return html.Div(
            rows,
            className=f"kpi-grid {className}"
        )

# 创建全局实例
indicator_components = IndicatorComponents()

# 导出便捷函数和类
MetricCard = indicator_components.create_metric_card
ProgressIndicator = indicator_components.create_progress_indicator

def create_metric_card(*args, **kwargs):
    """创建指标卡片的便捷函数"""
    return indicator_components.create_metric_card(*args, **kwargs)

def create_progress_indicator(*args, **kwargs):
    """创建进度指示器的便捷函数"""
    return indicator_components.create_progress_indicator(*args, **kwargs)

def create_gauge_indicator(*args, **kwargs):
    """创建仪表盘指示器的便捷函数"""
    return indicator_components.create_gauge_indicator(*args, **kwargs)

def create_status_indicator(*args, **kwargs):
    """创建状态指示器的便捷函数"""
    return indicator_components.create_status_indicator(*args, **kwargs)

def create_kpi_grid(*args, **kwargs):
    """创建KPI网格的便捷函数"""
    return indicator_components.create_kpi_grid(*args, **kwargs)
