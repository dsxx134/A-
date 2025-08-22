# -*- coding: utf-8 -*-
"""
CSS生成器 - 生成设计系统的CSS样式
"""

import logging
from typing import Dict, Any, Optional

from .design_tokens import design_tokens
from .theme_system import theme_system

logger = logging.getLogger(__name__)

def get_design_system_css() -> str:
    """
    生成完整的设计系统CSS
    
    Returns:
        CSS样式字符串
    """
    css_parts = [
        get_base_css(),
        get_design_tokens_css(),
        get_theme_css(),
        get_component_css(),
        get_utility_css(),
        get_responsive_css()
    ]
    
    return "\n\n".join(css_parts)

def get_base_css() -> str:
    """获取基础CSS样式"""
    return """
/* 基础样式重置 */
* {
    box-sizing: border-box;
}

html, body {
    margin: 0;
    padding: 0;
    height: 100%;
    font-family: var(--typography-font-family-primary);
    font-size: var(--typography-font-size-base);
    line-height: var(--typography-line-height-normal);
    color: var(--theme-text-primary);
    background-color: var(--theme-background-primary);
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
}

::-webkit-scrollbar-thumb {
    background: var(--theme-border-secondary);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: var(--theme-text-tertiary);
}

/* 选择文本样式 */
::selection {
    background-color: var(--theme-brand-primary);
    color: var(--theme-text-inverse);
}

/* 焦点样式 */
:focus {
    outline: none;
}

:focus-visible {
    outline: 2px solid var(--theme-border-focus);
    outline-offset: 2px;
}
"""

def get_design_tokens_css() -> str:
    """获取设计令牌CSS变量"""
    return design_tokens.to_css_variables()

def get_theme_css() -> str:
    """获取主题CSS变量"""
    return theme_system.get_theme_css_variables()

def get_component_css() -> str:
    """获取组件样式"""
    return """
/* 现代化组件样式 */

/* 卡片组件 */
.modern-card {
    transition: var(--transitions-all);
    border: none;
    border-radius: var(--radius-lg);
    box-shadow: var(--shadow-md);
    background-color: var(--theme-surface-primary);
    color: var(--theme-text-primary);
}

.modern-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-lg);
}

/* 按钮组件 */
.modern-button {
    transition: var(--transitions-all);
    border-radius: var(--radius-md);
    font-weight: var(--typography-font-weight-medium);
    border: none;
    cursor: pointer;
}

.modern-button:hover:not(:disabled) {
    transform: translateY(-1px);
}

.modern-button:active {
    transform: translateY(0);
}

.modern-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* 输入框组件 */
.modern-input {
    transition: var(--transitions-all);
    border-radius: var(--radius-md);
    border: 1px solid var(--theme-border-primary);
    background-color: var(--theme-surface-primary);
    color: var(--theme-text-primary);
}

.modern-input:focus {
    border-color: var(--theme-border-focus);
    box-shadow: 0 0 0 0.2rem rgba(33, 150, 243, 0.25);
}

.modern-input::placeholder {
    color: var(--theme-text-tertiary);
}

/* 警告框组件 */
.modern-alert {
    border-radius: var(--radius-md);
    border: none;
    box-shadow: var(--shadow-sm);
    border-left: 4px solid currentColor;
}

/* 徽章组件 */
.modern-badge {
    transition: var(--transitions-all);
    font-weight: var(--typography-font-weight-medium);
}

/* 进度条组件 */
.modern-progress .progress-bar {
    transition: var(--transitions-all);
}

/* 导航栏组件 */
.modern-navbar {
    background-color: var(--theme-surface-primary);
    border-bottom: 1px solid var(--theme-border-primary);
    box-shadow: var(--shadow-sm);
    transition: var(--transitions-all);
}

.modern-nav-link {
    transition: var(--transitions-all);
    border-radius: var(--radius-md);
}

.modern-nav-link:hover {
    background-color: var(--theme-surface-hover);
    color: var(--theme-text-primary);
}

/* 侧边栏组件 */
.modern-sidebar {
    background-color: var(--theme-surface-secondary);
    border-right: 1px solid var(--theme-border-primary);
    transition: width var(--transitions-duration-normal) var(--transitions-ease-in-out);
}

.nav-item {
    transition: var(--transitions-all);
    border-radius: var(--radius-md);
}

.nav-item:hover {
    background-color: var(--theme-surface-hover);
}

.nav-item.active {
    background-color: var(--theme-surface-active);
    color: var(--theme-brand-primary);
}

.nav-child-link {
    transition: var(--transitions-all);
    border-radius: var(--radius-sm);
}

.nav-child-link:hover {
    background-color: var(--theme-surface-hover);
    color: var(--theme-text-primary);
}

.nav-item-chevron {
    transition: transform var(--transitions-duration-normal);
}

.nav-item-expandable.expanded .nav-item-chevron {
    transform: rotate(180deg);
}

/* 表格样式 */
.modern-table {
    background-color: var(--theme-surface-primary);
    color: var(--theme-text-primary);
    border-radius: var(--radius-lg);
    overflow: hidden;
    box-shadow: var(--shadow-sm);
}

.modern-table th {
    background-color: var(--theme-surface-secondary);
    border-color: var(--theme-border-primary);
    color: var(--theme-text-primary);
    font-weight: var(--typography-font-weight-semibold);
}

.modern-table td {
    border-color: var(--theme-border-primary);
}

.modern-table tbody tr:hover {
    background-color: var(--theme-surface-hover);
}

/* 模态框样式 */
.modern-modal .modal-content {
    background-color: var(--theme-surface-primary);
    color: var(--theme-text-primary);
    border: none;
    border-radius: var(--radius-lg);
    box-shadow: var(--shadow-xl);
}

.modern-modal .modal-header {
    border-bottom: 1px solid var(--theme-border-primary);
}

.modern-modal .modal-footer {
    border-top: 1px solid var(--theme-border-primary);
}

/* 下拉菜单样式 */
.dropdown-menu {
    background-color: var(--theme-surface-primary);
    border: 1px solid var(--theme-border-primary);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-lg);
}

.dropdown-item {
    color: var(--theme-text-primary);
    transition: var(--transitions-all);
}

.dropdown-item:hover {
    background-color: var(--theme-surface-hover);
    color: var(--theme-text-primary);
}

.dropdown-divider {
    border-color: var(--theme-border-primary);
}
"""

def get_utility_css() -> str:
    """获取工具类样式"""
    return """
/* 工具类样式 */

/* 间距工具类 */
.p-xs { padding: var(--spacing-xs) !important; }
.p-sm { padding: var(--spacing-sm) !important; }
.p-md { padding: var(--spacing-md) !important; }
.p-lg { padding: var(--spacing-lg) !important; }
.p-xl { padding: var(--spacing-xl) !important; }

.m-xs { margin: var(--spacing-xs) !important; }
.m-sm { margin: var(--spacing-sm) !important; }
.m-md { margin: var(--spacing-md) !important; }
.m-lg { margin: var(--spacing-lg) !important; }
.m-xl { margin: var(--spacing-xl) !important; }

/* 文本工具类 */
.text-primary { color: var(--theme-text-primary) !important; }
.text-secondary { color: var(--theme-text-secondary) !important; }
.text-tertiary { color: var(--theme-text-tertiary) !important; }
.text-disabled { color: var(--theme-text-disabled) !important; }
.text-inverse { color: var(--theme-text-inverse) !important; }

.text-brand-primary { color: var(--theme-brand-primary) !important; }
.text-brand-success { color: var(--theme-brand-success) !important; }
.text-brand-warning { color: var(--theme-brand-warning) !important; }
.text-brand-error { color: var(--theme-brand-error) !important; }
.text-brand-info { color: var(--theme-brand-info) !important; }

/* 背景工具类 */
.bg-primary { background-color: var(--theme-background-primary) !important; }
.bg-secondary { background-color: var(--theme-background-secondary) !important; }
.bg-tertiary { background-color: var(--theme-background-tertiary) !important; }
.bg-paper { background-color: var(--theme-background-paper) !important; }

.bg-surface-primary { background-color: var(--theme-surface-primary) !important; }
.bg-surface-secondary { background-color: var(--theme-surface-secondary) !important; }
.bg-surface-tertiary { background-color: var(--theme-surface-tertiary) !important; }

/* 边框工具类 */
.border-primary { border-color: var(--theme-border-primary) !important; }
.border-secondary { border-color: var(--theme-border-secondary) !important; }
.border-focus { border-color: var(--theme-border-focus) !important; }

/* 圆角工具类 */
.rounded-xs { border-radius: var(--radius-sm) !important; }
.rounded-sm { border-radius: var(--radius-base) !important; }
.rounded-md { border-radius: var(--radius-md) !important; }
.rounded-lg { border-radius: var(--radius-lg) !important; }
.rounded-xl { border-radius: var(--radius-xl) !important; }
.rounded-full { border-radius: var(--radius-full) !important; }

/* 阴影工具类 */
.shadow-none { box-shadow: var(--shadow-none) !important; }
.shadow-sm { box-shadow: var(--shadow-sm) !important; }
.shadow-md { box-shadow: var(--shadow-md) !important; }
.shadow-lg { box-shadow: var(--shadow-lg) !important; }
.shadow-xl { box-shadow: var(--shadow-xl) !important; }

/* 过渡工具类 */
.transition-all { transition: var(--transitions-all) !important; }
.transition-colors { transition: var(--transitions-colors) !important; }
.transition-opacity { transition: var(--transitions-opacity) !important; }
.transition-shadow { transition: var(--transitions-shadow) !important; }
.transition-transform { transition: var(--transitions-transform) !important; }

/* 显示工具类 */
.fade-in {
    animation: fadeIn var(--transitions-duration-normal) var(--transitions-ease-out);
}

.slide-in-up {
    animation: slideInUp var(--transitions-duration-normal) var(--transitions-ease-out);
}

.slide-in-down {
    animation: slideInDown var(--transitions-duration-normal) var(--transitions-ease-out);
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

/* 股票相关工具类 */
.stock-up { color: var(--color-stock-up) !important; }
.stock-down { color: var(--color-stock-down) !important; }
.stock-neutral { color: var(--color-stock-neutral) !important; }

.bg-stock-up { background-color: var(--color-stock-up) !important; }
.bg-stock-down { background-color: var(--color-stock-down) !important; }
.bg-stock-neutral { background-color: var(--color-stock-neutral) !important; }
"""

def get_responsive_css() -> str:
    """获取响应式样式"""
    return f"""
/* 响应式样式 */

/* 小屏幕 */
@media (max-width: {design_tokens.breakpoints.sm}) {{
    .modern-sidebar {{
        transform: translateX(-100%);
        position: fixed !important;
        z-index: {design_tokens.z_index.overlay};
    }}
    
    .modern-sidebar.show {{
        transform: translateX(0);
    }}
    
    #main-content {{
        margin-left: 0 !important;
    }}
    
    .grid-layout {{
        grid-template-columns: 1fr !important;
    }}
    
    .d-sm-none {{
        display: none !important;
    }}
    
    .d-sm-block {{
        display: block !important;
    }}
}}

/* 中等屏幕 */
@media (max-width: {design_tokens.breakpoints.md}) {{
    .grid-layout {{
        grid-template-columns: repeat(2, 1fr) !important;
    }}
    
    .d-md-none {{
        display: none !important;
    }}
    
    .d-md-block {{
        display: block !important;
    }}
}}

/* 大屏幕 */
@media (min-width: {design_tokens.breakpoints.lg}) {{
    .d-lg-none {{
        display: none !important;
    }}
    
    .d-lg-block {{
        display: block !important;
    }}
}}

/* 超大屏幕 */
@media (min-width: {design_tokens.breakpoints.xl}) {{
    .container-xl {{
        max-width: 1200px;
    }}
}}

/* 打印样式 */
@media print {{
    .modern-sidebar,
    .modern-navbar,
    .no-print {{
        display: none !important;
    }}
    
    #main-content {{
        margin-left: 0 !important;
    }}
    
    .modern-card {{
        box-shadow: none !important;
        border: 1px solid #ddd !important;
    }}
}}

/* 深色模式媒体查询 */
@media (prefers-color-scheme: dark) {{
    :root {{
        color-scheme: dark;
    }}
}}

/* 减少动画偏好 */
@media (prefers-reduced-motion: reduce) {{
    * {{
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }}
}}
"""
