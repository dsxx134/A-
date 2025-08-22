# -*- coding: utf-8 -*-
"""
智能重试机制 - 指数退避重试装饰器和重试管理器
提供灵活的重试策略和错误处理
"""

import logging
import time
import random
import functools
from typing import Callable, Optional, Union, Type, Tuple, Any
from abc import ABC, abstractmethod

from ..exceptions import (
    NetworkError, 
    RetryableError, 
    PermanentError, 
    ConnectionTimeoutError,
    is_retryable_error
)

logger = logging.getLogger(__name__)

class RetryStrategy(ABC):
    """重试策略基类"""
    
    @abstractmethod
    def get_delay(self, attempt: int) -> float:
        """
        获取重试延迟时间
        
        Args:
            attempt: 当前重试次数（从1开始）
            
        Returns:
            延迟时间（秒）
        """
        pass

class ExponentialBackoffStrategy(RetryStrategy):
    """指数退避策略"""
    
    def __init__(
        self, 
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        multiplier: float = 2.0,
        jitter: bool = True
    ):
        """
        初始化指数退避策略
        
        Args:
            base_delay: 基础延迟时间
            max_delay: 最大延迟时间
            multiplier: 延迟倍数
            jitter: 是否添加随机抖动
        """
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.multiplier = multiplier
        self.jitter = jitter
    
    def get_delay(self, attempt: int) -> float:
        """计算指数退避延迟"""
        delay = self.base_delay * (self.multiplier ** (attempt - 1))
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            # 添加±25%的随机抖动
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)

class LinearBackoffStrategy(RetryStrategy):
    """线性退避策略"""
    
    def __init__(
        self, 
        base_delay: float = 2.0,
        max_delay: float = 30.0,
        increment: float = 1.0
    ):
        """
        初始化线性退避策略
        
        Args:
            base_delay: 基础延迟时间
            max_delay: 最大延迟时间
            increment: 每次增加的延迟时间
        """
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.increment = increment
    
    def get_delay(self, attempt: int) -> float:
        """计算线性退避延迟"""
        delay = self.base_delay + (attempt - 1) * self.increment
        return min(delay, self.max_delay)

class FixedDelayStrategy(RetryStrategy):
    """固定延迟策略"""
    
    def __init__(self, delay: float = 5.0):
        """
        初始化固定延迟策略
        
        Args:
            delay: 固定延迟时间
        """
        self.delay = delay
    
    def get_delay(self, attempt: int) -> float:
        """返回固定延迟"""
        return self.delay

class RetryManager:
    """重试管理器"""
    
    def __init__(
        self,
        max_retries: int = 3,
        strategy: Optional[RetryStrategy] = None,
        retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None
    ):
        """
        初始化重试管理器
        
        Args:
            max_retries: 最大重试次数
            strategy: 重试策略
            retryable_exceptions: 可重试的异常类型
        """
        self.max_retries = max_retries
        self.strategy = strategy or ExponentialBackoffStrategy()
        self.retryable_exceptions = retryable_exceptions or (
            NetworkError,
            RetryableError,
            ConnectionTimeoutError,
        )
    
    def execute(self, func: Callable, *args, **kwargs) -> Any:
        """
        执行函数并处理重试
        
        Args:
            func: 要执行的函数
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数执行结果
            
        Raises:
            最后一次执行的异常
        """
        last_exception = None
        
        for attempt in range(1, self.max_retries + 2):  # +1 for initial attempt
            try:
                result = func(*args, **kwargs)
                if attempt > 1:
                    logger.info(f"重试成功，第{attempt}次尝试")
                return result
                
            except Exception as e:
                last_exception = e
                
                # 检查是否为永久性错误
                if isinstance(e, PermanentError):
                    logger.error(f"永久性错误，停止重试: {e}")
                    raise e
                
                # 检查是否为可重试错误
                if not self._is_retryable(e):
                    logger.error(f"不可重试错误: {e}")
                    raise e
                
                # 检查是否还有重试机会
                if attempt > self.max_retries:
                    logger.error(f"重试次数已用完，最后错误: {e}")
                    raise e
                
                # 计算延迟时间并等待
                delay = self.strategy.get_delay(attempt)
                logger.warning(f"第{attempt}次尝试失败: {e}，{delay:.2f}秒后重试")
                time.sleep(delay)
        
        # 理论上不会到达这里
        raise last_exception
    
    def _is_retryable(self, exception: Exception) -> bool:
        """判断异常是否可重试"""
        # 检查异常类型
        if isinstance(exception, self.retryable_exceptions):
            return True
        
        # 使用全局重试判断函数
        return is_retryable_error(exception)

def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    multiplier: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None
):
    """
    重试装饰器，使用指数退避策略
    
    Args:
        max_retries: 最大重试次数
        base_delay: 基础延迟时间
        max_delay: 最大延迟时间
        multiplier: 延迟倍数
        jitter: 是否添加随机抖动
        retryable_exceptions: 可重试的异常类型
    
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            strategy = ExponentialBackoffStrategy(
                base_delay=base_delay,
                max_delay=max_delay,
                multiplier=multiplier,
                jitter=jitter
            )
            
            retry_manager = RetryManager(
                max_retries=max_retries,
                strategy=strategy,
                retryable_exceptions=retryable_exceptions
            )
            
            return retry_manager.execute(func, *args, **kwargs)
        
        return wrapper
    return decorator

def retry_with_linear_backoff(
    max_retries: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 30.0,
    increment: float = 1.0,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None
):
    """
    重试装饰器，使用线性退避策略
    
    Args:
        max_retries: 最大重试次数
        base_delay: 基础延迟时间
        max_delay: 最大延迟时间
        increment: 每次增加的延迟时间
        retryable_exceptions: 可重试的异常类型
    
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            strategy = LinearBackoffStrategy(
                base_delay=base_delay,
                max_delay=max_delay,
                increment=increment
            )
            
            retry_manager = RetryManager(
                max_retries=max_retries,
                strategy=strategy,
                retryable_exceptions=retryable_exceptions
            )
            
            return retry_manager.execute(func, *args, **kwargs)
        
        return wrapper
    return decorator

def retry_with_fixed_delay(
    max_retries: int = 3,
    delay: float = 5.0,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None
):
    """
    重试装饰器，使用固定延迟策略
    
    Args:
        max_retries: 最大重试次数
        delay: 固定延迟时间
        retryable_exceptions: 可重试的异常类型
    
    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            strategy = FixedDelayStrategy(delay=delay)
            
            retry_manager = RetryManager(
                max_retries=max_retries,
                strategy=strategy,
                retryable_exceptions=retryable_exceptions
            )
            
            return retry_manager.execute(func, *args, **kwargs)
        
        return wrapper
    return decorator

# 便捷的重试装饰器别名
retry = retry_with_backoff
