# -*- coding: utf-8 -*-
"""
Prometheus指标导出模块
提供轻量级的指标收集与导出功能，支持可配置开关
"""

import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)

# 可选依赖：prometheus_client
try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server, CollectorRegistry, REGISTRY
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.info("prometheus_client 未安装，指标将仅记录到日志")

@dataclass
class MetricsConfig:
    """指标配置"""
    enabled: bool = False
    port: int = 9090
    registry: Optional[Any] = None

class StockDataMetrics:
    """股票数据相关指标收集器"""
    
    def __init__(self, config: MetricsConfig):
        self.config = config
        self.enabled = config.enabled and PROMETHEUS_AVAILABLE
        
        if self.enabled:
            self.registry = config.registry or REGISTRY
            self._init_metrics()
        else:
            logger.info("Prometheus指标已禁用或依赖不可用")
    
    def _init_metrics(self):
        """初始化Prometheus指标"""
        if not self.enabled:
            return
            
        # EastMoney 数据获取指标
        self.eastmoney_fetch_duration = Histogram(
            'eastmoney_fetch_duration_seconds',
            'EastMoney数据获取耗时',
            ['source'],
            registry=self.registry
        )
        
        self.eastmoney_fetch_total = Counter(
            'eastmoney_fetch_total',
            'EastMoney数据获取次数',
            ['source', 'status'],
            registry=self.registry
        )
        
        self.eastmoney_records_fetched = Gauge(
            'eastmoney_records_fetched',
            '最近一次EastMoney获取的记录数',
            ['source'],
            registry=self.registry
        )
        
        self.eastmoney_pages_fetched = Gauge(
            'eastmoney_pages_fetched',
            '最近一次EastMoney获取的页数',
            ['source'],
            registry=self.registry
        )
        
        # 搜索相关指标
        self.search_duration = Histogram(
            'stock_search_duration_seconds',
            '股票搜索耗时',
            ['search_type'],
            registry=self.registry
        )
        
        self.search_total = Counter(
            'stock_search_total',
            '股票搜索次数',
            ['search_type', 'status'],
            registry=self.registry
        )
        
        # 缓存指标
        self.cache_hits = Counter(
            'stock_cache_hits_total',
            '缓存命中次数',
            ['cache_type'],
            registry=self.registry
        )
        
        self.cache_misses = Counter(
            'stock_cache_misses_total',
            '缓存未命中次数',
            ['cache_type'],
            registry=self.registry
        )
    
    def record_eastmoney_fetch(self, duration: float, records_count: int, pages_count: int, success: bool = True):
        """记录EastMoney数据获取指标"""
        if self.enabled:
            self.eastmoney_fetch_duration.labels(source='eastmoney').observe(duration)
            self.eastmoney_fetch_total.labels(source='eastmoney', status='success' if success else 'error').inc()
            if success:
                self.eastmoney_records_fetched.labels(source='eastmoney').set(records_count)
                self.eastmoney_pages_fetched.labels(source='eastmoney').set(pages_count)
        
        # 始终记录到日志
        status = "成功" if success else "失败"
        logger.info(f"EastMoney获取{status}: 耗时{duration:.3f}s, 记录数{records_count}, 页数{pages_count}")
    
    def record_search(self, search_type: str, duration: float, success: bool = True):
        """记录搜索指标"""
        if self.enabled:
            self.search_duration.labels(search_type=search_type).observe(duration)
            self.search_total.labels(search_type=search_type, status='success' if success else 'error').inc()
        
        status = "成功" if success else "失败"
        logger.debug(f"搜索{status}: 类型{search_type}, 耗时{duration:.3f}s")
    
    def record_cache_hit(self, cache_type: str):
        """记录缓存命中"""
        if self.enabled:
            self.cache_hits.labels(cache_type=cache_type).inc()
        logger.debug(f"缓存命中: {cache_type}")
    
    def record_cache_miss(self, cache_type: str):
        """记录缓存未命中"""
        if self.enabled:
            self.cache_misses.labels(cache_type=cache_type).inc()
        logger.debug(f"缓存未命中: {cache_type}")

# 全局指标实例
_metrics_instance: Optional[StockDataMetrics] = None

def init_metrics(config: MetricsConfig) -> StockDataMetrics:
    """初始化全局指标实例"""
    global _metrics_instance
    _metrics_instance = StockDataMetrics(config)
    
    if config.enabled and PROMETHEUS_AVAILABLE:
        try:
            start_http_server(config.port)
            logger.info(f"Prometheus指标服务器启动在端口 {config.port}")
        except Exception as e:
            logger.warning(f"启动Prometheus指标服务器失败: {e}")
    
    return _metrics_instance

def get_metrics() -> Optional[StockDataMetrics]:
    """获取全局指标实例"""
    return _metrics_instance
