# -*- coding: utf-8 -*-
"""
A股数据可视化平台 V1.1 - 统一配置管理
提供环境分离的配置管理和动态配置加载
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"

@dataclass
class DatabaseConfig:
    """数据库配置"""
    sqlite_path: str = str(PROJECT_ROOT / "data" / "stock_platform.db")
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_max_connections: int = 20

@dataclass
class NetworkConfig:
    """网络配置"""
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    max_retry_delay: float = 60.0
    connection_pool_size: int = 10
    enable_proxy: bool = False
    proxy_url: Optional[str] = None
    user_agent: str = "A股数据可视化平台/1.1.0"

@dataclass
class CacheConfig:
    """缓存配置"""
    memory_cache_size: int = 1000
    memory_cache_ttl: int = 300  # 5分钟
    redis_cache_ttl: int = 3600  # 1小时
    file_cache_dir: str = str(PROJECT_ROOT / "cache")
    file_cache_ttl: int = 86400  # 24小时
    enable_cache: bool = True

@dataclass
class APIConfig:
    """API配置"""
    akshare_timeout: int = 30
    tushare_token: Optional[str] = None
    eastmoney_timeout: int = 30
    eastmoney_page_size: int = 1000
    eastmoney_max_pages: int = 10
    eastmoney_request_delay: float = 0.5
    data_validation_enabled: bool = True
    mock_data_enabled: bool = False  # 严格禁止Mock数据

@dataclass
class MonitoringConfig:
    """监控配置"""
    prometheus_enabled: bool = False
    prometheus_port: int = 9090

@dataclass
class CacheConfig:
    """缓存配置"""
    redis_enabled: bool = False
    redis_host: str = 'localhost'
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_ttl_seconds: int = 3600

@dataclass
class DashConfig:
    """Dash应用配置"""
    host: str = "127.0.0.1"
    port: int = 8050
    debug: bool = False
    dev_tools_hot_reload: bool = False
    dev_tools_ui: bool = False
    suppress_callback_exceptions: bool = False
    external_stylesheets: list = field(default_factory=lambda: [
        "https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css"
    ])

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: str = str(PROJECT_ROOT / "logs" / "app.log")
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    enable_console: bool = True
    enable_file: bool = True

@dataclass
class MonitoringConfig:
    """监控配置"""
    enable_metrics: bool = True
    metrics_port: int = 9090
    prometheus_enabled: bool = False
    prometheus_port: int = 9090
    health_check_interval: int = 60
    alert_email: Optional[str] = None
    sentry_dsn: Optional[str] = None

@dataclass
class CacheConfig:
    """缓存配置"""
    redis_enabled: bool = False
    redis_host: str = 'localhost'
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_ttl_seconds: int = 3600

class Settings:
    """统一配置管理器"""
    
    def __init__(self, env: str = None):
        self.env = env or os.getenv("ENVIRONMENT", "development")
        self.config_file = CONFIG_DIR / f"{self.env}.yaml"
        
        # 初始化默认配置
        self.database = DatabaseConfig()
        self.network = NetworkConfig()
        self.cache = CacheConfig()
        self.api = APIConfig()
        self.dash = DashConfig()
        self.logging = LoggingConfig()
        self.monitoring = MonitoringConfig()
        
        # 加载配置文件
        self._load_config()
        
        # 从环境变量覆盖配置
        self._load_from_env()
    
    def _load_config(self):
        """从YAML文件加载配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                    self._update_config(config_data)
            except Exception as e:
                print(f"警告：无法加载配置文件 {self.config_file}: {e}")
    
    def _update_config(self, config_data: Dict[str, Any]):
        """更新配置对象"""
        if not config_data:
            return
            
        for section_name, section_data in config_data.items():
            if hasattr(self, section_name) and isinstance(section_data, dict):
                section_obj = getattr(self, section_name)
                for key, value in section_data.items():
                    if hasattr(section_obj, key):
                        setattr(section_obj, key, value)
    
    def _load_from_env(self):
        """从环境变量加载配置"""
        # 数据库配置
        if os.getenv("REDIS_HOST"):
            self.database.redis_host = os.getenv("REDIS_HOST")
        if os.getenv("REDIS_PORT"):
            self.database.redis_port = int(os.getenv("REDIS_PORT"))
        if os.getenv("REDIS_PASSWORD"):
            self.database.redis_password = os.getenv("REDIS_PASSWORD")
        
        # API配置
        if os.getenv("TUSHARE_TOKEN"):
            self.api.tushare_token = os.getenv("TUSHARE_TOKEN")
        
        # Dash配置
        if os.getenv("DASH_HOST"):
            self.dash.host = os.getenv("DASH_HOST")
        if os.getenv("DASH_PORT"):
            self.dash.port = int(os.getenv("DASH_PORT"))
        if os.getenv("DASH_DEBUG"):
            self.dash.debug = os.getenv("DASH_DEBUG").lower() == "true"
        
        # 监控配置
        if os.getenv("SENTRY_DSN"):
            self.monitoring.sentry_dsn = os.getenv("SENTRY_DSN")
    
    def get_config_dict(self) -> Dict[str, Any]:
        """获取完整配置字典"""
        return {
            "database": self.database.__dict__,
            "network": self.network.__dict__,
            "cache": self.cache.__dict__,
            "api": self.api.__dict__,
            "dash": self.dash.__dict__,
            "logging": self.logging.__dict__,
            "monitoring": self.monitoring.__dict__,
        }
    
    def save_config(self, file_path: Optional[str] = None):
        """保存配置到文件"""
        file_path = file_path or self.config_file
        config_dict = self.get_config_dict()
        
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)

# 全局配置实例
settings = Settings()
SETTINGS = settings  # 别名

# 便捷访问
DATABASE_CONFIG = settings.database
NETWORK_CONFIG = settings.network
CACHE_CONFIG = settings.cache
API_CONFIG = settings.api
DASH_CONFIG = settings.dash
LOGGING_CONFIG = settings.logging
MONITORING_CONFIG = settings.monitoring
