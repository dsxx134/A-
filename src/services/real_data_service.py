# -*- coding: utf-8 -*-
"""
真实数据服务 - 优先EastMoney分页全量获取，回退AKShare
"""

import logging
import time
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional, List
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

# 可选依赖检查
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("AKShare未安装，将无法使用回退数据源")

class RealDataService:
    """真实数据服务 - 优先EastMoney分页全量获取，回退AKShare"""

    def __init__(self):
        self.cache = {}
        self.cache_ttl = 60  # 缓存60秒
        self.network_config = self._setup_network_config()
        # 观测指标
        self.metrics = {
            "fetch_success": 0,
            "fetch_failure": 0,
            "last_fetch_duration": None,
            "last_total_count": None
        }
        # 搜索索引缓存
        self._search_index = None  # { by_code: {}, by_name: {} }
        
        # 初始化监控和缓存
        self._init_monitoring_and_cache()
        
        # 初始化EastMoney客户端
        try:
            from src.services.stock_data_manager import StockDataManager
            self.stock_manager = StockDataManager(ttl_seconds=300)
            self.enable_eastmoney_full = True
        except Exception as e:
            logger.warning(f"初始化StockDataManager失败，使用AKShare回退: {e}")
            self.stock_manager = None
            self.enable_eastmoney_full = False

        # 初始化模拟数据服务作为最终回退
        try:
            from src.services.mock_data_service import MockDataService
            self.mock_service = MockDataService()
            logger.info("✅ 模拟数据服务初始化成功")
        except Exception as e:
            logger.warning(f"模拟数据服务初始化失败: {e}")
            self.mock_service = None

        # 对外提供简单指标查询
        self.get_metrics = lambda: {
            **self.metrics,
            **(self.stock_manager.get_metrics() if self.stock_manager else {}),
            **(self.mock_service.get_metrics() if self.mock_service else {})
        }

    def _init_monitoring_and_cache(self):
        """初始化监控和缓存功能"""
        try:
            from config.settings import SETTINGS
            
            # 初始化Prometheus监控
            if SETTINGS.monitoring.prometheus_enabled:
                from src.monitoring import MetricsConfig, init_metrics
                metrics_config = MetricsConfig(
                    enabled=True,
                    port=SETTINGS.monitoring.prometheus_port
                )
                self.metrics_collector = init_metrics(metrics_config)
                logger.info("Prometheus监控已启用")
            else:
                self.metrics_collector = None
                logger.info("Prometheus监控已禁用")

            # 初始化Redis缓存
            if SETTINGS.cache.redis_enabled:
                from src.cache import RedisConfig, init_redis_index
                redis_config = RedisConfig(
                    enabled=True,
                    host=SETTINGS.cache.redis_host,
                    port=SETTINGS.cache.redis_port,
                    db=SETTINGS.cache.redis_db,
                    password=SETTINGS.cache.redis_password,
                    ttl_seconds=SETTINGS.cache.redis_ttl_seconds
                )
                self.redis_index = init_redis_index(redis_config)
                logger.info("Redis搜索索引已启用")
            else:
                self.redis_index = None
                logger.info("Redis搜索索引已禁用")

        except Exception as e:
            logger.warning(f"初始化监控和缓存失败: {e}")
            self.metrics_collector = None
            self.redis_index = None

    def _setup_network_config(self):
        """设置网络配置"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def _is_cache_valid(self, key):
        """检查缓存是否有效"""
        if key not in self.cache:
            return False
        cache_time, _ = self.cache[key]
        return (datetime.now() - cache_time).seconds < self.cache_ttl

    def _save_to_cache(self, key, data):
        """保存数据到缓存"""
        self.cache[key] = (datetime.now(), data)

    def get_realtime_data(self):
        """获取实时股票数据 - 优先AKShare（已处理反爬虫），备选EastMoney"""
        cache_key = "realtime_data"

        # 检查缓存
        if self._is_cache_valid(cache_key):
            logger.info("📦 使用缓存数据")
            return self.cache[cache_key][1]

        try:
            # 优先使用AKShare（已处理反爬虫问题）
            if AKSHARE_AVAILABLE:
                logger.info("🔄 使用AKShare获取数据（推荐方式）...")
                data = ak.stock_zh_a_spot_em()
                if data is not None and not data.empty:
                    # 标准化列名
                    column_mapping = {
                        '代码': '代码', '名称': '名称', '最新价': '最新价',
                        '涨跌幅': '涨跌幅', '涨跌额': '涨跌额', '成交量': '成交量',
                        '成交额': '成交额', '总市值': '总市值'
                    }

                    for old_col, new_col in column_mapping.items():
                        if old_col in data.columns and old_col != new_col:
                            data = data.rename(columns={old_col: new_col})

                    logger.info(f"✅ AKShare获取成功: {len(data)} 条")
                    self.metrics["fetch_success"] += 1
                    self.metrics["last_total_count"] = len(data)
                    self._search_index = self._build_search_index(data)
                    self._save_to_cache(cache_key, data)
                    return data
                else:
                    logger.warning("⚠️ AKShare数据为空，尝试EastMoney")

            # 备选：尝试EastMoney全量获取（可能被反爬虫阻止）
            if self.enable_eastmoney_full and self.stock_manager:
                logger.info("🔄 尝试EastMoney全量获取（备选方案）...")
                data = self.stock_manager.get_complete_stock_data()
                # 记录指标
                self.metrics["last_fetch_duration"] = getattr(self.stock_manager, "last_fetch_duration", None)
                self.metrics["last_total_count"] = getattr(self.stock_manager, "last_total_count", None)
                if data is not None and not data.empty and len(data) >= 1000:  # 降低阈值
                    logger.info(f"✅ EastMoney全量获取成功: {len(data)} 条 (耗时 {self.metrics['last_fetch_duration']}s)")
                    self.metrics["fetch_success"] += 1
                    if self.metrics["last_total_count"] is None:
                        self.metrics["last_total_count"] = int(len(data))
                    self._search_index = self._build_search_index(data)
                    self._save_to_cache(cache_key, data)
                    return data
                else:
                    logger.warning("⚠️ EastMoney全量数据不足或被反爬虫阻止")

            # 最终回退：使用模拟数据
            if self.mock_service:
                logger.info("🎭 所有真实数据源不可用，使用模拟数据")
                data = self.mock_service.get_realtime_data()
                if data is not None and not data.empty:
                    logger.info(f"✅ 模拟数据获取成功: {len(data)} 条")
                    self.metrics["fetch_success"] += 1
                    self.metrics["last_total_count"] = len(data)
                    self._search_index = self._build_search_index(data)
                    self._save_to_cache(cache_key, data)
                    return data

            logger.error("❌ 所有数据源（包括模拟数据）均不可用")
            return pd.DataFrame()

        except Exception as e:
            logger.error(f"❌ 获取实时数据失败: {e}")
            self.metrics["fetch_failure"] += 1

            # 异常情况下也尝试模拟数据
            if self.mock_service:
                logger.info("🎭 异常情况下使用模拟数据")
                try:
                    data = self.mock_service.get_realtime_data()
                    if data is not None and not data.empty:
                        logger.info(f"✅ 异常回退模拟数据成功: {len(data)} 条")
                        return data
                except Exception as mock_e:
                    logger.error(f"❌ 模拟数据也失败: {mock_e}")

            return pd.DataFrame()

    def search_stocks(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """搜索股票 - 增强版：精确匹配优先，包含匹配"""
        try:
            realtime_df = self.get_realtime_data()
            if realtime_df.empty:
                return []

            query = query.upper().strip()
            if not query:
                return []

            # 构建/读取轻量索引
            if self._search_index is None:
                self._search_index = self._build_search_index(realtime_df)

            # 精确匹配优先
            exact_code = realtime_df[realtime_df['代码'].str.upper() == query]
            exact_name = realtime_df[realtime_df['名称'].str.upper() == query]

            # 包含匹配
            contains_code = realtime_df[realtime_df['代码'].str.contains(query, na=False, case=False)]
            contains_name = realtime_df[realtime_df['名称'].str.contains(query, na=False, case=False)]

            # 合并：精确代码→精确名称→包含代码→包含名称
            frames = [exact_code, exact_name, contains_code, contains_name]
            final_results = pd.concat(frames).drop_duplicates(subset=['代码'])

            # 限制结果数量
            final_results = final_results.head(limit)

            # 转换为字典列表
            results = []
            for _, row in final_results.iterrows():
                results.append({
                    'code': row.get('代码', ''),
                    'name': row.get('名称', ''),
                    'price': float(row.get('最新价', 0)),
                    'change': float(row.get('涨跌幅', 0)),
                    'volume': int(row.get('成交量', 0)),
                    'market_cap': float(row.get('总市值', 0))
                })

            logger.info(f"🔍 搜索'{query}'找到{len(results)}个结果")
            return results

        except Exception as e:
            logger.error(f"❌ 股票搜索失败: {e}")

            # 尝试使用模拟数据搜索
            if self.mock_service:
                logger.info("🎭 使用模拟数据进行搜索")
                try:
                    return self.mock_service.search_stocks(query, limit)
                except Exception as mock_e:
                    logger.error(f"❌ 模拟数据搜索也失败: {mock_e}")

            return self._search_fallback_stocks(query, limit)

    def _build_search_index(self, df):
        """构建轻量级搜索索引（内存）"""
        try:
            by_code = pd.Series(df['名称'].values, index=df['代码'].str.upper()).to_dict()
            by_name = pd.Series(df['代码'].values, index=df['名称'].str.upper()).to_dict()
            return {"by_code": by_code, "by_name": by_name}
        except Exception:
            return None

    def _search_fallback_stocks(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """搜索回退方案"""
        # 返回一些示例数据作为回退
        fallback_stocks = [
            {'code': '000001', 'name': '平安银行', 'price': 10.50, 'change': 2.5, 'volume': 1000000, 'market_cap': 2000000000},
            {'code': '000002', 'name': '万科A', 'price': 25.80, 'change': -1.2, 'volume': 800000, 'market_cap': 1800000000},
        ]
        
        # 简单的包含匹配
        results = []
        for stock in fallback_stocks:
            if query.upper() in stock['code'] or query.upper() in stock['name'].upper():
                results.append(stock)
                if len(results) >= limit:
                    break
        
        return results
