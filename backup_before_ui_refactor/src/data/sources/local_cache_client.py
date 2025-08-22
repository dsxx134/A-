# -*- coding: utf-8 -*-
"""
本地缓存客户端 - 本地缓存数据源
提供本地缓存数据的访问接口，用于离线模式和降级场景
"""

import logging
import json
import sqlite3
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pathlib import Path

from ...core.exceptions import DataError, CacheError

logger = logging.getLogger(__name__)

class LocalCacheClient:
    """本地缓存数据客户端"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化本地缓存客户端
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.cache_dir = Path(self.config.get("cache_dir", "cache"))
        self.db_path = self.cache_dir / "stock_data.db"
        
        # 创建缓存目录
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化数据库
        self._initialize_database()
    
    def _initialize_database(self):
        """初始化SQLite数据库"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 创建实时数据表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS realtime_data (
                        symbol TEXT PRIMARY KEY,
                        data TEXT NOT NULL,
                        timestamp REAL NOT NULL
                    )
                """)
                
                # 创建历史数据表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS history_data (
                        symbol TEXT,
                        period TEXT,
                        data TEXT NOT NULL,
                        timestamp REAL NOT NULL,
                        PRIMARY KEY (symbol, period)
                    )
                """)
                
                # 创建市场概览表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS market_overview (
                        id INTEGER PRIMARY KEY,
                        data TEXT NOT NULL,
                        timestamp REAL NOT NULL
                    )
                """)
                
                conn.commit()
                logger.info("本地缓存数据库初始化成功")
                
        except Exception as e:
            logger.error(f"本地缓存数据库初始化失败: {e}")
            raise CacheError(f"数据库初始化失败: {e}")
    
    def supports_data_type(self, data_type: str) -> bool:
        """
        检查是否支持指定的数据类型
        
        Args:
            data_type: 数据类型
            
        Returns:
            是否支持
        """
        supported_types = [
            "stock_realtime",
            "stock_history",
            "market_overview"
        ]
        return data_type in supported_types
    
    def get_stock_realtime(self, symbol: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取股票实时数据
        
        Args:
            symbol: 股票代码
            **kwargs: 其他参数
            
        Returns:
            实时数据字典或None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "SELECT data, timestamp FROM realtime_data WHERE symbol = ?",
                    (symbol,)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                data_str, timestamp = result
                
                # 检查数据是否过期（5分钟）
                if datetime.now().timestamp() - timestamp > 300:
                    logger.debug(f"缓存数据已过期: {symbol}")
                    return None
                
                data = json.loads(data_str)
                data["source"] = "local_cache"
                
                logger.debug(f"从本地缓存获取实时数据: {symbol}")
                return data
                
        except Exception as e:
            logger.error(f"从本地缓存获取实时数据失败 {symbol}: {e}")
            return None
    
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
            历史数据字典或None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "SELECT data, timestamp FROM history_data WHERE symbol = ? AND period = ?",
                    (symbol, period)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                data_str, timestamp = result
                
                # 检查数据是否过期（1小时）
                if datetime.now().timestamp() - timestamp > 3600:
                    logger.debug(f"缓存历史数据已过期: {symbol}")
                    return None
                
                data = json.loads(data_str)
                data["source"] = "local_cache"
                
                logger.debug(f"从本地缓存获取历史数据: {symbol}")
                return data
                
        except Exception as e:
            logger.error(f"从本地缓存获取历史数据失败 {symbol}: {e}")
            return None
    
    def get_market_overview(self, **kwargs) -> Optional[Dict[str, Any]]:
        """
        获取市场概览数据
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            市场概览数据字典或None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "SELECT data, timestamp FROM market_overview ORDER BY timestamp DESC LIMIT 1"
                )
                
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                data_str, timestamp = result
                
                # 检查数据是否过期（10分钟）
                if datetime.now().timestamp() - timestamp > 600:
                    logger.debug("缓存市场概览数据已过期")
                    return None
                
                data = json.loads(data_str)
                data["source"] = "local_cache"
                
                logger.debug("从本地缓存获取市场概览数据")
                return data
                
        except Exception as e:
            logger.error(f"从本地缓存获取市场概览数据失败: {e}")
            return None
    
    def cache_realtime_data(self, symbol: str, data: Dict[str, Any]):
        """
        缓存实时数据
        
        Args:
            symbol: 股票代码
            data: 数据字典
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "INSERT OR REPLACE INTO realtime_data (symbol, data, timestamp) VALUES (?, ?, ?)",
                    (symbol, json.dumps(data), datetime.now().timestamp())
                )
                
                conn.commit()
                logger.debug(f"缓存实时数据成功: {symbol}")
                
        except Exception as e:
            logger.error(f"缓存实时数据失败 {symbol}: {e}")
    
    def cache_history_data(self, symbol: str, period: str, data: Dict[str, Any]):
        """
        缓存历史数据
        
        Args:
            symbol: 股票代码
            period: 周期
            data: 数据字典
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "INSERT OR REPLACE INTO history_data (symbol, period, data, timestamp) VALUES (?, ?, ?, ?)",
                    (symbol, period, json.dumps(data), datetime.now().timestamp())
                )
                
                conn.commit()
                logger.debug(f"缓存历史数据成功: {symbol}")
                
        except Exception as e:
            logger.error(f"缓存历史数据失败 {symbol}: {e}")
    
    def cache_market_overview(self, data: Dict[str, Any]):
        """
        缓存市场概览数据
        
        Args:
            data: 数据字典
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    "INSERT INTO market_overview (data, timestamp) VALUES (?, ?)",
                    (json.dumps(data), datetime.now().timestamp())
                )
                
                # 只保留最近10条记录
                cursor.execute(
                    "DELETE FROM market_overview WHERE id NOT IN (SELECT id FROM market_overview ORDER BY timestamp DESC LIMIT 10)"
                )
                
                conn.commit()
                logger.debug("缓存市场概览数据成功")
                
        except Exception as e:
            logger.error(f"缓存市场概览数据失败: {e}")
    
    def clear_expired_data(self):
        """清理过期数据"""
        try:
            current_time = datetime.now().timestamp()
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 清理过期的实时数据（超过1小时）
                cursor.execute(
                    "DELETE FROM realtime_data WHERE timestamp < ?",
                    (current_time - 3600,)
                )
                
                # 清理过期的历史数据（超过24小时）
                cursor.execute(
                    "DELETE FROM history_data WHERE timestamp < ?",
                    (current_time - 86400,)
                )
                
                # 清理过期的市场概览数据（超过2小时）
                cursor.execute(
                    "DELETE FROM market_overview WHERE timestamp < ?",
                    (current_time - 7200,)
                )
                
                conn.commit()
                logger.info("清理过期缓存数据完成")
                
        except Exception as e:
            logger.error(f"清理过期缓存数据失败: {e}")
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            是否健康
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            logger.warning(f"本地缓存健康检查失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        # SQLite连接会自动关闭
        logger.info("本地缓存客户端已关闭")
