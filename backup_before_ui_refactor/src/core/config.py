# -*- coding: utf-8 -*-
"""
配置管理模块
提供应用程序的配置管理功能
"""

import os
import json
import logging
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, asdict
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class DatabaseConfig:
    """数据库配置"""
    host: str = "localhost"
    port: int = 5432
    database: str = "stock_platform"
    username: str = "postgres"
    password: str = ""
    pool_size: int = 10
    max_overflow: int = 20

@dataclass
class CacheConfig:
    """缓存配置"""
    backend: str = "memory"  # memory, redis, file
    host: str = "localhost"
    port: int = 6379
    database: int = 0
    password: str = ""
    default_timeout: int = 3600
    max_entries: int = 10000

@dataclass
class NetworkConfig:
    """网络配置"""
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    max_connections: int = 100
    user_agent: str = "StockPlatform/1.0"

@dataclass
class DataSourceConfig:
    """数据源配置"""
    primary_source: str = "akshare"
    fallback_sources: list = None
    refresh_interval: int = 300  # 5分钟
    cache_enabled: bool = True
    validation_enabled: bool = True
    
    def __post_init__(self):
        if self.fallback_sources is None:
            self.fallback_sources = ["tushare", "eastmoney"]

@dataclass
class WebConfig:
    """Web应用配置"""
    host: str = "0.0.0.0"
    port: int = 8050
    debug: bool = False
    auto_reload: bool = False
    theme: str = "bootstrap"
    assets_folder: str = "assets"

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: str = "logs/app.log"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    console_output: bool = True

@dataclass
class SecurityConfig:
    """安全配置"""
    secret_key: str = "your-secret-key-here"
    session_timeout: int = 3600
    rate_limit_enabled: bool = True
    max_requests_per_minute: int = 100
    allowed_hosts: list = None
    
    def __post_init__(self):
        if self.allowed_hosts is None:
            self.allowed_hosts = ["localhost", "127.0.0.1"]

@dataclass
class AppConfig:
    """应用程序主配置"""
    app_name: str = "A股数据可视化平台"
    version: str = "1.1.0"
    environment: str = "development"  # development, testing, production
    
    # 子配置
    database: DatabaseConfig = None
    cache: CacheConfig = None
    network: NetworkConfig = None
    data_source: DataSourceConfig = None
    web: WebConfig = None
    logging: LoggingConfig = None
    security: SecurityConfig = None
    
    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig()
        if self.cache is None:
            self.cache = CacheConfig()
        if self.network is None:
            self.network = NetworkConfig()
        if self.data_source is None:
            self.data_source = DataSourceConfig()
        if self.web is None:
            self.web = WebConfig()
        if self.logging is None:
            self.logging = LoggingConfig()
        if self.security is None:
            self.security = SecurityConfig()

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file or "config.json"
        self._config: Optional[AppConfig] = None
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def load_config(self) -> AppConfig:
        """
        加载配置
        
        Returns:
            应用配置对象
        """
        if self._config is not None:
            return self._config
        
        # 尝试从文件加载
        if os.path.exists(self.config_file):
            try:
                self._config = self._load_from_file()
                self.logger.info(f"从文件加载配置: {self.config_file}")
            except Exception as e:
                self.logger.warning(f"加载配置文件失败: {e}")
                self._config = self._load_default_config()
        else:
            self._config = self._load_default_config()
            self.logger.info("使用默认配置")
        
        # 从环境变量覆盖配置
        self._override_from_env()
        
        return self._config
    
    def _load_from_file(self) -> AppConfig:
        """从文件加载配置"""
        with open(self.config_file, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        return self._dict_to_config(config_data)
    
    def _load_default_config(self) -> AppConfig:
        """加载默认配置"""
        return AppConfig()
    
    def _dict_to_config(self, config_data: Dict[str, Any]) -> AppConfig:
        """将字典转换为配置对象"""
        # 创建子配置对象
        database_config = DatabaseConfig(**config_data.get('database', {}))
        cache_config = CacheConfig(**config_data.get('cache', {}))
        network_config = NetworkConfig(**config_data.get('network', {}))
        data_source_config = DataSourceConfig(**config_data.get('data_source', {}))
        web_config = WebConfig(**config_data.get('web', {}))
        logging_config = LoggingConfig(**config_data.get('logging', {}))
        security_config = SecurityConfig(**config_data.get('security', {}))
        
        # 创建主配置对象
        main_config = {k: v for k, v in config_data.items() 
                      if k not in ['database', 'cache', 'network', 'data_source', 
                                  'web', 'logging', 'security']}
        
        return AppConfig(
            **main_config,
            database=database_config,
            cache=cache_config,
            network=network_config,
            data_source=data_source_config,
            web=web_config,
            logging=logging_config,
            security=security_config
        )
    
    def _override_from_env(self):
        """从环境变量覆盖配置"""
        if not self._config:
            return
        
        # Web配置
        if os.getenv('WEB_HOST'):
            self._config.web.host = os.getenv('WEB_HOST')
        if os.getenv('WEB_PORT'):
            self._config.web.port = int(os.getenv('WEB_PORT'))
        if os.getenv('WEB_DEBUG'):
            self._config.web.debug = os.getenv('WEB_DEBUG').lower() == 'true'
        
        # 数据库配置
        if os.getenv('DB_HOST'):
            self._config.database.host = os.getenv('DB_HOST')
        if os.getenv('DB_PORT'):
            self._config.database.port = int(os.getenv('DB_PORT'))
        if os.getenv('DB_NAME'):
            self._config.database.database = os.getenv('DB_NAME')
        if os.getenv('DB_USER'):
            self._config.database.username = os.getenv('DB_USER')
        if os.getenv('DB_PASSWORD'):
            self._config.database.password = os.getenv('DB_PASSWORD')
        
        # 缓存配置
        if os.getenv('CACHE_BACKEND'):
            self._config.cache.backend = os.getenv('CACHE_BACKEND')
        if os.getenv('REDIS_HOST'):
            self._config.cache.host = os.getenv('REDIS_HOST')
        if os.getenv('REDIS_PORT'):
            self._config.cache.port = int(os.getenv('REDIS_PORT'))
        
        # 环境配置
        if os.getenv('ENVIRONMENT'):
            self._config.environment = os.getenv('ENVIRONMENT')
        
        self.logger.info("已从环境变量覆盖配置")
    
    def save_config(self, config: Optional[AppConfig] = None):
        """
        保存配置到文件
        
        Args:
            config: 要保存的配置，为空时保存当前配置
        """
        if config is None:
            config = self._config
        
        if config is None:
            raise ValueError("没有可保存的配置")
        
        config_dict = asdict(config)
        
        # 确保目录存在
        config_path = Path(self.config_file)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"配置已保存到: {self.config_file}")
    
    def get_config(self) -> AppConfig:
        """获取当前配置"""
        if self._config is None:
            return self.load_config()
        return self._config
    
    def update_config(self, **kwargs):
        """更新配置"""
        if self._config is None:
            self.load_config()
        
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
        
        self.logger.info("配置已更新")

# 全局配置管理器实例
config_manager = ConfigManager()

def get_config() -> AppConfig:
    """获取应用配置"""
    return config_manager.get_config()

def get_web_config() -> WebConfig:
    """获取Web配置"""
    return get_config().web

def get_database_config() -> DatabaseConfig:
    """获取数据库配置"""
    return get_config().database

def get_cache_config() -> CacheConfig:
    """获取缓存配置"""
    return get_config().cache

def get_network_config() -> NetworkConfig:
    """获取网络配置"""
    return get_config().network

def get_data_source_config() -> DataSourceConfig:
    """获取数据源配置"""
    return get_config().data_source

def get_logging_config() -> LoggingConfig:
    """获取日志配置"""
    return get_config().logging

def get_security_config() -> SecurityConfig:
    """获取安全配置"""
    return get_config().security
