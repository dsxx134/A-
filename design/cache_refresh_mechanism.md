# 缓存和数据刷新机制设计

## 执行时间
2025-01-21

## 设计目标
设计多层缓存策略，包括内存缓存、分布式缓存，以及智能数据刷新调度机制，提升系统性能和用户体验。

## 1. 多层缓存架构

### 1.1 缓存层次结构

```
┌─────────────────────────────────────────────────────────────┐
│                    L1: 内存缓存 (Memory Cache)               │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Hot Data      │  │  Search Index   │  │  User Session   │ │
│  │   (最新数据)     │  │   (搜索索引)     │  │   (用户会话)     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                   L2: 分布式缓存 (Redis Cache)               │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Complete Data  │  │  Historical     │  │   Metadata      │ │
│  │   (完整数据)     │  │   (历史数据)     │  │   (元数据)       │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                   L3: 持久化存储 (Persistent Storage)        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Database      │  │   File System   │  │   Backup        │ │
│  │   (数据库)       │  │   (文件系统)     │  │   (备份)         │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 缓存策略配置

```python
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any
import time

class CacheLevel(Enum):
    """缓存级别"""
    MEMORY = "memory"      # L1: 内存缓存
    REDIS = "redis"        # L2: 分布式缓存
    PERSISTENT = "persistent"  # L3: 持久化存储

class CachePolicy(Enum):
    """缓存策略"""
    LRU = "lru"           # 最近最少使用
    LFU = "lfu"           # 最少使用频率
    TTL = "ttl"           # 时间过期
    WRITE_THROUGH = "write_through"    # 写穿透
    WRITE_BACK = "write_back"          # 写回
    WRITE_AROUND = "write_around"      # 写绕过

@dataclass
class CacheConfig:
    """缓存配置"""
    level: CacheLevel
    policy: CachePolicy
    ttl: int                    # 生存时间（秒）
    max_size: Optional[int]     # 最大大小
    eviction_policy: str        # 淘汰策略
    compression: bool = False   # 是否压缩
    serialization: str = "pickle"  # 序列化方式
```

## 2. 内存缓存设计 (L1)

### 2.1 内存缓存管理器

```python
import threading
from collections import OrderedDict
import weakref
import gc

class MemoryCacheManager:
    """内存缓存管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.caches = {
            "hot_data": LRUCache(max_size=100, ttl=300),      # 5分钟
            "search_index": LRUCache(max_size=50, ttl=600),   # 10分钟
            "user_session": LRUCache(max_size=1000, ttl=1800) # 30分钟
        }
        self.lock = threading.RLock()
        self.stats = CacheStats()
        
    def get(self, cache_name: str, key: str) -> Optional[Any]:
        """获取缓存数据"""
        with self.lock:
            cache = self.caches.get(cache_name)
            if cache:
                result = cache.get(key)
                if result is not None:
                    self.stats.record_hit(cache_name)
                    return result
                else:
                    self.stats.record_miss(cache_name)
            return None
    
    def set(self, cache_name: str, key: str, value: Any, ttl: Optional[int] = None):
        """设置缓存数据"""
        with self.lock:
            cache = self.caches.get(cache_name)
            if cache:
                cache.set(key, value, ttl)
                self.stats.record_set(cache_name)
    
    def invalidate(self, cache_name: str, key: Optional[str] = None):
        """失效缓存"""
        with self.lock:
            cache = self.caches.get(cache_name)
            if cache:
                if key:
                    cache.delete(key)
                else:
                    cache.clear()
    
    def get_memory_usage(self) -> Dict[str, int]:
        """获取内存使用情况"""
        usage = {}
        for name, cache in self.caches.items():
            usage[name] = cache.get_memory_usage()
        return usage

class LRUCache:
    """LRU缓存实现"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 300):
        self.max_size = max_size
        self.ttl = ttl
        self.cache = OrderedDict()
        self.timestamps = {}
        self.lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存项"""
        with self.lock:
            if key not in self.cache:
                return None
            
            # 检查是否过期
            if self._is_expired(key):
                self._remove(key)
                return None
            
            # 移动到末尾（最近使用）
            value = self.cache.pop(key)
            self.cache[key] = value
            return value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """设置缓存项"""
        with self.lock:
            # 如果已存在，更新
            if key in self.cache:
                self.cache.pop(key)
            
            # 检查容量限制
            while len(self.cache) >= self.max_size:
                self._evict_lru()
            
            # 添加新项
            self.cache[key] = value
            self.timestamps[key] = time.time()
    
    def _is_expired(self, key: str) -> bool:
        """检查是否过期"""
        if key not in self.timestamps:
            return True
        return time.time() - self.timestamps[key] > self.ttl
    
    def _evict_lru(self):
        """淘汰最少使用的项"""
        if self.cache:
            lru_key = next(iter(self.cache))
            self._remove(lru_key)
    
    def _remove(self, key: str):
        """移除缓存项"""
        self.cache.pop(key, None)
        self.timestamps.pop(key, None)
    
    def get_memory_usage(self) -> int:
        """估算内存使用量"""
        import sys
        total_size = 0
        for key, value in self.cache.items():
            total_size += sys.getsizeof(key) + sys.getsizeof(value)
        return total_size
```

### 2.2 智能预加载机制

```python
class PreloadManager:
    """预加载管理器"""
    
    def __init__(self, cache_manager: MemoryCacheManager, data_fetcher):
        self.cache_manager = cache_manager
        self.data_fetcher = data_fetcher
        self.access_patterns = {}
        self.preload_scheduler = None
        
    def record_access(self, key: str):
        """记录访问模式"""
        current_time = time.time()
        if key not in self.access_patterns:
            self.access_patterns[key] = []
        
        self.access_patterns[key].append(current_time)
        
        # 保留最近100次访问记录
        if len(self.access_patterns[key]) > 100:
            self.access_patterns[key] = self.access_patterns[key][-100:]
    
    def predict_next_access(self, key: str) -> Optional[float]:
        """预测下次访问时间"""
        if key not in self.access_patterns or len(self.access_patterns[key]) < 3:
            return None
        
        # 计算平均访问间隔
        intervals = []
        accesses = self.access_patterns[key]
        for i in range(1, len(accesses)):
            intervals.append(accesses[i] - accesses[i-1])
        
        if intervals:
            avg_interval = sum(intervals) / len(intervals)
            return accesses[-1] + avg_interval
        
        return None
    
    def schedule_preload(self):
        """调度预加载"""
        current_time = time.time()
        
        for key in self.access_patterns:
            next_access = self.predict_next_access(key)
            if next_access and next_access - current_time < 60:  # 1分钟内
                # 检查缓存是否即将过期
                cached_data = self.cache_manager.get("hot_data", key)
                if not cached_data:
                    self._preload_data(key)
    
    def _preload_data(self, key: str):
        """预加载数据"""
        try:
            data = self.data_fetcher.fetch_data(key)
            self.cache_manager.set("hot_data", key, data)
        except Exception as e:
            logging.warning(f"预加载失败 {key}: {e}")
```

## 3. 分布式缓存设计 (L2)

### 3.1 Redis缓存管理器

```python
import redis
import pickle
import json
import gzip
from typing import Union

class RedisCacheManager:
    """Redis缓存管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.redis_client = redis.Redis(
            host=config.get("redis_host", "localhost"),
            port=config.get("redis_port", 6379),
            db=config.get("redis_db", 0),
            password=config.get("redis_password"),
            decode_responses=False  # 处理二进制数据
        )
        self.compression_enabled = config.get("compression", True)
        self.serialization_method = config.get("serialization", "pickle")
        
    def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        try:
            raw_data = self.redis_client.get(key)
            if raw_data is None:
                return None
            
            # 解压缩
            if self.compression_enabled:
                raw_data = gzip.decompress(raw_data)
            
            # 反序列化
            return self._deserialize(raw_data)
            
        except Exception as e:
            logging.error(f"Redis获取失败 {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """设置缓存数据"""
        try:
            # 序列化
            serialized_data = self._serialize(value)
            
            # 压缩
            if self.compression_enabled:
                serialized_data = gzip.compress(serialized_data)
            
            # 设置到Redis
            if ttl:
                self.redis_client.setex(key, ttl, serialized_data)
            else:
                self.redis_client.set(key, serialized_data)
                
        except Exception as e:
            logging.error(f"Redis设置失败 {key}: {e}")
    
    def delete(self, key: str):
        """删除缓存数据"""
        try:
            self.redis_client.delete(key)
        except Exception as e:
            logging.error(f"Redis删除失败 {key}: {e}")
    
    def exists(self, key: str) -> bool:
        """检查键是否存在"""
        try:
            return self.redis_client.exists(key) > 0
        except Exception as e:
            logging.error(f"Redis检查失败 {key}: {e}")
            return False
    
    def get_ttl(self, key: str) -> int:
        """获取键的剩余生存时间"""
        try:
            return self.redis_client.ttl(key)
        except Exception as e:
            logging.error(f"Redis TTL获取失败 {key}: {e}")
            return -1
    
    def _serialize(self, data: Any) -> bytes:
        """序列化数据"""
        if self.serialization_method == "pickle":
            return pickle.dumps(data)
        elif self.serialization_method == "json":
            return json.dumps(data, ensure_ascii=False).encode('utf-8')
        else:
            raise ValueError(f"不支持的序列化方法: {self.serialization_method}")
    
    def _deserialize(self, data: bytes) -> Any:
        """反序列化数据"""
        if self.serialization_method == "pickle":
            return pickle.loads(data)
        elif self.serialization_method == "json":
            return json.loads(data.decode('utf-8'))
        else:
            raise ValueError(f"不支持的序列化方法: {self.serialization_method}")

class DistributedCacheCoordinator:
    """分布式缓存协调器"""
    
    def __init__(self, redis_manager: RedisCacheManager):
        self.redis_manager = redis_manager
        self.local_invalidation_channel = "cache_invalidation"
        
    def invalidate_across_cluster(self, cache_key: str):
        """在集群中失效缓存"""
        try:
            # 发布失效消息
            message = {
                "action": "invalidate",
                "key": cache_key,
                "timestamp": time.time()
            }
            
            self.redis_manager.redis_client.publish(
                self.local_invalidation_channel,
                json.dumps(message)
            )
            
        except Exception as e:
            logging.error(f"集群缓存失效失败: {e}")
    
    def subscribe_to_invalidations(self, callback):
        """订阅缓存失效消息"""
        try:
            pubsub = self.redis_manager.redis_client.pubsub()
            pubsub.subscribe(self.local_invalidation_channel)
            
            for message in pubsub.listen():
                if message['type'] == 'message':
                    try:
                        data = json.loads(message['data'])
                        callback(data)
                    except Exception as e:
                        logging.error(f"处理失效消息失败: {e}")
                        
        except Exception as e:
            logging.error(f"订阅失效消息失败: {e}")
```

## 4. 智能数据刷新机制

### 4.1 刷新策略

```python
from enum import Enum
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

class RefreshStrategy(Enum):
    """刷新策略"""
    TIME_BASED = "time_based"        # 基于时间
    ACCESS_BASED = "access_based"    # 基于访问
    CHANGE_BASED = "change_based"    # 基于变化
    HYBRID = "hybrid"                # 混合策略

class DataRefreshManager:
    """数据刷新管理器"""
    
    def __init__(self, cache_manager, data_fetcher, config: Dict[str, Any]):
        self.cache_manager = cache_manager
        self.data_fetcher = data_fetcher
        self.config = config
        self.scheduler = BackgroundScheduler()
        self.refresh_stats = RefreshStats()
        self.access_tracker = AccessTracker()
        
    def start_refresh_scheduler(self):
        """启动刷新调度器"""
        strategy = self.config.get("refresh_strategy", RefreshStrategy.HYBRID)
        
        if strategy in [RefreshStrategy.TIME_BASED, RefreshStrategy.HYBRID]:
            self._schedule_time_based_refresh()
        
        if strategy in [RefreshStrategy.ACCESS_BASED, RefreshStrategy.HYBRID]:
            self._schedule_access_based_refresh()
        
        if strategy in [RefreshStrategy.CHANGE_BASED, RefreshStrategy.HYBRID]:
            self._schedule_change_based_refresh()
        
        self.scheduler.start()
    
    def _schedule_time_based_refresh(self):
        """基于时间的刷新调度"""
        # 工作日交易时间频繁刷新
        self.scheduler.add_job(
            func=self._refresh_hot_data,
            trigger=CronTrigger(
                day_of_week='mon-fri',
                hour='9-15',
                minute='*/5'  # 每5分钟
            ),
            id='trading_hours_refresh',
            max_instances=1
        )
        
        # 非交易时间较少刷新
        self.scheduler.add_job(
            func=self._refresh_hot_data,
            trigger=CronTrigger(
                day_of_week='mon-fri',
                hour='16-23,0-8',
                minute='*/30'  # 每30分钟
            ),
            id='non_trading_hours_refresh',
            max_instances=1
        )
        
        # 周末刷新
        self.scheduler.add_job(
            func=self._refresh_hot_data,
            trigger=CronTrigger(
                day_of_week='sat-sun',
                hour='*/2'  # 每2小时
            ),
            id='weekend_refresh',
            max_instances=1
        )
    
    def _schedule_access_based_refresh(self):
        """基于访问的刷新调度"""
        self.scheduler.add_job(
            func=self._check_access_patterns,
            trigger=IntervalTrigger(minutes=1),
            id='access_pattern_check',
            max_instances=1
        )
    
    def _refresh_hot_data(self):
        """刷新热点数据"""
        try:
            start_time = time.time()
            
            # 获取新数据
            new_data = self.data_fetcher.fetch_all_stocks()
            
            if new_data.success and new_data.data is not None:
                # 更新内存缓存
                self.cache_manager.set("hot_data", "complete_stock_data", new_data.data)
                
                # 更新Redis缓存
                if hasattr(self.cache_manager, 'redis_manager'):
                    self.cache_manager.redis_manager.set(
                        "complete_stock_data", 
                        new_data.data, 
                        ttl=self.config.get("redis_ttl", 600)
                    )
                
                # 更新搜索索引
                self._update_search_index(new_data.data)
                
                duration = time.time() - start_time
                self.refresh_stats.record_refresh(True, duration, len(new_data.data))
                
                logging.info(f"✅ 数据刷新成功: {len(new_data.data)}条, 耗时{duration:.2f}秒")
            else:
                self.refresh_stats.record_refresh(False, 0, 0)
                logging.error("❌ 数据刷新失败")
                
        except Exception as e:
            self.refresh_stats.record_refresh(False, 0, 0)
            logging.error(f"❌ 数据刷新异常: {e}")
    
    def _check_access_patterns(self):
        """检查访问模式"""
        high_access_keys = self.access_tracker.get_high_access_keys()
        
        for key in high_access_keys:
            # 检查缓存是否即将过期
            if self._should_preemptive_refresh(key):
                self._refresh_specific_data(key)
    
    def _should_preemptive_refresh(self, key: str) -> bool:
        """判断是否应该预先刷新"""
        # 检查Redis TTL
        if hasattr(self.cache_manager, 'redis_manager'):
            ttl = self.cache_manager.redis_manager.get_ttl(key)
            if 0 < ttl < 60:  # 1分钟内过期
                return True
        
        # 检查访问频率
        access_rate = self.access_tracker.get_access_rate(key)
        if access_rate > 10:  # 每分钟超过10次访问
            return True
        
        return False
    
    def _update_search_index(self, data):
        """更新搜索索引"""
        try:
            # 构建新的搜索索引
            search_index = {
                'by_code': data.set_index('代码')['名称'].to_dict(),
                'by_name': data.set_index('名称')['代码'].to_dict(),
                'full_data': data
            }
            
            # 更新缓存
            self.cache_manager.set("search_index", "stock_search", search_index)
            
        except Exception as e:
            logging.error(f"搜索索引更新失败: {e}")

class AccessTracker:
    """访问跟踪器"""
    
    def __init__(self):
        self.access_counts = {}
        self.access_times = {}
        self.window_size = 300  # 5分钟窗口
    
    def record_access(self, key: str):
        """记录访问"""
        current_time = time.time()
        
        if key not in self.access_counts:
            self.access_counts[key] = 0
            self.access_times[key] = []
        
        self.access_counts[key] += 1
        self.access_times[key].append(current_time)
        
        # 清理过期的访问记录
        self._cleanup_old_accesses(key, current_time)
    
    def get_access_rate(self, key: str) -> float:
        """获取访问频率（每分钟）"""
        if key not in self.access_times:
            return 0.0
        
        current_time = time.time()
        recent_accesses = [
            t for t in self.access_times[key] 
            if current_time - t < 60  # 最近1分钟
        ]
        
        return len(recent_accesses)
    
    def get_high_access_keys(self, threshold: int = 5) -> List[str]:
        """获取高访问频率的键"""
        high_access_keys = []
        
        for key in self.access_counts:
            if self.get_access_rate(key) >= threshold:
                high_access_keys.append(key)
        
        return high_access_keys
    
    def _cleanup_old_accesses(self, key: str, current_time: float):
        """清理过期的访问记录"""
        if key in self.access_times:
            self.access_times[key] = [
                t for t in self.access_times[key]
                if current_time - t < self.window_size
            ]
```

## 5. 缓存统计和监控

### 5.1 缓存统计

```python
class CacheStats:
    """缓存统计"""
    
    def __init__(self):
        self.stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "deletes": 0,
            "evictions": 0
        }
        self.cache_stats = {}  # 按缓存名称分类的统计
        
    def record_hit(self, cache_name: str):
        """记录缓存命中"""
        self.stats["hits"] += 1
        self._ensure_cache_stats(cache_name)
        self.cache_stats[cache_name]["hits"] += 1
    
    def record_miss(self, cache_name: str):
        """记录缓存未命中"""
        self.stats["misses"] += 1
        self._ensure_cache_stats(cache_name)
        self.cache_stats[cache_name]["misses"] += 1
    
    def record_set(self, cache_name: str):
        """记录缓存设置"""
        self.stats["sets"] += 1
        self._ensure_cache_stats(cache_name)
        self.cache_stats[cache_name]["sets"] += 1
    
    def get_hit_rate(self, cache_name: Optional[str] = None) -> float:
        """获取命中率"""
        if cache_name:
            stats = self.cache_stats.get(cache_name, {"hits": 0, "misses": 0})
        else:
            stats = self.stats
        
        total = stats["hits"] + stats["misses"]
        return stats["hits"] / total if total > 0 else 0.0
    
    def get_performance_report(self) -> Dict[str, Any]:
        """获取性能报告"""
        return {
            "overall_hit_rate": self.get_hit_rate(),
            "total_operations": sum(self.stats.values()),
            "cache_breakdown": {
                name: {
                    "hit_rate": self.get_hit_rate(name),
                    "operations": sum(stats.values())
                }
                for name, stats in self.cache_stats.items()
            }
        }
    
    def _ensure_cache_stats(self, cache_name: str):
        """确保缓存统计存在"""
        if cache_name not in self.cache_stats:
            self.cache_stats[cache_name] = {
                "hits": 0, "misses": 0, "sets": 0, "deletes": 0
            }

class RefreshStats:
    """刷新统计"""
    
    def __init__(self):
        self.refresh_history = []
        self.success_count = 0
        self.failure_count = 0
        
    def record_refresh(self, success: bool, duration: float, data_count: int):
        """记录刷新结果"""
        self.refresh_history.append({
            "timestamp": time.time(),
            "success": success,
            "duration": duration,
            "data_count": data_count
        })
        
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1
        
        # 保留最近100次记录
        if len(self.refresh_history) > 100:
            self.refresh_history = self.refresh_history[-100:]
    
    def get_success_rate(self) -> float:
        """获取刷新成功率"""
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.0
    
    def get_average_duration(self) -> float:
        """获取平均刷新时间"""
        successful_refreshes = [
            r for r in self.refresh_history if r["success"]
        ]
        
        if not successful_refreshes:
            return 0.0
        
        total_duration = sum(r["duration"] for r in successful_refreshes)
        return total_duration / len(successful_refreshes)
```

## 6. 配置化缓存管理

### 6.1 缓存配置

```python
CACHE_CONFIG = {
    "memory_cache": {
        "hot_data": {
            "max_size": 100,
            "ttl": 300,
            "policy": "lru"
        },
        "search_index": {
            "max_size": 50,
            "ttl": 600,
            "policy": "lru"
        },
        "user_session": {
            "max_size": 1000,
            "ttl": 1800,
            "policy": "lru"
        }
    },
    "redis_cache": {
        "host": "localhost",
        "port": 6379,
        "db": 0,
        "password": None,
        "compression": True,
        "serialization": "pickle",
        "default_ttl": 600
    },
    "refresh_strategy": {
        "strategy": "hybrid",
        "time_based": {
            "trading_hours_interval": 5,    # 分钟
            "non_trading_hours_interval": 30,
            "weekend_interval": 120
        },
        "access_based": {
            "high_access_threshold": 10,
            "preemptive_refresh_threshold": 60
        }
    }
}
```

## 7. 集成示例

### 7.1 统一缓存服务

```python
class UnifiedCacheService:
    """统一缓存服务"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.memory_cache = MemoryCacheManager(config["memory_cache"])
        self.redis_cache = RedisCacheManager(config["redis_cache"])
        self.refresh_manager = DataRefreshManager(
            self, None, config["refresh_strategy"]
        )
        self.stats = CacheStats()
        
    def get(self, key: str, cache_level: CacheLevel = CacheLevel.MEMORY) -> Optional[Any]:
        """多级缓存获取"""
        # L1: 内存缓存
        if cache_level == CacheLevel.MEMORY:
            result = self.memory_cache.get("hot_data", key)
            if result is not None:
                self.stats.record_hit("memory")
                return result
            self.stats.record_miss("memory")
        
        # L2: Redis缓存
        result = self.redis_cache.get(key)
        if result is not None:
            # 回填到内存缓存
            self.memory_cache.set("hot_data", key, result)
            self.stats.record_hit("redis")
            return result
        
        self.stats.record_miss("redis")
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """多级缓存设置"""
        # 设置到内存缓存
        self.memory_cache.set("hot_data", key, value, ttl)
        
        # 设置到Redis缓存
        self.redis_cache.set(key, value, ttl)
        
        self.stats.record_set("unified")
    
    def invalidate(self, key: str):
        """多级缓存失效"""
        self.memory_cache.invalidate("hot_data", key)
        self.redis_cache.delete(key)
    
    def get_cache_status(self) -> Dict[str, Any]:
        """获取缓存状态"""
        return {
            "memory_usage": self.memory_cache.get_memory_usage(),
            "performance": self.stats.get_performance_report(),
            "refresh_stats": self.refresh_manager.refresh_stats.get_success_rate()
        }
```

---

**设计完成时间**: 2025-01-21
**设计人员**: Claude 4.0 Sonnet (Augment Agent)
**文档版本**: v1.0
