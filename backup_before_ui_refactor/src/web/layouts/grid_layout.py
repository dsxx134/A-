# -*- coding: utf-8 -*-
"""
网格布局系统 - 提供灵活的网格布局组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html

logger = logging.getLogger(__name__)

class GridLayout:
    """网格布局管理器"""
    
    def __init__(self):
        """初始化网格布局管理器"""
        self.logger = logger
        
    def create_responsive_grid(
        self,
        items: List[Dict[str, Any]],
        columns: Dict[str, int] = None,
        gap: str = "3",
        className: str = ""
    ) -> html.Div:
        """
        创建响应式网格布局
        
        Args:
            items: 网格项目列表
            columns: 不同屏幕尺寸的列数配置 {"xs": 1, "sm": 2, "md": 3, "lg": 4}
            gap: 间距
            className: 额外CSS类名
            
        Returns:
            响应式网格布局
        """
        if columns is None:
            columns = {"xs": 1, "sm": 2, "md": 3, "lg": 4}
        
        # 计算列宽
        col_props = {}
        for breakpoint, cols in columns.items():
            col_props[breakpoint] = 12 // cols
        
        rows = []
        max_cols = max(columns.values())
        
        for i in range(0, len(items), max_cols):
            row_items = items[i:i + max_cols]
            cols = []
            
            for item in row_items:
                cols.append(
                    dbc.Col(
                        item.get("content", ""),
                        className=item.get("className", ""),
                        **col_props
                    )
                )
            
            rows.append(
                dbc.Row(cols, className=f"g-{gap}")
            )
        
        return html.Div(
            rows,
            className=f"responsive-grid {className}"
        )
    
    def create_masonry_grid(
        self,
        items: List[Dict[str, Any]],
        columns: int = 3,
        className: str = ""
    ) -> html.Div:
        """
        创建瀑布流网格布局
        
        Args:
            items: 网格项目列表
            columns: 列数
            className: 额外CSS类名
            
        Returns:
            瀑布流网格布局
        """
        # 创建列容器
        column_containers = [[] for _ in range(columns)]
        
        # 分配项目到不同列
        for i, item in enumerate(items):
            column_index = i % columns
            column_containers[column_index].append(item.get("content", ""))
        
        # 创建列
        cols = []
        for container in column_containers:
            cols.append(
                dbc.Col(
                    html.Div(container, className="masonry-column"),
                    width=12 // columns
                )
            )
        
        return html.Div([
            dbc.Row(cols, className="g-3")
        ], className=f"masonry-grid {className}")
    
    def create_dashboard_grid(
        self,
        widgets: List[Dict[str, Any]],
        layout_config: Optional[Dict] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建仪表板网格布局
        
        Args:
            widgets: 小部件列表，每个包含 content, size, position 等信息
            layout_config: 布局配置
            className: 额外CSS类名
            
        Returns:
            仪表板网格布局
        """
        if layout_config is None:
            layout_config = {"columns": 12, "row_height": 100}
        
        grid_items = []
        
        for widget in widgets:
            size = widget.get("size", {"width": 6, "height": 2})
            position = widget.get("position", {"x": 0, "y": 0})
            content = widget.get("content", "")
            
            # 计算网格项目样式
            grid_style = {
                "gridColumn": f"span {size.get('width', 6)}",
                "gridRow": f"span {size.get('height', 2)}",
                "minHeight": f"{size.get('height', 2) * layout_config['row_height']}px"
            }
            
            grid_items.append(
                html.Div(
                    content,
                    className="dashboard-widget",
                    style=grid_style
                )
            )
        
        return html.Div(
            grid_items,
            className=f"dashboard-grid {className}",
            style={
                "display": "grid",
                "gridTemplateColumns": f"repeat({layout_config['columns']}, 1fr)",
                "gap": "1rem",
                "gridAutoRows": f"{layout_config['row_height']}px"
            }
        )
    
    def create_card_grid(
        self,
        cards: List[Dict[str, Any]],
        columns: int = 3,
        equal_height: bool = True,
        gap: str = "3",
        className: str = ""
    ) -> html.Div:
        """
        创建卡片网格布局
        
        Args:
            cards: 卡片列表
            columns: 列数
            equal_height: 是否等高
            gap: 间距
            className: 额外CSS类名
            
        Returns:
            卡片网格布局
        """
        col_width = 12 // columns
        rows = []
        
        for i in range(0, len(cards), columns):
            row_cards = cards[i:i + columns]
            cols = []
            
            for card in row_cards:
                card_content = card.get("content", "")
                card_className = "h-100" if equal_height else ""
                card_className += f" {card.get('className', '')}"
                
                cols.append(
                    dbc.Col(
                        dbc.Card(
                            card_content,
                            className=card_className
                        ),
                        width=col_width
                    )
                )
            
            rows.append(
                dbc.Row(cols, className=f"g-{gap} mb-{gap}")
            )
        
        return html.Div(
            rows,
            className=f"card-grid {className}"
        )
    
    def create_flex_grid(
        self,
        items: List[Dict[str, Any]],
        direction: str = "row",
        wrap: bool = True,
        justify: str = "start",
        align: str = "stretch",
        gap: str = "3",
        className: str = ""
    ) -> html.Div:
        """
        创建弹性网格布局
        
        Args:
            items: 项目列表
            direction: 方向 (row, column)
            wrap: 是否换行
            justify: 主轴对齐方式
            align: 交叉轴对齐方式
            gap: 间距
            className: 额外CSS类名
            
        Returns:
            弹性网格布局
        """
        flex_items = []
        
        for item in items:
            flex_style = {}
            if "flex" in item:
                flex_style["flex"] = item["flex"]
            if "width" in item:
                flex_style["width"] = item["width"]
            if "minWidth" in item:
                flex_style["minWidth"] = item["minWidth"]
            
            flex_items.append(
                html.Div(
                    item.get("content", ""),
                    className=f"flex-item {item.get('className', '')}",
                    style=flex_style
                )
            )
        
        flex_classes = [
            "d-flex",
            f"flex-{direction}",
            f"justify-content-{justify}",
            f"align-items-{align}",
            f"gap-{gap}"
        ]
        
        if wrap:
            flex_classes.append("flex-wrap")
        
        return html.Div(
            flex_items,
            className=f"{' '.join(flex_classes)} {className}"
        )

# 创建全局实例
grid_layout = GridLayout()

# 导出便捷函数
def create_responsive_grid(*args, **kwargs):
    """创建响应式网格的便捷函数"""
    return grid_layout.create_responsive_grid(*args, **kwargs)

def create_masonry_grid(*args, **kwargs):
    """创建瀑布流网格的便捷函数"""
    return grid_layout.create_masonry_grid(*args, **kwargs)

def create_dashboard_grid(*args, **kwargs):
    """创建仪表板网格的便捷函数"""
    return grid_layout.create_dashboard_grid(*args, **kwargs)

def create_card_grid(*args, **kwargs):
    """创建卡片网格的便捷函数"""
    return grid_layout.create_card_grid(*args, **kwargs)

def create_flex_grid(*args, **kwargs):
    """创建弹性网格的便捷函数"""
    return grid_layout.create_flex_grid(*args, **kwargs)
