# -*- coding: utf-8 -*-
"""
服务降级管理器 - 智能服务降级和熔断机制
根据系统状态自动调整服务级别，确保系统稳定性
"""

import logging
import time
import threading
from enum import Enum
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from collections import deque, defaultdict

from .exceptions import ServiceDegradationError, NetworkError

logger = logging.getLogger(__name__)

class ServiceLevel(Enum):
    """服务级别枚举"""
    NORMAL = "normal"           # 正常服务
    LIMITED = "limited"         # 限制功能
    CACHED_ONLY = "cached_only" # 仅缓存数据
    OFFLINE = "offline"         # 离线模式

@dataclass
class DegradationRule:
    """降级规则"""
    name: str
    condition: Callable[['ServiceMetrics'], bool]
    target_level: ServiceLevel
    description: str
    priority: int = 1  # 优先级，数字越小优先级越高

@dataclass
class ServiceMetrics:
    """服务指标"""
    error_rate: float = 0.0           # 错误率
    avg_response_time: float = 0.0    # 平均响应时间
    consecutive_failures: int = 0      # 连续失败次数
    total_requests: int = 0           # 总请求数
    successful_requests: int = 0      # 成功请求数
    failed_requests: int = 0          # 失败请求数
    last_success_time: Optional[float] = None  # 最后成功时间
    last_failure_time: Optional[float] = None  # 最后失败时间
    
    # 时间窗口内的请求记录
    request_times: deque = field(default_factory=lambda: deque(maxlen=100))
    response_times: deque = field(default_factory=lambda: deque(maxlen=100))

class DegradationManager:
    """服务降级管理器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化降级管理器
        
        Args:
            config: 降级配置
        """
        self.config = config or {}
        self.current_level = ServiceLevel.NORMAL
        self.metrics = ServiceMetrics()
        self.rules: List[DegradationRule] = []
        self.lock = threading.RLock()
        
        # 配置参数
        self.error_rate_threshold = self.config.get("error_rate_threshold", 0.5)
        self.response_time_threshold = self.config.get("response_time_threshold", 10.0)
        self.consecutive_failures_threshold = self.config.get("consecutive_failures_threshold", 5)
        self.recovery_success_threshold = self.config.get("recovery_success_threshold", 10)
        self.metrics_window_size = self.config.get("metrics_window_size", 100)
        
        # 服务级别配置
        self.service_levels = self.config.get("levels", {
            ServiceLevel.NORMAL: {
                "description": "正常服务",
                "features": ["real_time_data", "historical_data", "technical_indicators", "market_overview"]
            },
            ServiceLevel.LIMITED: {
                "description": "限制功能",
                "features": ["cached_data", "basic_indicators", "market_overview"]
            },
            ServiceLevel.CACHED_ONLY: {
                "description": "仅缓存数据",
                "features": ["cached_data", "basic_overview"]
            },
            ServiceLevel.OFFLINE: {
                "description": "离线模式",
                "features": ["static_data", "error_message"]
            }
        })
        
        # 初始化默认规则
        self._initialize_default_rules()
        
        # 恢复检查
        self.recovery_check_interval = 60  # 秒
        self.last_recovery_check = time.time()
    
    def _initialize_default_rules(self):
        """初始化默认降级规则"""
        # 错误率过高降级到限制功能
        self.add_rule(DegradationRule(
            name="high_error_rate_limited",
            condition=lambda m: m.error_rate > self.error_rate_threshold and m.total_requests > 10,
            target_level=ServiceLevel.LIMITED,
            description=f"错误率超过{self.error_rate_threshold*100}%",
            priority=2
        ))
        
        # 响应时间过长降级到限制功能
        self.add_rule(DegradationRule(
            name="slow_response_limited",
            condition=lambda m: m.avg_response_time > self.response_time_threshold,
            target_level=ServiceLevel.LIMITED,
            description=f"响应时间超过{self.response_time_threshold}秒",
            priority=3
        ))
        
        # 连续失败降级到仅缓存
        self.add_rule(DegradationRule(
            name="consecutive_failures_cached",
            condition=lambda m: m.consecutive_failures >= self.consecutive_failures_threshold,
            target_level=ServiceLevel.CACHED_ONLY,
            description=f"连续失败{self.consecutive_failures_threshold}次",
            priority=1
        ))
        
        # 极高错误率降级到离线模式
        self.add_rule(DegradationRule(
            name="critical_error_rate_offline",
            condition=lambda m: m.error_rate > 0.9 and m.total_requests > 5,
            target_level=ServiceLevel.OFFLINE,
            description="错误率超过90%",
            priority=0
        ))
    
    def add_rule(self, rule: DegradationRule):
        """
        添加降级规则
        
        Args:
            rule: 降级规则
        """
        with self.lock:
            self.rules.append(rule)
            # 按优先级排序
            self.rules.sort(key=lambda r: r.priority)
    
    def remove_rule(self, rule_name: str) -> bool:
        """
        移除降级规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            是否移除成功
        """
        with self.lock:
            for i, rule in enumerate(self.rules):
                if rule.name == rule_name:
                    del self.rules[i]
                    return True
            return False
    
    def record_request(self, success: bool, response_time: float = 0.0, error: Optional[Exception] = None):
        """
        记录请求结果
        
        Args:
            success: 请求是否成功
            response_time: 响应时间
            error: 错误信息
        """
        with self.lock:
            current_time = time.time()
            
            # 更新基础指标
            self.metrics.total_requests += 1
            self.metrics.request_times.append(current_time)
            self.metrics.response_times.append(response_time)
            
            if success:
                self.metrics.successful_requests += 1
                self.metrics.last_success_time = current_time
                self.metrics.consecutive_failures = 0
            else:
                self.metrics.failed_requests += 1
                self.metrics.last_failure_time = current_time
                self.metrics.consecutive_failures += 1
            
            # 计算错误率
            if self.metrics.total_requests > 0:
                self.metrics.error_rate = self.metrics.failed_requests / self.metrics.total_requests
            
            # 计算平均响应时间
            if self.metrics.response_times:
                self.metrics.avg_response_time = sum(self.metrics.response_times) / len(self.metrics.response_times)
            
            # 检查是否需要降级
            self._check_degradation()
            
            # 检查是否可以恢复
            if success:
                self._check_recovery()
    
    def _check_degradation(self):
        """检查是否需要降级"""
        for rule in self.rules:
            try:
                if rule.condition(self.metrics):
                    if rule.target_level.value < self.current_level.value:
                        self._degrade_to(rule.target_level, rule.description)
                        break
            except Exception as e:
                logger.error(f"检查降级规则失败 {rule.name}: {e}")
    
    def _check_recovery(self):
        """检查是否可以恢复"""
        current_time = time.time()
        
        # 限制恢复检查频率
        if current_time - self.last_recovery_check < self.recovery_check_interval:
            return
        
        self.last_recovery_check = current_time
        
        # 如果当前不是正常级别，检查是否可以恢复
        if self.current_level != ServiceLevel.NORMAL:
            # 检查最近的成功率
            recent_success_count = 0
            recent_total_count = 0
            
            # 检查最近的请求
            cutoff_time = current_time - 300  # 5分钟内
            for i, request_time in enumerate(reversed(self.metrics.request_times)):
                if request_time < cutoff_time:
                    break
                recent_total_count += 1
                # 假设最近的请求按时间顺序存储
                if i < len(self.metrics.response_times) and self.metrics.response_times[-(i+1)] > 0:
                    recent_success_count += 1
            
            # 如果最近成功率足够高，尝试恢复
            if recent_total_count >= self.recovery_success_threshold:
                recent_success_rate = recent_success_count / recent_total_count
                if recent_success_rate > 0.8:  # 80%成功率
                    self._recover_service()
    
    def _degrade_to(self, level: ServiceLevel, reason: str):
        """
        降级到指定级别
        
        Args:
            level: 目标服务级别
            reason: 降级原因
        """
        if level != self.current_level:
            old_level = self.current_level
            self.current_level = level
            
            logger.warning(f"服务降级: {old_level.value} -> {level.value}, 原因: {reason}")
            
            # 触发降级事件
            self._on_degradation(old_level, level, reason)
    
    def _recover_service(self):
        """恢复服务级别"""
        if self.current_level != ServiceLevel.NORMAL:
            # 逐步恢复
            recovery_order = [ServiceLevel.OFFLINE, ServiceLevel.CACHED_ONLY, ServiceLevel.LIMITED, ServiceLevel.NORMAL]
            current_index = recovery_order.index(self.current_level)
            
            if current_index > 0:
                new_level = recovery_order[current_index - 1]
                old_level = self.current_level
                self.current_level = new_level
                
                logger.info(f"服务恢复: {old_level.value} -> {new_level.value}")
                
                # 触发恢复事件
                self._on_recovery(old_level, new_level)
    
    def _on_degradation(self, old_level: ServiceLevel, new_level: ServiceLevel, reason: str):
        """降级事件处理"""
        # 可以在这里添加降级通知逻辑
        pass
    
    def _on_recovery(self, old_level: ServiceLevel, new_level: ServiceLevel):
        """恢复事件处理"""
        # 可以在这里添加恢复通知逻辑
        pass
    
    def get_current_level(self) -> ServiceLevel:
        """获取当前服务级别"""
        return self.current_level
    
    def get_available_features(self) -> List[str]:
        """获取当前可用功能"""
        level_config = self.service_levels.get(self.current_level, {})
        return level_config.get("features", [])
    
    def is_feature_available(self, feature: str) -> bool:
        """
        检查功能是否可用
        
        Args:
            feature: 功能名称
            
        Returns:
            功能是否可用
        """
        return feature in self.get_available_features()
    
    def force_degradation(self, level: ServiceLevel, reason: str = "手动降级"):
        """
        强制降级
        
        Args:
            level: 目标服务级别
            reason: 降级原因
        """
        with self.lock:
            self._degrade_to(level, reason)
    
    def force_recovery(self):
        """强制恢复到正常级别"""
        with self.lock:
            if self.current_level != ServiceLevel.NORMAL:
                old_level = self.current_level
                self.current_level = ServiceLevel.NORMAL
                logger.info(f"强制恢复服务: {old_level.value} -> {ServiceLevel.NORMAL.value}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取服务指标"""
        with self.lock:
            return {
                "current_level": self.current_level.value,
                "error_rate": self.metrics.error_rate,
                "avg_response_time": self.metrics.avg_response_time,
                "consecutive_failures": self.metrics.consecutive_failures,
                "total_requests": self.metrics.total_requests,
                "successful_requests": self.metrics.successful_requests,
                "failed_requests": self.metrics.failed_requests,
                "last_success_time": self.metrics.last_success_time,
                "last_failure_time": self.metrics.last_failure_time,
                "available_features": self.get_available_features(),
            }
    
    def reset_metrics(self):
        """重置指标"""
        with self.lock:
            self.metrics = ServiceMetrics()
            logger.info("服务指标已重置")

def degradation_guard(degradation_manager: DegradationManager, feature: str):
    """
    降级保护装饰器
    
    Args:
        degradation_manager: 降级管理器
        feature: 功能名称
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # 检查功能是否可用
            if not degradation_manager.is_feature_available(feature):
                raise ServiceDegradationError(
                    f"功能 {feature} 当前不可用",
                    degradation_level=degradation_manager.get_current_level().value
                )
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                response_time = time.time() - start_time
                degradation_manager.record_request(True, response_time)
                return result
                
            except Exception as e:
                response_time = time.time() - start_time
                degradation_manager.record_request(False, response_time, e)
                raise
        
        return wrapper
    return decorator
