# -*- coding: utf-8 -*-
"""
主题系统 - 支持明暗主题切换的主题管理系统
"""

import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
import json

from .design_tokens import design_tokens

logger = logging.getLogger(__name__)

@dataclass
class ThemeColors:
    """主题颜色配置"""
    # 背景色
    background_primary: str
    background_secondary: str
    background_tertiary: str
    background_paper: str
    background_overlay: str
    
    # 文本色
    text_primary: str
    text_secondary: str
    text_tertiary: str
    text_disabled: str
    text_inverse: str
    
    # 边框色
    border_primary: str
    border_secondary: str
    border_focus: str
    border_error: str
    border_success: str
    
    # 表面色
    surface_primary: str
    surface_secondary: str
    surface_tertiary: str
    surface_hover: str
    surface_active: str
    surface_disabled: str
    
    # 品牌色（保持不变）
    brand_primary: str = design_tokens.colors.primary_500
    brand_secondary: str = design_tokens.colors.secondary_500
    brand_success: str = design_tokens.colors.success_500
    brand_warning: str = design_tokens.colors.warning_500
    brand_error: str = design_tokens.colors.error_500
    brand_info: str = design_tokens.colors.info_500

class ThemeSystem:
    """主题系统管理器"""
    
    def __init__(self):
        """初始化主题系统"""
        self.current_theme = "light"
        self.themes = self._create_themes()
        logger.info("主题系统初始化完成")
    
    def _create_themes(self) -> Dict[str, ThemeColors]:
        """创建主题配置"""
        # 明亮主题
        light_theme = ThemeColors(
            # 背景色
            background_primary=design_tokens.colors.white,
            background_secondary=design_tokens.colors.gray_50,
            background_tertiary=design_tokens.colors.gray_100,
            background_paper=design_tokens.colors.white,
            background_overlay="rgba(0, 0, 0, 0.5)",
            
            # 文本色
            text_primary=design_tokens.colors.gray_900,
            text_secondary=design_tokens.colors.gray_700,
            text_tertiary=design_tokens.colors.gray_500,
            text_disabled=design_tokens.colors.gray_400,
            text_inverse=design_tokens.colors.white,
            
            # 边框色
            border_primary=design_tokens.colors.gray_200,
            border_secondary=design_tokens.colors.gray_300,
            border_focus=design_tokens.colors.primary_500,
            border_error=design_tokens.colors.error_500,
            border_success=design_tokens.colors.success_500,
            
            # 表面色
            surface_primary=design_tokens.colors.white,
            surface_secondary=design_tokens.colors.gray_50,
            surface_tertiary=design_tokens.colors.gray_100,
            surface_hover=design_tokens.colors.gray_50,
            surface_active=design_tokens.colors.gray_100,
            surface_disabled=design_tokens.colors.gray_100
        )
        
        # 暗黑主题
        dark_theme = ThemeColors(
            # 背景色
            background_primary="#121212",
            background_secondary="#1e1e1e",
            background_tertiary="#2d2d2d",
            background_paper="#1e1e1e",
            background_overlay="rgba(0, 0, 0, 0.7)",
            
            # 文本色
            text_primary="#ffffff",
            text_secondary="#b3b3b3",
            text_tertiary="#808080",
            text_disabled="#4d4d4d",
            text_inverse="#121212",
            
            # 边框色
            border_primary="#404040",
            border_secondary="#4d4d4d",
            border_focus=design_tokens.colors.primary_400,
            border_error=design_tokens.colors.error_400,
            border_success=design_tokens.colors.success_400,
            
            # 表面色
            surface_primary="#1e1e1e",
            surface_secondary="#2d2d2d",
            surface_tertiary="#404040",
            surface_hover="#2d2d2d",
            surface_active="#404040",
            surface_disabled="#2d2d2d"
        )
        
        # 蓝色主题
        blue_theme = ThemeColors(
            # 背景色
            background_primary="#f8fafc",
            background_secondary="#f1f5f9",
            background_tertiary="#e2e8f0",
            background_paper="#ffffff",
            background_overlay="rgba(15, 23, 42, 0.5)",
            
            # 文本色
            text_primary="#0f172a",
            text_secondary="#334155",
            text_tertiary="#64748b",
            text_disabled="#94a3b8",
            text_inverse="#ffffff",
            
            # 边框色
            border_primary="#e2e8f0",
            border_secondary="#cbd5e1",
            border_focus="#3b82f6",
            border_error="#ef4444",
            border_success="#10b981",
            
            # 表面色
            surface_primary="#ffffff",
            surface_secondary="#f8fafc",
            surface_tertiary="#f1f5f9",
            surface_hover="#f1f5f9",
            surface_active="#e2e8f0",
            surface_disabled="#f1f5f9"
        )
        
        return {
            "light": light_theme,
            "dark": dark_theme,
            "blue": blue_theme
        }
    
    def get_current_theme(self) -> ThemeColors:
        """
        获取当前主题
        
        Returns:
            当前主题颜色配置
        """
        return self.themes[self.current_theme]
    
    def set_theme(self, theme_name: str) -> bool:
        """
        设置主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            是否设置成功
        """
        if theme_name in self.themes:
            self.current_theme = theme_name
            logger.info(f"主题已切换到: {theme_name}")
            return True
        else:
            logger.warning(f"主题不存在: {theme_name}")
            return False
    
    def get_available_themes(self) -> list:
        """
        获取可用主题列表
        
        Returns:
            主题名称列表
        """
        return list(self.themes.keys())
    
    def get_theme_css_variables(self, theme_name: Optional[str] = None) -> str:
        """
        获取主题CSS变量
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            CSS变量字符串
        """
        theme = self.themes.get(theme_name or self.current_theme)
        if not theme:
            return ""
        
        css_vars = [":root {"]
        
        # 添加主题颜色变量
        theme_dict = asdict(theme)
        for key, value in theme_dict.items():
            css_name = f"--theme-{key.replace('_', '-')}"
            css_vars.append(f"  {css_name}: {value};")
        
        css_vars.append("}")
        return "\n".join(css_vars)
    
    def get_plotly_theme(self, theme_name: Optional[str] = None) -> Dict[str, Any]:
        """
        获取Plotly图表主题配置
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            Plotly主题配置
        """
        theme = self.themes.get(theme_name or self.current_theme)
        if not theme:
            return {}
        
        # 根据主题生成Plotly配置
        plotly_theme = {
            "layout": {
                "paper_bgcolor": theme.background_paper,
                "plot_bgcolor": theme.background_primary,
                "font": {
                    "color": theme.text_primary,
                    "family": design_tokens.typography.font_family_primary
                },
                "colorway": [
                    theme.brand_primary,
                    theme.brand_secondary,
                    theme.brand_success,
                    theme.brand_warning,
                    theme.brand_error,
                    theme.brand_info,
                    design_tokens.colors.primary_300,
                    design_tokens.colors.secondary_300
                ],
                "xaxis": {
                    "gridcolor": theme.border_primary,
                    "linecolor": theme.border_secondary,
                    "tickcolor": theme.text_secondary,
                    "zerolinecolor": theme.border_secondary
                },
                "yaxis": {
                    "gridcolor": theme.border_primary,
                    "linecolor": theme.border_secondary,
                    "tickcolor": theme.text_secondary,
                    "zerolinecolor": theme.border_secondary
                },
                "legend": {
                    "bgcolor": theme.surface_primary,
                    "bordercolor": theme.border_primary,
                    "font": {"color": theme.text_primary}
                },
                "title": {
                    "font": {"color": theme.text_primary}
                }
            }
        }
        
        return plotly_theme
    
    def get_dash_bootstrap_theme(self, theme_name: Optional[str] = None) -> str:
        """
        获取Dash Bootstrap主题URL
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            Bootstrap主题URL
        """
        theme_urls = {
            "light": "https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css",
            "dark": "https://cdn.jsdelivr.net/npm/bootswatch@5.1.3/dist/darkly/bootstrap.min.css",
            "blue": "https://cdn.jsdelivr.net/npm/bootswatch@5.1.3/dist/flatly/bootstrap.min.css"
        }
        
        return theme_urls.get(theme_name or self.current_theme, theme_urls["light"])
    
    def create_theme_toggle_component(self) -> dict:
        """
        创建主题切换组件配置
        
        Returns:
            主题切换组件配置
        """
        return {
            "type": "dropdown",
            "options": [
                {"label": "明亮主题", "value": "light"},
                {"label": "暗黑主题", "value": "dark"},
                {"label": "蓝色主题", "value": "blue"}
            ],
            "value": self.current_theme,
            "placeholder": "选择主题"
        }
    
    def get_component_styles(self, theme_name: Optional[str] = None) -> Dict[str, Dict[str, str]]:
        """
        获取组件样式配置
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            组件样式字典
        """
        theme = self.themes.get(theme_name or self.current_theme)
        if not theme:
            return {}
        
        return {
            "card": {
                "backgroundColor": theme.surface_primary,
                "borderColor": theme.border_primary,
                "color": theme.text_primary
            },
            "button_primary": {
                "backgroundColor": theme.brand_primary,
                "borderColor": theme.brand_primary,
                "color": theme.text_inverse
            },
            "button_secondary": {
                "backgroundColor": theme.surface_secondary,
                "borderColor": theme.border_primary,
                "color": theme.text_primary
            },
            "input": {
                "backgroundColor": theme.surface_primary,
                "borderColor": theme.border_primary,
                "color": theme.text_primary
            },
            "input_focus": {
                "borderColor": theme.border_focus,
                "boxShadow": f"0 0 0 0.2rem {theme.border_focus}25"
            },
            "table": {
                "backgroundColor": theme.surface_primary,
                "color": theme.text_primary
            },
            "table_header": {
                "backgroundColor": theme.surface_secondary,
                "borderColor": theme.border_primary,
                "color": theme.text_primary
            },
            "table_row_hover": {
                "backgroundColor": theme.surface_hover
            },
            "navbar": {
                "backgroundColor": theme.surface_primary,
                "borderColor": theme.border_primary
            },
            "sidebar": {
                "backgroundColor": theme.surface_secondary,
                "borderColor": theme.border_primary
            },
            "modal": {
                "backgroundColor": theme.surface_primary,
                "color": theme.text_primary
            },
            "modal_backdrop": {
                "backgroundColor": theme.background_overlay
            }
        }
    
    def export_theme(self, theme_name: str, file_path: str) -> bool:
        """
        导出主题配置到文件
        
        Args:
            theme_name: 主题名称
            file_path: 文件路径
            
        Returns:
            是否导出成功
        """
        try:
            theme = self.themes.get(theme_name)
            if not theme:
                return False
            
            theme_data = {
                "name": theme_name,
                "colors": asdict(theme),
                "metadata": {
                    "version": "1.0",
                    "created_by": "A股数据可视化平台",
                    "description": f"{theme_name}主题配置"
                }
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(theme_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"主题已导出到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"主题导出失败: {e}")
            return False
    
    def import_theme(self, file_path: str, theme_name: str) -> bool:
        """
        从文件导入主题配置
        
        Args:
            file_path: 文件路径
            theme_name: 主题名称
            
        Returns:
            是否导入成功
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                theme_data = json.load(f)
            
            if "colors" not in theme_data:
                return False
            
            # 创建主题对象
            theme = ThemeColors(**theme_data["colors"])
            self.themes[theme_name] = theme
            
            logger.info(f"主题已导入: {theme_name}")
            return True
            
        except Exception as e:
            logger.error(f"主题导入失败: {e}")
            return False


# 全局主题系统实例
theme_system = ThemeSystem()
