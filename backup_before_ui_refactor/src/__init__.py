# -*- coding: utf-8 -*-
"""
A股数据可视化平台源码模块
严格确保所有模块都基于真实AKShare数据，绝不使用Mock数据
"""

__version__ = "1.0.0"
__author__ = "A股数据可视化平台开发团队"
__description__ = "基于AKShare真实数据的A股可视化分析平台"

# 核心原则声明
CORE_PRINCIPLES = {
    "NO_MOCK_DATA": "绝对禁止使用Mock数据",
    "REAL_API_ONLY": "仅使用真实AKShare API",
    "DATA_VALIDATION": "强制数据验证",
    "HUMAN_INTERVENTION": "异常情况需人工介入"
}
