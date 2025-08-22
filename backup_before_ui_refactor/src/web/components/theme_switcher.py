# -*- coding: utf-8 -*-
"""
主题切换组件 - 提供主题切换功能的UI组件
"""

import logging
from typing import Dict, List, Optional, Any
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback, clientside_callback

from ..design_system import design_tokens, theme_system, icon_system

logger = logging.getLogger(__name__)

class ThemeSwitcher:
    """主题切换组件"""
    
    def __init__(self):
        """初始化主题切换组件"""
        self.theme_system = theme_system
        self.icon_system = icon_system
        
    def create_theme_toggle_button(
        self,
        size: str = "sm",
        variant: str = "outline",
        show_label: bool = False,
        className: str = ""
    ) -> html.Div:
        """
        创建主题切换按钮
        
        Args:
            size: 按钮大小
            variant: 按钮变体
            show_label: 是否显示标签
            className: 额外CSS类名
            
        Returns:
            主题切换按钮组件
        """
        # 主题图标映射
        theme_icons = {
            "light": "sun",
            "dark": "moon",
            "blue": "palette"
        }
        
        # 当前主题图标
        current_icon = theme_icons.get(self.theme_system.current_theme, "sun")
        
        button_content = [
            self.icon_system.get_icon(current_icon, size="sm")
        ]
        
        if show_label:
            button_content.append(
                html.Span("主题", className="ms-2")
            )
        
        return html.Div([
            dbc.Button(
                button_content,
                id="theme-toggle-button",
                color="light" if variant == "outline" else "primary",
                outline=variant == "outline",
                size=size,
                className=f"theme-toggle-btn {className}",
                style={
                    "border": "none" if variant == "ghost" else None,
                    "backgroundColor": "transparent" if variant == "ghost" else None
                }
            ),
            # 主题存储
            dcc.Store(id="theme-store", data=self.theme_system.current_theme)
        ])
    
    def create_theme_dropdown(
        self,
        size: str = "sm",
        show_icons: bool = True,
        className: str = ""
    ) -> dbc.DropdownMenu:
        """
        创建主题下拉菜单
        
        Args:
            size: 菜单大小
            show_icons: 是否显示图标
            className: 额外CSS类名
            
        Returns:
            主题下拉菜单组件
        """
        # 主题配置
        themes = [
            {"name": "light", "label": "明亮主题", "icon": "sun"},
            {"name": "dark", "label": "暗黑主题", "icon": "moon"},
            {"name": "blue", "label": "蓝色主题", "icon": "palette"}
        ]
        
        # 创建下拉项
        dropdown_items = []
        for theme in themes:
            item_content = []
            
            if show_icons:
                item_content.append(
                    self.icon_system.get_icon(
                        theme["icon"],
                        size="sm",
                        className="me-2"
                    )
                )
            
            item_content.append(theme["label"])
            
            # 当前主题标记
            if theme["name"] == self.theme_system.current_theme:
                item_content.append(
                    self.icon_system.get_icon(
                        "check",
                        size="xs",
                        className="ms-auto",
                        color=design_tokens.colors.success_500
                    )
                )
            
            dropdown_items.append(
                dbc.DropdownMenuItem(
                    item_content,
                    id=f"theme-{theme['name']}",
                    n_clicks=0,
                    className="d-flex align-items-center"
                )
            )
        
        # 当前主题图标
        current_theme_icon = next(
            (t["icon"] for t in themes if t["name"] == self.theme_system.current_theme),
            "sun"
        )
        
        return dbc.DropdownMenu(
            children=dropdown_items,
            label=self.icon_system.get_icon(current_theme_icon, size="sm"),
            color="light",
            size=size,
            className=f"theme-dropdown {className}",
            toggle_style={
                "border": "none",
                "backgroundColor": "transparent",
                "color": "var(--theme-text-primary)"
            }
        )
    
    def create_theme_selector_card(
        self,
        title: str = "主题设置",
        description: str = "选择您喜欢的界面主题",
        className: str = ""
    ) -> dbc.Card:
        """
        创建主题选择卡片
        
        Args:
            title: 卡片标题
            description: 卡片描述
            className: 额外CSS类名
            
        Returns:
            主题选择卡片组件
        """
        # 主题预览配置
        theme_previews = [
            {
                "name": "light",
                "label": "明亮主题",
                "description": "清爽明亮的界面风格",
                "icon": "sun",
                "colors": ["#ffffff", "#f5f5f5", "#2196f3"]
            },
            {
                "name": "dark",
                "label": "暗黑主题",
                "description": "护眼的深色界面风格",
                "icon": "moon",
                "colors": ["#121212", "#1e1e1e", "#2196f3"]
            },
            {
                "name": "blue",
                "label": "蓝色主题",
                "description": "专业的蓝色界面风格",
                "icon": "palette",
                "colors": ["#f8fafc", "#f1f5f9", "#3b82f6"]
            }
        ]
        
        # 创建主题预览项
        theme_items = []
        for theme in theme_previews:
            # 颜色预览
            color_preview = html.Div([
                html.Div(
                    style={
                        "width": "20px",
                        "height": "20px",
                        "backgroundColor": color,
                        "borderRadius": "4px",
                        "border": "1px solid var(--theme-border-primary)"
                    }
                ) for color in theme["colors"]
            ], className="d-flex gap-1 mb-2")
            
            # 主题项
            is_active = theme["name"] == self.theme_system.current_theme
            
            theme_item = html.Div([
                html.Div([
                    # 图标和标题
                    html.Div([
                        self.icon_system.get_icon(
                            theme["icon"],
                            size="md",
                            className="me-2",
                            color=design_tokens.colors.primary_500
                        ),
                        html.Div([
                            html.H6(theme["label"], className="mb-1"),
                            html.Small(
                                theme["description"],
                                className="text-muted"
                            )
                        ])
                    ], className="d-flex align-items-start"),
                    
                    # 选中状态
                    html.Div([
                        self.icon_system.get_icon(
                            "check",
                            size="sm",
                            color=design_tokens.colors.success_500
                        ) if is_active else None
                    ], className="ms-auto")
                ], className="d-flex align-items-center justify-content-between mb-2"),
                
                # 颜色预览
                color_preview
            ], 
            id=f"theme-card-{theme['name']}",
            className=f"theme-preview-item p-3 border rounded cursor-pointer {'border-primary' if is_active else ''}",
            style={
                "transition": design_tokens.transitions.all,
                "cursor": "pointer"
            })
            
            theme_items.append(theme_item)
        
        return dbc.Card([
            dbc.CardHeader([
                html.H5(title, className="mb-1"),
                html.P(description, className="text-muted mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col(item, width=12, md=4) for item in theme_items
                ])
            ])
        ], className=f"theme-selector-card {className}")
    
    def create_theme_customizer(
        self,
        title: str = "主题定制",
        className: str = ""
    ) -> dbc.Card:
        """
        创建主题定制器
        
        Args:
            title: 标题
            className: 额外CSS类名
            
        Returns:
            主题定制器组件
        """
        return dbc.Card([
            dbc.CardHeader([
                html.H5(title, className="mb-0")
            ]),
            dbc.CardBody([
                # 主色调选择
                html.Div([
                    dbc.Label("主色调"),
                    html.Div([
                        html.Div(
                            style={
                                "width": "40px",
                                "height": "40px",
                                "backgroundColor": color,
                                "borderRadius": "50%",
                                "cursor": "pointer",
                                "border": "2px solid transparent",
                                "transition": design_tokens.transitions.all
                            },
                            id=f"color-{i}",
                            className="color-option"
                        ) for i, color in enumerate([
                            "#2196f3", "#9c27b0", "#f44336", "#ff9800",
                            "#4caf50", "#00bcd4", "#795548", "#607d8b"
                        ])
                    ], className="d-flex gap-2 flex-wrap")
                ], className="mb-4"),
                
                # 圆角设置
                html.Div([
                    dbc.Label("圆角大小"),
                    dcc.Slider(
                        id="border-radius-slider",
                        min=0,
                        max=20,
                        step=2,
                        value=8,
                        marks={i: f"{i}px" for i in range(0, 21, 4)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    )
                ], className="mb-4"),
                
                # 阴影设置
                html.Div([
                    dbc.Label("阴影强度"),
                    dcc.Slider(
                        id="shadow-intensity-slider",
                        min=0,
                        max=5,
                        step=1,
                        value=2,
                        marks={i: ["无", "很轻", "轻", "中等", "重", "很重"][i] for i in range(6)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    )
                ], className="mb-4"),
                
                # 字体大小
                html.Div([
                    dbc.Label("字体大小"),
                    dcc.Slider(
                        id="font-size-slider",
                        min=12,
                        max=20,
                        step=1,
                        value=16,
                        marks={i: f"{i}px" for i in range(12, 21, 2)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    )
                ], className="mb-4"),
                
                # 操作按钮
                html.Div([
                    dbc.Button(
                        "重置默认",
                        id="theme-reset-button",
                        color="secondary",
                        outline=True,
                        size="sm",
                        className="me-2"
                    ),
                    dbc.Button(
                        "应用设置",
                        id="theme-apply-button",
                        color="primary",
                        size="sm"
                    )
                ], className="d-flex justify-content-end")
            ])
        ], className=f"theme-customizer {className}")
    
    def create_theme_preview(
        self,
        theme_name: str,
        className: str = ""
    ) -> html.Div:
        """
        创建主题预览
        
        Args:
            theme_name: 主题名称
            className: 额外CSS类名
            
        Returns:
            主题预览组件
        """
        # 获取主题配置
        theme = self.theme_system.themes.get(theme_name)
        if not theme:
            return html.Div("主题不存在")
        
        # 预览组件
        preview_components = [
            # 卡片预览
            html.Div([
                html.H6("卡片组件", className="mb-2"),
                html.P("这是一个示例卡片内容，展示主题的颜色和样式。"),
                dbc.Button("示例按钮", color="primary", size="sm")
            ], style={
                "backgroundColor": theme.surface_primary,
                "color": theme.text_primary,
                "padding": design_tokens.spacing.md,
                "borderRadius": design_tokens.border_radius.md,
                "border": f"1px solid {theme.border_primary}",
                "marginBottom": design_tokens.spacing.sm
            }),
            
            # 表格预览
            html.Div([
                html.H6("表格组件", style={"color": theme.text_primary}),
                html.Table([
                    html.Thead([
                        html.Tr([
                            html.Th("列1", style={
                                "backgroundColor": theme.surface_secondary,
                                "color": theme.text_primary,
                                "padding": f"{design_tokens.spacing.sm}px"
                            }),
                            html.Th("列2", style={
                                "backgroundColor": theme.surface_secondary,
                                "color": theme.text_primary,
                                "padding": f"{design_tokens.spacing.sm}px"
                            })
                        ])
                    ]),
                    html.Tbody([
                        html.Tr([
                            html.Td("数据1", style={
                                "color": theme.text_primary,
                                "padding": f"{design_tokens.spacing.sm}px",
                                "borderBottom": f"1px solid {theme.border_primary}"
                            }),
                            html.Td("数据2", style={
                                "color": theme.text_primary,
                                "padding": f"{design_tokens.spacing.sm}px",
                                "borderBottom": f"1px solid {theme.border_primary}"
                            })
                        ])
                    ])
                ], style={
                    "width": "100%",
                    "backgroundColor": theme.surface_primary,
                    "borderRadius": design_tokens.border_radius.md,
                    "overflow": "hidden"
                })
            ], className="mb-3")
        ]
        
        return html.Div(
            preview_components,
            style={
                "backgroundColor": theme.background_primary,
                "padding": design_tokens.spacing.lg,
                "borderRadius": design_tokens.border_radius.lg,
                "border": f"1px solid {theme.border_primary}"
            },
            className=f"theme-preview {className}"
        )
    
    def register_callbacks(self, app):
        """注册主题切换回调函数"""
        
        # 主题切换按钮回调
        @app.callback(
            [Output("theme-store", "data"),
             Output("theme-toggle-button", "children")],
            [Input("theme-toggle-button", "n_clicks")],
            [State("theme-store", "data")]
        )
        def toggle_theme(n_clicks, current_theme):
            """切换主题"""
            if n_clicks is None:
                n_clicks = 0
            
            # 主题循环
            themes = ["light", "dark", "blue"]
            current_index = themes.index(current_theme) if current_theme in themes else 0
            next_index = (current_index + 1) % len(themes)
            new_theme = themes[next_index]
            
            # 更新主题系统
            self.theme_system.set_theme(new_theme)
            
            # 更新按钮图标
            theme_icons = {"light": "sun", "dark": "moon", "blue": "palette"}
            new_icon = self.icon_system.get_icon(theme_icons[new_theme], size="sm")
            
            return new_theme, [new_icon]
        
        # 主题下拉菜单回调
        @app.callback(
            Output("theme-store", "data", allow_duplicate=True),
            [Input("theme-light", "n_clicks"),
             Input("theme-dark", "n_clicks"),
             Input("theme-blue", "n_clicks")],
            prevent_initial_call=True
        )
        def change_theme_dropdown(light_clicks, dark_clicks, blue_clicks):
            """下拉菜单主题切换"""
            from dash import callback_context
            
            if not callback_context.triggered:
                return self.theme_system.current_theme
            
            button_id = callback_context.triggered[0]["prop_id"].split(".")[0]
            theme_map = {
                "theme-light": "light",
                "theme-dark": "dark",
                "theme-blue": "blue"
            }
            
            new_theme = theme_map.get(button_id, "light")
            self.theme_system.set_theme(new_theme)
            
            return new_theme
        
        # 主题卡片选择回调
        @app.callback(
            Output("theme-store", "data", allow_duplicate=True),
            [Input("theme-card-light", "n_clicks"),
             Input("theme-card-dark", "n_clicks"),
             Input("theme-card-blue", "n_clicks")],
            prevent_initial_call=True
        )
        def change_theme_card(light_clicks, dark_clicks, blue_clicks):
            """卡片主题切换"""
            from dash import callback_context
            
            if not callback_context.triggered:
                return self.theme_system.current_theme
            
            button_id = callback_context.triggered[0]["prop_id"].split(".")[0]
            theme_map = {
                "theme-card-light": "light",
                "theme-card-dark": "dark",
                "theme-card-blue": "blue"
            }
            
            new_theme = theme_map.get(button_id, "light")
            self.theme_system.set_theme(new_theme)
            
            return new_theme


# 全局主题切换器实例
theme_switcher = ThemeSwitcher()
