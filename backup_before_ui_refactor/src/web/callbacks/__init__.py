# -*- coding: utf-8 -*-
"""
Web回调模块 - 处理用户交互和数据更新的回调函数
提供各种功能模块的回调函数注册和管理
"""

from .export_callbacks import (
    register_export_callbacks,
    register_quick_export_callbacks,
    create_progress_display,
    create_download_display,
    create_error_display
)
from .custom_indicator_callbacks import (
    register_custom_indicator_callbacks,
    register_quick_custom_indicator_callbacks,
    create_indicator_chart
)

__all__ = [
    "register_export_callbacks",
    "register_quick_export_callbacks",
    "create_progress_display",
    "create_download_display",
    "create_error_display",
    "register_custom_indicator_callbacks",
    "register_quick_custom_indicator_callbacks",
    "create_indicator_chart",
]
