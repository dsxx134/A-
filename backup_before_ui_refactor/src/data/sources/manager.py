# -*- coding: utf-8 -*-
"""
数据源管理器 - 多数据源统一管理
支持AKShare、Tushare、东方财富等多个数据源的智能切换和负载均衡
"""

import logging
import time
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from dataclasses import dataclass

from ...core.exceptions import DataError, DataUnavailableError, NetworkError
from ...core.network import NetworkAdapter
from ...core.degradation import DegradationManager, degradation_guard
from .akshare_client import AKShareClient
from .tushare_client import TushareClient
from .eastmoney_client import EastMoneyClient
from .local_cache_client import LocalCacheClient

logger = logging.getLogger(__name__)

class DataSourceType(Enum):
    """数据源类型"""
    AKSHARE = "akshare"
    TUSHARE = "tushare"
    EASTMONEY = "eastmoney"
    LOCAL_CACHE = "local_cache"

@dataclass
class DataSourceConfig:
    """数据源配置"""
    source_type: DataSourceType
    priority: int = 1  # 优先级，数字越小优先级越高
    enabled: bool = True
    timeout: int = 30
    max_retries: int = 3
    config: Dict[str, Any] = None

class DataSourceManager:
    """数据源管理器"""
    
    def __init__(
        self, 
        network_adapter: Optional[NetworkAdapter] = None,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化数据源管理器
        
        Args:
            network_adapter: 网络适配器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.network_adapter = network_adapter or NetworkAdapter()
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 数据源客户端
        self.clients: Dict[DataSourceType, Any] = {}
        self.source_configs: Dict[DataSourceType, DataSourceConfig] = {}
        
        # 性能统计
        self.source_stats: Dict[DataSourceType, Dict[str, Any]] = {}
        
        # 初始化数据源
        self._initialize_data_sources()
    
    def _initialize_data_sources(self):
        """初始化数据源"""
        # 默认数据源配置
        default_configs = {
            DataSourceType.AKSHARE: DataSourceConfig(
                source_type=DataSourceType.AKSHARE,
                priority=1,
                enabled=True,
                timeout=30,
                max_retries=3,
                config=self.config.get("akshare", {})
            ),
            DataSourceType.TUSHARE: DataSourceConfig(
                source_type=DataSourceType.TUSHARE,
                priority=2,
                enabled=self.config.get("tushare", {}).get("token") is not None,
                timeout=30,
                max_retries=3,
                config=self.config.get("tushare", {})
            ),
            DataSourceType.EASTMONEY: DataSourceConfig(
                source_type=DataSourceType.EASTMONEY,
                priority=3,
                enabled=True,
                timeout=30,
                max_retries=3,
                config=self.config.get("eastmoney", {})
            ),
            DataSourceType.LOCAL_CACHE: DataSourceConfig(
                source_type=DataSourceType.LOCAL_CACHE,
                priority=4,
                enabled=True,
                timeout=5,
                max_retries=1,
                config=self.config.get("local_cache", {})
            )
        }
        
        # 合并用户配置
        for source_type, default_config in default_configs.items():
            user_config = self.config.get(source_type.value, {})
            if user_config:
                # 更新配置
                if "priority" in user_config:
                    default_config.priority = user_config["priority"]
                if "enabled" in user_config:
                    default_config.enabled = user_config["enabled"]
                if "timeout" in user_config:
                    default_config.timeout = user_config["timeout"]
                if "max_retries" in user_config:
                    default_config.max_retries = user_config["max_retries"]
            
            self.source_configs[source_type] = default_config
        
        # 初始化客户端
        self._initialize_clients()
    
    def _initialize_clients(self):
        """初始化数据源客户端"""
        for source_type, config in self.source_configs.items():
            if not config.enabled:
                continue
            
            try:
                if source_type == DataSourceType.AKSHARE:
                    self.clients[source_type] = AKShareClient(
                        network_adapter=self.network_adapter,
                        config=config.config
                    )
                elif source_type == DataSourceType.TUSHARE:
                    self.clients[source_type] = TushareClient(
                        network_adapter=self.network_adapter,
                        config=config.config
                    )
                elif source_type == DataSourceType.EASTMONEY:
                    self.clients[source_type] = EastMoneyClient(
                        network_adapter=self.network_adapter,
                        config=config.config
                    )
                elif source_type == DataSourceType.LOCAL_CACHE:
                    self.clients[source_type] = LocalCacheClient(
                        config=config.config
                    )
                
                # 初始化统计信息
                self.source_stats[source_type] = {
                    "requests": 0,
                    "successes": 0,
                    "failures": 0,
                    "avg_response_time": 0.0,
                    "last_success_time": None,
                    "last_failure_time": None
                }
                
                logger.info(f"数据源初始化成功: {source_type.value}")
                
            except Exception as e:
                logger.error(f"数据源初始化失败 {source_type.value}: {e}")
    
    def _get_available_sources(self, data_type: str = None) -> List[DataSourceType]:
        """
        获取可用的数据源列表
        
        Args:
            data_type: 数据类型（用于筛选支持的数据源）
            
        Returns:
            按优先级排序的可用数据源列表
        """
        available_sources = []
        
        for source_type, client in self.clients.items():
            config = self.source_configs[source_type]
            
            # 检查是否启用
            if not config.enabled:
                continue
            
            # 检查是否支持指定的数据类型
            if data_type and hasattr(client, 'supports_data_type'):
                if not client.supports_data_type(data_type):
                    continue
            
            # 检查健康状态
            if self._is_source_healthy(source_type):
                available_sources.append(source_type)
        
        # 按优先级排序
        available_sources.sort(key=lambda x: self.source_configs[x].priority)
        
        return available_sources
    
    def _is_source_healthy(self, source_type: DataSourceType) -> bool:
        """
        检查数据源是否健康
        
        Args:
            source_type: 数据源类型
            
        Returns:
            是否健康
        """
        stats = self.source_stats.get(source_type, {})
        
        # 如果没有请求记录，认为是健康的
        if stats.get("requests", 0) == 0:
            return True
        
        # 计算成功率
        success_rate = stats.get("successes", 0) / stats.get("requests", 1)
        
        # 如果成功率过低，认为不健康
        if success_rate < 0.5 and stats.get("requests", 0) > 10:
            return False
        
        # 检查最近是否有成功请求
        last_success = stats.get("last_success_time")
        if last_success and time.time() - last_success > 3600:  # 1小时内没有成功请求
            return False
        
        return True
    
    def _record_request(self, source_type: DataSourceType, success: bool, response_time: float):
        """
        记录请求统计
        
        Args:
            source_type: 数据源类型
            success: 是否成功
            response_time: 响应时间
        """
        if source_type not in self.source_stats:
            self.source_stats[source_type] = {
                "requests": 0,
                "successes": 0,
                "failures": 0,
                "avg_response_time": 0.0,
                "last_success_time": None,
                "last_failure_time": None
            }
        
        stats = self.source_stats[source_type]
        stats["requests"] += 1
        
        if success:
            stats["successes"] += 1
            stats["last_success_time"] = time.time()
        else:
            stats["failures"] += 1
            stats["last_failure_time"] = time.time()
        
        # 更新平均响应时间
        current_avg = stats["avg_response_time"]
        request_count = stats["requests"]
        stats["avg_response_time"] = (current_avg * (request_count - 1) + response_time) / request_count
    
    def get_stock_realtime(self, symbol: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取股票实时数据

        Args:
            symbol: 股票代码
            **kwargs: 其他参数

        Returns:
            实时数据字典
        """
        # 检查功能是否可用
        if self.degradation_manager and not self.degradation_manager.is_feature_available("real_time_data"):
            logger.warning("实时数据功能当前不可用")
            return None

        return self._fetch_data("get_stock_realtime", symbol=symbol, **kwargs)
    
    def get_stock_history(
        self, 
        symbol: str, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "daily",
        **kwargs
    ) -> Optional[Dict[str, Any]]:
        """
        获取股票历史数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期
            **kwargs: 其他参数
            
        Returns:
            历史数据字典
        """
        return self._fetch_data(
            "get_stock_history",
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            period=period,
            **kwargs
        )
    
    def get_market_overview(self, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取市场概览数据

        Args:
            **kwargs: 其他参数

        Returns:
            市场概览数据字典
        """
        return self._fetch_data("get_market_overview", **kwargs)

    def get_index_data(self, symbol: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取指数数据

        Args:
            symbol: 指数代码
            **kwargs: 其他参数

        Returns:
            指数数据字典
        """
        return self._fetch_data("get_index_data", symbol=symbol, **kwargs)

    def get_sector_data(self, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取板块数据

        Args:
            **kwargs: 其他参数

        Returns:
            板块数据字典
        """
        return self._fetch_data("get_sector_data", **kwargs)

    def get_market_statistics(self, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取市场统计数据

        Args:
            **kwargs: 其他参数

        Returns:
            市场统计数据字典
        """
        return self._fetch_data("get_market_statistics", **kwargs)
    
    def _fetch_data(self, method_name: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        从数据源获取数据
        
        Args:
            method_name: 方法名称
            **kwargs: 方法参数
            
        Returns:
            数据字典或None
        """
        available_sources = self._get_available_sources()
        
        if not available_sources:
            raise DataUnavailableError("没有可用的数据源")
        
        last_exception = None
        
        for source_type in available_sources:
            client = self.clients[source_type]
            
            # 检查客户端是否支持该方法
            if not hasattr(client, method_name):
                logger.debug(f"数据源 {source_type.value} 不支持方法 {method_name}")
                continue
            
            try:
                start_time = time.time()
                method = getattr(client, method_name)
                result = method(**kwargs)
                response_time = time.time() - start_time
                
                # 记录成功统计
                self._record_request(source_type, True, response_time)
                
                logger.debug(f"从 {source_type.value} 获取数据成功: {method_name}")
                return result
                
            except Exception as e:
                response_time = time.time() - start_time
                self._record_request(source_type, False, response_time)
                
                logger.warning(f"从 {source_type.value} 获取数据失败: {e}")
                last_exception = e
                continue
        
        # 所有数据源都失败
        if last_exception:
            raise DataError(f"所有数据源获取数据失败: {method_name}", cause=last_exception)
        else:
            raise DataUnavailableError(f"没有数据源支持方法: {method_name}")
    
    def get_source_stats(self) -> Dict[str, Dict[str, Any]]:
        """获取数据源统计信息"""
        return self.source_stats.copy()
    
    def health_check(self) -> Dict[str, bool]:
        """
        健康检查
        
        Returns:
            各数据源的健康状态
        """
        health_status = {}
        
        for source_type, client in self.clients.items():
            try:
                if hasattr(client, 'health_check'):
                    health_status[source_type.value] = client.health_check()
                else:
                    health_status[source_type.value] = self._is_source_healthy(source_type)
            except Exception as e:
                logger.error(f"数据源健康检查失败 {source_type.value}: {e}")
                health_status[source_type.value] = False
        
        return health_status
    
    def close(self):
        """关闭所有数据源连接"""
        for source_type, client in self.clients.items():
            try:
                if hasattr(client, 'close'):
                    client.close()
                logger.info(f"数据源连接已关闭: {source_type.value}")
            except Exception as e:
                logger.error(f"关闭数据源连接失败 {source_type.value}: {e}")
