# -*- coding: utf-8 -*-
"""
StockDataManager - 基于EastMoney分页全量获取的股票数据管理器
- 封装分页获取
- 内存缓存与TTL
- 失败回退
"""

import time
import logging
from typing import Optional, Dict, Any
import pandas as pd

from src.data.sources.eastmoney_client import EastMoneyClient
from config.settings import API_CONFIG

logger = logging.getLogger(__name__)

class StockDataManager:
    """股票数据管理器，集成缓存和刷新机制"""

    def __init__(self, ttl_seconds: int = 300):
        self.fetcher = EastMoneyClient()
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.ttl = ttl_seconds
        self.last_update: Optional[float] = None
        # 观测指标（最近一次）
        self.last_fetch_duration: Optional[float] = None
        self.last_total_count: Optional[int] = None

    def _is_cache_valid(self, key: str) -> bool:
        if key not in self.cache:
            return False
        cache_time = self.cache[key]["timestamp"]
        return (time.time() - cache_time) < self.ttl

    def get_complete_stock_data(self, force_refresh: bool = False) -> pd.DataFrame:
        cache_key = "complete_stock_data"
        if not force_refresh and self._is_cache_valid(cache_key):
            logger.info("使用缓存数据")
            return self.cache[cache_key]["data"]

        logger.info("获取EastMoney分页全量A股数据...")
        _t0 = time.time()
        df = self.fetcher.get_all_a_spot(
            page_size=API_CONFIG.eastmoney_page_size,
            max_pages=API_CONFIG.eastmoney_max_pages,
            request_delay=API_CONFIG.eastmoney_request_delay
        )
        _t1 = time.time()
        self.last_fetch_duration = round(_t1 - _t0, 3)
        self.last_total_count = int(len(df)) if df is not None else 0
        if df is not None and not df.empty:
            self.cache[cache_key] = {
                "data": df,
                "timestamp": time.time(),
                "total_count": len(df)
            }
            self.last_update = time.time()
            logger.info(f"数据更新成功，共{len(df)}条股票，耗时{self.last_fetch_duration}s")
            return df
        else:
            logger.warning("EastMoney分页全量数据为空，返回空DataFrame作为降级")
            return pd.DataFrame()

    def get_metrics(self) -> Dict[str, Any]:
        """返回最近一次抓取的指标"""
        return {
            "last_update": self.last_update,
            "last_fetch_duration": self.last_fetch_duration,
            "last_total_count": self.last_total_count,
            "cache_ttl": self.ttl
        }

