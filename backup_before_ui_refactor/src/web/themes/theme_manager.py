# -*- coding: utf-8 -*-
"""
主题管理器 - 统一的主题管理和样式配置
支持深色/浅色模式切换、自定义主题和动态样式更新
"""

import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json

logger = logging.getLogger(__name__)

class ThemeMode(Enum):
    """主题模式"""
    LIGHT = "light"
    DARK = "dark"
    AUTO = "auto"

class ColorType(Enum):
    """颜色类型"""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    SUCCESS = "success"
    DANGER = "danger"
    WARNING = "warning"
    INFO = "info"
    LIGHT = "light"
    DARK = "dark"

@dataclass
class ColorPalette:
    """颜色调色板"""
    primary: str = "#007bff"
    secondary: str = "#6c757d"
    success: str = "#28a745"
    danger: str = "#dc3545"
    warning: str = "#ffc107"
    info: str = "#17a2b8"
    light: str = "#f8f9fa"
    dark: str = "#343a40"
    
    # 股票相关颜色
    up_color: str = "#ff4444"      # 上涨红色
    down_color: str = "#00aa00"    # 下跌绿色
    volume_color: str = "#888888"  # 成交量颜色
    
    # 背景颜色
    background: str = "#ffffff"
    surface: str = "#ffffff"
    card_background: str = "#ffffff"
    
    # 文本颜色
    text_primary: str = "#212529"
    text_secondary: str = "#6c757d"
    text_muted: str = "#868e96"
    
    # 边框颜色
    border_color: str = "#dee2e6"
    divider_color: str = "#e9ecef"

@dataclass
class Typography:
    """字体配置"""
    font_family: str = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    font_size_base: str = "14px"
    font_size_sm: str = "12px"
    font_size_lg: str = "16px"
    font_size_xl: str = "18px"
    
    # 标题字体大小
    h1_size: str = "2.5rem"
    h2_size: str = "2rem"
    h3_size: str = "1.75rem"
    h4_size: str = "1.5rem"
    h5_size: str = "1.25rem"
    h6_size: str = "1rem"
    
    # 字重
    font_weight_light: int = 300
    font_weight_normal: int = 400
    font_weight_medium: int = 500
    font_weight_semibold: int = 600
    font_weight_bold: int = 700
    
    # 行高
    line_height_base: float = 1.5
    line_height_sm: float = 1.25
    line_height_lg: float = 1.75

@dataclass
class Spacing:
    """间距配置"""
    xs: str = "0.25rem"
    sm: str = "0.5rem"
    md: str = "1rem"
    lg: str = "1.5rem"
    xl: str = "3rem"
    xxl: str = "4.5rem"

@dataclass
class BorderRadius:
    """圆角配置"""
    none: str = "0"
    sm: str = "0.125rem"
    md: str = "0.25rem"
    lg: str = "0.375rem"
    xl: str = "0.5rem"
    pill: str = "50rem"
    circle: str = "50%"

@dataclass
class Shadow:
    """阴影配置"""
    none: str = "none"
    sm: str = "0 0.125rem 0.25rem rgba(0, 0, 0, 0.075)"
    md: str = "0 0.5rem 1rem rgba(0, 0, 0, 0.15)"
    lg: str = "0 1rem 3rem rgba(0, 0, 0, 0.175)"
    xl: str = "0 2.5rem 5rem rgba(0, 0, 0, 0.25)"

@dataclass
class Theme:
    """主题配置"""
    name: str
    mode: ThemeMode
    colors: ColorPalette
    typography: Typography
    spacing: Spacing
    border_radius: BorderRadius
    shadow: Shadow
    custom_properties: Dict[str, str] = None

class ThemeManager:
    """主题管理器"""
    
    def __init__(self):
        """初始化主题管理器"""
        self.current_theme: Optional[Theme] = None
        self.themes: Dict[str, Theme] = {}
        
        # 初始化默认主题
        self._initialize_default_themes()
        
        # 设置默认主题
        self.set_theme("light")
        
        logger.info("主题管理器初始化完成")
    
    def _initialize_default_themes(self):
        """初始化默认主题"""
        # 浅色主题
        light_colors = ColorPalette(
            primary="#007bff",
            secondary="#6c757d",
            success="#28a745",
            danger="#dc3545",
            warning="#ffc107",
            info="#17a2b8",
            light="#f8f9fa",
            dark="#343a40",
            up_color="#ff4444",
            down_color="#00aa00",
            volume_color="#888888",
            background="#ffffff",
            surface="#ffffff",
            card_background="#ffffff",
            text_primary="#212529",
            text_secondary="#6c757d",
            text_muted="#868e96",
            border_color="#dee2e6",
            divider_color="#e9ecef"
        )
        
        light_theme = Theme(
            name="light",
            mode=ThemeMode.LIGHT,
            colors=light_colors,
            typography=Typography(),
            spacing=Spacing(),
            border_radius=BorderRadius(),
            shadow=Shadow()
        )
        
        # 深色主题
        dark_colors = ColorPalette(
            primary="#0d6efd",
            secondary="#6c757d",
            success="#198754",
            danger="#dc3545",
            warning="#fd7e14",
            info="#0dcaf0",
            light="#f8f9fa",
            dark="#212529",
            up_color="#ff6b6b",
            down_color="#51cf66",
            volume_color="#adb5bd",
            background="#121212",
            surface="#1e1e1e",
            card_background="#2d2d2d",
            text_primary="#ffffff",
            text_secondary="#adb5bd",
            text_muted="#6c757d",
            border_color="#404040",
            divider_color="#343a40"
        )
        
        dark_theme = Theme(
            name="dark",
            mode=ThemeMode.DARK,
            colors=dark_colors,
            typography=Typography(),
            spacing=Spacing(),
            border_radius=BorderRadius(),
            shadow=Shadow(
                sm="0 0.125rem 0.25rem rgba(0, 0, 0, 0.3)",
                md="0 0.5rem 1rem rgba(0, 0, 0, 0.4)",
                lg="0 1rem 3rem rgba(0, 0, 0, 0.5)",
                xl="0 2.5rem 5rem rgba(0, 0, 0, 0.6)"
            )
        )
        
        self.themes["light"] = light_theme
        self.themes["dark"] = dark_theme
    
    def get_theme(self, theme_name: str) -> Optional[Theme]:
        """
        获取主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            主题对象
        """
        return self.themes.get(theme_name)
    
    def set_theme(self, theme_name: str) -> bool:
        """
        设置当前主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            是否设置成功
        """
        theme = self.get_theme(theme_name)
        if theme:
            self.current_theme = theme
            logger.info(f"切换到主题: {theme_name}")
            return True
        else:
            logger.warning(f"主题不存在: {theme_name}")
            return False
    
    def get_current_theme(self) -> Optional[Theme]:
        """获取当前主题"""
        return self.current_theme
    
    def register_theme(self, theme: Theme) -> bool:
        """
        注册自定义主题
        
        Args:
            theme: 主题对象
            
        Returns:
            是否注册成功
        """
        try:
            self.themes[theme.name] = theme
            logger.info(f"注册主题: {theme.name}")
            return True
        except Exception as e:
            logger.error(f"注册主题失败: {e}")
            return False
    
    def get_theme_list(self) -> List[str]:
        """获取所有主题名称列表"""
        return list(self.themes.keys())
    
    def generate_css_variables(self, theme_name: Optional[str] = None) -> str:
        """
        生成CSS变量
        
        Args:
            theme_name: 主题名称，None表示使用当前主题
            
        Returns:
            CSS变量字符串
        """
        theme = self.get_theme(theme_name) if theme_name else self.current_theme
        if not theme:
            return ""
        
        css_vars = [":root {"]
        
        # 颜色变量
        colors = asdict(theme.colors)
        for key, value in colors.items():
            css_vars.append(f"  --color-{key.replace('_', '-')}: {value};")
        
        # 字体变量
        typography = asdict(theme.typography)
        for key, value in typography.items():
            css_vars.append(f"  --font-{key.replace('_', '-')}: {value};")
        
        # 间距变量
        spacing = asdict(theme.spacing)
        for key, value in spacing.items():
            css_vars.append(f"  --spacing-{key}: {value};")
        
        # 圆角变量
        border_radius = asdict(theme.border_radius)
        for key, value in border_radius.items():
            css_vars.append(f"  --border-radius-{key}: {value};")
        
        # 阴影变量
        shadow = asdict(theme.shadow)
        for key, value in shadow.items():
            css_vars.append(f"  --shadow-{key}: {value};")
        
        # 自定义属性
        if theme.custom_properties:
            for key, value in theme.custom_properties.items():
                css_vars.append(f"  --{key}: {value};")
        
        css_vars.append("}")
        
        return "\n".join(css_vars)
    
    def generate_plotly_theme(self, theme_name: Optional[str] = None) -> Dict[str, Any]:
        """
        生成Plotly主题配置
        
        Args:
            theme_name: 主题名称，None表示使用当前主题
            
        Returns:
            Plotly主题配置字典
        """
        theme = self.get_theme(theme_name) if theme_name else self.current_theme
        if not theme:
            return {}
        
        colors = theme.colors
        
        plotly_theme = {
            "layout": {
                "colorway": [
                    colors.primary, colors.success, colors.danger, 
                    colors.warning, colors.info, colors.secondary
                ],
                "font": {
                    "family": theme.typography.font_family,
                    "size": 12,
                    "color": colors.text_primary
                },
                "title": {
                    "font": {
                        "family": theme.typography.font_family,
                        "size": 16,
                        "color": colors.text_primary
                    }
                },
                "paper_bgcolor": colors.background,
                "plot_bgcolor": colors.surface,
                "hovermode": "x unified",
                "hoverlabel": {
                    "bgcolor": colors.card_background,
                    "bordercolor": colors.border_color,
                    "font": {"color": colors.text_primary}
                },
                "legend": {
                    "font": {"color": colors.text_primary},
                    "bgcolor": colors.card_background,
                    "bordercolor": colors.border_color
                },
                "xaxis": {
                    "gridcolor": colors.border_color,
                    "linecolor": colors.border_color,
                    "tickcolor": colors.text_secondary,
                    "tickfont": {"color": colors.text_secondary},
                    "titlefont": {"color": colors.text_primary}
                },
                "yaxis": {
                    "gridcolor": colors.border_color,
                    "linecolor": colors.border_color,
                    "tickcolor": colors.text_secondary,
                    "tickfont": {"color": colors.text_secondary},
                    "titlefont": {"color": colors.text_primary}
                }
            }
        }
        
        return plotly_theme
    
    def get_stock_colors(self, theme_name: Optional[str] = None) -> Dict[str, str]:
        """
        获取股票相关颜色
        
        Args:
            theme_name: 主题名称，None表示使用当前主题
            
        Returns:
            股票颜色字典
        """
        theme = self.get_theme(theme_name) if theme_name else self.current_theme
        if not theme:
            return {}
        
        return {
            "up": theme.colors.up_color,
            "down": theme.colors.down_color,
            "volume": theme.colors.volume_color,
            "neutral": theme.colors.text_muted
        }
    
    def export_theme(self, theme_name: str) -> Optional[str]:
        """
        导出主题配置为JSON
        
        Args:
            theme_name: 主题名称
            
        Returns:
            JSON字符串
        """
        theme = self.get_theme(theme_name)
        if not theme:
            return None
        
        try:
            theme_dict = asdict(theme)
            return json.dumps(theme_dict, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"导出主题失败: {e}")
            return None
    
    def import_theme(self, theme_json: str) -> bool:
        """
        从JSON导入主题配置
        
        Args:
            theme_json: JSON字符串
            
        Returns:
            是否导入成功
        """
        try:
            theme_dict = json.loads(theme_json)
            
            # 重构主题对象
            colors = ColorPalette(**theme_dict["colors"])
            typography = Typography(**theme_dict["typography"])
            spacing = Spacing(**theme_dict["spacing"])
            border_radius = BorderRadius(**theme_dict["border_radius"])
            shadow = Shadow(**theme_dict["shadow"])
            
            theme = Theme(
                name=theme_dict["name"],
                mode=ThemeMode(theme_dict["mode"]),
                colors=colors,
                typography=typography,
                spacing=spacing,
                border_radius=border_radius,
                shadow=shadow,
                custom_properties=theme_dict.get("custom_properties")
            )
            
            return self.register_theme(theme)
            
        except Exception as e:
            logger.error(f"导入主题失败: {e}")
            return False
    
    def create_custom_theme(
        self,
        name: str,
        base_theme: str = "light",
        color_overrides: Optional[Dict[str, str]] = None,
        typography_overrides: Optional[Dict[str, Any]] = None,
        custom_properties: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        创建自定义主题
        
        Args:
            name: 主题名称
            base_theme: 基础主题
            color_overrides: 颜色覆盖
            typography_overrides: 字体覆盖
            custom_properties: 自定义属性
            
        Returns:
            是否创建成功
        """
        base = self.get_theme(base_theme)
        if not base:
            logger.error(f"基础主题不存在: {base_theme}")
            return False
        
        try:
            # 复制基础主题
            colors_dict = asdict(base.colors)
            typography_dict = asdict(base.typography)
            
            # 应用覆盖
            if color_overrides:
                colors_dict.update(color_overrides)
            if typography_overrides:
                typography_dict.update(typography_overrides)
            
            # 创建新主题
            custom_theme = Theme(
                name=name,
                mode=base.mode,
                colors=ColorPalette(**colors_dict),
                typography=Typography(**typography_dict),
                spacing=base.spacing,
                border_radius=base.border_radius,
                shadow=base.shadow,
                custom_properties=custom_properties
            )
            
            return self.register_theme(custom_theme)
            
        except Exception as e:
            logger.error(f"创建自定义主题失败: {e}")
            return False
