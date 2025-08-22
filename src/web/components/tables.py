# -*- coding: utf-8 -*-
"""
表格组件 - 各种数据表格组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc, dash_table
import pandas as pd

logger = logging.getLogger(__name__)

class TableComponents:
    """表格组件管理器"""
    
    def __init__(self):
        """初始化表格组件管理器"""
        self.logger = logger
        
    def create_data_table(
        self,
        data: Union[pd.DataFrame, List[Dict]],
        columns: Optional[List[Dict]] = None,
        page_size: int = 10,
        sortable: bool = True,
        filterable: bool = True,
        selectable: bool = False,
        className: str = ""
    ) -> dash_table.DataTable:
        """
        创建数据表格
        
        Args:
            data: 数据源
            columns: 列配置
            page_size: 每页显示行数
            sortable: 是否可排序
            filterable: 是否可筛选
            selectable: 是否可选择
            className: 额外CSS类名
            
        Returns:
            数据表格组件
        """
        # 处理数据
        if isinstance(data, pd.DataFrame):
            records = data.to_dict('records')
            if columns is None:
                columns = [{"name": col, "id": col} for col in data.columns]
        else:
            records = data
            if columns is None and records:
                columns = [{"name": key, "id": key} for key in records[0].keys()]
        
        # 表格配置
        table_props = {
            "data": records,
            "columns": columns,
            "page_size": page_size,
            "style_table": {"overflowX": "auto"},
            "style_cell": {
                "textAlign": "left",
                "padding": "10px",
                "fontFamily": "Inter, sans-serif"
            },
            "style_header": {
                "backgroundColor": "#f8f9fa",
                "fontWeight": "bold",
                "border": "1px solid #dee2e6"
            },
            "style_data": {
                "border": "1px solid #dee2e6"
            },
            "className": f"data-table {className}"
        }
        
        # 可选功能
        if sortable:
            table_props["sort_action"] = "native"
        
        if filterable:
            table_props["filter_action"] = "native"
        
        if selectable:
            table_props["row_selectable"] = "multi"
        
        return dash_table.DataTable(**table_props)
    
    def create_sortable_table(
        self,
        data: List[Dict],
        headers: List[str],
        sortable_columns: Optional[List[str]] = None,
        className: str = ""
    ) -> dbc.Table:
        """
        创建可排序表格
        
        Args:
            data: 表格数据
            headers: 表头列表
            sortable_columns: 可排序的列
            className: 额外CSS类名
            
        Returns:
            可排序表格组件
        """
        if sortable_columns is None:
            sortable_columns = headers
        
        # 创建表头
        header_cells = []
        for header in headers:
            if header in sortable_columns:
                header_cells.append(
                    html.Th([
                        header,
                        html.I(className="fas fa-sort ms-2 text-muted")
                    ], className="sortable-header", **{"data-column": header})
                )
            else:
                header_cells.append(html.Th(header))
        
        table_header = html.Thead(html.Tr(header_cells))
        
        # 创建表格行
        table_rows = []
        for row_data in data:
            cells = []
            for header in headers:
                cells.append(html.Td(str(row_data.get(header, ""))))
            table_rows.append(html.Tr(cells))
        
        table_body = html.Tbody(table_rows)
        
        return dbc.Table(
            [table_header, table_body],
            striped=True,
            bordered=True,
            hover=True,
            responsive=True,
            className=f"sortable-table {className}"
        )
    
    def create_stock_table(
        self,
        stocks: List[Dict],
        show_columns: Optional[List[str]] = None,
        className: str = ""
    ) -> dbc.Table:
        """
        创建股票表格
        
        Args:
            stocks: 股票数据列表
            show_columns: 显示的列
            className: 额外CSS类名
            
        Returns:
            股票表格组件
        """
        if show_columns is None:
            show_columns = ["code", "name", "price", "change", "change_pct", "volume"]
        
        column_config = {
            "code": {"name": "代码", "width": "80px"},
            "name": {"name": "名称", "width": "120px"},
            "price": {"name": "价格", "width": "80px", "format": "¥{:.2f}"},
            "change": {"name": "涨跌", "width": "80px", "format": "{:+.2f}"},
            "change_pct": {"name": "涨跌幅", "width": "80px", "format": "{:+.2f}%"},
            "volume": {"name": "成交量", "width": "100px"},
            "turnover": {"name": "成交额", "width": "100px"}
        }
        
        # 创建表头
        header_cells = []
        for col in show_columns:
            config = column_config.get(col, {"name": col})
            header_cells.append(html.Th(config["name"]))
        
        table_header = html.Thead(html.Tr(header_cells))
        
        # 创建表格行
        table_rows = []
        for stock in stocks:
            cells = []
            for col in show_columns:
                value = stock.get(col, "")
                config = column_config.get(col, {})
                
                # 格式化数值
                if "format" in config and isinstance(value, (int, float)):
                    formatted_value = config["format"].format(value)
                else:
                    formatted_value = str(value)
                
                # 特殊样式处理
                cell_class = ""
                if col in ["change", "change_pct"] and isinstance(value, (int, float)):
                    cell_class = "text-success" if value >= 0 else "text-danger"
                
                cells.append(html.Td(formatted_value, className=cell_class))
            
            table_rows.append(html.Tr(cells))
        
        table_body = html.Tbody(table_rows)
        
        return dbc.Table(
            [table_header, table_body],
            striped=True,
            bordered=True,
            hover=True,
            responsive=True,
            className=f"stock-table {className}"
        )
    
    def create_comparison_table(
        self,
        items: List[Dict],
        comparison_fields: List[str],
        labels: Optional[Dict[str, str]] = None,
        className: str = ""
    ) -> dbc.Table:
        """
        创建对比表格
        
        Args:
            items: 对比项目列表
            comparison_fields: 对比字段
            labels: 字段标签映射
            className: 额外CSS类名
            
        Returns:
            对比表格组件
        """
        if labels is None:
            labels = {field: field for field in comparison_fields}
        
        # 创建表头
        header_cells = [html.Th("项目")]
        for item in items:
            header_cells.append(html.Th(item.get("name", "未知")))
        
        table_header = html.Thead(html.Tr(header_cells))
        
        # 创建表格行
        table_rows = []
        for field in comparison_fields:
            cells = [html.Td(labels.get(field, field), className="fw-bold")]
            
            for item in items:
                value = item.get(field, "")
                cells.append(html.Td(str(value)))
            
            table_rows.append(html.Tr(cells))
        
        table_body = html.Tbody(table_rows)
        
        return dbc.Table(
            [table_header, table_body],
            striped=True,
            bordered=True,
            hover=True,
            responsive=True,
            className=f"comparison-table {className}"
        )
    
    def create_ranking_table(
        self,
        items: List[Dict],
        rank_field: str,
        display_fields: List[str],
        ascending: bool = False,
        show_rank: bool = True,
        className: str = ""
    ) -> dbc.Table:
        """
        创建排行榜表格
        
        Args:
            items: 排行项目列表
            rank_field: 排序字段
            display_fields: 显示字段
            ascending: 是否升序
            show_rank: 是否显示排名
            className: 额外CSS类名
            
        Returns:
            排行榜表格组件
        """
        # 排序数据
        sorted_items = sorted(
            items,
            key=lambda x: x.get(rank_field, 0),
            reverse=not ascending
        )
        
        # 创建表头
        header_cells = []
        if show_rank:
            header_cells.append(html.Th("排名", style={"width": "60px"}))
        
        for field in display_fields:
            header_cells.append(html.Th(field))
        
        table_header = html.Thead(html.Tr(header_cells))
        
        # 创建表格行
        table_rows = []
        for i, item in enumerate(sorted_items):
            cells = []
            
            # 排名
            if show_rank:
                rank_badge_color = "primary"
                if i < 3:
                    rank_badge_color = ["warning", "secondary", "dark"][i]
                
                cells.append(
                    html.Td([
                        dbc.Badge(
                            str(i + 1),
                            color=rank_badge_color,
                            className="rank-badge"
                        )
                    ])
                )
            
            # 数据字段
            for field in display_fields:
                value = item.get(field, "")
                cells.append(html.Td(str(value)))
            
            table_rows.append(html.Tr(cells))
        
        table_body = html.Tbody(table_rows)
        
        return dbc.Table(
            [table_header, table_body],
            striped=True,
            bordered=True,
            hover=True,
            responsive=True,
            className=f"ranking-table {className}"
        )

# 创建全局实例
table_components = TableComponents()

# 导出便捷函数和类
DataTable = table_components.create_data_table
SortableTable = table_components.create_sortable_table

def create_data_table(*args, **kwargs):
    """创建数据表格的便捷函数"""
    return table_components.create_data_table(*args, **kwargs)

def create_sortable_table(*args, **kwargs):
    """创建可排序表格的便捷函数"""
    return table_components.create_sortable_table(*args, **kwargs)

def create_stock_table(*args, **kwargs):
    """创建股票表格的便捷函数"""
    return table_components.create_stock_table(*args, **kwargs)

def create_comparison_table(*args, **kwargs):
    """创建对比表格的便捷函数"""
    return table_components.create_comparison_table(*args, **kwargs)

def create_ranking_table(*args, **kwargs):
    """创建排行榜表格的便捷函数"""
    return table_components.create_ranking_table(*args, **kwargs)
