# -*- coding: utf-8 -*-
"""
主题应用器 - 动态应用主题到界面组件
"""

import logging
from typing import Dict, Any, Optional, List
from dash import html, dcc, clientside_callback, ClientsideFunction, Output, Input

from ..design_system import theme_system, design_tokens

logger = logging.getLogger(__name__)

class ThemeApplier:
    """主题应用器"""
    
    def __init__(self):
        """初始化主题应用器"""
        self.theme_system = theme_system
        self.applied_theme = None
        
    def create_dynamic_theme_styles(self, theme_name: Optional[str] = None) -> html.Div:
        """
        创建动态主题样式
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            动态样式组件
        """
        if theme_name is None:
            theme_name = self.theme_system.current_theme
        
        # 获取主题CSS变量
        theme_css = self.theme_system.get_theme_css_variables(theme_name)
        
        # 获取设计令牌CSS变量
        tokens_css = design_tokens.to_css_variables()
        
        # 组合CSS
        combined_css = f"""
        {tokens_css}
        
        {theme_css}
        
        /* 动态主题应用 */
        body {{
            background-color: var(--theme-background-primary);
            color: var(--theme-text-primary);
            transition: background-color 0.3s ease, color 0.3s ease;
        }}
        
        /* 更新所有组件的主题变量 */
        .dash-bootstrap {{
            --bs-body-bg: var(--theme-background-primary);
            --bs-body-color: var(--theme-text-primary);
            --bs-border-color: var(--theme-border-primary);
        }}
        """
        
        return html.Div([
            html.Style(combined_css)
        ], id="dynamic-theme-styles", style={"display": "none"})
    
    def apply_theme_to_plotly(self, theme_name: Optional[str] = None) -> Dict[str, Any]:
        """
        应用主题到Plotly图表
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            Plotly主题配置
        """
        if theme_name is None:
            theme_name = self.theme_system.current_theme
        
        return self.theme_system.get_plotly_theme(theme_name)
    
    def get_component_styles(self, theme_name: Optional[str] = None) -> Dict[str, Dict[str, str]]:
        """
        获取组件样式
        
        Args:
            theme_name: 主题名称，默认为当前主题
            
        Returns:
            组件样式字典
        """
        if theme_name is None:
            theme_name = self.theme_system.current_theme
        
        return self.theme_system.get_component_styles(theme_name)
    
    def create_theme_transition_effect(self) -> html.Div:
        """
        创建主题切换过渡效果
        
        Returns:
            过渡效果组件
        """
        transition_css = """
        /* 主题切换过渡效果 */
        * {
            transition: 
                background-color 0.3s ease,
                color 0.3s ease,
                border-color 0.3s ease,
                box-shadow 0.3s ease !important;
        }
        
        /* 防止某些元素的过渡效果过于明显 */
        .no-theme-transition,
        .no-theme-transition * {
            transition: none !important;
        }
        
        /* 主题切换动画 */
        @keyframes themeSwitch {
            0% { opacity: 1; }
            50% { opacity: 0.8; }
            100% { opacity: 1; }
        }
        
        .theme-switching {
            animation: themeSwitch 0.3s ease-in-out;
        }
        """
        
        return html.Div([
            html.Style(transition_css)
        ], style={"display": "none"})
    
    def create_theme_loader(self) -> html.Div:
        """
        创建主题加载器
        
        Returns:
            主题加载器组件
        """
        return html.Div([
            html.Div([
                html.Div(className="spinner-border spinner-border-sm me-2"),
                "正在切换主题..."
            ], className="d-flex align-items-center justify-content-center"),
        ], 
        id="theme-loader",
        style={
            "position": "fixed",
            "top": "50%",
            "left": "50%",
            "transform": "translate(-50%, -50%)",
            "backgroundColor": "var(--theme-surface-primary)",
            "padding": f"{design_tokens.spacing.lg}px",
            "borderRadius": design_tokens.border_radius.lg,
            "boxShadow": design_tokens.shadows.xl,
            "zIndex": design_tokens.z_index.modal,
            "display": "none"
        },
        className="theme-loader")
    
    def register_theme_callbacks(self, app):
        """
        注册主题相关的客户端回调
        
        Args:
            app: Dash应用实例
        """
        
        # 主题切换客户端回调
        clientside_callback(
            """
            function(theme_name) {
                if (!theme_name) return '';
                
                // 显示加载器
                const loader = document.getElementById('theme-loader');
                if (loader) {
                    loader.style.display = 'block';
                }
                
                // 添加切换动画类
                document.body.classList.add('theme-switching');
                
                // 延迟隐藏加载器和移除动画类
                setTimeout(() => {
                    if (loader) {
                        loader.style.display = 'none';
                    }
                    document.body.classList.remove('theme-switching');
                }, 300);
                
                // 保存主题到localStorage
                localStorage.setItem('preferred-theme', theme_name);
                
                // 触发自定义事件
                window.dispatchEvent(new CustomEvent('themeChanged', {
                    detail: { theme: theme_name }
                }));
                
                return '';
            }
            """,
            Output('theme-callback-trigger', 'children'),
            Input('theme-store', 'data')
        )
        
        # 系统主题检测
        clientside_callback(
            """
            function() {
                // 检测系统主题偏好
                const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
                const savedTheme = localStorage.getItem('preferred-theme');
                
                // 如果没有保存的主题，使用系统偏好
                if (!savedTheme) {
                    return prefersDark ? 'dark' : 'light';
                }
                
                return savedTheme;
            }
            """,
            Output('theme-store', 'data', allow_duplicate=True),
            Input('app-init-trigger', 'data'),
            prevent_initial_call=True
        )
        
        # 监听系统主题变化
        clientside_callback(
            """
            function() {
                // 监听系统主题变化
                const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
                
                function handleThemeChange(e) {
                    const followSystem = localStorage.getItem('follow-system-theme') === 'true';
                    if (followSystem) {
                        const newTheme = e.matches ? 'dark' : 'light';
                        // 触发主题更新
                        window.dispatchEvent(new CustomEvent('systemThemeChanged', {
                            detail: { theme: newTheme }
                        }));
                    }
                }
                
                mediaQuery.addListener(handleThemeChange);
                
                return '';
            }
            """,
            Output('system-theme-listener', 'children'),
            Input('app-init-trigger', 'data')
        )
    
    def create_theme_css_injector(self, theme_name: str) -> str:
        """
        创建主题CSS注入器
        
        Args:
            theme_name: 主题名称
            
        Returns:
            CSS字符串
        """
        theme = self.theme_system.themes.get(theme_name)
        if not theme:
            return ""
        
        # 生成CSS变量
        css_vars = []
        theme_dict = theme.__dict__
        
        for key, value in theme_dict.items():
            css_name = f"--theme-{key.replace('_', '-')}"
            css_vars.append(f"{css_name}: {value};")
        
        return f"""
        :root {{
            {chr(10).join(css_vars)}
        }}
        """
    
    def update_plotly_figures(self, figures: List[Any], theme_name: str) -> List[Any]:
        """
        更新Plotly图表主题
        
        Args:
            figures: 图表列表
            theme_name: 主题名称
            
        Returns:
            更新后的图表列表
        """
        theme_config = self.apply_theme_to_plotly(theme_name)
        updated_figures = []
        
        for figure in figures:
            if figure and hasattr(figure, 'update_layout'):
                # 更新图表布局
                figure.update_layout(theme_config.get('layout', {}))
                updated_figures.append(figure)
            else:
                updated_figures.append(figure)
        
        return updated_figures
    
    def get_theme_aware_style(
        self,
        base_style: Dict[str, str],
        theme_overrides: Optional[Dict[str, Dict[str, str]]] = None
    ) -> Dict[str, str]:
        """
        获取主题感知的样式
        
        Args:
            base_style: 基础样式
            theme_overrides: 主题覆盖样式
            
        Returns:
            主题感知样式
        """
        current_theme = self.theme_system.current_theme
        style = base_style.copy()
        
        if theme_overrides and current_theme in theme_overrides:
            style.update(theme_overrides[current_theme])
        
        return style
    
    def create_theme_meta_tags(self, theme_name: str) -> List[html.Meta]:
        """
        创建主题相关的meta标签
        
        Args:
            theme_name: 主题名称
            
        Returns:
            meta标签列表
        """
        theme = self.theme_system.themes.get(theme_name)
        if not theme:
            return []
        
        meta_tags = [
            # 主题颜色
            html.Meta(name="theme-color", content=theme.brand_primary),
            
            # 状态栏样式（移动端）
            html.Meta(name="apple-mobile-web-app-status-bar-style", 
                     content="default" if theme_name == "light" else "black-translucent"),
            
            # 颜色方案
            html.Meta(name="color-scheme", content=theme_name),
        ]
        
        return meta_tags
    
    def create_theme_preloader(self) -> html.Script:
        """
        创建主题预加载器脚本
        
        Returns:
            预加载器脚本
        """
        preloader_script = """
        (function() {
            // 主题预加载器 - 防止主题闪烁
            const savedTheme = localStorage.getItem('preferred-theme');
            const systemDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
            const theme = savedTheme || (systemDark ? 'dark' : 'light');
            
            // 立即应用主题类
            document.documentElement.setAttribute('data-theme', theme);
            document.body.classList.add('theme-' + theme);
            
            // 设置基础CSS变量
            const themes = {
                light: {
                    '--theme-background-primary': '#ffffff',
                    '--theme-text-primary': '#212121'
                },
                dark: {
                    '--theme-background-primary': '#121212',
                    '--theme-text-primary': '#ffffff'
                },
                blue: {
                    '--theme-background-primary': '#f8fafc',
                    '--theme-text-primary': '#0f172a'
                }
            };
            
            const themeVars = themes[theme] || themes.light;
            Object.entries(themeVars).forEach(([key, value]) => {
                document.documentElement.style.setProperty(key, value);
            });
        })();
        """
        
        return html.Script(preloader_script)


# 全局主题应用器实例
theme_applier = ThemeApplier()
