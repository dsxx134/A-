# -*- coding: utf-8 -*-
"""
现代化布局系统 - 响应式、主题感知的页面布局
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc

from ..design_system import (
    design_tokens, theme_system, get_design_system_css
)
from ..components.modern_navbar import modern_navbar
from ..components.modern_sidebar import modern_sidebar

logger = logging.getLogger(__name__)

class ModernLayout:
    """现代化布局管理器"""
    
    def __init__(self):
        """初始化布局管理器"""
        self.theme_system = theme_system
        self.navbar = modern_navbar
        self.sidebar = modern_sidebar
        
    def create_app_layout(
        self,
        content: Union[html.Div, List],
        layout_type: str = "sidebar",
        show_navbar: bool = True,
        show_sidebar: bool = True,
        sidebar_collapsed: bool = False,
        fluid: bool = True,
        className: str = ""
    ) -> html.Div:
        """
        创建应用布局
        
        Args:
            content: 页面内容
            layout_type: 布局类型 (sidebar, navbar-only, full)
            show_navbar: 是否显示导航栏
            show_sidebar: 是否显示侧边栏
            sidebar_collapsed: 侧边栏是否默认折叠
            fluid: 是否使用流式布局
            className: 额外CSS类名
            
        Returns:
            完整的应用布局
        """
        layout_children = []
        
        # 主题存储
        layout_children.append(
            dcc.Store(id="theme-store", data=self.theme_system.current_theme)
        )
        
        # 样式表
        layout_children.append(
            html.Style(get_design_system_css())
        )
        
        # 动态主题样式
        layout_children.append(
            html.Style(id="dynamic-theme-styles")
        )
        
        # 根据布局类型构建页面
        if layout_type == "sidebar":
            layout_children.extend(
                self._create_sidebar_layout(
                    content, show_navbar, show_sidebar, sidebar_collapsed, fluid
                )
            )
        elif layout_type == "navbar-only":
            layout_children.extend(
                self._create_navbar_only_layout(content, show_navbar, fluid)
            )
        elif layout_type == "full":
            layout_children.extend(
                self._create_full_layout(content, fluid)
            )
        else:
            raise ValueError(f"未知的布局类型: {layout_type}")
        
        return html.Div(
            layout_children,
            id="app-layout",
            className=f"modern-layout layout-{layout_type} {className}",
            style={
                "minHeight": "100vh",
                "backgroundColor": "var(--theme-background-primary)",
                "color": "var(--theme-text-primary)",
                "fontFamily": design_tokens.typography.font_family_primary
            }
        )
    
    def _create_sidebar_layout(
        self,
        content: Union[html.Div, List],
        show_navbar: bool,
        show_sidebar: bool,
        sidebar_collapsed: bool,
        fluid: bool
    ) -> List:
        """创建侧边栏布局"""
        layout_parts = []
        
        # 侧边栏
        if show_sidebar:
            layout_parts.append(
                self.sidebar.create_sidebar(collapsed=sidebar_collapsed)
            )
        
        # 主内容区域
        main_content_style = {
            "marginLeft": "64px" if (show_sidebar and sidebar_collapsed) else "280px" if show_sidebar else "0",
            "transition": f"margin-left {design_tokens.transitions.duration_normal} {design_tokens.transitions.ease_in_out}",
            "minHeight": "100vh"
        }
        
        main_content_children = []
        
        # 顶部导航栏
        if show_navbar:
            main_content_children.append(
                self.navbar.create_navbar(sticky=True)
            )
            main_content_style["paddingTop"] = "0"
        
        # 页面内容
        content_container = dbc.Container(
            content,
            fluid=fluid,
            className="py-4",
            style={
                "minHeight": "calc(100vh - 64px)" if show_navbar else "100vh"
            }
        )
        main_content_children.append(content_container)
        
        layout_parts.append(
            html.Div(
                main_content_children,
                id="main-content",
                style=main_content_style
            )
        )
        
        return layout_parts
    
    def _create_navbar_only_layout(
        self,
        content: Union[html.Div, List],
        show_navbar: bool,
        fluid: bool
    ) -> List:
        """创建仅导航栏布局"""
        layout_parts = []
        
        # 顶部导航栏
        if show_navbar:
            layout_parts.append(
                self.navbar.create_navbar(sticky=True)
            )
        
        # 主内容
        content_style = {
            "paddingTop": "80px" if show_navbar else "0",
            "minHeight": "100vh"
        }
        
        layout_parts.append(
            html.Div([
                dbc.Container(
                    content,
                    fluid=fluid,
                    className="py-4"
                )
            ], style=content_style)
        )
        
        return layout_parts
    
    def _create_full_layout(
        self,
        content: Union[html.Div, List],
        fluid: bool
    ) -> List:
        """创建全屏布局"""
        return [
            html.Div(
                dbc.Container(content, fluid=fluid) if fluid else content,
                style={
                    "minHeight": "100vh",
                    "padding": "0" if not fluid else design_tokens.spacing.lg
                }
            )
        ]
    
    def create_page_header(
        self,
        title: str,
        subtitle: Optional[str] = None,
        breadcrumbs: Optional[List[Dict[str, str]]] = None,
        actions: Optional[List] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建页面头部
        
        Args:
            title: 页面标题
            subtitle: 页面副标题
            breadcrumbs: 面包屑导航
            actions: 操作按钮列表
            className: 额外CSS类名
            
        Returns:
            页面头部组件
        """
        header_children = []
        
        # 面包屑导航
        if breadcrumbs:
            breadcrumb_items = []
            for i, crumb in enumerate(breadcrumbs):
                if i == len(breadcrumbs) - 1:
                    # 最后一项不可点击
                    breadcrumb_items.append(
                        dbc.BreadcrumbItem(crumb["label"], active=True)
                    )
                else:
                    breadcrumb_items.append(
                        dbc.BreadcrumbItem(crumb["label"], href=crumb.get("href"))
                    )
            
            header_children.append(
                dbc.Breadcrumb(breadcrumb_items, className="mb-3")
            )
        
        # 标题区域
        title_section = []
        
        # 主标题
        title_section.append(
            html.H1(title, style={
                "fontSize": design_tokens.typography.font_size_3xl,
                "fontWeight": design_tokens.typography.font_weight_bold,
                "color": "var(--theme-text-primary)",
                "marginBottom": design_tokens.spacing.xs if subtitle else design_tokens.spacing.md
            })
        )
        
        # 副标题
        if subtitle:
            title_section.append(
                html.P(subtitle, style={
                    "fontSize": design_tokens.typography.font_size_lg,
                    "color": "var(--theme-text-secondary)",
                    "marginBottom": design_tokens.spacing.md
                })
            )
        
        # 构建头部行
        if actions:
            header_children.append(
                dbc.Row([
                    dbc.Col(title_section, width="auto"),
                    dbc.Col(
                        html.Div(actions, className="d-flex gap-2"),
                        width="auto",
                        className="ms-auto"
                    )
                ], align="center")
            )
        else:
            header_children.extend(title_section)
        
        return html.Div(
            header_children,
            className=f"page-header mb-4 {className}",
            style={
                "paddingBottom": design_tokens.spacing.lg,
                "borderBottom": f"1px solid var(--theme-border-primary)"
            }
        )
    
    def create_content_section(
        self,
        children: Union[html.Div, List],
        title: Optional[str] = None,
        description: Optional[str] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建内容区块
        
        Args:
            children: 区块内容
            title: 区块标题
            description: 区块描述
            className: 额外CSS类名
            
        Returns:
            内容区块组件
        """
        section_children = []
        
        # 区块头部
        if title or description:
            header_content = []
            
            if title:
                header_content.append(
                    html.H3(title, style={
                        "fontSize": design_tokens.typography.font_size_xl,
                        "fontWeight": design_tokens.typography.font_weight_semibold,
                        "color": "var(--theme-text-primary)",
                        "marginBottom": design_tokens.spacing.xs if description else design_tokens.spacing.md
                    })
                )
            
            if description:
                header_content.append(
                    html.P(description, style={
                        "fontSize": design_tokens.typography.font_size_base,
                        "color": "var(--theme-text-secondary)",
                        "marginBottom": design_tokens.spacing.md
                    })
                )
            
            section_children.extend(header_content)
        
        # 区块内容
        section_children.append(children)
        
        return html.Div(
            section_children,
            className=f"content-section mb-4 {className}"
        )
    
    def create_grid_layout(
        self,
        items: List[Dict[str, Any]],
        columns: int = 3,
        gap: str = "md",
        className: str = ""
    ) -> html.Div:
        """
        创建网格布局
        
        Args:
            items: 网格项列表，每项包含 content 和可选的 width
            columns: 默认列数
            gap: 间距大小 (xs, sm, md, lg, xl)
            className: 额外CSS类名
            
        Returns:
            网格布局组件
        """
        gap_map = {
            "xs": design_tokens.spacing.xs,
            "sm": design_tokens.spacing.sm,
            "md": design_tokens.spacing.md,
            "lg": design_tokens.spacing.lg,
            "xl": design_tokens.spacing.xl
        }
        
        grid_style = {
            "display": "grid",
            "gridTemplateColumns": f"repeat({columns}, 1fr)",
            "gap": f"{gap_map.get(gap, design_tokens.spacing.md)}px",
            "width": "100%"
        }
        
        # 响应式调整
        responsive_style = f"""
        @media (max-width: {design_tokens.breakpoints.md}) {{
            .grid-layout {{
                grid-template-columns: repeat(2, 1fr) !important;
            }}
        }}
        @media (max-width: {design_tokens.breakpoints.sm}) {{
            .grid-layout {{
                grid-template-columns: 1fr !important;
            }}
        }}
        """
        
        grid_items = []
        for item in items:
            item_style = {}
            if item.get("width"):
                item_style["gridColumn"] = f"span {item['width']}"
            
            grid_items.append(
                html.Div(
                    item["content"],
                    style=item_style,
                    className="grid-item"
                )
            )
        
        return html.Div([
            html.Style(responsive_style),
            html.Div(
                grid_items,
                style=grid_style,
                className=f"grid-layout {className}"
            )
        ])
    
    def register_callbacks(self, app):
        """注册布局相关回调函数"""
        
        # 注册子组件回调
        self.navbar.register_callbacks(app)
        self.sidebar.register_callbacks(app)
        
        @app.callback(
            Output("dynamic-theme-styles", "children"),
            [Input("theme-store", "data")]
        )
        def update_theme_styles(theme_name):
            """更新主题样式"""
            if theme_name:
                self.theme_system.set_theme(theme_name)
                return self.theme_system.get_theme_css_variables()
            return ""


# 全局布局管理器实例
modern_layout = ModernLayout()
