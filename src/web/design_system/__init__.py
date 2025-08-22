# -*- coding: utf-8 -*-
"""
设计系统 - 统一的UI设计系统
包括设计令牌、组件库、图标系统、主题系统等
"""

from .design_tokens import design_tokens, DesignTokens, ColorPalette, Spacing, Typography, Shadows, BorderRadius, Breakpoints, ZIndex, Transitions
from .component_library import component_library, ComponentLibrary, ModernCard, ModernButton, ModernInput, ModernAlert, ModernBadge, ModernProgress
from .icon_system import icon_system, IconSystem
from .theme_system import theme_system, ThemeSystem, ThemeColors
from .css_generator import (
    get_design_system_css as _get_design_system_css,
    get_base_css,
    get_design_tokens_css,
    get_theme_css,
    get_component_css,
    get_utility_css,
    get_responsive_css
)

# 导出所有公共接口
__all__ = [
    # 设计令牌
    "design_tokens",
    "DesignTokens",
    "ColorPalette",
    "Spacing",
    "Typography",
    "Shadows",
    "BorderRadius",
    "Breakpoints",
    "ZIndex",
    "Transitions",
    
    # 组件库
    "component_library",
    "ComponentLibrary",
    "ModernCard",
    "ModernButton",
    "ModernInput",
    "ModernAlert",
    "ModernBadge",
    "ModernProgress",
    
    # 图标系统
    "icon_system",
    "IconSystem",
    
    # 主题系统
    "theme_system",
    "ThemeSystem",
    "ThemeColors",

    # CSS生成器
    "get_base_css",
    "get_design_tokens_css",
    "get_theme_css",
    "get_component_css",
    "get_utility_css",
    "get_responsive_css"
]

def get_design_system_css() -> str:
    """
    获取完整的设计系统CSS
    
    Returns:
        CSS样式字符串
    """
    css_parts = [
        "/* A股数据可视化平台 - 设计系统样式 */",
        "",
        "/* 设计令牌 CSS 变量 */",
        design_tokens.to_css_variables(),
        "",
        "/* 主题 CSS 变量 */",
        theme_system.get_theme_css_variables(),
        "",
        "/* 组件库样式 */",
        component_library.get_css_styles(),
        "",
        "/* 全局样式重置和基础样式 */",
        """
        * {
            box-sizing: border-box;
        }
        
        body {
            font-family: var(--typography-font-family-primary);
            font-size: var(--typography-font-size-base);
            line-height: var(--typography-line-height-normal);
            color: var(--theme-text-primary);
            background-color: var(--theme-background-primary);
            margin: 0;
            padding: 0;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }
        
        /* 滚动条样式 */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: var(--theme-surface-secondary);
            border-radius: var(--radius-base);
        }
        
        ::-webkit-scrollbar-thumb {
            background: var(--theme-border-secondary);
            border-radius: var(--radius-base);
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: var(--theme-text-tertiary);
        }
        
        /* 焦点样式 */
        .focus-visible {
            outline: 2px solid var(--theme-border-focus);
            outline-offset: 2px;
        }
        
        /* 动画类 */
        .fade-in {
            animation: fadeIn var(--transitions-duration-normal) var(--transitions-ease-out);
        }
        
        .slide-in-up {
            animation: slideInUp var(--transitions-duration-normal) var(--transitions-ease-out);
        }
        
        .slide-in-down {
            animation: slideInDown var(--transitions-duration-normal) var(--transitions-ease-out);
        }
        
        .scale-in {
            animation: scaleIn var(--transitions-duration-fast) var(--transitions-ease-out);
        }
        
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        
        @keyframes slideInUp {
            from {
                opacity: 0;
                transform: translateY(20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        @keyframes slideInDown {
            from {
                opacity: 0;
                transform: translateY(-20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        @keyframes scaleIn {
            from {
                opacity: 0;
                transform: scale(0.9);
            }
            to {
                opacity: 1;
                transform: scale(1);
            }
        }
        
        /* 工具类 */
        .text-truncate {
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        
        .text-break {
            word-wrap: break-word;
            word-break: break-word;
        }
        
        .visually-hidden {
            position: absolute !important;
            width: 1px !important;
            height: 1px !important;
            padding: 0 !important;
            margin: -1px !important;
            overflow: hidden !important;
            clip: rect(0, 0, 0, 0) !important;
            white-space: nowrap !important;
            border: 0 !important;
        }
        
        /* 响应式工具类 */
        .d-none { display: none !important; }
        .d-block { display: block !important; }
        .d-flex { display: flex !important; }
        .d-inline-flex { display: inline-flex !important; }
        .d-grid { display: grid !important; }
        
        @media (min-width: 576px) {
            .d-sm-none { display: none !important; }
            .d-sm-block { display: block !important; }
            .d-sm-flex { display: flex !important; }
        }
        
        @media (min-width: 768px) {
            .d-md-none { display: none !important; }
            .d-md-block { display: block !important; }
            .d-md-flex { display: flex !important; }
        }
        
        @media (min-width: 992px) {
            .d-lg-none { display: none !important; }
            .d-lg-block { display: block !important; }
            .d-lg-flex { display: flex !important; }
        }
        
        /* 间距工具类 */
        .m-0 { margin: 0 !important; }
        .m-1 { margin: var(--spacing-xs) !important; }
        .m-2 { margin: var(--spacing-sm) !important; }
        .m-3 { margin: var(--spacing-md) !important; }
        .m-4 { margin: var(--spacing-lg) !important; }
        .m-5 { margin: var(--spacing-xl) !important; }
        
        .p-0 { padding: 0 !important; }
        .p-1 { padding: var(--spacing-xs) !important; }
        .p-2 { padding: var(--spacing-sm) !important; }
        .p-3 { padding: var(--spacing-md) !important; }
        .p-4 { padding: var(--spacing-lg) !important; }
        .p-5 { padding: var(--spacing-xl) !important; }
        
        .mt-0 { margin-top: 0 !important; }
        .mt-1 { margin-top: var(--spacing-xs) !important; }
        .mt-2 { margin-top: var(--spacing-sm) !important; }
        .mt-3 { margin-top: var(--spacing-md) !important; }
        .mt-4 { margin-top: var(--spacing-lg) !important; }
        .mt-5 { margin-top: var(--spacing-xl) !important; }
        
        .mb-0 { margin-bottom: 0 !important; }
        .mb-1 { margin-bottom: var(--spacing-xs) !important; }
        .mb-2 { margin-bottom: var(--spacing-sm) !important; }
        .mb-3 { margin-bottom: var(--spacing-md) !important; }
        .mb-4 { margin-bottom: var(--spacing-lg) !important; }
        .mb-5 { margin-bottom: var(--spacing-xl) !important; }
        
        .ms-0 { margin-left: 0 !important; }
        .ms-1 { margin-left: var(--spacing-xs) !important; }
        .ms-2 { margin-left: var(--spacing-sm) !important; }
        .ms-3 { margin-left: var(--spacing-md) !important; }
        .ms-auto { margin-left: auto !important; }
        
        .me-0 { margin-right: 0 !important; }
        .me-1 { margin-right: var(--spacing-xs) !important; }
        .me-2 { margin-right: var(--spacing-sm) !important; }
        .me-3 { margin-right: var(--spacing-md) !important; }
        .me-auto { margin-right: auto !important; }
        
        /* 文本工具类 */
        .text-start { text-align: left !important; }
        .text-center { text-align: center !important; }
        .text-end { text-align: right !important; }
        
        .fw-light { font-weight: var(--typography-font-weight-light) !important; }
        .fw-normal { font-weight: var(--typography-font-weight-normal) !important; }
        .fw-medium { font-weight: var(--typography-font-weight-medium) !important; }
        .fw-semibold { font-weight: var(--typography-font-weight-semibold) !important; }
        .fw-bold { font-weight: var(--typography-font-weight-bold) !important; }
        
        .fs-xs { font-size: var(--typography-font-size-xs) !important; }
        .fs-sm { font-size: var(--typography-font-size-sm) !important; }
        .fs-base { font-size: var(--typography-font-size-base) !important; }
        .fs-lg { font-size: var(--typography-font-size-lg) !important; }
        .fs-xl { font-size: var(--typography-font-size-xl) !important; }
        
        /* 颜色工具类 */
        .text-primary { color: var(--theme-brand-primary) !important; }
        .text-secondary { color: var(--theme-text-secondary) !important; }
        .text-success { color: var(--theme-brand-success) !important; }
        .text-warning { color: var(--theme-brand-warning) !important; }
        .text-danger { color: var(--theme-brand-error) !important; }
        .text-info { color: var(--theme-brand-info) !important; }
        .text-muted { color: var(--theme-text-tertiary) !important; }
        
        .bg-primary { background-color: var(--theme-brand-primary) !important; }
        .bg-secondary { background-color: var(--theme-surface-secondary) !important; }
        .bg-success { background-color: var(--theme-brand-success) !important; }
        .bg-warning { background-color: var(--theme-brand-warning) !important; }
        .bg-danger { background-color: var(--theme-brand-error) !important; }
        .bg-info { background-color: var(--theme-brand-info) !important; }
        
        /* 阴影工具类 */
        .shadow-none { box-shadow: none !important; }
        .shadow-sm { box-shadow: var(--shadow-sm) !important; }
        .shadow { box-shadow: var(--shadow-base) !important; }
        .shadow-md { box-shadow: var(--shadow-md) !important; }
        .shadow-lg { box-shadow: var(--shadow-lg) !important; }
        .shadow-xl { box-shadow: var(--shadow-xl) !important; }
        
        /* 圆角工具类 */
        .rounded-none { border-radius: 0 !important; }
        .rounded-sm { border-radius: var(--radius-sm) !important; }
        .rounded { border-radius: var(--radius-base) !important; }
        .rounded-md { border-radius: var(--radius-md) !important; }
        .rounded-lg { border-radius: var(--radius-lg) !important; }
        .rounded-xl { border-radius: var(--radius-xl) !important; }
        .rounded-full { border-radius: var(--radius-full) !important; }
        """
    ]
    
    return "\n".join(css_parts)

def get_design_system_info() -> dict:
    """
    获取设计系统信息
    
    Returns:
        设计系统信息字典
    """
    return {
        "name": "A股数据可视化平台设计系统",
        "version": "1.0.0",
        "description": "统一的UI设计系统，包含设计令牌、组件库、图标系统和主题系统",
        "components": {
            "design_tokens": "设计令牌 - 颜色、间距、字体等基础设计元素",
            "component_library": "组件库 - 现代化UI组件集合",
            "icon_system": "图标系统 - 统一的图标管理",
            "theme_system": "主题系统 - 支持明暗主题切换"
        },
        "features": [
            "响应式设计",
            "主题切换",
            "无障碍支持",
            "现代化组件",
            "统一设计语言",
            "可扩展架构"
        ]
    }
