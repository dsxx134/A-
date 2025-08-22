# -*- coding: utf-8 -*-
"""
性能优化和缓存组件 - 提供数据缓存和性能优化功能
"""

import logging
import time
import hashlib
import json
from typing import Dict, Any, Optional, Callable, Union
from datetime import datetime, timedelta
from functools import wraps
import threading
import dash_bootstrap_components as dbc
from dash import html, dcc

logger = logging.getLogger(__name__)

class PerformanceCache:
    """性能缓存管理器"""
    
    def __init__(self, default_ttl: int = 300):
        """
        初始化缓存管理器
        
        Args:
            default_ttl: 默认缓存时间（秒）
        """
        self.cache = {}
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "total_requests": 0,
            "cache_size": 0
        }
        self.default_ttl = default_ttl
        self.lock = threading.RLock()
    
    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """
        生成缓存键
        
        Args:
            func_name: 函数名
            args: 位置参数
            kwargs: 关键字参数
            
        Returns:
            缓存键
        """
        # 创建参数的哈希值
        params_str = json.dumps({
            "args": args,
            "kwargs": kwargs
        }, sort_keys=True, default=str)
        
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        return f"{func_name}:{params_hash}"
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存数据
        
        Args:
            key: 缓存键
            
        Returns:
            缓存的数据或None
        """
        with self.lock:
            self.cache_stats["total_requests"] += 1
            
            if key in self.cache:
                cache_entry = self.cache[key]
                
                # 检查是否过期
                if datetime.now() < cache_entry["expires_at"]:
                    self.cache_stats["hits"] += 1
                    cache_entry["last_accessed"] = datetime.now()
                    cache_entry["access_count"] += 1
                    return cache_entry["data"]
                else:
                    # 删除过期数据
                    del self.cache[key]
                    self.cache_stats["cache_size"] = len(self.cache)
            
            self.cache_stats["misses"] += 1
            return None
    
    def set(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """
        设置缓存数据
        
        Args:
            key: 缓存键
            data: 要缓存的数据
            ttl: 缓存时间（秒）
        """
        with self.lock:
            ttl = ttl or self.default_ttl
            expires_at = datetime.now() + timedelta(seconds=ttl)
            
            self.cache[key] = {
                "data": data,
                "created_at": datetime.now(),
                "expires_at": expires_at,
                "last_accessed": datetime.now(),
                "access_count": 0,
                "ttl": ttl
            }
            
            self.cache_stats["cache_size"] = len(self.cache)
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.cache_stats["cache_size"] = 0
    
    def cleanup_expired(self) -> int:
        """
        清理过期缓存
        
        Returns:
            清理的缓存项数量
        """
        with self.lock:
            now = datetime.now()
            expired_keys = [
                key for key, entry in self.cache.items()
                if now >= entry["expires_at"]
            ]
            
            for key in expired_keys:
                del self.cache[key]
            
            self.cache_stats["cache_size"] = len(self.cache)
            return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            缓存统计数据
        """
        with self.lock:
            hit_rate = 0
            if self.cache_stats["total_requests"] > 0:
                hit_rate = self.cache_stats["hits"] / self.cache_stats["total_requests"]
            
            return {
                **self.cache_stats,
                "hit_rate": hit_rate,
                "miss_rate": 1 - hit_rate
            }
    
    def get_cache_info(self) -> Dict[str, Any]:
        """
        获取详细缓存信息
        
        Returns:
            详细缓存信息
        """
        with self.lock:
            cache_info = []
            now = datetime.now()
            
            for key, entry in self.cache.items():
                remaining_ttl = (entry["expires_at"] - now).total_seconds()
                cache_info.append({
                    "key": key,
                    "created_at": entry["created_at"],
                    "last_accessed": entry["last_accessed"],
                    "access_count": entry["access_count"],
                    "ttl": entry["ttl"],
                    "remaining_ttl": max(0, remaining_ttl),
                    "is_expired": remaining_ttl <= 0
                })
            
            return {
                "entries": cache_info,
                "total_entries": len(cache_info),
                "stats": self.get_stats()
            }

# 全局缓存实例
global_cache = PerformanceCache()

def cached(ttl: int = 300, cache_instance: PerformanceCache = None):
    """
    缓存装饰器
    
    Args:
        ttl: 缓存时间（秒）
        cache_instance: 缓存实例
    """
    def decorator(func: Callable) -> Callable:
        cache = cache_instance or global_cache
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = cache._generate_key(func.__name__, args, kwargs)
            
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                logger.debug(f"缓存命中: {func.__name__}")
                return cached_result
            
            # 执行函数并缓存结果
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                # 缓存结果
                cache.set(cache_key, result, ttl)
                logger.debug(f"缓存设置: {func.__name__} (执行时间: {execution_time:.3f}s)")
                
                return result
            except Exception as e:
                logger.error(f"函数执行失败: {func.__name__} - {e}")
                raise
        
        return wrapper
    return decorator

class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.metrics = {
            "function_calls": {},
            "execution_times": {},
            "error_counts": {},
            "start_time": datetime.now()
        }
        self.lock = threading.RLock()
    
    def record_execution(self, func_name: str, execution_time: float, success: bool = True):
        """
        记录函数执行信息
        
        Args:
            func_name: 函数名
            execution_time: 执行时间
            success: 是否成功
        """
        with self.lock:
            # 记录调用次数
            if func_name not in self.metrics["function_calls"]:
                self.metrics["function_calls"][func_name] = 0
            self.metrics["function_calls"][func_name] += 1
            
            # 记录执行时间
            if func_name not in self.metrics["execution_times"]:
                self.metrics["execution_times"][func_name] = []
            self.metrics["execution_times"][func_name].append(execution_time)
            
            # 记录错误次数
            if not success:
                if func_name not in self.metrics["error_counts"]:
                    self.metrics["error_counts"][func_name] = 0
                self.metrics["error_counts"][func_name] += 1
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        获取性能统计信息
        
        Returns:
            性能统计数据
        """
        with self.lock:
            stats = {}
            
            for func_name in self.metrics["function_calls"]:
                call_count = self.metrics["function_calls"][func_name]
                execution_times = self.metrics["execution_times"].get(func_name, [])
                error_count = self.metrics["error_counts"].get(func_name, 0)
                
                if execution_times:
                    avg_time = sum(execution_times) / len(execution_times)
                    max_time = max(execution_times)
                    min_time = min(execution_times)
                else:
                    avg_time = max_time = min_time = 0
                
                stats[func_name] = {
                    "call_count": call_count,
                    "error_count": error_count,
                    "success_rate": (call_count - error_count) / call_count if call_count > 0 else 0,
                    "avg_execution_time": avg_time,
                    "max_execution_time": max_time,
                    "min_execution_time": min_time
                }
            
            return stats

# 全局性能监控器
global_monitor = PerformanceMonitor()

def performance_monitor(monitor_instance: PerformanceMonitor = None):
    """
    性能监控装饰器

    Args:
        monitor_instance: 监控器实例
    """
    def decorator(func: Callable) -> Callable:
        monitor = monitor_instance or global_monitor

        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            success = True

            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                raise
            finally:
                execution_time = time.time() - start_time
                monitor.record_execution(func.__name__, execution_time, success)

        return wrapper

    # 支持直接使用 @performance_monitor 或 @performance_monitor()
    if isinstance(monitor_instance, type(lambda: None)) and hasattr(monitor_instance, '__name__'):
        # 直接装饰函数的情况
        func = monitor_instance
        return decorator(func)
    else:
        # 带参数装饰的情况
        return decorator

def create_cache_stats_component() -> html.Div:
    """
    创建缓存统计组件
    
    Returns:
        缓存统计显示组件
    """
    stats = global_cache.get_stats()
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-database me-2"),
                "缓存统计"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H4(f"{stats['hits']}", className="text-success"),
                    html.P("缓存命中", className="text-muted mb-0")
                ], md=3),
                dbc.Col([
                    html.H4(f"{stats['misses']}", className="text-warning"),
                    html.P("缓存未命中", className="text-muted mb-0")
                ], md=3),
                dbc.Col([
                    html.H4(f"{stats['hit_rate']:.1%}", className="text-info"),
                    html.P("命中率", className="text-muted mb-0")
                ], md=3),
                dbc.Col([
                    html.H4(f"{stats['cache_size']}", className="text-primary"),
                    html.P("缓存项数", className="text-muted mb-0")
                ], md=3)
            ])
        ])
    ])

def create_performance_stats_component() -> html.Div:
    """
    创建性能统计组件
    
    Returns:
        性能统计显示组件
    """
    stats = global_monitor.get_performance_stats()
    
    if not stats:
        return dbc.Alert("暂无性能数据", color="info")
    
    # 创建性能表格
    table_rows = []
    for func_name, func_stats in stats.items():
        table_rows.append(
            html.Tr([
                html.Td(func_name),
                html.Td(func_stats["call_count"]),
                html.Td(f"{func_stats['success_rate']:.1%}"),
                html.Td(f"{func_stats['avg_execution_time']:.3f}s"),
                html.Td(f"{func_stats['max_execution_time']:.3f}s")
            ])
        )
    
    return dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-tachometer-alt me-2"),
                "性能统计"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            dbc.Table([
                html.Thead([
                    html.Tr([
                        html.Th("函数名"),
                        html.Th("调用次数"),
                        html.Th("成功率"),
                        html.Th("平均耗时"),
                        html.Th("最大耗时")
                    ])
                ]),
                html.Tbody(table_rows)
            ], striped=True, bordered=True, hover=True, size="sm")
        ])
    ])

def create_performance_dashboard() -> html.Div:
    """
    创建性能监控仪表板
    
    Returns:
        性能监控仪表板
    """
    return html.Div([
        dbc.Row([
            dbc.Col([
                create_cache_stats_component()
            ], md=6),
            dbc.Col([
                html.Div(id="performance-stats-placeholder")
            ], md=6)
        ], className="mb-4"),
        dbc.Row([
            dbc.Col([
                create_performance_stats_component()
            ], md=12)
        ])
    ])
