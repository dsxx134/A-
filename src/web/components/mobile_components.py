# -*- coding: utf-8 -*-
"""
移动端优化组件 - 专为移动设备优化的UI组件
"""

import logging
from typing import Dict, List, Optional, Any, Union
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback

from ..design_system import design_tokens, theme_system, icon_system

logger = logging.getLogger(__name__)

class MobileDrawer:
    """移动端抽屉组件"""
    
    @staticmethod
    def create(
        children,
        position: str = "left",
        width: str = "280px",
        backdrop: bool = True,
        swipe_to_close: bool = True,
        className: str = ""
    ) -> html.Div:
        """
        创建移动端抽屉
        
        Args:
            children: 抽屉内容
            position: 位置 (left, right, top, bottom)
            width: 宽度（left/right时）或高度（top/bottom时）
            backdrop: 是否显示背景遮罩
            swipe_to_close: 是否支持滑动关闭
            className: 额外CSS类名
            
        Returns:
            抽屉组件
        """
        # 根据位置设置样式
        position_styles = {
            "left": {
                "left": "0",
                "top": "0",
                "width": width,
                "height": "100vh",
                "transform": "translateX(-100%)"
            },
            "right": {
                "right": "0",
                "top": "0",
                "width": width,
                "height": "100vh",
                "transform": "translateX(100%)"
            },
            "top": {
                "top": "0",
                "left": "0",
                "width": "100vw",
                "height": width,
                "transform": "translateY(-100%)"
            },
            "bottom": {
                "bottom": "0",
                "left": "0",
                "width": "100vw",
                "height": width,
                "transform": "translateY(100%)"
            }
        }
        
        drawer_style = {
            "position": "fixed",
            "zIndex": design_tokens.z_index.modal,
            "backgroundColor": "var(--theme-surface-primary)",
            "boxShadow": design_tokens.shadows.xl,
            "transition": f"transform {design_tokens.transitions.duration_normal} {design_tokens.transitions.ease_in_out}",
            **position_styles.get(position, position_styles["left"])
        }
        
        # 背景遮罩
        backdrop_element = html.Div(
            id="drawer-backdrop",
            style={
                "position": "fixed",
                "top": "0",
                "left": "0",
                "width": "100vw",
                "height": "100vh",
                "backgroundColor": "var(--theme-background-overlay)",
                "zIndex": design_tokens.z_index.overlay,
                "opacity": "0",
                "visibility": "hidden",
                "transition": f"opacity {design_tokens.transitions.duration_normal}, visibility {design_tokens.transitions.duration_normal}"
            }
        ) if backdrop else None
        
        # 抽屉内容
        drawer_content = html.Div(
            children,
            id="mobile-drawer",
            style=drawer_style,
            className=f"mobile-drawer drawer-{position} {className}"
        )
        
        # CSS样式
        drawer_css = f"""
        .mobile-drawer.open {{
            transform: translate(0, 0) !important;
        }}
        
        .drawer-backdrop.show {{
            opacity: 1 !important;
            visibility: visible !important;
        }}
        
        /* 滑动手势支持 */
        .mobile-drawer {{
            touch-action: pan-y;
        }}
        
        .mobile-drawer.swipe-enabled {{
            transition: transform 0.1s ease-out;
        }}
        """
        
        components = [html.Style(drawer_css)]
        if backdrop_element:
            components.append(backdrop_element)
        components.append(drawer_content)
        
        return html.Div(components)

class MobileBottomSheet:
    """移动端底部弹出层"""
    
    @staticmethod
    def create(
        children,
        height: str = "50vh",
        handle: bool = True,
        backdrop: bool = True,
        className: str = ""
    ) -> html.Div:
        """
        创建移动端底部弹出层
        
        Args:
            children: 内容
            height: 高度
            handle: 是否显示拖拽手柄
            backdrop: 是否显示背景遮罩
            className: 额外CSS类名
            
        Returns:
            底部弹出层组件
        """
        # 拖拽手柄
        handle_element = html.Div(
            style={
                "width": "40px",
                "height": "4px",
                "backgroundColor": "var(--theme-border-secondary)",
                "borderRadius": "2px",
                "margin": f"{design_tokens.spacing.sm}px auto",
                "cursor": "grab"
            }
        ) if handle else None
        
        # 内容区域
        content_area = html.Div([
            handle_element,
            html.Div(children, style={"padding": f"0 {design_tokens.spacing.md}px {design_tokens.spacing.md}px"})
        ])
        
        # 底部弹出层样式
        sheet_style = {
            "position": "fixed",
            "bottom": "0",
            "left": "0",
            "right": "0",
            "height": height,
            "backgroundColor": "var(--theme-surface-primary)",
            "borderTopLeftRadius": design_tokens.border_radius.xl,
            "borderTopRightRadius": design_tokens.border_radius.xl,
            "boxShadow": design_tokens.shadows.xl,
            "zIndex": design_tokens.z_index.modal,
            "transform": "translateY(100%)",
            "transition": f"transform {design_tokens.transitions.duration_normal} {design_tokens.transitions.ease_in_out}"
        }
        
        # 背景遮罩
        backdrop_element = html.Div(
            id="bottom-sheet-backdrop",
            style={
                "position": "fixed",
                "top": "0",
                "left": "0",
                "width": "100vw",
                "height": "100vh",
                "backgroundColor": "var(--theme-background-overlay)",
                "zIndex": design_tokens.z_index.overlay,
                "opacity": "0",
                "visibility": "hidden",
                "transition": f"opacity {design_tokens.transitions.duration_normal}, visibility {design_tokens.transitions.duration_normal}"
            }
        ) if backdrop else None
        
        # CSS样式
        sheet_css = """
        .mobile-bottom-sheet.open {
            transform: translateY(0) !important;
        }
        
        .bottom-sheet-backdrop.show {
            opacity: 1 !important;
            visibility: visible !important;
        }
        
        /* 拖拽支持 */
        .mobile-bottom-sheet {
            touch-action: pan-y;
        }
        """
        
        components = [html.Style(sheet_css)]
        if backdrop_element:
            components.append(backdrop_element)
        components.append(
            html.Div(
                content_area,
                id="mobile-bottom-sheet",
                style=sheet_style,
                className=f"mobile-bottom-sheet {className}"
            )
        )
        
        return html.Div(components)

class MobileActionSheet:
    """移动端操作表单"""
    
    @staticmethod
    def create(
        actions: List[Dict[str, Any]],
        title: Optional[str] = None,
        cancel_text: str = "取消",
        className: str = ""
    ) -> html.Div:
        """
        创建移动端操作表单
        
        Args:
            actions: 操作列表
            title: 标题
            cancel_text: 取消按钮文本
            className: 额外CSS类名
            
        Returns:
            操作表单组件
        """
        sheet_content = []
        
        # 标题
        if title:
            sheet_content.append(
                html.Div(
                    title,
                    style={
                        "padding": f"{design_tokens.spacing.md}px",
                        "textAlign": "center",
                        "fontSize": design_tokens.typography.font_size_lg,
                        "fontWeight": design_tokens.typography.font_weight_semibold,
                        "color": "var(--theme-text-primary)",
                        "borderBottom": f"1px solid var(--theme-border-primary)"
                    }
                )
            )
        
        # 操作按钮
        action_buttons = []
        for action in actions:
            button_style = {
                "width": "100%",
                "padding": f"{design_tokens.spacing.md}px",
                "border": "none",
                "backgroundColor": "transparent",
                "color": action.get("color", "var(--theme-text-primary)"),
                "fontSize": design_tokens.typography.font_size_base,
                "textAlign": "left",
                "cursor": "pointer",
                "transition": design_tokens.transitions.all,
                "borderBottom": f"1px solid var(--theme-border-primary)"
            }
            
            if action.get("destructive"):
                button_style["color"] = "var(--theme-brand-error)"
            
            button_content = []
            if action.get("icon"):
                button_content.append(
                    icon_system.get_icon(
                        action["icon"],
                        size="sm",
                        className="me-2",
                        color="currentColor"
                    )
                )
            button_content.append(action["label"])
            
            action_buttons.append(
                html.Button(
                    button_content,
                    id=action.get("id", f"action-{action['label'].replace(' ', '-').lower()}"),
                    style=button_style,
                    className="action-sheet-button"
                )
            )
        
        sheet_content.append(html.Div(action_buttons))
        
        # 取消按钮
        cancel_button = html.Button(
            cancel_text,
            id="action-sheet-cancel",
            style={
                "width": "100%",
                "padding": f"{design_tokens.spacing.md}px",
                "border": "none",
                "backgroundColor": "var(--theme-surface-secondary)",
                "color": "var(--theme-text-primary)",
                "fontSize": design_tokens.typography.font_size_base,
                "fontWeight": design_tokens.typography.font_weight_medium,
                "cursor": "pointer",
                "marginTop": design_tokens.spacing.sm,
                "borderRadius": design_tokens.border_radius.md
            }
        )
        
        sheet_content.append(cancel_button)
        
        # 使用底部弹出层
        return MobileBottomSheet.create(
            sheet_content,
            height="auto",
            handle=False,
            className=f"mobile-action-sheet {className}"
        )

class MobileSwipeCard:
    """移动端滑动卡片"""
    
    @staticmethod
    def create(
        content,
        left_action: Optional[Dict[str, Any]] = None,
        right_action: Optional[Dict[str, Any]] = None,
        className: str = ""
    ) -> html.Div:
        """
        创建移动端滑动卡片
        
        Args:
            content: 卡片内容
            left_action: 左滑动作
            right_action: 右滑动作
            className: 额外CSS类名
            
        Returns:
            滑动卡片组件
        """
        # 左侧操作
        left_action_element = None
        if left_action:
            left_action_element = html.Div(
                [
                    icon_system.get_icon(
                        left_action.get("icon", "check"),
                        size="md",
                        color="white"
                    ),
                    html.Span(left_action.get("label", ""), className="ms-2")
                ],
                style={
                    "position": "absolute",
                    "left": "0",
                    "top": "0",
                    "bottom": "0",
                    "width": "80px",
                    "backgroundColor": left_action.get("color", design_tokens.colors.success_500),
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "color": "white",
                    "fontSize": design_tokens.typography.font_size_sm
                },
                className="swipe-action swipe-left"
            )
        
        # 右侧操作
        right_action_element = None
        if right_action:
            right_action_element = html.Div(
                [
                    icon_system.get_icon(
                        right_action.get("icon", "delete"),
                        size="md",
                        color="white"
                    ),
                    html.Span(right_action.get("label", ""), className="ms-2")
                ],
                style={
                    "position": "absolute",
                    "right": "0",
                    "top": "0",
                    "bottom": "0",
                    "width": "80px",
                    "backgroundColor": right_action.get("color", design_tokens.colors.error_500),
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "color": "white",
                    "fontSize": design_tokens.typography.font_size_sm
                },
                className="swipe-action swipe-right"
            )
        
        # 卡片内容
        card_content = html.Div(
            content,
            style={
                "position": "relative",
                "zIndex": "2",
                "backgroundColor": "var(--theme-surface-primary)",
                "padding": design_tokens.spacing.md,
                "transition": f"transform {design_tokens.transitions.duration_fast} ease-out",
                "touchAction": "pan-x"
            },
            className="swipe-card-content"
        )
        
        # CSS样式
        swipe_css = """
        .mobile-swipe-card {
            position: relative;
            overflow: hidden;
            border-radius: var(--radius-md);
            box-shadow: var(--shadow-sm);
            margin-bottom: var(--spacing-sm);
        }
        
        .swipe-card-content.swiping {
            transition: none;
        }
        
        .swipe-action {
            opacity: 0;
            transition: opacity var(--transitions-duration-fast);
        }
        
        .mobile-swipe-card.swiping .swipe-action {
            opacity: 1;
        }
        """
        
        return html.Div([
            html.Style(swipe_css),
            html.Div([
                left_action_element,
                right_action_element,
                card_content
            ], className=f"mobile-swipe-card {className}")
        ])

class MobilePullToRefresh:
    """移动端下拉刷新"""
    
    @staticmethod
    def create(
        children,
        refresh_threshold: int = 60,
        className: str = ""
    ) -> html.Div:
        """
        创建移动端下拉刷新
        
        Args:
            children: 内容
            refresh_threshold: 刷新阈值（像素）
            className: 额外CSS类名
            
        Returns:
            下拉刷新组件
        """
        # 刷新指示器
        refresh_indicator = html.Div([
            html.Div(
                icon_system.get_icon("refresh", size="md", animation="spin"),
                id="refresh-icon",
                style={"opacity": "0", "transform": "scale(0.8)"}
            ),
            html.Div(
                "下拉刷新",
                id="refresh-text",
                style={
                    "fontSize": design_tokens.typography.font_size_sm,
                    "color": "var(--theme-text-secondary)",
                    "marginTop": design_tokens.spacing.xs
                }
            )
        ], style={
            "position": "absolute",
            "top": f"-{refresh_threshold + 20}px",
            "left": "50%",
            "transform": "translateX(-50%)",
            "textAlign": "center",
            "transition": f"opacity {design_tokens.transitions.duration_fast}, transform {design_tokens.transitions.duration_fast}",
            "zIndex": "10"
        }, id="refresh-indicator")
        
        # 内容容器
        content_container = html.Div(
            children,
            style={
                "position": "relative",
                "transition": f"transform {design_tokens.transitions.duration_fast} ease-out",
                "touchAction": "pan-y"
            },
            id="pull-refresh-content"
        )
        
        # CSS样式
        pull_refresh_css = f"""
        .mobile-pull-refresh {{
            position: relative;
            overflow: hidden;
            height: 100%;
        }}
        
        .pull-refresh-content.pulling {{
            transition: none;
        }}
        
        .pull-refresh-content.refreshing {{
            transform: translateY({refresh_threshold}px);
        }}
        
        .refresh-indicator.show {{
            opacity: 1 !important;
            transform: translateX(-50%) scale(1) !important;
        }}
        """
        
        return html.Div([
            html.Style(pull_refresh_css),
            html.Div([
                refresh_indicator,
                content_container
            ], className=f"mobile-pull-refresh {className}")
        ])

def register_mobile_callbacks(app):
    """注册移动端组件回调函数"""
    
    # 这里可以添加移动端特定的回调函数
    # 由于涉及复杂的触摸事件处理，建议使用clientside_callback
    pass
