# -*- coding: utf-8 -*-
"""
设计系统 - 设计令牌定义
包括颜色规范、间距系统、字体系统、阴影效果等设计基础元素
"""

from typing import Dict, Any
from dataclasses import dataclass

@dataclass
class ColorPalette:
    """颜色调色板"""
    # 主色调
    primary_50: str = "#e3f2fd"
    primary_100: str = "#bbdefb"
    primary_200: str = "#90caf9"
    primary_300: str = "#64b5f6"
    primary_400: str = "#42a5f5"
    primary_500: str = "#2196f3"  # 主色
    primary_600: str = "#1e88e5"
    primary_700: str = "#1976d2"
    primary_800: str = "#1565c0"
    primary_900: str = "#0d47a1"
    
    # 辅助色调
    secondary_50: str = "#f3e5f5"
    secondary_100: str = "#e1bee7"
    secondary_200: str = "#ce93d8"
    secondary_300: str = "#ba68c8"
    secondary_400: str = "#ab47bc"
    secondary_500: str = "#9c27b0"  # 辅助色
    secondary_600: str = "#8e24aa"
    secondary_700: str = "#7b1fa2"
    secondary_800: str = "#6a1b9a"
    secondary_900: str = "#4a148c"
    
    # 成功色调
    success_50: str = "#e8f5e8"
    success_100: str = "#c8e6c9"
    success_200: str = "#a5d6a7"
    success_300: str = "#81c784"
    success_400: str = "#66bb6a"
    success_500: str = "#4caf50"  # 成功色
    success_600: str = "#43a047"
    success_700: str = "#388e3c"
    success_800: str = "#2e7d32"
    success_900: str = "#1b5e20"
    
    # 警告色调
    warning_50: str = "#fff8e1"
    warning_100: str = "#ffecb3"
    warning_200: str = "#ffe082"
    warning_300: str = "#ffd54f"
    warning_400: str = "#ffca28"
    warning_500: str = "#ffc107"  # 警告色
    warning_600: str = "#ffb300"
    warning_700: str = "#ffa000"
    warning_800: str = "#ff8f00"
    warning_900: str = "#ff6f00"
    
    # 错误色调
    error_50: str = "#ffebee"
    error_100: str = "#ffcdd2"
    error_200: str = "#ef9a9a"
    error_300: str = "#e57373"
    error_400: str = "#ef5350"
    error_500: str = "#f44336"  # 错误色
    error_600: str = "#e53935"
    error_700: str = "#d32f2f"
    error_800: str = "#c62828"
    error_900: str = "#b71c1c"
    
    # 信息色调
    info_50: str = "#e1f5fe"
    info_100: str = "#b3e5fc"
    info_200: str = "#81d4fa"
    info_300: str = "#4fc3f7"
    info_400: str = "#29b6f6"
    info_500: str = "#03a9f4"  # 信息色
    info_600: str = "#039be5"
    info_700: str = "#0288d1"
    info_800: str = "#0277bd"
    info_900: str = "#01579b"
    
    # 中性色调
    gray_50: str = "#fafafa"
    gray_100: str = "#f5f5f5"
    gray_200: str = "#eeeeee"
    gray_300: str = "#e0e0e0"
    gray_400: str = "#bdbdbd"
    gray_500: str = "#9e9e9e"
    gray_600: str = "#757575"
    gray_700: str = "#616161"
    gray_800: str = "#424242"
    gray_900: str = "#212121"
    
    # 特殊颜色
    white: str = "#ffffff"
    black: str = "#000000"
    transparent: str = "transparent"
    
    # 股票相关颜色
    stock_up: str = "#f44336"      # 上涨红色
    stock_down: str = "#4caf50"    # 下跌绿色
    stock_neutral: str = "#9e9e9e" # 平盘灰色

@dataclass
class Spacing:
    """间距系统"""
    # 基础间距单位 (4px)
    base: int = 4
    
    # 间距级别
    xs: int = 4    # 4px
    sm: int = 8    # 8px
    md: int = 16   # 16px
    lg: int = 24   # 24px
    xl: int = 32   # 32px
    xxl: int = 48  # 48px
    xxxl: int = 64 # 64px
    
    # 组件间距
    component_xs: int = 8
    component_sm: int = 12
    component_md: int = 16
    component_lg: int = 24
    component_xl: int = 32
    
    # 布局间距
    layout_xs: int = 16
    layout_sm: int = 24
    layout_md: int = 32
    layout_lg: int = 48
    layout_xl: int = 64

@dataclass
class Typography:
    """字体系统"""
    # 字体族
    font_family_primary: str = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif"
    font_family_mono: str = "'JetBrains Mono', 'Fira Code', 'Consolas', monospace"
    font_family_chinese: str = "'PingFang SC', 'Microsoft YaHei', 'SimHei', sans-serif"
    
    # 字体大小
    font_size_xs: str = "0.75rem"    # 12px
    font_size_sm: str = "0.875rem"   # 14px
    font_size_base: str = "1rem"     # 16px
    font_size_lg: str = "1.125rem"   # 18px
    font_size_xl: str = "1.25rem"    # 20px
    font_size_2xl: str = "1.5rem"    # 24px
    font_size_3xl: str = "1.875rem"  # 30px
    font_size_4xl: str = "2.25rem"   # 36px
    font_size_5xl: str = "3rem"      # 48px
    
    # 字体粗细
    font_weight_light: int = 300
    font_weight_normal: int = 400
    font_weight_medium: int = 500
    font_weight_semibold: int = 600
    font_weight_bold: int = 700
    font_weight_extrabold: int = 800
    
    # 行高
    line_height_tight: float = 1.25
    line_height_snug: float = 1.375
    line_height_normal: float = 1.5
    line_height_relaxed: float = 1.625
    line_height_loose: float = 2.0

@dataclass
class Shadows:
    """阴影系统"""
    # 基础阴影
    none: str = "none"
    sm: str = "0 1px 2px 0 rgba(0, 0, 0, 0.05)"
    base: str = "0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)"
    md: str = "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)"
    lg: str = "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)"
    xl: str = "0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)"
    xxl: str = "0 25px 50px -12px rgba(0, 0, 0, 0.25)"
    
    # 内阴影
    inner: str = "inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)"
    
    # 特殊阴影
    outline: str = "0 0 0 3px rgba(66, 153, 225, 0.5)"
    focus: str = "0 0 0 3px rgba(66, 153, 225, 0.5)"

@dataclass
class BorderRadius:
    """圆角系统"""
    none: str = "0"
    sm: str = "0.125rem"   # 2px
    base: str = "0.25rem"  # 4px
    md: str = "0.375rem"   # 6px
    lg: str = "0.5rem"     # 8px
    xl: str = "0.75rem"    # 12px
    xxl: str = "1rem"      # 16px
    full: str = "9999px"

@dataclass
class Breakpoints:
    """响应式断点"""
    xs: str = "0px"
    sm: str = "576px"
    md: str = "768px"
    lg: str = "992px"
    xl: str = "1200px"
    xxl: str = "1400px"

@dataclass
class ZIndex:
    """层级系统"""
    hide: int = -1
    auto: int = 0
    base: int = 1
    docked: int = 10
    dropdown: int = 1000
    sticky: int = 1100
    banner: int = 1200
    overlay: int = 1300
    modal: int = 1400
    popover: int = 1500
    skipLink: int = 1600
    toast: int = 1700
    tooltip: int = 1800

@dataclass
class Transitions:
    """过渡动画"""
    # 持续时间
    duration_fast: str = "150ms"
    duration_normal: str = "200ms"
    duration_slow: str = "300ms"
    duration_slower: str = "500ms"
    
    # 缓动函数
    ease_in: str = "cubic-bezier(0.4, 0, 1, 1)"
    ease_out: str = "cubic-bezier(0, 0, 0.2, 1)"
    ease_in_out: str = "cubic-bezier(0.4, 0, 0.2, 1)"
    
    # 常用过渡
    all: str = "all 200ms cubic-bezier(0.4, 0, 0.2, 1)"
    colors: str = "background-color 200ms cubic-bezier(0.4, 0, 0.2, 1), border-color 200ms cubic-bezier(0.4, 0, 0.2, 1), color 200ms cubic-bezier(0.4, 0, 0.2, 1), fill 200ms cubic-bezier(0.4, 0, 0.2, 1), stroke 200ms cubic-bezier(0.4, 0, 0.2, 1)"
    opacity: str = "opacity 200ms cubic-bezier(0.4, 0, 0.2, 1)"
    shadow: str = "box-shadow 200ms cubic-bezier(0.4, 0, 0.2, 1)"
    transform: str = "transform 200ms cubic-bezier(0.4, 0, 0.2, 1)"

class DesignTokens:
    """设计令牌管理器"""
    
    def __init__(self):
        """初始化设计令牌"""
        self.colors = ColorPalette()
        self.spacing = Spacing()
        self.typography = Typography()
        self.shadows = Shadows()
        self.border_radius = BorderRadius()
        self.breakpoints = Breakpoints()
        self.z_index = ZIndex()
        self.transitions = Transitions()
    
    def to_css_variables(self) -> str:
        """
        转换为CSS变量
        
        Returns:
            CSS变量字符串
        """
        css_vars = [":root {"]
        
        # 颜色变量
        for attr_name in dir(self.colors):
            if not attr_name.startswith('_'):
                value = getattr(self.colors, attr_name)
                css_name = f"--color-{attr_name.replace('_', '-')}"
                css_vars.append(f"  {css_name}: {value};")
        
        # 间距变量
        for attr_name in dir(self.spacing):
            if not attr_name.startswith('_') and attr_name != 'base':
                value = getattr(self.spacing, attr_name)
                css_name = f"--spacing-{attr_name.replace('_', '-')}"
                css_vars.append(f"  {css_name}: {value}px;")
        
        # 字体变量
        for attr_name in dir(self.typography):
            if not attr_name.startswith('_'):
                value = getattr(self.typography, attr_name)
                css_name = f"--typography-{attr_name.replace('_', '-')}"
                css_vars.append(f"  {css_name}: {value};")
        
        # 阴影变量
        for attr_name in dir(self.shadows):
            if not attr_name.startswith('_'):
                value = getattr(self.shadows, attr_name)
                css_name = f"--shadow-{attr_name.replace('_', '-')}"
                css_vars.append(f"  {css_name}: {value};")
        
        # 圆角变量
        for attr_name in dir(self.border_radius):
            if not attr_name.startswith('_'):
                value = getattr(self.border_radius, attr_name)
                css_name = f"--radius-{attr_name.replace('_', '-')}"
                css_vars.append(f"  {css_name}: {value};")
        
        css_vars.append("}")
        return "\n".join(css_vars)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            设计令牌字典
        """
        return {
            "colors": self.colors.__dict__,
            "spacing": self.spacing.__dict__,
            "typography": self.typography.__dict__,
            "shadows": self.shadows.__dict__,
            "borderRadius": self.border_radius.__dict__,
            "breakpoints": self.breakpoints.__dict__,
            "zIndex": self.z_index.__dict__,
            "transitions": self.transitions.__dict__
        }


# 全局设计令牌实例
design_tokens = DesignTokens()
