# -*- coding: utf-8 -*-
"""
控制组件 - 用户交互控制组件
提供股票选择器、日期选择器、参数配置等控制组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc

logger = logging.getLogger(__name__)

class ControlComponents:
    """控制组件管理器"""
    
    def __init__(self):
        """初始化控制组件"""
        pass

class StockSelector:
    """股票选择器组件"""
    
    def __init__(self, component_id: str = "stock-selector"):
        """
        初始化股票选择器
        
        Args:
            component_id: 组件ID
        """
        self.component_id = component_id
    
    def create_stock_input(
        self,
        placeholder: str = "请输入股票代码或名称",
        value: str = "",
        className: str = ""
    ) -> dbc.InputGroup:
        """
        创建股票输入框
        
        Args:
            placeholder: 占位符文本
            value: 默认值
            className: CSS类名
            
        Returns:
            股票输入组件
        """
        return dbc.InputGroup([
            dbc.InputGroupText([
                html.I(className="fas fa-search")
            ]),
            dbc.Input(
                id=f"{self.component_id}-input",
                type="text",
                placeholder=placeholder,
                value=value,
                className="stock-input"
            ),
            dbc.Button(
                "搜索",
                id=f"{self.component_id}-search-btn",
                color="primary",
                outline=True
            )
        ], className=f"stock-selector {className}".strip())
    
    def create_stock_dropdown(
        self,
        options: List[Dict[str, str]] = None,
        value: str = "",
        placeholder: str = "选择股票",
        multi: bool = False,
        searchable: bool = True,
        className: str = ""
    ) -> dcc.Dropdown:
        """
        创建股票下拉选择器
        
        Args:
            options: 选项列表
            value: 默认值
            placeholder: 占位符文本
            multi: 是否多选
            searchable: 是否可搜索
            className: CSS类名
            
        Returns:
            股票下拉选择器
        """
        if options is None:
            options = [
                {"label": "平安银行 (000001)", "value": "000001"},
                {"label": "万科A (000002)", "value": "000002"},
                {"label": "招商银行 (600036)", "value": "600036"},
                {"label": "贵州茅台 (600519)", "value": "600519"},
                {"label": "五粮液 (000858)", "value": "000858"}
            ]
        
        return dcc.Dropdown(
            id=f"{self.component_id}-dropdown",
            options=options,
            value=value,
            placeholder=placeholder,
            multi=multi,
            searchable=searchable,
            className=f"stock-dropdown {className}".strip(),
            style={"minWidth": "200px"}
        )
    
    def create_stock_list_selector(
        self,
        stocks: List[Dict[str, Any]] = None,
        selected_stocks: List[str] = None,
        max_selections: int = 10,
        className: str = ""
    ) -> html.Div:
        """
        创建股票列表选择器
        
        Args:
            stocks: 股票列表
            selected_stocks: 已选择的股票
            max_selections: 最大选择数量
            className: CSS类名
            
        Returns:
            股票列表选择器组件
        """
        if stocks is None:
            stocks = [
                {"symbol": "000001", "name": "平安银行", "sector": "银行"},
                {"symbol": "000002", "name": "万科A", "sector": "房地产"},
                {"symbol": "600036", "name": "招商银行", "sector": "银行"},
                {"symbol": "600519", "name": "贵州茅台", "sector": "食品饮料"},
                {"symbol": "000858", "name": "五粮液", "sector": "食品饮料"}
            ]
        
        if selected_stocks is None:
            selected_stocks = []
        
        # 创建股票项
        stock_items = []
        for stock in stocks:
            is_selected = stock["symbol"] in selected_stocks
            
            stock_item = dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.H6(stock["name"], className="mb-1"),
                            html.Small(f"{stock['symbol']} | {stock.get('sector', '')}", 
                                     className="text-muted")
                        ], width=8),
                        dbc.Col([
                            dbc.Checkbox(
                                id=f"{self.component_id}-check-{stock['symbol']}",
                                value=is_selected,
                                className="stock-checkbox"
                            )
                        ], width=4, className="text-end")
                    ], align="center")
                ])
            ], className=f"stock-item {'selected' if is_selected else ''} mb-2")
            
            stock_items.append(stock_item)
        
        return html.Div([
            html.Div([
                html.H6(f"选择股票 (最多{max_selections}只)", className="mb-3"),
                html.Div(id=f"{self.component_id}-selected-count", 
                        children=f"已选择: {len(selected_stocks)}/{max_selections}",
                        className="text-muted mb-3")
            ]),
            html.Div(
                stock_items,
                className="stock-list-container",
                style={"maxHeight": "400px", "overflowY": "auto"}
            )
        ], className=f"stock-list-selector {className}".strip())

class DateRangePicker:
    """日期范围选择器组件"""
    
    def __init__(self, component_id: str = "date-range-picker"):
        """
        初始化日期范围选择器
        
        Args:
            component_id: 组件ID
        """
        self.component_id = component_id
    
    def create_date_picker(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        display_format: str = "YYYY-MM-DD",
        className: str = ""
    ) -> dcc.DatePickerRange:
        """
        创建日期范围选择器
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            display_format: 显示格式
            className: CSS类名
            
        Returns:
            日期范围选择器
        """
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            start_date = end_date - timedelta(days=365)
        
        return dcc.DatePickerRange(
            id=f"{self.component_id}-range",
            start_date=start_date,
            end_date=end_date,
            display_format=display_format,
            style={"width": "100%"},
            className=f"date-range-picker {className}".strip()
        )
    
    def create_quick_date_buttons(
        self,
        className: str = ""
    ) -> dbc.ButtonGroup:
        """
        创建快速日期选择按钮
        
        Args:
            className: CSS类名
            
        Returns:
            快速日期按钮组
        """
        return dbc.ButtonGroup([
            dbc.Button("1周", id=f"{self.component_id}-1w", size="sm", outline=True),
            dbc.Button("1月", id=f"{self.component_id}-1m", size="sm", outline=True),
            dbc.Button("3月", id=f"{self.component_id}-3m", size="sm", outline=True),
            dbc.Button("6月", id=f"{self.component_id}-6m", size="sm", outline=True),
            dbc.Button("1年", id=f"{self.component_id}-1y", size="sm", outline=True),
            dbc.Button("3年", id=f"{self.component_id}-3y", size="sm", outline=True)
        ], className=f"quick-date-buttons {className}".strip())
    
    def create_period_selector(
        self,
        periods: List[Dict[str, str]] = None,
        value: str = "daily",
        className: str = ""
    ) -> dbc.RadioItems:
        """
        创建周期选择器
        
        Args:
            periods: 周期选项
            value: 默认值
            className: CSS类名
            
        Returns:
            周期选择器
        """
        if periods is None:
            periods = [
                {"label": "日线", "value": "daily"},
                {"label": "周线", "value": "weekly"},
                {"label": "月线", "value": "monthly"}
            ]
        
        return dbc.RadioItems(
            id=f"{self.component_id}-period",
            options=periods,
            value=value,
            inline=True,
            className=f"period-selector {className}".strip()
        )

class ParameterControls:
    """参数控制组件"""
    
    def __init__(self, component_id: str = "parameter-controls"):
        """
        初始化参数控制组件
        
        Args:
            component_id: 组件ID
        """
        self.component_id = component_id
    
    def create_slider_control(
        self,
        label: str,
        min_value: float,
        max_value: float,
        value: float,
        step: float = 1,
        marks: Dict[float, str] = None,
        tooltip: str = "",
        className: str = ""
    ) -> html.Div:
        """
        创建滑块控制器
        
        Args:
            label: 标签
            min_value: 最小值
            max_value: 最大值
            value: 默认值
            step: 步长
            marks: 标记
            tooltip: 提示信息
            className: CSS类名
            
        Returns:
            滑块控制器组件
        """
        slider_id = f"{self.component_id}-slider-{label.lower().replace(' ', '-')}"
        
        return html.Div([
            html.Label([
                label,
                html.I(
                    className="fas fa-question-circle ms-1",
                    title=tooltip
                ) if tooltip else None
            ], className="form-label"),
            dcc.Slider(
                id=slider_id,
                min=min_value,
                max=max_value,
                value=value,
                step=step,
                marks=marks,
                tooltip={"placement": "bottom", "always_visible": True},
                className="parameter-slider"
            )
        ], className=f"slider-control {className}".strip())
    
    def create_input_control(
        self,
        label: str,
        value: Union[str, int, float],
        input_type: str = "number",
        placeholder: str = "",
        tooltip: str = "",
        className: str = ""
    ) -> html.Div:
        """
        创建输入控制器
        
        Args:
            label: 标签
            value: 默认值
            input_type: 输入类型
            placeholder: 占位符
            tooltip: 提示信息
            className: CSS类名
            
        Returns:
            输入控制器组件
        """
        input_id = f"{self.component_id}-input-{label.lower().replace(' ', '-')}"
        
        return html.Div([
            html.Label([
                label,
                html.I(
                    className="fas fa-question-circle ms-1",
                    title=tooltip
                ) if tooltip else None
            ], className="form-label"),
            dbc.Input(
                id=input_id,
                type=input_type,
                value=value,
                placeholder=placeholder,
                className="parameter-input"
            )
        ], className=f"input-control {className}".strip())
    
    def create_switch_control(
        self,
        label: str,
        value: bool = False,
        tooltip: str = "",
        className: str = ""
    ) -> html.Div:
        """
        创建开关控制器
        
        Args:
            label: 标签
            value: 默认值
            tooltip: 提示信息
            className: CSS类名
            
        Returns:
            开关控制器组件
        """
        switch_id = f"{self.component_id}-switch-{label.lower().replace(' ', '-')}"
        
        return html.Div([
            dbc.Switch(
                id=switch_id,
                label=label,
                value=value,
                className="parameter-switch"
            ),
            html.Small(tooltip, className="text-muted") if tooltip else None
        ], className=f"switch-control {className}".strip())
    
    def create_select_control(
        self,
        label: str,
        options: List[Dict[str, str]],
        value: str = "",
        multi: bool = False,
        tooltip: str = "",
        className: str = ""
    ) -> html.Div:
        """
        创建选择控制器
        
        Args:
            label: 标签
            options: 选项列表
            value: 默认值
            multi: 是否多选
            tooltip: 提示信息
            className: CSS类名
            
        Returns:
            选择控制器组件
        """
        select_id = f"{self.component_id}-select-{label.lower().replace(' ', '-')}"
        
        return html.Div([
            html.Label([
                label,
                html.I(
                    className="fas fa-question-circle ms-1",
                    title=tooltip
                ) if tooltip else None
            ], className="form-label"),
            dcc.Dropdown(
                id=select_id,
                options=options,
                value=value,
                multi=multi,
                className="parameter-select"
            )
        ], className=f"select-control {className}".strip())

class AlertControls:
    """预警控制组件"""
    
    def __init__(self, component_id: str = "alert-controls"):
        """
        初始化预警控制组件
        
        Args:
            component_id: 组件ID
        """
        self.component_id = component_id
    
    def create_alert_form(
        self,
        alert_types: List[Dict[str, str]] = None,
        className: str = ""
    ) -> dbc.Form:
        """
        创建预警设置表单
        
        Args:
            alert_types: 预警类型选项
            className: CSS类名
            
        Returns:
            预警设置表单
        """
        if alert_types is None:
            alert_types = [
                {"label": "价格上涨", "value": "price_up"},
                {"label": "价格下跌", "value": "price_down"},
                {"label": "成交量放大", "value": "volume_high"},
                {"label": "涨跌停", "value": "change_limit"}
            ]
        
        return dbc.Form([
            dbc.Row([
                dbc.Col([
                    html.Label("股票代码", className="form-label"),
                    dbc.Input(
                        id=f"{self.component_id}-symbol",
                        type="text",
                        placeholder="请输入股票代码"
                    )
                ], width=6),
                dbc.Col([
                    html.Label("预警类型", className="form-label"),
                    dcc.Dropdown(
                        id=f"{self.component_id}-type",
                        options=alert_types,
                        placeholder="选择预警类型"
                    )
                ], width=6)
            ], className="mb-3"),
            dbc.Row([
                dbc.Col([
                    html.Label("阈值", className="form-label"),
                    dbc.Input(
                        id=f"{self.component_id}-threshold",
                        type="number",
                        placeholder="请输入阈值"
                    )
                ], width=6),
                dbc.Col([
                    html.Label("描述", className="form-label"),
                    dbc.Input(
                        id=f"{self.component_id}-description",
                        type="text",
                        placeholder="预警描述（可选）"
                    )
                ], width=6)
            ], className="mb-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Switch(
                        id=f"{self.component_id}-enabled",
                        label="启用预警",
                        value=True
                    )
                ], width=6),
                dbc.Col([
                    dbc.Button(
                        "添加预警",
                        id=f"{self.component_id}-add-btn",
                        color="primary",
                        className="w-100"
                    )
                ], width=6)
            ])
        ], className=f"alert-form {className}".strip())
    
    def create_alert_list(
        self,
        alerts: List[Dict[str, Any]] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建预警列表
        
        Args:
            alerts: 预警列表
            className: CSS类名
            
        Returns:
            预警列表组件
        """
        if not alerts:
            return html.Div([
                html.I(className="fas fa-bell-slash fa-2x text-muted mb-2"),
                html.P("暂无预警设置", className="text-muted")
            ], className="text-center py-4")
        
        alert_items = []
        for i, alert in enumerate(alerts):
            alert_item = dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.H6(f"{alert.get('symbol', '')} - {alert.get('type', '')}", 
                                   className="mb-1"),
                            html.Small(f"阈值: {alert.get('threshold', '')}", 
                                     className="text-muted")
                        ], width=8),
                        dbc.Col([
                            dbc.Switch(
                                id=f"{self.component_id}-toggle-{i}",
                                value=alert.get("enabled", True),
                                size="sm"
                            ),
                            dbc.Button(
                                html.I(className="fas fa-trash"),
                                id=f"{self.component_id}-delete-{i}",
                                color="danger",
                                size="sm",
                                outline=True,
                                className="ms-2"
                            )
                        ], width=4, className="text-end")
                    ], align="center")
                ])
            ], className="alert-item mb-2")
            
            alert_items.append(alert_item)
        
        return html.Div(alert_items, className=f"alert-list {className}".strip())
