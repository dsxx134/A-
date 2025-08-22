# -*- coding: utf-8 -*-
"""
应用配置文件
严格确保所有配置都支持真实数据处理，绝不允许Mock模式
"""

import os
from datetime import timedelta

class Config:
    """基础配置类"""
    
    # 应用基础配置
    APP_NAME = "A股数据可视化分析平台"
    VERSION = "1.0.0"
    DEBUG = True
    
    # 服务器配置
    HOST = "0.0.0.0"
    PORT = 8050
    
    # 数据源配置 - 严格禁止Mock模式
    DATA_SOURCE = "AKSHARE_REAL_API"  # 明确标识使用真实API
    MOCK_MODE_ENABLED = False  # 严格禁止Mock模式
    
    # API验证配置
    API_VALIDATION_ENABLED = True  # 强制启用API验证
    DATA_FRESHNESS_THRESHOLD_DAYS = 2  # 数据新鲜度阈值（天）
    CROSS_VALIDATION_ENABLED = True  # 启用跨数据源验证
    PRICE_RANGE_MIN = 0.01  # 最小合理价格
    PRICE_RANGE_MAX = 10000  # 最大合理价格
    DATA_CONSISTENCY_THRESHOLD = 5.0  # 数据一致性阈值（百分比）
    
    # 网络连接配置
    NETWORK_TIMEOUT = 30  # 网络超时时间（秒）
    MAX_RETRY_ATTEMPTS = 3  # 最大重试次数
    RETRY_DELAY = 1  # 重试延迟（秒）
    
    # 缓存配置（仅缓存验证过的真实数据）
    CACHE_ENABLED = True
    CACHE_TTL = 300  # 缓存生存时间（秒）
    CACHE_MAX_SIZE = 1000  # 最大缓存条目数
    
    # 日志配置
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 5
    
    # 数据刷新配置
    AUTO_REFRESH_INTERVAL = 30  # 自动刷新间隔（秒）
    REALTIME_DATA_REFRESH = True
    
    # 图表配置
    CHART_HEIGHT = 600
    CHART_WIDTH = 1200
    MAX_DISPLAY_STOCKS = 100  # 最大显示股票数量
    
    # 技术指标配置
    MA_PERIODS = [5, 10, 20, 60]  # 移动平均线周期
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    RSI_PERIOD = 14
    
    # 安全配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'akshare-real-data-only-2024'
    
    # 人工介入触发条件
    HUMAN_INTERVENTION_CONDITIONS = {
        'api_failure_threshold': 3,  # API连续失败次数
        'data_age_threshold_days': 2,  # 数据过期天数
        'price_volatility_threshold': 20,  # 价格异常波动百分比
        'network_failure_threshold': 3,  # 网络连接失败次数
        'data_inconsistency_threshold': 5  # 数据源差异百分比
    }

class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    LOG_LEVEL = "DEBUG"

class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    LOG_LEVEL = "INFO"
    
class TestingConfig(Config):
    """测试环境配置"""
    DEBUG = True
    LOG_LEVEL = "DEBUG"
    # 注意：即使在测试环境也不允许Mock数据
    MOCK_MODE_ENABLED = False  # 严格禁止

# 配置映射
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config(config_name=None):
    """获取配置对象"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    
    config_class = config.get(config_name, config['default'])
    
    # 验证关键安全设置
    if config_class.MOCK_MODE_ENABLED:
        raise ValueError("❌ 严重错误：检测到Mock模式被启用！这违反了项目核心原则！")
    
    if not config_class.API_VALIDATION_ENABLED:
        raise ValueError("❌ 严重错误：API验证被禁用！这违反了项目安全要求！")
    
    return config_class
