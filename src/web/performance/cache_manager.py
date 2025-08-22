# -*- coding: utf-8 -*-
"""
前端缓存管理器 - 优化数据加载和用户体验
提供智能的前端数据缓存、预加载和缓存策略管理
"""

import logging
import json
import hashlib
from typing import Dict, List, Optional, Any, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import time

logger = logging.getLogger(__name__)

class CacheStrategy(Enum):
    """缓存策略"""
    NO_CACHE = "no_cache"           # 不缓存
    MEMORY_ONLY = "memory_only"     # 仅内存缓存
    SESSION_STORAGE = "session"     # 会话存储
    LOCAL_STORAGE = "local"         # 本地存储
    HYBRID = "hybrid"               # 混合策略

class CacheLevel(Enum):
    """缓存级别"""
    L1_MEMORY = "l1_memory"         # L1内存缓存
    L2_SESSION = "l2_session"       # L2会话缓存
    L3_LOCAL = "l3_local"           # L3本地缓存

@dataclass
class CacheItem:
    """缓存项"""
    key: str
    data: Any
    timestamp: datetime
    ttl: int  # 生存时间（秒）
    access_count: int = 0
    last_access: Optional[datetime] = None
    size: int = 0
    metadata: Dict[str, Any] = None

@dataclass
class CacheConfig:
    """缓存配置"""
    strategy: CacheStrategy = CacheStrategy.HYBRID
    default_ttl: int = 300  # 默认5分钟
    max_memory_size: int = 100 * 1024 * 1024  # 100MB
    max_items: int = 1000
    cleanup_interval: int = 60  # 清理间隔（秒）
    enable_compression: bool = True
    enable_encryption: bool = False

class FrontendCacheManager:
    """前端缓存管理器"""
    
    def __init__(self, config: Optional[CacheConfig] = None):
        """
        初始化前端缓存管理器
        
        Args:
            config: 缓存配置
        """
        self.config = config or CacheConfig()
        
        # 多级缓存存储
        self.l1_cache: Dict[str, CacheItem] = {}  # 内存缓存
        self.l2_cache: Dict[str, CacheItem] = {}  # 会话缓存
        self.l3_cache: Dict[str, CacheItem] = {}  # 本地缓存
        
        # 缓存统计
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "total_size": 0,
            "total_items": 0
        }
        
        # 缓存策略映射
        self.strategy_handlers = {
            CacheStrategy.MEMORY_ONLY: self._handle_memory_only,
            CacheStrategy.SESSION_STORAGE: self._handle_session_storage,
            CacheStrategy.LOCAL_STORAGE: self._handle_local_storage,
            CacheStrategy.HYBRID: self._handle_hybrid
        }
        
        # 启动清理线程
        self._start_cleanup_thread()
        
        logger.info("前端缓存管理器初始化完成")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取缓存数据
        
        Args:
            key: 缓存键
            default: 默认值
            
        Returns:
            缓存的数据或默认值
        """
        try:
            # 生成缓存键
            cache_key = self._generate_cache_key(key)
            
            # 按优先级查找缓存
            for cache_level in [CacheLevel.L1_MEMORY, CacheLevel.L2_SESSION, CacheLevel.L3_LOCAL]:
                cache_store = self._get_cache_store(cache_level)
                
                if cache_key in cache_store:
                    item = cache_store[cache_key]
                    
                    # 检查是否过期
                    if self._is_expired(item):
                        self._remove_from_cache(cache_key, cache_level)
                        continue
                    
                    # 更新访问信息
                    item.access_count += 1
                    item.last_access = datetime.now()
                    
                    # 如果在低级缓存中找到，提升到高级缓存
                    if cache_level != CacheLevel.L1_MEMORY:
                        self._promote_to_higher_cache(cache_key, item)
                    
                    self.stats["hits"] += 1
                    logger.debug(f"缓存命中: {key}")
                    return item.data
            
            # 缓存未命中
            self.stats["misses"] += 1
            logger.debug(f"缓存未命中: {key}")
            return default
            
        except Exception as e:
            logger.error(f"获取缓存失败 {key}: {e}")
            return default
    
    def set(
        self,
        key: str,
        data: Any,
        ttl: Optional[int] = None,
        strategy: Optional[CacheStrategy] = None
    ) -> bool:
        """
        设置缓存数据
        
        Args:
            key: 缓存键
            data: 缓存数据
            ttl: 生存时间（秒）
            strategy: 缓存策略
            
        Returns:
            是否设置成功
        """
        try:
            cache_key = self._generate_cache_key(key)
            ttl = ttl or self.config.default_ttl
            strategy = strategy or self.config.strategy
            
            # 创建缓存项
            cache_item = CacheItem(
                key=cache_key,
                data=data,
                timestamp=datetime.now(),
                ttl=ttl,
                size=self._calculate_size(data),
                metadata={"original_key": key, "strategy": strategy.value}
            )
            
            # 根据策略存储
            handler = self.strategy_handlers.get(strategy)
            if handler:
                success = handler(cache_key, cache_item, "set")
                if success:
                    self._update_stats(cache_item, "add")
                    logger.debug(f"缓存设置成功: {key}")
                return success
            else:
                logger.warning(f"不支持的缓存策略: {strategy}")
                return False
                
        except Exception as e:
            logger.error(f"设置缓存失败 {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存数据
        
        Args:
            key: 缓存键
            
        Returns:
            是否删除成功
        """
        try:
            cache_key = self._generate_cache_key(key)
            deleted = False
            
            # 从所有缓存级别删除
            for cache_level in [CacheLevel.L1_MEMORY, CacheLevel.L2_SESSION, CacheLevel.L3_LOCAL]:
                if self._remove_from_cache(cache_key, cache_level):
                    deleted = True
            
            if deleted:
                logger.debug(f"缓存删除成功: {key}")
            
            return deleted
            
        except Exception as e:
            logger.error(f"删除缓存失败 {key}: {e}")
            return False
    
    def clear(self, cache_level: Optional[CacheLevel] = None) -> bool:
        """
        清空缓存
        
        Args:
            cache_level: 缓存级别，None表示清空所有
            
        Returns:
            是否清空成功
        """
        try:
            if cache_level:
                cache_store = self._get_cache_store(cache_level)
                cache_store.clear()
                logger.info(f"清空{cache_level.value}缓存")
            else:
                self.l1_cache.clear()
                self.l2_cache.clear()
                self.l3_cache.clear()
                logger.info("清空所有缓存")
            
            # 重置统计
            self.stats = {
                "hits": 0,
                "misses": 0,
                "evictions": 0,
                "total_size": 0,
                "total_items": 0
            }
            
            return True
            
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
            return False
    
    def get_or_set(
        self,
        key: str,
        fetch_func: Callable[[], Any],
        ttl: Optional[int] = None,
        strategy: Optional[CacheStrategy] = None
    ) -> Any:
        """
        获取缓存数据，如果不存在则调用函数获取并缓存
        
        Args:
            key: 缓存键
            fetch_func: 获取数据的函数
            ttl: 生存时间
            strategy: 缓存策略
            
        Returns:
            缓存或新获取的数据
        """
        # 先尝试从缓存获取
        data = self.get(key)
        
        if data is not None:
            return data
        
        # 缓存未命中，调用函数获取数据
        try:
            data = fetch_func()
            if data is not None:
                self.set(key, data, ttl, strategy)
            return data
        except Exception as e:
            logger.error(f"获取数据失败 {key}: {e}")
            return None
    
    def prefetch(self, keys: List[str], fetch_func: Callable[[str], Any]) -> Dict[str, bool]:
        """
        预取数据
        
        Args:
            keys: 缓存键列表
            fetch_func: 获取数据的函数
            
        Returns:
            预取结果字典
        """
        results = {}
        
        for key in keys:
            try:
                # 检查是否已缓存
                if self.get(key) is not None:
                    results[key] = True
                    continue
                
                # 获取并缓存数据
                data = fetch_func(key)
                if data is not None:
                    results[key] = self.set(key, data)
                else:
                    results[key] = False
                    
            except Exception as e:
                logger.error(f"预取数据失败 {key}: {e}")
                results[key] = False
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        hit_rate = 0
        total_requests = self.stats["hits"] + self.stats["misses"]
        if total_requests > 0:
            hit_rate = self.stats["hits"] / total_requests
        
        return {
            **self.stats,
            "hit_rate": hit_rate,
            "l1_items": len(self.l1_cache),
            "l2_items": len(self.l2_cache),
            "l3_items": len(self.l3_cache),
            "config": asdict(self.config)
        }
    
    def _generate_cache_key(self, key: str) -> str:
        """生成缓存键"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _get_cache_store(self, cache_level: CacheLevel) -> Dict[str, CacheItem]:
        """获取缓存存储"""
        if cache_level == CacheLevel.L1_MEMORY:
            return self.l1_cache
        elif cache_level == CacheLevel.L2_SESSION:
            return self.l2_cache
        elif cache_level == CacheLevel.L3_LOCAL:
            return self.l3_cache
        else:
            return self.l1_cache
    
    def _is_expired(self, item: CacheItem) -> bool:
        """检查缓存项是否过期"""
        if item.ttl <= 0:  # 永不过期
            return False
        
        age = (datetime.now() - item.timestamp).total_seconds()
        return age > item.ttl
    
    def _calculate_size(self, data: Any) -> int:
        """计算数据大小"""
        try:
            if isinstance(data, str):
                return len(data.encode('utf-8'))
            elif isinstance(data, (dict, list)):
                return len(json.dumps(data, ensure_ascii=False).encode('utf-8'))
            else:
                return len(str(data).encode('utf-8'))
        except Exception:
            return 0
    
    def _handle_memory_only(self, key: str, item: CacheItem, operation: str) -> bool:
        """处理仅内存缓存策略"""
        if operation == "set":
            # 检查内存限制
            if self._check_memory_limit():
                self._evict_lru_items(CacheLevel.L1_MEMORY)
            
            self.l1_cache[key] = item
            return True
        return False
    
    def _handle_session_storage(self, key: str, item: CacheItem, operation: str) -> bool:
        """处理会话存储策略"""
        if operation == "set":
            self.l2_cache[key] = item
            return True
        return False
    
    def _handle_local_storage(self, key: str, item: CacheItem, operation: str) -> bool:
        """处理本地存储策略"""
        if operation == "set":
            self.l3_cache[key] = item
            return True
        return False
    
    def _handle_hybrid(self, key: str, item: CacheItem, operation: str) -> bool:
        """处理混合缓存策略"""
        if operation == "set":
            # 根据数据特征选择缓存级别
            if item.size < 1024:  # 小数据存L1
                return self._handle_memory_only(key, item, operation)
            elif item.ttl < 3600:  # 短期数据存L2
                return self._handle_session_storage(key, item, operation)
            else:  # 长期数据存L3
                return self._handle_local_storage(key, item, operation)
        return False
    
    def _promote_to_higher_cache(self, key: str, item: CacheItem):
        """将缓存项提升到更高级别的缓存"""
        # 复制到L1缓存
        if key not in self.l1_cache:
            if self._check_memory_limit():
                self._evict_lru_items(CacheLevel.L1_MEMORY)
            self.l1_cache[key] = item
    
    def _check_memory_limit(self) -> bool:
        """检查内存限制"""
        current_size = sum(item.size for item in self.l1_cache.values())
        return (current_size > self.config.max_memory_size or 
                len(self.l1_cache) > self.config.max_items)
    
    def _evict_lru_items(self, cache_level: CacheLevel, count: int = 1):
        """驱逐最近最少使用的缓存项"""
        cache_store = self._get_cache_store(cache_level)
        
        if not cache_store:
            return
        
        # 按最后访问时间排序
        items = list(cache_store.items())
        items.sort(key=lambda x: x[1].last_access or x[1].timestamp)
        
        # 驱逐最旧的项
        for i in range(min(count, len(items))):
            key, item = items[i]
            del cache_store[key]
            self.stats["evictions"] += 1
            self._update_stats(item, "remove")
    
    def _remove_from_cache(self, key: str, cache_level: CacheLevel) -> bool:
        """从指定缓存级别移除项"""
        cache_store = self._get_cache_store(cache_level)
        
        if key in cache_store:
            item = cache_store[key]
            del cache_store[key]
            self._update_stats(item, "remove")
            return True
        
        return False
    
    def _update_stats(self, item: CacheItem, operation: str):
        """更新统计信息"""
        if operation == "add":
            self.stats["total_size"] += item.size
            self.stats["total_items"] += 1
        elif operation == "remove":
            self.stats["total_size"] -= item.size
            self.stats["total_items"] -= 1
    
    def _cleanup_expired_items(self):
        """清理过期的缓存项"""
        current_time = datetime.now()
        
        for cache_level in [CacheLevel.L1_MEMORY, CacheLevel.L2_SESSION, CacheLevel.L3_LOCAL]:
            cache_store = self._get_cache_store(cache_level)
            expired_keys = []
            
            for key, item in cache_store.items():
                if self._is_expired(item):
                    expired_keys.append(key)
            
            for key in expired_keys:
                self._remove_from_cache(key, cache_level)
        
        if expired_keys:
            logger.debug(f"清理过期缓存项: {len(expired_keys)}个")
    
    def _start_cleanup_thread(self):
        """启动清理线程"""
        def cleanup_worker():
            while True:
                try:
                    time.sleep(self.config.cleanup_interval)
                    self._cleanup_expired_items()
                except Exception as e:
                    logger.error(f"缓存清理线程错误: {e}")
        
        cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
        cleanup_thread.start()
        logger.info("缓存清理线程已启动")
