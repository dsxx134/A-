# -*- coding: utf-8 -*-
"""
响应式组件 - 适配不同屏幕尺寸的响应式UI组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback, clientside_callback, ClientsideFunction

from ..design_system import design_tokens, theme_system, icon_system

logger = logging.getLogger(__name__)

class ResponsiveGrid:
    """响应式网格组件"""
    
    @staticmethod
    def create(
        items: List[Dict[str, Any]],
        columns: Dict[str, int] = None,
        gap: str = "md",
        className: str = ""
    ) -> html.Div:
        """
        创建响应式网格
        
        Args:
            items: 网格项列表
            columns: 不同断点的列数 {"xs": 1, "sm": 2, "md": 3, "lg": 4, "xl": 6}
            gap: 间距大小
            className: 额外CSS类名
            
        Returns:
            响应式网格组件
        """
        if columns is None:
            columns = {"xs": 1, "sm": 2, "md": 3, "lg": 4, "xl": 6}
        
        gap_map = {
            "xs": design_tokens.spacing.xs,
            "sm": design_tokens.spacing.sm,
            "md": design_tokens.spacing.md,
            "lg": design_tokens.spacing.lg,
            "xl": design_tokens.spacing.xl
        }
        
        # 生成响应式CSS
        responsive_css = f"""
        .responsive-grid-{id(items)} {{
            display: grid;
            gap: {gap_map.get(gap, design_tokens.spacing.md)}px;
            width: 100%;
            grid-template-columns: repeat({columns.get('xs', 1)}, 1fr);
        }}
        
        @media (min-width: {design_tokens.breakpoints.sm}) {{
            .responsive-grid-{id(items)} {{
                grid-template-columns: repeat({columns.get('sm', 2)}, 1fr);
            }}
        }}
        
        @media (min-width: {design_tokens.breakpoints.md}) {{
            .responsive-grid-{id(items)} {{
                grid-template-columns: repeat({columns.get('md', 3)}, 1fr);
            }}
        }}
        
        @media (min-width: {design_tokens.breakpoints.lg}) {{
            .responsive-grid-{id(items)} {{
                grid-template-columns: repeat({columns.get('lg', 4)}, 1fr);
            }}
        }}
        
        @media (min-width: {design_tokens.breakpoints.xl}) {{
            .responsive-grid-{id(items)} {{
                grid-template-columns: repeat({columns.get('xl', 6)}, 1fr);
            }}
        }}
        """
        
        # 构建网格项
        grid_items = []
        for item in items:
            item_style = {}
            if item.get("span"):
                item_style["gridColumn"] = f"span {item['span']}"
            
            grid_items.append(
                html.Div(
                    item["content"],
                    style=item_style,
                    className="grid-item"
                )
            )
        
        return html.Div([
            html.Style(responsive_css),
            html.Div(
                grid_items,
                className=f"responsive-grid-{id(items)} {className}"
            )
        ])

class ResponsiveContainer:
    """响应式容器组件"""
    
    @staticmethod
    def create(
        children,
        max_width: str = "xl",
        padding: str = "md",
        center: bool = True,
        className: str = ""
    ) -> html.Div:
        """
        创建响应式容器
        
        Args:
            children: 容器内容
            max_width: 最大宽度 (sm, md, lg, xl, xxl, full)
            padding: 内边距
            center: 是否居中
            className: 额外CSS类名
            
        Returns:
            响应式容器组件
        """
        max_width_map = {
            "sm": "540px",
            "md": "720px",
            "lg": "960px",
            "xl": "1140px",
            "xxl": "1320px",
            "full": "100%"
        }
        
        padding_map = {
            "xs": design_tokens.spacing.xs,
            "sm": design_tokens.spacing.sm,
            "md": design_tokens.spacing.md,
            "lg": design_tokens.spacing.lg,
            "xl": design_tokens.spacing.xl
        }
        
        container_style = {
            "width": "100%",
            "maxWidth": max_width_map.get(max_width, "1140px"),
            "padding": f"0 {padding_map.get(padding, design_tokens.spacing.md)}px",
            "margin": "0 auto" if center else "0"
        }
        
        return html.Div(
            children,
            style=container_style,
            className=f"responsive-container {className}"
        )

class ResponsiveNavigation:
    """响应式导航组件"""
    
    @staticmethod
    def create(
        nav_items: List[Dict[str, Any]],
        brand: Optional[Dict[str, Any]] = None,
        mobile_breakpoint: str = "md",
        className: str = ""
    ) -> html.Div:
        """
        创建响应式导航
        
        Args:
            nav_items: 导航项列表
            brand: 品牌信息
            mobile_breakpoint: 移动端断点
            className: 额外CSS类名
            
        Returns:
            响应式导航组件
        """
        # 品牌区域
        brand_content = []
        if brand:
            if brand.get("logo"):
                brand_content.append(
                    html.Img(
                        src=brand["logo"],
                        alt=brand.get("name", "Logo"),
                        style={"height": "32px", "marginRight": design_tokens.spacing.sm}
                    )
                )
            if brand.get("name"):
                brand_content.append(
                    html.Span(brand["name"], style={
                        "fontSize": design_tokens.typography.font_size_lg,
                        "fontWeight": design_tokens.typography.font_weight_semibold
                    })
                )
        
        # 导航项
        nav_links = []
        for item in nav_items:
            nav_links.append(
                html.A(
                    item["label"],
                    href=item["href"],
                    style={
                        "color": "var(--theme-text-primary)",
                        "textDecoration": "none",
                        "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px",
                        "borderRadius": design_tokens.border_radius.md,
                        "transition": design_tokens.transitions.all
                    },
                    className="nav-link"
                )
            )
        
        # 移动端菜单按钮
        mobile_toggle = html.Button(
            icon_system.get_icon("menu", size="md"),
            id="mobile-nav-toggle",
            style={
                "background": "none",
                "border": "none",
                "color": "var(--theme-text-primary)",
                "cursor": "pointer",
                "padding": design_tokens.spacing.sm
            },
            className=f"d-{mobile_breakpoint}-none"
        )
        
        # 响应式CSS
        responsive_css = f"""
        .responsive-nav {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: {design_tokens.spacing.md}px;
            background-color: var(--theme-surface-primary);
            border-bottom: 1px solid var(--theme-border-primary);
        }}
        
        .nav-links {{
            display: flex;
            align-items: center;
            gap: {design_tokens.spacing.sm}px;
        }}
        
        .nav-link:hover {{
            background-color: var(--theme-surface-hover);
            color: var(--theme-text-primary);
        }}
        
        @media (max-width: {design_tokens.breakpoints.md}) {{
            .nav-links {{
                display: none;
                position: absolute;
                top: 100%;
                left: 0;
                right: 0;
                background-color: var(--theme-surface-primary);
                border-top: 1px solid var(--theme-border-primary);
                flex-direction: column;
                padding: {design_tokens.spacing.md}px;
                box-shadow: var(--shadow-lg);
            }}
            
            .nav-links.show {{
                display: flex;
            }}
        }}
        """
        
        return html.Div([
            html.Style(responsive_css),
            html.Nav([
                html.Div(brand_content, className="nav-brand"),
                html.Div(nav_links, id="nav-links", className="nav-links"),
                mobile_toggle
            ], className=f"responsive-nav {className}")
        ])

class ResponsiveTable:
    """响应式表格组件"""
    
    @staticmethod
    def create(
        data: List[Dict[str, Any]],
        columns: List[Dict[str, Any]],
        mobile_layout: str = "cards",
        className: str = ""
    ) -> html.Div:
        """
        创建响应式表格
        
        Args:
            data: 表格数据
            columns: 列配置
            mobile_layout: 移动端布局 (cards, scroll, stack)
            className: 额外CSS类名
            
        Returns:
            响应式表格组件
        """
        # 桌面端表格
        table_header = html.Thead([
            html.Tr([
                html.Th(col["label"], style={
                    "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px",
                    "backgroundColor": "var(--theme-surface-secondary)",
                    "borderBottom": f"1px solid var(--theme-border-primary)",
                    "fontWeight": design_tokens.typography.font_weight_semibold
                }) for col in columns
            ])
        ])
        
        table_body = html.Tbody([
            html.Tr([
                html.Td(
                    row.get(col["key"], ""),
                    style={
                        "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px",
                        "borderBottom": f"1px solid var(--theme-border-primary)"
                    }
                ) for col in columns
            ]) for row in data
        ])
        
        desktop_table = html.Table(
            [table_header, table_body],
            className="table table-responsive d-md-table",
            style={
                "backgroundColor": "var(--theme-surface-primary)",
                "borderRadius": design_tokens.border_radius.lg,
                "overflow": "hidden",
                "boxShadow": design_tokens.shadows.sm
            }
        )
        
        # 移动端布局
        mobile_content = []
        if mobile_layout == "cards":
            # 卡片布局
            for row in data:
                card_content = []
                for col in columns:
                    if col.get("mobile_show", True):
                        card_content.append(
                            html.Div([
                                html.Strong(f"{col['label']}: "),
                                html.Span(row.get(col["key"], ""))
                            ], style={"marginBottom": design_tokens.spacing.xs})
                        )
                
                mobile_content.append(
                    html.Div(
                        card_content,
                        style={
                            "backgroundColor": "var(--theme-surface-primary)",
                            "padding": design_tokens.spacing.md,
                            "marginBottom": design_tokens.spacing.sm,
                            "borderRadius": design_tokens.border_radius.md,
                            "boxShadow": design_tokens.shadows.sm,
                            "border": f"1px solid var(--theme-border-primary)"
                        }
                    )
                )
        
        mobile_table = html.Div(
            mobile_content,
            className="d-md-none mobile-table"
        )
        
        return html.Div([
            desktop_table,
            mobile_table
        ], className=f"responsive-table {className}")

class ResponsiveChart:
    """响应式图表组件"""
    
    @staticmethod
    def create(
        figure,
        height: Dict[str, int] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建响应式图表
        
        Args:
            figure: Plotly图表对象
            height: 不同断点的高度 {"xs": 300, "sm": 400, "md": 500, "lg": 600}
            className: 额外CSS类名
            
        Returns:
            响应式图表组件
        """
        if height is None:
            height = {"xs": 300, "sm": 400, "md": 500, "lg": 600}
        
        # 响应式CSS
        responsive_css = f"""
        .responsive-chart {{
            width: 100%;
            height: {height.get('xs', 300)}px;
        }}
        
        @media (min-width: {design_tokens.breakpoints.sm}) {{
            .responsive-chart {{
                height: {height.get('sm', 400)}px;
            }}
        }}
        
        @media (min-width: {design_tokens.breakpoints.md}) {{
            .responsive-chart {{
                height: {height.get('md', 500)}px;
            }}
        }}
        
        @media (min-width: {design_tokens.breakpoints.lg}) {{
            .responsive-chart {{
                height: {height.get('lg', 600)}px;
            }}
        }}
        """
        
        # 更新图表配置为响应式
        if figure:
            figure.update_layout(
                autosize=True,
                margin=dict(l=0, r=0, t=30, b=0),
                responsive=True
            )
        
        return html.Div([
            html.Style(responsive_css),
            dcc.Graph(
                figure=figure,
                config={
                    'responsive': True,
                    'displayModeBar': False
                },
                className=f"responsive-chart {className}"
            )
        ])

def register_responsive_callbacks(app):
    """注册响应式组件回调函数"""
    
    # 移动端导航切换
    clientside_callback(
        """
        function(n_clicks) {
            if (n_clicks) {
                const navLinks = document.getElementById('nav-links');
                if (navLinks) {
                    navLinks.classList.toggle('show');
                }
            }
            return '';
        }
        """,
        Output('mobile-nav-toggle', 'title'),
        Input('mobile-nav-toggle', 'n_clicks')
    )
    
    # 响应式断点检测
    clientside_callback(
        """
        function() {
            const width = window.innerWidth;
            let breakpoint = 'xs';
            
            if (width >= 1400) breakpoint = 'xxl';
            else if (width >= 1200) breakpoint = 'xl';
            else if (width >= 992) breakpoint = 'lg';
            else if (width >= 768) breakpoint = 'md';
            else if (width >= 576) breakpoint = 'sm';
            
            return breakpoint;
        }
        """,
        Output('current-breakpoint', 'data'),
        Input('window-resize-listener', 'n_intervals')
    )


# 响应式工具函数
def get_responsive_columns(base_columns: int, breakpoints: Dict[str, int] = None) -> str:
    """
    生成响应式列CSS类
    
    Args:
        base_columns: 基础列数
        breakpoints: 断点配置
        
    Returns:
        CSS类名字符串
    """
    if breakpoints is None:
        breakpoints = {"sm": base_columns * 2, "md": base_columns * 3, "lg": base_columns * 4}
    
    classes = [f"col-{12 // base_columns}"]
    
    for bp, cols in breakpoints.items():
        if cols <= 12:
            classes.append(f"col-{bp}-{12 // cols}")
    
    return " ".join(classes)


def create_responsive_spacing(
    property_name: str,
    values: Dict[str, Union[int, str]]
) -> str:
    """
    创建响应式间距CSS
    
    Args:
        property_name: CSS属性名
        values: 不同断点的值
        
    Returns:
        CSS字符串
    """
    css_rules = []
    
    # 基础值
    if "xs" in values:
        css_rules.append(f"{property_name}: {values['xs']};")
    
    # 响应式值
    for bp in ["sm", "md", "lg", "xl", "xxl"]:
        if bp in values:
            breakpoint_width = getattr(design_tokens.breakpoints, bp)
            css_rules.append(f"""
            @media (min-width: {breakpoint_width}) {{
                {property_name}: {values[bp]};
            }}
            """)
    
    return "\n".join(css_rules)
