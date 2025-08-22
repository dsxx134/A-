# -*- coding: utf-8 -*-
"""
组件库 - 现代化UI组件集合
基于设计系统的可复用组件库
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go

from .design_tokens import design_tokens

logger = logging.getLogger(__name__)

class ModernCard:
    """现代化卡片组件"""
    
    @staticmethod
    def create(
        children,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        actions: Optional[List] = None,
        variant: str = "default",
        size: str = "md",
        elevation: str = "md",
        className: str = ""
    ) -> dbc.Card:
        """
        创建现代化卡片
        
        Args:
            children: 卡片内容
            title: 标题
            subtitle: 副标题
            actions: 操作按钮列表
            variant: 变体 (default, outlined, filled)
            size: 大小 (sm, md, lg)
            elevation: 阴影级别 (none, sm, md, lg, xl)
            className: 额外CSS类名
            
        Returns:
            卡片组件
        """
        # 根据变体设置样式
        card_style = {
            "border": "none" if variant != "outlined" else f"1px solid {design_tokens.colors.gray_200}",
            "boxShadow": getattr(design_tokens.shadows, elevation),
            "borderRadius": design_tokens.border_radius.lg,
            "transition": design_tokens.transitions.all
        }
        
        if variant == "filled":
            card_style["backgroundColor"] = design_tokens.colors.gray_50
        
        # 根据大小设置内边距
        padding_map = {
            "sm": design_tokens.spacing.md,
            "md": design_tokens.spacing.lg,
            "lg": design_tokens.spacing.xl
        }
        
        # 构建头部
        header_content = []
        if title or subtitle or actions:
            title_section = []
            if title:
                title_section.append(
                    html.H5(title, className="mb-1", style={
                        "fontSize": design_tokens.typography.font_size_lg,
                        "fontWeight": design_tokens.typography.font_weight_semibold,
                        "color": design_tokens.colors.gray_900
                    })
                )
            if subtitle:
                title_section.append(
                    html.P(subtitle, className="mb-0 text-muted", style={
                        "fontSize": design_tokens.typography.font_size_sm,
                        "color": design_tokens.colors.gray_600
                    })
                )
            
            header_content = [
                dbc.Row([
                    dbc.Col(title_section, width="auto" if actions else 12),
                    dbc.Col(
                        html.Div(actions or [], className="d-flex gap-2"),
                        width="auto",
                        className="ms-auto"
                    ) if actions else None
                ], align="center", className="mb-3")
            ]
        
        return dbc.Card([
            dbc.CardBody(
                header_content + [children] if isinstance(children, list) else header_content + [children],
                style={"padding": f"{padding_map[size]}px"}
            )
        ], style=card_style, className=f"modern-card {className}")

class ModernButton:
    """现代化按钮组件"""
    
    @staticmethod
    def create(
        children,
        variant: str = "primary",
        size: str = "md",
        disabled: bool = False,
        loading: bool = False,
        icon: Optional[str] = None,
        icon_position: str = "left",
        full_width: bool = False,
        className: str = "",
        **kwargs
    ) -> dbc.Button:
        """
        创建现代化按钮
        
        Args:
            children: 按钮内容
            variant: 变体 (primary, secondary, success, warning, error, ghost, link)
            size: 大小 (sm, md, lg)
            disabled: 是否禁用
            loading: 是否加载中
            icon: 图标名称
            icon_position: 图标位置 (left, right)
            full_width: 是否全宽
            className: 额外CSS类名
            **kwargs: 其他属性
            
        Returns:
            按钮组件
        """
        # 颜色映射
        color_map = {
            "primary": "primary",
            "secondary": "secondary",
            "success": "success",
            "warning": "warning",
            "error": "danger",
            "ghost": "outline-primary",
            "link": "link"
        }
        
        # 大小映射
        size_map = {
            "sm": "sm",
            "md": None,
            "lg": "lg"
        }
        
        # 构建按钮内容
        button_content = []
        
        if loading:
            button_content.append(
                dbc.Spinner(size="sm", className="me-2")
            )
        elif icon and icon_position == "left":
            button_content.append(
                html.I(className=f"{icon} me-2")
            )
        
        button_content.append(children)
        
        if icon and icon_position == "right":
            button_content.append(
                html.I(className=f"{icon} ms-2")
            )
        
        button_style = {
            "borderRadius": design_tokens.border_radius.md,
            "transition": design_tokens.transitions.all,
            "fontWeight": design_tokens.typography.font_weight_medium
        }
        
        if full_width:
            button_style["width"] = "100%"
        
        return dbc.Button(
            button_content,
            color=color_map.get(variant, "primary"),
            size=size_map.get(size),
            disabled=disabled or loading,
            style=button_style,
            className=f"modern-button {className}",
            **kwargs
        )

class ModernInput:
    """现代化输入组件"""
    
    @staticmethod
    def create(
        label: Optional[str] = None,
        placeholder: Optional[str] = None,
        help_text: Optional[str] = None,
        error_message: Optional[str] = None,
        size: str = "md",
        variant: str = "outlined",
        prefix_icon: Optional[str] = None,
        suffix_icon: Optional[str] = None,
        className: str = "",
        **kwargs
    ) -> html.Div:
        """
        创建现代化输入框
        
        Args:
            label: 标签
            placeholder: 占位符
            help_text: 帮助文本
            error_message: 错误信息
            size: 大小 (sm, md, lg)
            variant: 变体 (outlined, filled)
            prefix_icon: 前缀图标
            suffix_icon: 后缀图标
            className: 额外CSS类名
            **kwargs: 其他属性
            
        Returns:
            输入框组件
        """
        components = []
        
        # 标签
        if label:
            components.append(
                dbc.Label(label, style={
                    "fontSize": design_tokens.typography.font_size_sm,
                    "fontWeight": design_tokens.typography.font_weight_medium,
                    "color": design_tokens.colors.gray_700,
                    "marginBottom": f"{design_tokens.spacing.xs}px"
                })
            )
        
        # 输入框容器
        input_style = {
            "borderRadius": design_tokens.border_radius.md,
            "transition": design_tokens.transitions.all,
            "fontSize": design_tokens.typography.font_size_base
        }
        
        if variant == "filled":
            input_style["backgroundColor"] = design_tokens.colors.gray_50
            input_style["border"] = "none"
        
        if error_message:
            input_style["borderColor"] = design_tokens.colors.error_500
        
        # 大小映射
        size_map = {
            "sm": "sm",
            "md": None,
            "lg": "lg"
        }
        
        input_component = dbc.Input(
            placeholder=placeholder,
            size=size_map.get(size),
            style=input_style,
            className=f"modern-input {className}",
            **kwargs
        )
        
        # 如果有图标，使用InputGroup
        if prefix_icon or suffix_icon:
            input_group_children = []
            
            if prefix_icon:
                input_group_children.append(
                    dbc.InputGroupText(
                        html.I(className=prefix_icon),
                        style={"backgroundColor": "transparent", "border": "none"}
                    )
                )
            
            input_group_children.append(input_component)
            
            if suffix_icon:
                input_group_children.append(
                    dbc.InputGroupText(
                        html.I(className=suffix_icon),
                        style={"backgroundColor": "transparent", "border": "none"}
                    )
                )
            
            components.append(dbc.InputGroup(input_group_children))
        else:
            components.append(input_component)
        
        # 帮助文本或错误信息
        if error_message:
            components.append(
                html.Small(error_message, style={
                    "color": design_tokens.colors.error_500,
                    "fontSize": design_tokens.typography.font_size_xs,
                    "marginTop": f"{design_tokens.spacing.xs}px"
                })
            )
        elif help_text:
            components.append(
                html.Small(help_text, style={
                    "color": design_tokens.colors.gray_600,
                    "fontSize": design_tokens.typography.font_size_xs,
                    "marginTop": f"{design_tokens.spacing.xs}px"
                })
            )
        
        return html.Div(components, className="modern-input-group")

class ModernAlert:
    """现代化警告组件"""
    
    @staticmethod
    def create(
        children,
        variant: str = "info",
        title: Optional[str] = None,
        dismissible: bool = False,
        icon: bool = True,
        className: str = ""
    ) -> dbc.Alert:
        """
        创建现代化警告框
        
        Args:
            children: 内容
            variant: 变体 (success, info, warning, error)
            title: 标题
            dismissible: 是否可关闭
            icon: 是否显示图标
            className: 额外CSS类名
            
        Returns:
            警告框组件
        """
        # 图标映射
        icon_map = {
            "success": "fas fa-check-circle",
            "info": "fas fa-info-circle",
            "warning": "fas fa-exclamation-triangle",
            "error": "fas fa-times-circle"
        }
        
        # 颜色映射
        color_map = {
            "success": "success",
            "info": "info",
            "warning": "warning",
            "error": "danger"
        }
        
        alert_content = []
        
        # 构建内容
        if icon or title:
            header_content = []
            
            if icon:
                header_content.append(
                    html.I(className=f"{icon_map.get(variant, 'fas fa-info-circle')} me-2")
                )
            
            if title:
                header_content.append(
                    html.Strong(title, className="me-2")
                )
            
            if header_content:
                alert_content.append(html.Div(header_content, className="d-flex align-items-center mb-1"))
        
        alert_content.append(children)
        
        alert_style = {
            "borderRadius": design_tokens.border_radius.md,
            "border": "none",
            "boxShadow": design_tokens.shadows.sm
        }
        
        return dbc.Alert(
            alert_content,
            color=color_map.get(variant, "info"),
            dismissible=dismissible,
            style=alert_style,
            className=f"modern-alert {className}"
        )

class ModernBadge:
    """现代化徽章组件"""
    
    @staticmethod
    def create(
        children,
        variant: str = "primary",
        size: str = "md",
        pill: bool = False,
        className: str = ""
    ) -> dbc.Badge:
        """
        创建现代化徽章
        
        Args:
            children: 内容
            variant: 变体 (primary, secondary, success, warning, error, light, dark)
            size: 大小 (sm, md, lg)
            pill: 是否为药丸形状
            className: 额外CSS类名
            
        Returns:
            徽章组件
        """
        # 大小样式映射
        size_styles = {
            "sm": {
                "fontSize": design_tokens.typography.font_size_xs,
                "padding": f"{design_tokens.spacing.xs//2}px {design_tokens.spacing.xs}px"
            },
            "md": {
                "fontSize": design_tokens.typography.font_size_sm,
                "padding": f"{design_tokens.spacing.xs}px {design_tokens.spacing.sm}px"
            },
            "lg": {
                "fontSize": design_tokens.typography.font_size_base,
                "padding": f"{design_tokens.spacing.sm}px {design_tokens.spacing.md}px"
            }
        }
        
        badge_style = {
            **size_styles.get(size, size_styles["md"]),
            "borderRadius": design_tokens.border_radius.full if pill else design_tokens.border_radius.md,
            "fontWeight": design_tokens.typography.font_weight_medium,
            "transition": design_tokens.transitions.all
        }
        
        # 颜色映射
        color_map = {
            "primary": "primary",
            "secondary": "secondary",
            "success": "success",
            "warning": "warning",
            "error": "danger",
            "light": "light",
            "dark": "dark"
        }
        
        return dbc.Badge(
            children,
            color=color_map.get(variant, "primary"),
            pill=pill,
            style=badge_style,
            className=f"modern-badge {className}"
        )

class ModernProgress:
    """现代化进度条组件"""
    
    @staticmethod
    def create(
        value: float,
        max_value: float = 100,
        variant: str = "primary",
        size: str = "md",
        striped: bool = False,
        animated: bool = False,
        show_label: bool = False,
        className: str = ""
    ) -> html.Div:
        """
        创建现代化进度条
        
        Args:
            value: 当前值
            max_value: 最大值
            variant: 变体 (primary, secondary, success, warning, error)
            size: 大小 (sm, md, lg)
            striped: 是否条纹
            animated: 是否动画
            show_label: 是否显示标签
            className: 额外CSS类名
            
        Returns:
            进度条组件
        """
        percentage = (value / max_value) * 100
        
        # 高度映射
        height_map = {
            "sm": "4px",
            "md": "8px",
            "lg": "12px"
        }
        
        # 颜色映射
        color_map = {
            "primary": "primary",
            "secondary": "secondary",
            "success": "success",
            "warning": "warning",
            "error": "danger"
        }
        
        progress_style = {
            "height": height_map.get(size, "8px"),
            "borderRadius": design_tokens.border_radius.full,
            "backgroundColor": design_tokens.colors.gray_200
        }
        
        components = []
        
        if show_label:
            components.append(
                html.Div([
                    html.Span(f"{percentage:.1f}%", style={
                        "fontSize": design_tokens.typography.font_size_sm,
                        "fontWeight": design_tokens.typography.font_weight_medium,
                        "color": design_tokens.colors.gray_700
                    })
                ], className="d-flex justify-content-between align-items-center mb-1")
            )
        
        components.append(
            dbc.Progress(
                value=percentage,
                color=color_map.get(variant, "primary"),
                striped=striped,
                animated=animated,
                style=progress_style,
                className=f"modern-progress {className}"
            )
        )
        
        return html.Div(components)

class ComponentLibrary:
    """组件库管理器"""
    
    def __init__(self):
        """初始化组件库"""
        self.card = ModernCard()
        self.button = ModernButton()
        self.input = ModernInput()
        self.alert = ModernAlert()
        self.badge = ModernBadge()
        self.progress = ModernProgress()
    
    def get_css_styles(self) -> str:
        """
        获取组件库CSS样式
        
        Returns:
            CSS样式字符串
        """
        return f"""
        /* 现代化组件库样式 */
        .modern-card {{
            transition: {design_tokens.transitions.all};
        }}
        
        .modern-card:hover {{
            transform: translateY(-2px);
            box-shadow: {design_tokens.shadows.lg};
        }}
        
        .modern-button {{
            transition: {design_tokens.transitions.all};
        }}
        
        .modern-button:hover {{
            transform: translateY(-1px);
        }}
        
        .modern-input:focus {{
            box-shadow: {design_tokens.shadows.focus};
            border-color: {design_tokens.colors.primary_500};
        }}
        
        .modern-alert {{
            border-left: 4px solid currentColor;
        }}
        
        .modern-badge {{
            transition: {design_tokens.transitions.all};
        }}
        
        .modern-progress .progress-bar {{
            transition: {design_tokens.transitions.all};
        }}
        """


# 全局组件库实例
component_library = ComponentLibrary()
