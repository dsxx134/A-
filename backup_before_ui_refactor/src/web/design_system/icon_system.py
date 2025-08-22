# -*- coding: utf-8 -*-
"""
图标系统 - 统一的图标管理和使用
基于Font Awesome和自定义图标的图标系统
"""

import logging
from typing import Dict, List, Optional, Any
from dash import html

logger = logging.getLogger(__name__)

class IconSystem:
    """图标系统管理器"""
    
    def __init__(self):
        """初始化图标系统"""
        # 定义图标映射
        self.icons = {
            # 通用图标
            "home": "fas fa-home",
            "dashboard": "fas fa-tachometer-alt",
            "settings": "fas fa-cog",
            "user": "fas fa-user",
            "users": "fas fa-users",
            "search": "fas fa-search",
            "filter": "fas fa-filter",
            "sort": "fas fa-sort",
            "refresh": "fas fa-sync-alt",
            "download": "fas fa-download",
            "upload": "fas fa-upload",
            "export": "fas fa-file-export",
            "import": "fas fa-file-import",
            "print": "fas fa-print",
            "share": "fas fa-share-alt",
            "copy": "fas fa-copy",
            "edit": "fas fa-edit",
            "delete": "fas fa-trash",
            "save": "fas fa-save",
            "cancel": "fas fa-times",
            "confirm": "fas fa-check",
            "add": "fas fa-plus",
            "remove": "fas fa-minus",
            "close": "fas fa-times",
            "menu": "fas fa-bars",
            "more": "fas fa-ellipsis-h",
            "expand": "fas fa-expand",
            "collapse": "fas fa-compress",
            "fullscreen": "fas fa-expand-arrows-alt",
            "minimize": "fas fa-window-minimize",
            "maximize": "fas fa-window-maximize",
            
            # 导航图标
            "arrow_up": "fas fa-arrow-up",
            "arrow_down": "fas fa-arrow-down",
            "arrow_left": "fas fa-arrow-left",
            "arrow_right": "fas fa-arrow-right",
            "chevron_up": "fas fa-chevron-up",
            "chevron_down": "fas fa-chevron-down",
            "chevron_left": "fas fa-chevron-left",
            "chevron_right": "fas fa-chevron-right",
            "caret_up": "fas fa-caret-up",
            "caret_down": "fas fa-caret-down",
            "caret_left": "fas fa-caret-left",
            "caret_right": "fas fa-caret-right",
            
            # 状态图标
            "success": "fas fa-check-circle",
            "error": "fas fa-times-circle",
            "warning": "fas fa-exclamation-triangle",
            "info": "fas fa-info-circle",
            "loading": "fas fa-spinner",
            "pending": "fas fa-clock",
            "completed": "fas fa-check",
            "failed": "fas fa-times",
            "active": "fas fa-circle",
            "inactive": "fas fa-circle",
            
            # 金融/股票图标
            "chart_line": "fas fa-chart-line",
            "chart_bar": "fas fa-chart-bar",
            "chart_pie": "fas fa-chart-pie",
            "chart_area": "fas fa-chart-area",
            "trending_up": "fas fa-trending-up",
            "trending_down": "fas fa-trending-down",
            "trending_flat": "fas fa-minus",
            "stock_up": "fas fa-arrow-up",
            "stock_down": "fas fa-arrow-down",
            "stock_flat": "fas fa-minus",
            "money": "fas fa-dollar-sign",
            "yuan": "fas fa-yen-sign",
            "calculator": "fas fa-calculator",
            "percentage": "fas fa-percentage",
            "balance": "fas fa-balance-scale",
            "wallet": "fas fa-wallet",
            "bank": "fas fa-university",
            "investment": "fas fa-chart-line",
            "portfolio": "fas fa-briefcase",
            "strategy": "fas fa-chess",
            "backtest": "fas fa-history",
            "analysis": "fas fa-analytics",
            "report": "fas fa-file-alt",
            "alert": "fas fa-bell",
            "notification": "fas fa-bell",
            
            # 数据图标
            "database": "fas fa-database",
            "table": "fas fa-table",
            "list": "fas fa-list",
            "grid": "fas fa-th",
            "calendar": "fas fa-calendar",
            "clock": "fas fa-clock",
            "date": "fas fa-calendar-day",
            "time": "fas fa-clock",
            "timeline": "fas fa-stream",
            "history": "fas fa-history",
            "archive": "fas fa-archive",
            "folder": "fas fa-folder",
            "file": "fas fa-file",
            "document": "fas fa-file-alt",
            "pdf": "fas fa-file-pdf",
            "excel": "fas fa-file-excel",
            "csv": "fas fa-file-csv",
            "json": "fas fa-file-code",
            
            # 工具图标
            "tools": "fas fa-tools",
            "wrench": "fas fa-wrench",
            "hammer": "fas fa-hammer",
            "screwdriver": "fas fa-screwdriver",
            "gear": "fas fa-cog",
            "gears": "fas fa-cogs",
            "magic": "fas fa-magic",
            "wand": "fas fa-magic",
            "brush": "fas fa-paint-brush",
            "palette": "fas fa-palette",
            "eyedropper": "fas fa-eye-dropper",
            "ruler": "fas fa-ruler",
            "compass": "fas fa-compass",
            "microscope": "fas fa-microscope",
            "telescope": "fas fa-search-plus",
            
            # 通信图标
            "email": "fas fa-envelope",
            "message": "fas fa-comment",
            "chat": "fas fa-comments",
            "phone": "fas fa-phone",
            "mobile": "fas fa-mobile-alt",
            "fax": "fas fa-fax",
            "wifi": "fas fa-wifi",
            "signal": "fas fa-signal",
            "bluetooth": "fab fa-bluetooth",
            "network": "fas fa-network-wired",
            "globe": "fas fa-globe",
            "link": "fas fa-link",
            "unlink": "fas fa-unlink",
            
            # 媒体图标
            "play": "fas fa-play",
            "pause": "fas fa-pause",
            "stop": "fas fa-stop",
            "record": "fas fa-circle",
            "forward": "fas fa-forward",
            "backward": "fas fa-backward",
            "skip_next": "fas fa-step-forward",
            "skip_previous": "fas fa-step-backward",
            "repeat": "fas fa-redo",
            "shuffle": "fas fa-random",
            "volume_up": "fas fa-volume-up",
            "volume_down": "fas fa-volume-down",
            "volume_mute": "fas fa-volume-mute",
            "volume_off": "fas fa-volume-off",
            
            # 安全图标
            "lock": "fas fa-lock",
            "unlock": "fas fa-unlock",
            "key": "fas fa-key",
            "shield": "fas fa-shield-alt",
            "security": "fas fa-shield-alt",
            "privacy": "fas fa-user-secret",
            "password": "fas fa-key",
            "fingerprint": "fas fa-fingerprint",
            "eye": "fas fa-eye",
            "eye_slash": "fas fa-eye-slash",
            "visible": "fas fa-eye",
            "hidden": "fas fa-eye-slash",
            
            # 天气图标
            "sun": "fas fa-sun",
            "moon": "fas fa-moon",
            "cloud": "fas fa-cloud",
            "rain": "fas fa-cloud-rain",
            "snow": "fas fa-snowflake",
            "wind": "fas fa-wind",
            "temperature": "fas fa-thermometer-half",
            
            # 社交图标
            "facebook": "fab fa-facebook",
            "twitter": "fab fa-twitter",
            "linkedin": "fab fa-linkedin",
            "github": "fab fa-github",
            "instagram": "fab fa-instagram",
            "youtube": "fab fa-youtube",
            "wechat": "fab fa-weixin",
            "qq": "fab fa-qq",
            "weibo": "fab fa-weibo",
            
            # 品牌图标
            "apple": "fab fa-apple",
            "google": "fab fa-google",
            "microsoft": "fab fa-microsoft",
            "amazon": "fab fa-amazon",
            "android": "fab fa-android",
            "windows": "fab fa-windows",
            "linux": "fab fa-linux",
            "chrome": "fab fa-chrome",
            "firefox": "fab fa-firefox",
            "safari": "fab fa-safari",
            "edge": "fab fa-edge"
        }
        
        # 图标大小映射
        self.sizes = {
            "xs": "fa-xs",
            "sm": "fa-sm",
            "md": "",
            "lg": "fa-lg",
            "xl": "fa-2x",
            "2xl": "fa-3x",
            "3xl": "fa-4x",
            "4xl": "fa-5x"
        }
        
        # 图标动画
        self.animations = {
            "spin": "fa-spin",
            "pulse": "fa-pulse",
            "bounce": "fa-bounce",
            "shake": "fa-shake",
            "flip": "fa-flip",
            "beat": "fa-beat"
        }
        
        logger.info("图标系统初始化完成")
    
    def get_icon(
        self,
        name: str,
        size: str = "md",
        color: Optional[str] = None,
        animation: Optional[str] = None,
        className: str = "",
        style: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> html.I:
        """
        获取图标组件
        
        Args:
            name: 图标名称
            size: 图标大小 (xs, sm, md, lg, xl, 2xl, 3xl, 4xl)
            color: 图标颜色
            animation: 动画效果 (spin, pulse, bounce, shake, flip, beat)
            className: 额外CSS类名
            style: 内联样式
            **kwargs: 其他属性
            
        Returns:
            图标组件
        """
        # 获取图标类名
        icon_class = self.icons.get(name, f"fas fa-{name}")
        
        # 构建完整类名
        classes = [icon_class]
        
        # 添加大小类
        size_class = self.sizes.get(size, "")
        if size_class:
            classes.append(size_class)
        
        # 添加动画类
        if animation:
            animation_class = self.animations.get(animation, "")
            if animation_class:
                classes.append(animation_class)
        
        # 添加额外类名
        if className:
            classes.append(className)
        
        # 构建样式
        icon_style = style or {}
        if color:
            icon_style["color"] = color
        
        return html.I(
            className=" ".join(classes),
            style=icon_style,
            **kwargs
        )
    
    def get_stock_icon(self, trend: str, **kwargs) -> html.I:
        """
        获取股票趋势图标
        
        Args:
            trend: 趋势 (up, down, flat)
            **kwargs: 其他属性
            
        Returns:
            股票图标组件
        """
        icon_map = {
            "up": "stock_up",
            "down": "stock_down",
            "flat": "stock_flat"
        }
        
        color_map = {
            "up": "#f44336",    # 红色
            "down": "#4caf50",  # 绿色
            "flat": "#9e9e9e"   # 灰色
        }
        
        icon_name = icon_map.get(trend, "stock_flat")
        color = kwargs.pop("color", color_map.get(trend))
        
        return self.get_icon(icon_name, color=color, **kwargs)
    
    def get_status_icon(self, status: str, **kwargs) -> html.I:
        """
        获取状态图标
        
        Args:
            status: 状态 (success, error, warning, info, loading, pending)
            **kwargs: 其他属性
            
        Returns:
            状态图标组件
        """
        color_map = {
            "success": "#4caf50",
            "error": "#f44336",
            "warning": "#ff9800",
            "info": "#2196f3",
            "loading": "#9e9e9e",
            "pending": "#ff9800"
        }
        
        animation_map = {
            "loading": "spin"
        }
        
        color = kwargs.pop("color", color_map.get(status))
        animation = kwargs.pop("animation", animation_map.get(status))
        
        return self.get_icon(status, color=color, animation=animation, **kwargs)
    
    def list_icons(self, category: Optional[str] = None) -> List[str]:
        """
        列出可用图标
        
        Args:
            category: 图标分类（可选）
            
        Returns:
            图标名称列表
        """
        if category:
            # 简单的分类过滤（基于名称前缀）
            category_prefixes = {
                "chart": ["chart_", "trending_"],
                "stock": ["stock_", "money", "yuan", "investment"],
                "navigation": ["arrow_", "chevron_", "caret_"],
                "status": ["success", "error", "warning", "info", "loading"],
                "media": ["play", "pause", "stop", "volume_"],
                "social": ["facebook", "twitter", "linkedin", "github"],
                "file": ["file", "pdf", "excel", "csv", "json"]
            }
            
            prefixes = category_prefixes.get(category, [])
            if prefixes:
                return [name for name in self.icons.keys() 
                       if any(name.startswith(prefix) for prefix in prefixes)]
        
        return list(self.icons.keys())
    
    def get_icon_html(self, name: str, **kwargs) -> str:
        """
        获取图标HTML字符串
        
        Args:
            name: 图标名称
            **kwargs: 其他属性
            
        Returns:
            HTML字符串
        """
        icon = self.get_icon(name, **kwargs)
        return str(icon)
    
    def create_icon_button(
        self,
        icon_name: str,
        tooltip: Optional[str] = None,
        size: str = "md",
        variant: str = "ghost",
        **kwargs
    ) -> html.Button:
        """
        创建图标按钮
        
        Args:
            icon_name: 图标名称
            tooltip: 工具提示
            size: 按钮大小
            variant: 按钮变体
            **kwargs: 其他属性
            
        Returns:
            图标按钮组件
        """
        button_style = {
            "border": "none",
            "background": "transparent" if variant == "ghost" else None,
            "padding": "8px",
            "borderRadius": "4px",
            "cursor": "pointer",
            "transition": "all 0.2s ease"
        }
        
        button_props = {
            "style": button_style,
            "title": tooltip,
            **kwargs
        }
        
        return html.Button(
            self.get_icon(icon_name, size=size),
            **button_props
        )


# 全局图标系统实例
icon_system = IconSystem()
