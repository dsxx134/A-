"""
A股数据可视化平台 - DMC主题系统
现代化的主题管理和切换系统
"""

import dash_mantine_components as dmc
from dash import html, clientside_callback, Input, Output, State
from dash_iconify import DashIconify
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class DMCThemeSystem:
    """DMC主题系统管理器"""
    
    def __init__(self):
        """初始化主题系统"""
        self.current_theme = "light"
        self.themes = {
            "light": self._get_light_theme(),
            "dark": self._get_dark_theme(),
            "auto": self._get_auto_theme()
        }
    
    def _get_light_theme(self) -> Dict[str, Any]:
        """获取浅色主题配置"""
        return {
            "colorScheme": "light",
            "primaryColor": "blue",
            "defaultRadius": "md",
            "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "headings": {
                "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                "fontWeight": "600"
            },
            "colors": {
                "primary": [
                    "#e3f2fd",
                    "#bbdefb", 
                    "#90caf9",
                    "#64b5f6",
                    "#42a5f5",
                    "#2196f3",
                    "#1976d2",
                    "#1565c0",
                    "#0d47a1",
                    "#0277bd"
                ],
                "success": [
                    "#e8f5e8",
                    "#c8e6c9",
                    "#a5d6a7",
                    "#81c784",
                    "#66bb6a",
                    "#4caf50",
                    "#43a047",
                    "#388e3c",
                    "#2e7d32",
                    "#1b5e20"
                ],
                "warning": [
                    "#fff8e1",
                    "#ffecb3",
                    "#ffe082",
                    "#ffd54f",
                    "#ffca28",
                    "#ffc107",
                    "#ffb300",
                    "#ffa000",
                    "#ff8f00",
                    "#ff6f00"
                ],
                "error": [
                    "#ffebee",
                    "#ffcdd2",
                    "#ef9a9a",
                    "#e57373",
                    "#ef5350",
                    "#f44336",
                    "#e53935",
                    "#d32f2f",
                    "#c62828",
                    "#b71c1c"
                ]
            },
            "components": {
                "Button": {
                    "styles": {
                        "root": {
                            "fontWeight": "500",
                            "borderRadius": "8px",
                            "transition": "all 0.2s ease"
                        }
                    }
                },
                "Card": {
                    "styles": {
                        "root": {
                            "boxShadow": "0 2px 8px rgba(0, 0, 0, 0.1)",
                            "border": "1px solid #e0e0e0",
                            "borderRadius": "12px"
                        }
                    }
                },
                "Paper": {
                    "styles": {
                        "root": {
                            "boxShadow": "0 1px 3px rgba(0, 0, 0, 0.12)",
                            "borderRadius": "8px"
                        }
                    }
                },
                "NavLink": {
                    "styles": {
                        "root": {
                            "borderRadius": "8px",
                            "fontWeight": "500"
                        }
                    }
                },
                "AppShell": {
                    "styles": {
                        "main": {
                            "backgroundColor": "#f8f9fa"
                        },
                        "navbar": {
                            "backgroundColor": "#ffffff",
                            "borderRight": "1px solid #e0e0e0"
                        },
                        "header": {
                            "backgroundColor": "#ffffff",
                            "borderBottom": "1px solid #e0e0e0"
                        }
                    }
                }
            }
        }
    
    def _get_dark_theme(self) -> Dict[str, Any]:
        """获取深色主题配置"""
        return {
            "colorScheme": "dark",
            "primaryColor": "blue",
            "defaultRadius": "md",
            "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "headings": {
                "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                "fontWeight": "600"
            },
            "colors": {
                "dark": [
                    "#C1C2C5",
                    "#A6A7AB", 
                    "#909296",
                    "#5c5f66",
                    "#373A40",
                    "#2C2E33",
                    "#25262b",
                    "#1A1B1E",
                    "#141517",
                    "#101113"
                ]
            },
            "components": {
                "Button": {
                    "styles": {
                        "root": {
                            "fontWeight": "500",
                            "borderRadius": "8px",
                            "transition": "all 0.2s ease"
                        }
                    }
                },
                "Card": {
                    "styles": {
                        "root": {
                            "backgroundColor": "#25262b",
                            "border": "1px solid #373A40",
                            "borderRadius": "12px"
                        }
                    }
                },
                "Paper": {
                    "styles": {
                        "root": {
                            "backgroundColor": "#25262b",
                            "borderRadius": "8px"
                        }
                    }
                },
                "AppShell": {
                    "styles": {
                        "main": {
                            "backgroundColor": "#1A1B1E"
                        },
                        "navbar": {
                            "backgroundColor": "#25262b",
                            "borderRight": "1px solid #373A40"
                        },
                        "header": {
                            "backgroundColor": "#25262b",
                            "borderBottom": "1px solid #373A40"
                        }
                    }
                }
            }
        }
    
    def _get_auto_theme(self) -> Dict[str, Any]:
        """获取自动主题配置（跟随系统）"""
        return self._get_light_theme()  # 默认使用浅色主题
    
    def get_theme(self, theme_name: str = None) -> Dict[str, Any]:
        """
        获取指定主题配置
        
        Args:
            theme_name: 主题名称
            
        Returns:
            主题配置字典
        """
        if theme_name is None:
            theme_name = self.current_theme
            
        return self.themes.get(theme_name, self.themes["light"])
    
    def set_theme(self, theme_name: str):
        """
        设置当前主题
        
        Args:
            theme_name: 主题名称
        """
        if theme_name in self.themes:
            self.current_theme = theme_name
            logger.info(f"主题已切换为: {theme_name}")
    
    def create_theme_toggle(self) -> dmc.ActionIcon:
        """创建主题切换按钮"""
        return dmc.ActionIcon(
            DashIconify(icon="tabler:sun", width=18),
            id="theme-toggle",
            variant="subtle",
            size="lg"
        )
    
    def get_theme_css_variables(self, theme_name: str = None):
        """
        获取主题CSS变量
        
        Args:
            theme_name: 主题名称
            
        Returns:
            CSS样式组件
        """
        theme = self.get_theme(theme_name)
        
        if theme["colorScheme"] == "dark":
            css_vars = """
                :root {
                    --mantine-color-body: #1A1B1E;
                    --mantine-color-text: #C1C2C5;
                    --mantine-color-primary: #339af0;
                    --background-color: #1A1B1E;
                    --card-background: #25262b;
                    --border-color: #373A40;
                    --text-primary: #C1C2C5;
                    --text-secondary: #909296;
                }
                
                body {
                    background-color: var(--background-color) !important;
                    color: var(--text-primary) !important;
                }
                
                .content-area {
                    background-color: var(--background-color) !important;
                }
            """
        else:
            css_vars = """
                :root {
                    --mantine-color-body: #ffffff;
                    --mantine-color-text: #212529;
                    --mantine-color-primary: #1976d2;
                    --background-color: #f8f9fa;
                    --card-background: #ffffff;
                    --border-color: #e0e0e0;
                    --text-primary: #212529;
                    --text-secondary: #6c757d;
                }
                
                body {
                    background-color: var(--background-color) !important;
                    color: var(--text-primary) !important;
                }
                
                .content-area {
                    background-color: var(--background-color) !important;
                }
            """
        
        return html.Style(css_vars)
    
    def register_theme_callbacks(self, app):
        """注册主题切换回调函数"""
        
        # 主题切换回调
        @app.callback(
            [Output("theme-store", "data"),
             Output("theme-toggle", "children")],
            Input("theme-toggle", "n_clicks"),
            State("theme-store", "data"),
            prevent_initial_call=True
        )
        def toggle_theme(n_clicks, current_theme):
            """切换主题"""
            if n_clicks:
                new_theme = "dark" if current_theme == "light" else "light"
                icon = "tabler:moon" if new_theme == "dark" else "tabler:sun"
                self.set_theme(new_theme)
                return new_theme, DashIconify(icon=icon, width=18)
            
            return current_theme, DashIconify(icon="tabler:sun", width=18)
        
        # 客户端主题应用回调
        clientside_callback(
            """
            function(theme) {
                if (theme === 'dark') {
                    document.documentElement.setAttribute('data-mantine-color-scheme', 'dark');
                    localStorage.setItem('mantine-color-scheme', 'dark');
                } else {
                    document.documentElement.setAttribute('data-mantine-color-scheme', 'light');
                    localStorage.setItem('mantine-color-scheme', 'light');
                }
                return '';
            }
            """,
            Output("theme-store", "data", allow_duplicate=True),
            Input("theme-store", "data"),
            prevent_initial_call=True
        )

# 全局主题系统实例
dmc_theme_system = DMCThemeSystem()
