# -*- coding: utf-8 -*-
"""
指标系统优化模块 - 提供计算性能优化、内存管理、并发计算、缓存机制等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import threading
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import hashlib
import pickle
import gc
import psutil
import time
from functools import wraps, lru_cache
import weakref

logger = logging.getLogger(__name__)

class OptimizationLevel(Enum):
    """优化级别"""
    LOW = "low"           # 低优化，优先稳定性
    MEDIUM = "medium"     # 中等优化，平衡性能和稳定性
    HIGH = "high"         # 高优化，优先性能
    AGGRESSIVE = "aggressive"  # 激进优化，最大性能

@dataclass
class PerformanceMetrics:
    """性能指标"""
    calculation_time: float
    memory_usage: float  # MB
    cpu_usage: float     # %
    cache_hit_rate: float
    concurrent_tasks: int
    data_size: int       # 数据点数量

@dataclass
class OptimizationConfig:
    """优化配置"""
    level: OptimizationLevel = OptimizationLevel.MEDIUM
    enable_caching: bool = True
    enable_parallel: bool = True
    max_workers: Optional[int] = None
    chunk_size: int = 1000
    memory_limit_mb: int = 1024
    cache_size_limit: int = 100
    enable_vectorization: bool = True
    enable_memory_mapping: bool = False

class MemoryManager:
    """内存管理器"""
    
    def __init__(self, config: OptimizationConfig):
        """
        初始化内存管理器
        
        Args:
            config: 优化配置
        """
        self.config = config
        self.memory_limit = config.memory_limit_mb * 1024 * 1024  # 转换为字节
        self.allocated_objects = weakref.WeakSet()
        
    def get_memory_usage(self) -> float:
        """获取当前内存使用量（MB）"""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def check_memory_limit(self) -> bool:
        """检查是否超过内存限制"""
        current_usage = self.get_memory_usage()
        return current_usage < self.config.memory_limit_mb
    
    def optimize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化DataFrame内存使用"""
        if df.empty:
            return df
        
        # 优化数值类型
        for col in df.select_dtypes(include=['int64']).columns:
            if df[col].min() >= -128 and df[col].max() <= 127:
                df[col] = df[col].astype('int8')
            elif df[col].min() >= -32768 and df[col].max() <= 32767:
                df[col] = df[col].astype('int16')
            elif df[col].min() >= -2147483648 and df[col].max() <= 2147483647:
                df[col] = df[col].astype('int32')
        
        for col in df.select_dtypes(include=['float64']).columns:
            df[col] = pd.to_numeric(df[col], downcast='float')
        
        # 优化字符串类型
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = df[col].astype('category')
                except:
                    pass
        
        self.allocated_objects.add(df)
        return df
    
    def cleanup_memory(self):
        """清理内存"""
        # 强制垃圾回收
        gc.collect()
        
        # 清理弱引用集合中已删除的对象
        try:
            # 弱引用集合会自动清理，这里只是触发一次检查
            len(self.allocated_objects)
        except:
            pass

class CacheManager:
    """缓存管理器"""
    
    def __init__(self, config: OptimizationConfig):
        """
        初始化缓存管理器
        
        Args:
            config: 优化配置
        """
        self.config = config
        self.cache: Dict[str, Any] = {}
        self.cache_timestamps: Dict[str, datetime] = {}
        self.cache_access_count: Dict[str, int] = {}
        self.max_cache_size = config.cache_size_limit
        self.hit_count = 0
        self.miss_count = 0
        self._lock = threading.Lock()
    
    def _generate_cache_key(self, func_name: str, args: Tuple, kwargs: Dict) -> str:
        """生成缓存键"""
        # 创建包含函数名、参数的唯一键
        key_data = {
            'func': func_name,
            'args': str(args),
            'kwargs': str(sorted(kwargs.items()))
        }
        key_str = str(key_data)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self._lock:
            if key in self.cache:
                self.cache_access_count[key] = self.cache_access_count.get(key, 0) + 1
                self.hit_count += 1
                return self.cache[key]
            else:
                self.miss_count += 1
                return None
    
    def set(self, key: str, value: Any):
        """设置缓存值"""
        with self._lock:
            # 检查缓存大小限制
            if len(self.cache) >= self.max_cache_size:
                self._evict_cache()
            
            self.cache[key] = value
            self.cache_timestamps[key] = datetime.now()
            self.cache_access_count[key] = 1
    
    def _evict_cache(self):
        """缓存淘汰策略（LRU）"""
        if not self.cache:
            return
        
        # 找到访问次数最少的缓存项
        min_access_key = min(self.cache_access_count.keys(), 
                           key=lambda k: self.cache_access_count[k])
        
        # 删除缓存项
        del self.cache[min_access_key]
        del self.cache_timestamps[min_access_key]
        del self.cache_access_count[min_access_key]
    
    def get_hit_rate(self) -> float:
        """获取缓存命中率"""
        total = self.hit_count + self.miss_count
        return self.hit_count / total if total > 0 else 0.0
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self.cache.clear()
            self.cache_timestamps.clear()
            self.cache_access_count.clear()
            self.hit_count = 0
            self.miss_count = 0

class VectorizedCalculator:
    """向量化计算器"""
    
    @staticmethod
    def rolling_mean_optimized(data: pd.Series, window: int) -> pd.Series:
        """优化的滚动平均计算"""
        if len(data) < window:
            return pd.Series(index=data.index, dtype=float)
        
        # 使用numpy的卷积进行快速计算
        kernel = np.ones(window) / window
        result = np.convolve(data.values, kernel, mode='valid')
        
        # 创建结果Series，保持索引对齐
        result_index = data.index[window-1:]
        return pd.Series(result, index=result_index)
    
    @staticmethod
    def rolling_std_optimized(data: pd.Series, window: int) -> pd.Series:
        """优化的滚动标准差计算"""
        if len(data) < window:
            return pd.Series(index=data.index, dtype=float)
        
        # 使用滑动窗口算法
        result = []
        values = data.values
        
        for i in range(window-1, len(values)):
            window_data = values[i-window+1:i+1]
            result.append(np.std(window_data, ddof=1))
        
        result_index = data.index[window-1:]
        return pd.Series(result, index=result_index)
    
    @staticmethod
    def ema_optimized(data: pd.Series, span: int) -> pd.Series:
        """优化的指数移动平均计算"""
        alpha = 2.0 / (span + 1.0)
        result = np.zeros(len(data))
        result[0] = data.iloc[0]
        
        for i in range(1, len(data)):
            result[i] = alpha * data.iloc[i] + (1 - alpha) * result[i-1]
        
        return pd.Series(result, index=data.index)

class ParallelProcessor:
    """并行处理器"""
    
    def __init__(self, config: OptimizationConfig):
        """
        初始化并行处理器
        
        Args:
            config: 优化配置
        """
        self.config = config
        self.max_workers = config.max_workers or min(4, multiprocessing.cpu_count())
    
    def process_indicators_parallel(
        self,
        data: pd.DataFrame,
        indicator_functions: List[Callable],
        use_threads: bool = True
    ) -> List[Any]:
        """
        并行计算多个指标
        
        Args:
            data: 输入数据
            indicator_functions: 指标计算函数列表
            use_threads: 是否使用线程池（否则使用进程池）
            
        Returns:
            指标计算结果列表
        """
        if not self.config.enable_parallel or len(indicator_functions) <= 1:
            # 串行计算
            return [func(data) for func in indicator_functions]
        
        executor_class = ThreadPoolExecutor if use_threads else ProcessPoolExecutor
        
        with executor_class(max_workers=self.max_workers) as executor:
            # 提交任务
            future_to_func = {
                executor.submit(func, data): func 
                for func in indicator_functions
            }
            
            # 收集结果
            results = []
            for future in as_completed(future_to_func):
                try:
                    result = future.result(timeout=30)  # 30秒超时
                    results.append(result)
                except Exception as e:
                    logger.error(f"并行计算指标失败: {e}")
                    results.append(None)
        
        return results
    
    def process_data_chunks(
        self,
        data: pd.DataFrame,
        process_func: Callable,
        chunk_size: Optional[int] = None
    ) -> pd.DataFrame:
        """
        分块处理大数据集
        
        Args:
            data: 输入数据
            process_func: 处理函数
            chunk_size: 块大小
            
        Returns:
            处理后的数据
        """
        chunk_size = chunk_size or self.config.chunk_size
        
        if len(data) <= chunk_size:
            return process_func(data)
        
        # 分块处理
        chunks = [data.iloc[i:i+chunk_size] for i in range(0, len(data), chunk_size)]
        
        if self.config.enable_parallel and len(chunks) > 1:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                processed_chunks = list(executor.map(process_func, chunks))
        else:
            processed_chunks = [process_func(chunk) for chunk in chunks]
        
        # 合并结果
        return pd.concat(processed_chunks, ignore_index=True)

class IndicatorOptimizer:
    """指标优化器"""
    
    def __init__(self, config: OptimizationConfig):
        """
        初始化指标优化器
        
        Args:
            config: 优化配置
        """
        self.config = config
        self.memory_manager = MemoryManager(config)
        self.cache_manager = CacheManager(config)
        self.vectorized_calculator = VectorizedCalculator()
        self.parallel_processor = ParallelProcessor(config)
        self.performance_history: List[PerformanceMetrics] = []
    
    def cached_calculation(self, func: Callable) -> Callable:
        """缓存装饰器"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not self.config.enable_caching:
                return func(*args, **kwargs)
            
            # 生成缓存键
            cache_key = self.cache_manager._generate_cache_key(
                func.__name__, args, kwargs
            )
            
            # 尝试从缓存获取
            cached_result = self.cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # 计算并缓存结果
            result = func(*args, **kwargs)
            self.cache_manager.set(cache_key, result)
            
            return result
        
        return wrapper
    
    def performance_monitor(self, func: Callable) -> Callable:
        """性能监控装饰器"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_memory = self.memory_manager.get_memory_usage()
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 记录性能指标
            end_time = time.time()
            end_memory = self.memory_manager.get_memory_usage()
            
            metrics = PerformanceMetrics(
                calculation_time=end_time - start_time,
                memory_usage=end_memory - start_memory,
                cpu_usage=psutil.cpu_percent(),
                cache_hit_rate=self.cache_manager.get_hit_rate(),
                concurrent_tasks=threading.active_count(),
                data_size=len(args[0]) if args and hasattr(args[0], '__len__') else 0
            )
            
            self.performance_history.append(metrics)
            
            # 如果性能历史过长，保留最近的记录
            if len(self.performance_history) > 100:
                self.performance_history = self.performance_history[-50:]
            
            return result
        
        return wrapper
    
    def optimize_dataframe_operations(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化DataFrame操作"""
        # 内存优化
        df = self.memory_manager.optimize_dataframe(df)
        
        # 检查内存限制
        if not self.memory_manager.check_memory_limit():
            logger.warning("内存使用接近限制，执行清理")
            self.memory_manager.cleanup_memory()
        
        return df
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if not self.performance_history:
            return {}
        
        recent_metrics = self.performance_history[-10:]  # 最近10次
        
        return {
            "avg_calculation_time": np.mean([m.calculation_time for m in recent_metrics]),
            "avg_memory_usage": np.mean([m.memory_usage for m in recent_metrics]),
            "avg_cpu_usage": np.mean([m.cpu_usage for m in recent_metrics]),
            "cache_hit_rate": self.cache_manager.get_hit_rate(),
            "total_calculations": len(self.performance_history),
            "current_memory_usage": self.memory_manager.get_memory_usage(),
            "cache_size": len(self.cache_manager.cache)
        }
    
    def clear_all_caches(self):
        """清空所有缓存"""
        self.cache_manager.clear()
        self.memory_manager.cleanup_memory()
        logger.info("所有缓存已清空")


# 全局优化器实例
default_config = OptimizationConfig()
global_optimizer = IndicatorOptimizer(default_config)
