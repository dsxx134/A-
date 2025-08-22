# -*- coding: utf-8 -*-
"""
加载状态管理 - 用户体验增强的加载状态管理
提供统一的加载状态显示、进度条和加载动画
"""

import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
from dash import html, dcc
import dash_bootstrap_components as dbc

logger = logging.getLogger(__name__)

class LoadingType(Enum):
    """加载类型"""
    SPINNER = "spinner"         # 旋转加载器
    PROGRESS = "progress"       # 进度条
    SKELETON = "skeleton"       # 骨架屏
    OVERLAY = "overlay"         # 遮罩层
    DOTS = "dots"              # 点状加载器

class LoadingSize(Enum):
    """加载器大小"""
    SMALL = "sm"
    MEDIUM = "md"
    LARGE = "lg"
    EXTRA_LARGE = "xl"

@dataclass
class LoadingState:
    """加载状态"""
    is_loading: bool = False
    message: str = "正在加载..."
    progress: Optional[float] = None  # 0-100
    loading_type: LoadingType = LoadingType.SPINNER
    size: LoadingSize = LoadingSize.MEDIUM
    color: str = "primary"
    show_message: bool = True
    start_time: Optional[datetime] = None
    estimated_duration: Optional[int] = None  # 预估时长（秒）

class LoadingManager:
    """加载状态管理器"""
    
    def __init__(self):
        """初始化加载状态管理器"""
        self.loading_states: Dict[str, LoadingState] = {}
        self.global_loading = LoadingState()
        
        logger.info("加载状态管理器初始化完成")
    
    def start_loading(
        self,
        component_id: str,
        message: str = "正在加载...",
        loading_type: LoadingType = LoadingType.SPINNER,
        size: LoadingSize = LoadingSize.MEDIUM,
        color: str = "primary",
        estimated_duration: Optional[int] = None
    ) -> LoadingState:
        """
        开始加载状态
        
        Args:
            component_id: 组件ID
            message: 加载消息
            loading_type: 加载类型
            size: 加载器大小
            color: 颜色
            estimated_duration: 预估时长
            
        Returns:
            加载状态对象
        """
        loading_state = LoadingState(
            is_loading=True,
            message=message,
            loading_type=loading_type,
            size=size,
            color=color,
            start_time=datetime.now(),
            estimated_duration=estimated_duration
        )
        
        self.loading_states[component_id] = loading_state
        logger.debug(f"开始加载: {component_id} - {message}")
        
        return loading_state
    
    def update_progress(self, component_id: str, progress: float, message: Optional[str] = None):
        """
        更新加载进度
        
        Args:
            component_id: 组件ID
            progress: 进度值 (0-100)
            message: 更新消息
        """
        if component_id in self.loading_states:
            state = self.loading_states[component_id]
            state.progress = max(0, min(100, progress))
            if message:
                state.message = message
            
            logger.debug(f"更新进度: {component_id} - {progress}%")
    
    def stop_loading(self, component_id: str) -> bool:
        """
        停止加载状态
        
        Args:
            component_id: 组件ID
            
        Returns:
            是否成功停止
        """
        if component_id in self.loading_states:
            state = self.loading_states[component_id]
            state.is_loading = False
            
            # 计算加载时长
            if state.start_time:
                duration = (datetime.now() - state.start_time).total_seconds()
                logger.debug(f"加载完成: {component_id} - 耗时{duration:.2f}秒")
            
            del self.loading_states[component_id]
            return True
        
        return False
    
    def get_loading_state(self, component_id: str) -> Optional[LoadingState]:
        """
        获取加载状态
        
        Args:
            component_id: 组件ID
            
        Returns:
            加载状态对象
        """
        return self.loading_states.get(component_id)
    
    def is_loading(self, component_id: str) -> bool:
        """
        检查是否正在加载
        
        Args:
            component_id: 组件ID
            
        Returns:
            是否正在加载
        """
        state = self.get_loading_state(component_id)
        return state.is_loading if state else False
    
    def create_loading_component(
        self,
        component_id: str,
        children: Any = None,
        loading_state: Optional[LoadingState] = None
    ) -> html.Div:
        """
        创建加载组件
        
        Args:
            component_id: 组件ID
            children: 子组件
            loading_state: 加载状态
            
        Returns:
            加载组件
        """
        state = loading_state or self.get_loading_state(component_id)
        
        if not state or not state.is_loading:
            return html.Div(children, id=component_id)
        
        # 根据加载类型创建不同的加载器
        if state.loading_type == LoadingType.SPINNER:
            loader = self._create_spinner_loader(state)
        elif state.loading_type == LoadingType.PROGRESS:
            loader = self._create_progress_loader(state)
        elif state.loading_type == LoadingType.SKELETON:
            loader = self._create_skeleton_loader(state)
        elif state.loading_type == LoadingType.OVERLAY:
            loader = self._create_overlay_loader(state, children)
        elif state.loading_type == LoadingType.DOTS:
            loader = self._create_dots_loader(state)
        else:
            loader = self._create_spinner_loader(state)
        
        return html.Div([
            loader,
            html.Div(children, style={"display": "none"} if state.is_loading else {})
        ], id=component_id, className="loading-container")
    
    def _create_spinner_loader(self, state: LoadingState) -> html.Div:
        """创建旋转加载器"""
        size_map = {
            LoadingSize.SMALL: "sm",
            LoadingSize.MEDIUM: "md",
            LoadingSize.LARGE: "lg",
            LoadingSize.EXTRA_LARGE: "xl"
        }
        
        spinner = dbc.Spinner(
            color=state.color,
            size=size_map[state.size],
            className="loading-spinner"
        )
        
        components = [spinner]
        
        if state.show_message:
            components.append(
                html.P(state.message, className="loading-message mt-3 text-muted")
            )
        
        # 添加预估时间
        if state.estimated_duration and state.start_time:
            elapsed = (datetime.now() - state.start_time).total_seconds()
            remaining = max(0, state.estimated_duration - elapsed)
            
            if remaining > 0:
                components.append(
                    html.Small(
                        f"预计还需 {remaining:.0f} 秒",
                        className="loading-estimate text-muted"
                    )
                )
        
        return html.Div(
            components,
            className="loading-spinner-container text-center py-4"
        )
    
    def _create_progress_loader(self, state: LoadingState) -> html.Div:
        """创建进度条加载器"""
        progress_value = state.progress or 0
        
        progress_bar = dbc.Progress(
            value=progress_value,
            color=state.color,
            striped=True,
            animated=True,
            className="loading-progress mb-2"
        )
        
        components = [progress_bar]
        
        if state.show_message:
            components.append(
                html.P(
                    f"{state.message} ({progress_value:.0f}%)",
                    className="loading-message text-center text-muted"
                )
            )
        
        return html.Div(
            components,
            className="loading-progress-container py-4"
        )
    
    def _create_skeleton_loader(self, state: LoadingState) -> html.Div:
        """创建骨架屏加载器"""
        skeleton_lines = []
        
        # 创建多行骨架屏
        for i in range(5):
            width = "100%" if i < 4 else "60%"
            skeleton_lines.append(
                html.Div(
                    className=f"skeleton-line mb-2",
                    style={
                        "height": "1rem",
                        "width": width,
                        "backgroundColor": "#e9ecef",
                        "borderRadius": "0.25rem",
                        "animation": "skeleton-loading 1.5s ease-in-out infinite"
                    }
                )
            )
        
        return html.Div([
            html.Div(skeleton_lines, className="skeleton-content"),
            html.P(state.message, className="loading-message text-center text-muted mt-3") if state.show_message else None
        ], className="loading-skeleton-container py-4")
    
    def _create_overlay_loader(self, state: LoadingState, children: Any) -> html.Div:
        """创建遮罩层加载器"""
        overlay = html.Div([
            html.Div([
                dbc.Spinner(color=state.color, size="lg"),
                html.P(state.message, className="loading-message mt-3 text-white") if state.show_message else None
            ], className="loading-overlay-content")
        ], className="loading-overlay")
        
        return html.Div([
            html.Div(children, className="loading-overlay-target"),
            overlay
        ], className="loading-overlay-container position-relative")
    
    def _create_dots_loader(self, state: LoadingState) -> html.Div:
        """创建点状加载器"""
        dots = []
        for i in range(3):
            dots.append(
                html.Div(
                    className=f"loading-dot loading-dot-{i+1}",
                    style={
                        "width": "8px",
                        "height": "8px",
                        "backgroundColor": f"var(--bs-{state.color})",
                        "borderRadius": "50%",
                        "display": "inline-block",
                        "margin": "0 2px",
                        "animation": f"loading-dots 1.4s ease-in-out {i*0.16}s infinite both"
                    }
                )
            )
        
        components = [
            html.Div(dots, className="loading-dots-container text-center mb-3")
        ]
        
        if state.show_message:
            components.append(
                html.P(state.message, className="loading-message text-center text-muted")
            )
        
        return html.Div(
            components,
            className="loading-dots-wrapper py-4"
        )
    
    def create_loading_button(
        self,
        button_id: str,
        text: str,
        loading_text: str = "加载中...",
        is_loading: bool = False,
        color: str = "primary",
        size: str = "md",
        disabled: bool = False,
        **kwargs
    ) -> dbc.Button:
        """
        创建带加载状态的按钮
        
        Args:
            button_id: 按钮ID
            text: 按钮文本
            loading_text: 加载时文本
            is_loading: 是否加载中
            color: 按钮颜色
            size: 按钮大小
            disabled: 是否禁用
            **kwargs: 其他按钮属性
            
        Returns:
            按钮组件
        """
        button_content = []
        
        if is_loading:
            button_content.extend([
                dbc.Spinner(size="sm", className="me-2"),
                loading_text
            ])
        else:
            button_content.append(text)
        
        return dbc.Button(
            button_content,
            id=button_id,
            color=color,
            size=size,
            disabled=disabled or is_loading,
            className="loading-button",
            **kwargs
        )
    
    def create_loading_card(
        self,
        card_id: str,
        title: str,
        content: Any = None,
        is_loading: bool = False,
        loading_message: str = "正在加载数据...",
        **kwargs
    ) -> dbc.Card:
        """
        创建带加载状态的卡片
        
        Args:
            card_id: 卡片ID
            title: 卡片标题
            content: 卡片内容
            is_loading: 是否加载中
            loading_message: 加载消息
            **kwargs: 其他卡片属性
            
        Returns:
            卡片组件
        """
        if is_loading:
            card_content = html.Div([
                dbc.Spinner(color="primary", className="mb-3"),
                html.P(loading_message, className="text-muted text-center")
            ], className="text-center py-4")
        else:
            card_content = content
        
        return dbc.Card([
            dbc.CardHeader(html.H5(title, className="mb-0")),
            dbc.CardBody(card_content)
        ], id=card_id, className="loading-card", **kwargs)
    
    def get_loading_css(self) -> str:
        """获取加载动画CSS"""
        return """
        <style>
        @keyframes skeleton-loading {
            0% { opacity: 1; }
            50% { opacity: 0.4; }
            100% { opacity: 1; }
        }
        
        @keyframes loading-dots {
            0%, 80%, 100% { 
                transform: scale(0);
                opacity: 0.5;
            }
            40% { 
                transform: scale(1);
                opacity: 1;
            }
        }
        
        .loading-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }
        
        .loading-overlay-content {
            text-align: center;
            color: white;
        }
        
        .loading-container {
            min-height: 100px;
        }
        
        .loading-button:disabled {
            cursor: not-allowed;
        }
        </style>
        """
