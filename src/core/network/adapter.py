# -*- coding: utf-8 -*-
"""
网络适配器 - 智能网络连接管理
提供多种连接策略和自动选择最佳连接方式
"""

import logging
import time
from typing import List, Optional, Dict, Any, Type
from abc import ABC, abstractmethod

from ..exceptions import NetworkError, ConnectionTimeoutError, RetryableError
from .strategies import (
    ConnectionStrategy, 
    DirectConnection, 
    ProxyConnection, 
    VPNConnection, 
    MirrorConnection
)

logger = logging.getLogger(__name__)

class NetworkAdapter:
    """智能网络适配器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化网络适配器
        
        Args:
            config: 网络配置字典
        """
        self.config = config or {}
        self.connection_strategies: List[ConnectionStrategy] = []
        self.current_strategy: Optional[ConnectionStrategy] = None
        self.strategy_performance: Dict[str, Dict[str, Any]] = {}
        
        # 初始化连接策略
        self._initialize_strategies()
    
    def _initialize_strategies(self):
        """初始化连接策略"""
        strategy_configs = self.config.get("connection_strategies", {})
        
        # 按优先级排序的策略类
        strategy_classes = [
            (DirectConnection, "direct"),
            (ProxyConnection, "proxy"), 
            (VPNConnection, "vpn"),
            (MirrorConnection, "mirror")
        ]
        
        for strategy_class, strategy_name in strategy_classes:
            strategy_config = strategy_configs.get(strategy_name, {})
            
            # 检查策略是否启用
            if strategy_config.get("enabled", True):
                try:
                    strategy = strategy_class(strategy_config)
                    self.connection_strategies.append(strategy)
                    
                    # 初始化性能统计
                    self.strategy_performance[strategy_name] = {
                        "success_count": 0,
                        "failure_count": 0,
                        "avg_response_time": 0.0,
                        "last_success_time": None,
                        "last_failure_time": None
                    }
                    
                    logger.info(f"已加载连接策略: {strategy_name}")
                    
                except Exception as e:
                    logger.warning(f"加载连接策略失败 {strategy_name}: {e}")
        
        if not self.connection_strategies:
            # 如果没有配置策略，使用默认直连
            self.connection_strategies.append(DirectConnection())
            self.strategy_performance["direct"] = {
                "success_count": 0,
                "failure_count": 0,
                "avg_response_time": 0.0,
                "last_success_time": None,
                "last_failure_time": None
            }
    
    def get_optimal_connection(self) -> ConnectionStrategy:
        """
        获取最佳连接策略
        
        Returns:
            最佳的连接策略实例
        """
        if not self.connection_strategies:
            raise NetworkError("没有可用的连接策略")
        
        # 如果当前策略可用，继续使用
        if self.current_strategy and self._is_strategy_healthy(self.current_strategy):
            return self.current_strategy
        
        # 选择最佳策略
        best_strategy = self._select_best_strategy()
        self.current_strategy = best_strategy
        
        logger.info(f"选择连接策略: {best_strategy.__class__.__name__}")
        return best_strategy
    
    def _select_best_strategy(self) -> ConnectionStrategy:
        """选择最佳连接策略"""
        available_strategies = []
        
        for strategy in self.connection_strategies:
            if self.test_connection(strategy):
                available_strategies.append(strategy)
        
        if not available_strategies:
            # 如果没有可用策略，返回第一个策略
            logger.warning("没有可用的连接策略，使用默认策略")
            return self.connection_strategies[0]
        
        # 根据性能指标选择最佳策略
        best_strategy = min(
            available_strategies,
            key=lambda s: self._calculate_strategy_score(s)
        )
        
        return best_strategy
    
    def _calculate_strategy_score(self, strategy: ConnectionStrategy) -> float:
        """
        计算策略评分（越低越好）
        
        Args:
            strategy: 连接策略
            
        Returns:
            策略评分
        """
        strategy_name = strategy.__class__.__name__.lower().replace("connection", "")
        perf = self.strategy_performance.get(strategy_name, {})
        
        success_count = perf.get("success_count", 0)
        failure_count = perf.get("failure_count", 0)
        avg_response_time = perf.get("avg_response_time", 0.0)
        
        # 计算成功率
        total_attempts = success_count + failure_count
        success_rate = success_count / total_attempts if total_attempts > 0 else 0.5
        
        # 计算评分：响应时间 + 失败率惩罚
        score = avg_response_time + (1 - success_rate) * 10
        
        return score
    
    def _is_strategy_healthy(self, strategy: ConnectionStrategy) -> bool:
        """
        检查策略是否健康
        
        Args:
            strategy: 连接策略
            
        Returns:
            策略是否健康
        """
        strategy_name = strategy.__class__.__name__.lower().replace("connection", "")
        perf = self.strategy_performance.get(strategy_name, {})
        
        success_count = perf.get("success_count", 0)
        failure_count = perf.get("failure_count", 0)
        
        # 如果连续失败次数过多，认为不健康
        if failure_count > 3 and success_count == 0:
            return False
        
        # 如果成功率过低，认为不健康
        total_attempts = success_count + failure_count
        if total_attempts > 10:
            success_rate = success_count / total_attempts
            if success_rate < 0.3:
                return False
        
        return True
    
    def test_connection(self, strategy: Optional[ConnectionStrategy] = None) -> bool:
        """
        测试连接
        
        Args:
            strategy: 要测试的策略，如果为None则测试当前策略
            
        Returns:
            连接是否成功
        """
        if strategy is None:
            strategy = self.current_strategy or self.connection_strategies[0]
        
        strategy_name = strategy.__class__.__name__.lower().replace("connection", "")
        
        try:
            start_time = time.time()
            result = strategy.test_connection()
            response_time = time.time() - start_time
            
            if result:
                self._record_success(strategy_name, response_time)
                logger.debug(f"连接测试成功: {strategy_name} ({response_time:.2f}s)")
                return True
            else:
                self._record_failure(strategy_name)
                logger.debug(f"连接测试失败: {strategy_name}")
                return False
                
        except Exception as e:
            self._record_failure(strategy_name)
            logger.debug(f"连接测试异常: {strategy_name} - {e}")
            return False
    
    def _record_success(self, strategy_name: str, response_time: float):
        """记录成功统计"""
        if strategy_name not in self.strategy_performance:
            self.strategy_performance[strategy_name] = {
                "success_count": 0,
                "failure_count": 0,
                "avg_response_time": 0.0,
                "last_success_time": None,
                "last_failure_time": None
            }
        
        perf = self.strategy_performance[strategy_name]
        perf["success_count"] += 1
        perf["last_success_time"] = time.time()
        
        # 更新平均响应时间
        current_avg = perf["avg_response_time"]
        success_count = perf["success_count"]
        perf["avg_response_time"] = (current_avg * (success_count - 1) + response_time) / success_count
    
    def _record_failure(self, strategy_name: str):
        """记录失败统计"""
        if strategy_name not in self.strategy_performance:
            self.strategy_performance[strategy_name] = {
                "success_count": 0,
                "failure_count": 0,
                "avg_response_time": 0.0,
                "last_success_time": None,
                "last_failure_time": None
            }
        
        perf = self.strategy_performance[strategy_name]
        perf["failure_count"] += 1
        perf["last_failure_time"] = time.time()
    
    def get_performance_stats(self) -> Dict[str, Dict[str, Any]]:
        """
        获取性能统计信息
        
        Returns:
            性能统计字典
        """
        return self.strategy_performance.copy()
    
    def reset_performance_stats(self):
        """重置性能统计"""
        for strategy_name in self.strategy_performance:
            self.strategy_performance[strategy_name] = {
                "success_count": 0,
                "failure_count": 0,
                "avg_response_time": 0.0,
                "last_success_time": None,
                "last_failure_time": None
            }
