"""
A股数据可视化平台 - DMC现代化版本
基于Dash Mantine Components的现代化Web应用
"""

import dash
from dash import html, dcc, Input, Output, State, callback, clientside_callback, callback_context, ALL
from dash.exceptions import PreventUpdate
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import logging
from datetime import datetime

# 导入自定义模块
from src.web.layouts.dmc_layout import DMCLayoutManager
from src.web.themes.dmc_theme_system import dmc_theme_system
from src.web.components.dmc_components import DMCComponents
from src.web.components.error_handling import ErrorHandler
from src.web.components.performance_cache import global_cache, performance_monitor, cached
from src.web.components.error_handling import with_error_handling
from src.web.components.realtime_update import RealtimeUpdateManager, register_realtime_callbacks
from config.settings import SETTINGS

# 导入页面模块
from src.web.pages.market import create_market_page
from src.web.pages.stock import create_stock_page
from src.web.pages.sector import create_sector_page
from src.web.pages.monitor import create_monitor_page

# 导入真实数据服务
import sys
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import requests

import plotly.express as px
from datetime import datetime, timedelta

# 直接导入AKShare进行真实数据获取
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
    print("✅ AKShare导入成功，将使用真实数据")
except ImportError as e:
    print(f"❌ AKShare导入失败: {e}")
    print("请安装AKShare: pip install akshare")
    AKSHARE_AVAILABLE = False
    exit(1)

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# RealDataService类已移除，恢复原文件结构

class DMCWebApp:
    """基于DMC的现代化Web应用"""

    def __init__(self):
        """初始化应用"""
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[
                # Google Fonts
                "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
            ],
            from src.services.stock_data_manager import StockDataManager
            self.stock_manager = StockDataManager(ttl_seconds=300)
            self.enable_eastmoney_full = True
        except Exception as e:
            logger.warning(f"初始化StockDataManager失败，使用AKShare回退: {e}")
            self.stock_manager = None
            self.enable_eastmoney_full = False

        # 对外提供简单指标查询
        self.get_metrics = lambda: {
            **self.metrics,
            **(self.stock_manager.get_metrics() if self.stock_manager else {})
        }

    def _init_monitoring_and_cache(self):
        """初始化监控和缓存功能"""
        try:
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

    def _is_cache_valid(self, key):
        """检查缓存是否有效"""
        if key not in self.cache:
            return False
        cache_time, _ = self.cache[key]
        return (datetime.now() - cache_time).seconds < self.cache_ttl

    def _get_from_cache(self, key):
        """从缓存获取数据"""
        if self._is_cache_valid(key):
            _, data = self.cache[key]
            logger.info(f"📦 使用缓存数据: {key}")
            return data
        return None

    def _save_to_cache(self, key, data):
        """保存数据到缓存"""
        self.cache[key] = (datetime.now(), data)

    def _setup_network_config(self):
        """设置网络配置，解决代理问题"""
        import os
        import requests

        # 清除可能导致问题的代理设置
        proxy_vars = ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']
        for var in proxy_vars:
            if var in os.environ:
                logger.info(f"🔧 清除代理设置: {var}")
                del os.environ[var]

        # 配置requests会话
        session = requests.Session()
        session.proxies = {}  # 明确禁用代理
        session.verify = True  # 启用SSL验证
        session.timeout = 30   # 设置超时

        # 设置User-Agent
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

        return {
            'session': session,
            'timeout': 30,
            'max_retries': 3,
            'retry_delay': 2
        }

    def get_realtime_data(self):
        """获取实时行情数据 - 增强网络错误处理和代理绕过"""
        cache_key = "realtime_data"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        # 尝试多种方法获取数据
        for attempt in range(self.network_config['max_retries']):
            try:
                logger.info(f"📡 获取实时行情数据... (尝试 {attempt + 1}/{self.network_config['max_retries']})")

                # 创建专用session，绕过系统代理
                session = requests.Session()
                session.proxies = {
                    'http': None,
                    'https': None,
                }
                session.trust_env = False

                # 配置重试策略
                retry_strategy = Retry(
                    total=1,
                    backoff_factor=0.5,
                    status_forcelist=[429, 500, 502, 503, 504],
                )
                adapter = HTTPAdapter(max_retries=retry_strategy)
                session.mount("http://", adapter)
                session.mount("https://", adapter)

                # 临时替换requests.get来绕过代理
                original_get = requests.get
                def proxy_bypass_get(url, **kwargs):
                    kwargs.pop('proxies', None)  # 移除任何代理配置
                    return session.get(url, **kwargs)

                requests.get = proxy_bypass_get

                try:
                    # 优先使用EastMoney分页全量获取
                    if self.enable_eastmoney_full and self.stock_manager:
                        data = self.stock_manager.get_complete_stock_data()
                        # 记录指标
                        self.metrics["last_fetch_duration"] = getattr(self.stock_manager, "last_fetch_duration", None)
                        self.metrics["last_total_count"] = getattr(self.stock_manager, "last_total_count", None)
                        if data is not None and not data.empty and len(data) >= 3000:
                            logger.info(f"✅ EastMoney全量获取成功: {len(data)} 条 (耗时 {self.metrics['last_fetch_duration']}s)")
                            self.metrics["fetch_success"] += 1
                            if self.metrics["last_total_count"] is None:
                                self.metrics["last_total_count"] = int(len(data))
                            self._search_index = self._build_search_index(data)
                            self._save_to_cache(cache_key, data)
                            return data
                        else:
                            logger.warning("⚠️ EastMoney全量数据不足，回退AKShare")

                    # 回退: 直接调用AKShare
                    data = ak.stock_zh_a_spot_em()

                    if data is not None and not data.empty:
                        logger.info(f"✅ 成功获取{len(data)}条真实数据")
                        self._save_to_cache(cache_key, data)
                        return data
                    else:
                        logger.warning("⚠️ 获取实时数据为空")
                finally:
                    # 恢复原始requests.get
                    requests.get = original_get

            except Exception as e:
                logger.error(f"❌ 获取实时数据失败 (尝试 {attempt + 1}): {e}")

                # 如果是网络相关错误，等待后重试
                if "proxy" in str(e).lower() or "connection" in str(e).lower():
                    if attempt < self.network_config['max_retries'] - 1:
                        import time
                        wait_time = self.network_config['retry_delay'] * (attempt + 1)
                        logger.info(f"⏳ 等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                        continue

                # 其他错误直接跳出
                break

        logger.error("❌ 所有尝试都失败，无法获取真实数据")
        return None

    def get_stock_history(self, symbol, days=30):
        """获取股票历史数据"""
        cache_key = f"history_{symbol}_{days}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")

            logger.info(f"📈 获取{symbol}历史数据...")
            data = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"
            )

            if data is not None and not data.empty:
                logger.info(f"✅ 成功获取{symbol}的{len(data)}条历史数据")
                self._save_to_cache(cache_key, data)
                return data
            else:
                logger.error(f"❌ 获取{symbol}历史数据为空")
                return None

        except Exception as e:
            logger.error(f"❌ 获取{symbol}历史数据失败: {e}")
            return None

    def get_index_data(self):
        """获取指数数据"""
        cache_key = "index_data"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            logger.info("📊 获取指数数据...")
            data = ak.stock_zh_index_spot_em()

            if data is not None and not data.empty:
                logger.info(f"✅ 成功获取{len(data)}条指数数据")
                self._save_to_cache(cache_key, data)
                return data
            else:
                logger.error("❌ 获取指数数据为空")
                return None

        except Exception as e:
            logger.error(f"❌ 获取指数数据失败: {e}")
            return None

    def get_sector_data(self):
        """获取板块数据"""
        cache_key = "sector_data"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            logger.info("🏭 获取板块数据...")
            data = ak.stock_board_industry_name_em()

            if data is not None and not data.empty:
                logger.info(f"✅ 成功获取{len(data)}条板块数据")
                self._save_to_cache(cache_key, data)
                return data
            else:
                logger.error("❌ 获取板块数据为空")
                return None

        except Exception as e:
            logger.error(f"❌ 获取板块数据失败: {e}")
            return None

    def search_stocks(self, query, limit=10):
        """
        智能股票搜索功能 - 增强备选方案

        Args:
            query: 搜索关键词（股票代码或名称）
            limit: 返回结果数量限制

        Returns:
            list: 匹配的股票列表
        """
        try:
            # 获取实时数据进行搜索
            realtime_df = self.get_realtime_data()
            if realtime_df is None or realtime_df.empty:
                logger.warning("⚠️ 无法获取实时数据，使用备选股票数据进行搜索")
                return self._search_fallback_stocks(query, limit)

            # 清理搜索关键词
            query = str(query).strip().upper()
            if not query:
                return []

            # 构建/读取轻量索引
            if self._search_index is None:
                self._search_index = self._build_search_index(realtime_df)
            idx = self._search_index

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
                    'code': row['代码'],
                    'name': row['名称'],
                    'price': float(row['最新价']) if pd.notna(row['最新价']) else 0.0,
                    'change': float(row['涨跌额']) if pd.notna(row['涨跌额']) else 0.0,
                    'change_pct': float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0.0,
                    'volume': float(row['成交量']) if pd.notna(row['成交量']) else 0.0,
                    'amount': float(row['成交额']) if pd.notna(row['成交额']) else 0.0,
                    'market_cap': float(row['总市值']) if pd.notna(row['总市值']) else 0.0
                })

            logger.info(f"🔍 搜索'{query}'找到{len(results)}个结果")
            return results


        except Exception as e:
            logger.error(f"❌ 股票搜索失败: {e}")
            return self._search_fallback_stocks(query, limit)


    def _build_search_index(self, df):
        """构建轻量级搜索索引（内存）"""
        try:
            by_code = pd.Series(df['名称'].values, index=df['代码'].str.upper()).to_dict()
            by_name = pd.Series(df['代码'].values, index=df['名称'].str.upper()).to_dict()
            return {"by_code": by_code, "by_name": by_name}
        except Exception:
            return None

    def _search_fallback_stocks(self, query, limit=10):
        """备选股票搜索 - 当API不可用时使用，支持拼音搜索"""
        logger.info(f"🔄 使用备选数据搜索: {query}")

        # 扩展的备选股票数据库（添加拼音信息）
        fallback_stocks = [
            {"code": "000001", "name": "平安银行", "pinyin": "pingan yinhang", "pinyin_short": "payh", "price": 12.45, "change": 0.23, "change_pct": 1.88, "volume": 120000000, "amount": 1500000000, "market_cap": 240000000000},
            {"code": "000002", "name": "万科A", "pinyin": "wanke a", "pinyin_short": "wka", "price": 8.90, "change": -0.15, "change_pct": -1.66, "volume": 95000000, "amount": 850000000, "market_cap": 98000000000},
            {"code": "600036", "name": "招商银行", "pinyin": "zhaoshang yinhang", "pinyin_short": "zsyh", "price": 35.60, "change": 1.20, "change_pct": 3.49, "volume": 80000000, "amount": 2800000000, "market_cap": 890000000000},
            {"code": "600519", "name": "贵州茅台", "pinyin": "guizhou maotai", "pinyin_short": "gzmt", "price": 1680.50, "change": -25.30, "change_pct": -1.48, "volume": 2500000, "amount": 4200000000, "market_cap": 2100000000000},
            {"code": "000858", "name": "五粮液", "pinyin": "wuliang ye", "pinyin_short": "wly", "price": 145.80, "change": 3.20, "change_pct": 2.24, "volume": 15000000, "amount": 2200000000, "market_cap": 560000000000},
            {"code": "600000", "name": "浦发银行", "pinyin": "pufa yinhang", "pinyin_short": "pfyh", "price": 7.85, "change": 0.12, "change_pct": 1.55, "volume": 45000000, "amount": 350000000, "market_cap": 230000000000},
            {"code": "601318", "name": "中国平安", "pinyin": "zhongguo pingan", "pinyin_short": "zgpa", "price": 42.30, "change": -0.85, "change_pct": -1.97, "volume": 35000000, "amount": 1480000000, "market_cap": 770000000000},
            {"code": "000725", "name": "京东方A", "pinyin": "jingdongfang a", "pinyin_short": "jdfa", "price": 3.45, "change": 0.08, "change_pct": 2.38, "volume": 180000000, "amount": 620000000, "market_cap": 120000000000},
            {"code": "002415", "name": "海康威视", "pinyin": "haikang weishi", "pinyin_short": "hkws", "price": 28.90, "change": -0.45, "change_pct": -1.53, "volume": 25000000, "amount": 720000000, "market_cap": 270000000000},
            {"code": "300059", "name": "东方财富", "pinyin": "dongfang caifu", "pinyin_short": "dfcf", "price": 15.20, "change": 0.35, "change_pct": 2.36, "volume": 55000000, "amount": 840000000, "market_cap": 240000000000},
            {"code": "600887", "name": "伊利股份", "pinyin": "yili gufen", "pinyin_short": "ylgf", "price": 32.80, "change": 0.65, "change_pct": 2.02, "volume": 18000000, "amount": 590000000, "market_cap": 210000000000},
            {"code": "000568", "name": "泸州老窖", "pinyin": "luzhou laojiao", "pinyin_short": "lzlj", "price": 178.50, "change": -2.80, "change_pct": -1.54, "volume": 8500000, "amount": 1520000000, "market_cap": 260000000000},
            {"code": "002594", "name": "比亚迪", "pinyin": "biyadi", "pinyin_short": "byd", "price": 245.60, "change": 8.90, "change_pct": 3.76, "volume": 12000000, "amount": 2950000000, "market_cap": 710000000000},
            {"code": "600276", "name": "恒瑞医药", "pinyin": "hengrui yiyao", "pinyin_short": "hryy", "price": 58.40, "change": -1.20, "change_pct": -2.01, "volume": 15000000, "amount": 880000000, "market_cap": 380000000000},
            {"code": "000063", "name": "中兴通讯", "pinyin": "zhongxing tongxun", "pinyin_short": "zxtx", "price": 28.75, "change": 0.95, "change_pct": 3.42, "volume": 42000000, "amount": 1210000000, "market_cap": 135000000000}
        ]

        # 清理搜索关键词
        query = str(query).strip().lower()
        if not query:
            return fallback_stocks[:limit]

        # 智能搜索匹配（支持拼音）
        results = []
        for stock in fallback_stocks:
            score = self._calculate_match_score(query, stock)
            if score > 0:
                stock_copy = stock.copy()
                stock_copy['match_score'] = score
                results.append(stock_copy)

        # 按匹配分数排序
        results.sort(key=lambda x: x['match_score'], reverse=True)

        # 移除匹配分数字段
        for result in results:
            result.pop('match_score', None)

        return results[:limit]

    def _calculate_match_score(self, query, stock):
        """计算搜索匹配分数，支持拼音搜索"""
        score = 0
        query_lower = query.lower()

        # 1. 股票代码匹配（最高优先级）
        if query_lower in stock['code'].lower():
            score += 100
        if stock['code'].lower().startswith(query_lower):
            score += 80

        # 2. 中文名称匹配（高优先级）
        if query in stock['name']:
            score += 90
        if stock['name'].startswith(query):
            score += 70

        # 3. 完整拼音匹配（中等优先级）
        if query_lower in stock['pinyin'].lower():
            score += 60
        if stock['pinyin'].lower().startswith(query_lower):
            score += 50

        # 4. 拼音首字母匹配（中等优先级）
        if query_lower in stock['pinyin_short'].lower():
            score += 40
        if stock['pinyin_short'].lower().startswith(query_lower):
            score += 30

        # 5. 模糊拼音匹配（处理输入法中间状态）
        if self._fuzzy_pinyin_match(query_lower, stock['pinyin'].lower()):
            score += 25

        # 6. 部分匹配加分
        for word in stock['pinyin'].lower().split():
            if word.startswith(query_lower):
                score += 15

        return score

    def _fuzzy_pinyin_match(self, query, pinyin):
        """模糊拼音匹配，处理输入法中间状态"""
        # 移除拼音中的空格和特殊字符
        pinyin_clean = pinyin.replace(' ', '').replace("'", '')
        query_clean = query.replace("'", '').replace(' ', '')

        # 检查是否为拼音的开始部分
        if pinyin_clean.startswith(query_clean) and len(query_clean) >= 2:
            return True

        # 检查每个拼音单词的开始部分
        for word in pinyin.split():
            word_clean = word.replace("'", '')
            if word_clean.startswith(query_clean) and len(query_clean) >= 2:
                return True

        return False

    def get_stock_detail(self, symbol):
        """
        获取股票详细信息

        Args:
            symbol: 股票代码

        Returns:
            dict: 股票详细信息
        """
        cache_key = f"stock_detail_{symbol}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            logger.info(f"📊 获取{symbol}详细信息...")

            # 获取个股信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)

            # 获取实时行情
            realtime_df = self.get_realtime_data()
            stock_realtime = None
            if realtime_df is not None and not realtime_df.empty:
                stock_data = realtime_df[realtime_df['代码'] == symbol]
                if not stock_data.empty:
                    stock_realtime = stock_data.iloc[0]

            # 组装详细信息
            detail = {
                'basic_info': {},
                'realtime_data': {},
                'financial_data': {}
            }

            # 基本信息
            if stock_info is not None and not stock_info.empty:
                info_dict = dict(zip(stock_info['item'], stock_info['value']))
                detail['basic_info'] = {
                    'code': symbol,
                    'name': info_dict.get('股票简称', ''),
                    'industry': info_dict.get('行业', ''),
                    'total_shares': info_dict.get('总股本', 0),
                    'float_shares': info_dict.get('流通股', 0),
                    'list_date': info_dict.get('上市时间', ''),
                    'market_cap': info_dict.get('总市值', 0),
                    'float_market_cap': info_dict.get('流通市值', 0)
                }

            # 实时数据
            if stock_realtime is not None:
                detail['realtime_data'] = {
                    'price': float(stock_realtime['最新价']) if pd.notna(stock_realtime['最新价']) else 0.0,
                    'change': float(stock_realtime['涨跌额']) if pd.notna(stock_realtime['涨跌额']) else 0.0,
                    'change_pct': float(stock_realtime['涨跌幅']) if pd.notna(stock_realtime['涨跌幅']) else 0.0,
                    'volume': float(stock_realtime['成交量']) if pd.notna(stock_realtime['成交量']) else 0.0,
                    'amount': float(stock_realtime['成交额']) if pd.notna(stock_realtime['成交额']) else 0.0,
                    'high': float(stock_realtime['最高']) if pd.notna(stock_realtime['最高']) else 0.0,
                    'low': float(stock_realtime['最低']) if pd.notna(stock_realtime['最低']) else 0.0,
                    'open': float(stock_realtime['今开']) if pd.notna(stock_realtime['今开']) else 0.0,
                    'pre_close': float(stock_realtime['昨收']) if pd.notna(stock_realtime['昨收']) else 0.0,
                    'turnover_rate': float(stock_realtime['换手率']) if pd.notna(stock_realtime['换手率']) else 0.0,
                    'pe_ratio': float(stock_realtime['市盈率-动态']) if pd.notna(stock_realtime['市盈率-动态']) else 0.0,
                    'pb_ratio': float(stock_realtime['市净率']) if pd.notna(stock_realtime['市净率']) else 0.0
                }

            self._save_to_cache(cache_key, detail)
            logger.info(f"✅ 成功获取{symbol}详细信息")
            return detail

        except Exception as e:
            logger.error(f"❌ 获取{symbol}详细信息失败: {e}")
            return None


# 初始化真实数据服务
if AKSHARE_AVAILABLE:
    real_data_service = RealDataService()
    logger.info("🚀 真实数据服务初始化完成")
else:
    real_data_service = None
    logger.error("❌ 真实数据服务不可用")




class DMCWebApp:
    """基于DMC的现代化Web应用"""

    def __init__(self):
        """初始化应用"""
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[
                # Google Fonts
                "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
            ],
            suppress_callback_exceptions=True,
            title="A股数据可视化平台 - 现代版"
        )

        # 添加自定义CSS样式
        self.app.index_string = '''
        <!DOCTYPE html>
        <html>
            <head>
                {%metas%}
                <title>{%title%}</title>
                {%favicon%}
                {%css%}
                <style>
                    :root {
                        --mantine-color-primary: #1976d2;
                        --mantine-color-primary-light: #42a5f5;
                        --mantine-color-primary-dark: #1565c0;
                        --navbar-height: 60px;
                        --sidebar-width: 280px;
                    }

                    body {
                        margin: 0;
                        padding: 0;
                        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        background-color: #f8f9fa;
                    }

                    .app-shell {
                        min-height: 100vh;
                    }

                    .navbar-brand {
                        font-weight: 700;
                        font-size: 1.25rem;
                        color: #1976d2;
                    }

                    .sidebar-nav-link {
                        border-radius: 8px;
                        margin: 2px 0;
                        transition: all 0.2s ease;
                    }

                    .sidebar-nav-link:hover {
                        background-color: rgba(25, 118, 210, 0.08);
                    }

                    .sidebar-nav-link.active {
                        background-color: #1976d2;
                        color: white;
                    }

                    .content-area {
                        padding: 24px;
                        background-color: #f8f9fa;
                        min-height: calc(100vh - 60px);
                    }

                    .status-indicator {
                        display: flex;
                        align-items: center;
                        gap: 8px;
                        padding: 4px 12px;
                        border-radius: 16px;
                        font-size: 0.875rem;
                        font-weight: 500;
                    }

                    .status-online {
                        background-color: #e8f5e8;
                        color: #2e7d32;
                    }

                    .status-offline {
                        background-color: #ffebee;
                        color: #c62828;
                    }
                </style>
            </head>
            <body>
                {%app_entry%}
                <footer>
                    {%config%}
                    {%scripts%}
                    {%renderer%}
                </footer>
            </body>
        </html>
        '''

        # 初始化组件
        self.layout_manager = DMCLayoutManager()
        self.components = DMCComponents()

        # 设置布局和回调
        self.setup_layout()
        self.setup_callbacks()

        # 注册主题回调
        dmc_theme_system.register_theme_callbacks(self.app)

        # 注册实时更新回调
        register_realtime_callbacks(self.app)

    def setup_layout(self):
        """设置应用布局"""
        self.app.layout = self.layout_manager.create_app_shell()

    def setup_callbacks(self):
        """设置回调函数"""

        @self.app.callback(
            [Output('page-content', 'children'),
             Output('global-error-count', 'data')],
            Input('url', 'pathname'),
            prevent_initial_call=False
        )
        @with_error_handling
        @performance_monitor()
        @cached(ttl=60)  # 页面缓存1分钟
        def display_page(pathname):
            """根据URL显示不同页面"""
            try:
                if pathname == '/market':
                    return self.create_dmc_market_page(), 0
                elif pathname == '/stock':
                    return self.create_dmc_stock_page(), 0
                elif pathname == '/sector':
                    return self.create_dmc_sector_page(), 0
                elif pathname == '/monitor':
                    return self.create_dmc_monitor_page(), 0
                elif pathname == '/system':
                    return self.create_dmc_system_page(), 0
                else:
                    return self.create_dmc_home_page(), 0
            except Exception as e:
                logger.error(f"页面加载失败: {e}")
                error_page = self.components.create_alert(
                    message=f"页面加载失败: {str(e)}",
                    title="错误",
                    type="error",
                    closable=True
                )
                return error_page, 1

        @self.app.callback(
            Output("network-status", "children"),
            Input("network-status-data", "data")
        )
        def update_network_status(status_data):
            """更新网络状态显示"""
            is_online = status_data.get("is_online", True)
            status = "online" if is_online else "offline"
            label = "网络正常" if is_online else "网络异常"
            return self.components.create_status_indicator(status, label)

        @self.app.callback(
            Output("cache-status", "children"),
            Input("cache-stats-interval", "n_intervals")
        )
        def update_cache_status(n_intervals):
            """更新缓存状态显示"""
            stats = global_cache.get_stats()
            hit_rate = stats.get("hit_rate", 0)

            if hit_rate >= 0.8:
                color = "green"
                status = "excellent"
            elif hit_rate >= 0.5:
                color = "yellow"
                status = "good"
            else:
                color = "red"
                status = "poor"

            return dmc.Badge(
                f"缓存: {hit_rate:.1%}",
                color=color,
                variant="light",
                size="sm",
                leftSection=DashIconify(icon="tabler:database", width=12)
            )

        # 导航链接激活状态回调
        @self.app.callback(
            [Output(f"nav-{page}", "active") for page in ["home", "market", "stock", "sector", "monitor", "system"]],
            Input("url", "pathname")
        )
        def update_nav_active(pathname):
            """更新导航链接激活状态"""
            active_states = [False] * 6

            if pathname == "/":
                active_states[0] = True  # home
            elif pathname == "/market":
                active_states[1] = True  # market
            elif pathname == "/stock":
                active_states[2] = True  # stock
            elif pathname == "/sector":
                active_states[3] = True  # sector
            elif pathname == "/monitor":
                active_states[4] = True  # monitor
            elif pathname == "/system":
                active_states[5] = True  # system

            return active_states

        # 市场页面数据更新回调
        @self.app.callback(
            Output("market-last-update", "children"),
            Input("market-update-interval", "n_intervals")
        )
        def update_market_timestamp(n_intervals):
            """更新市场数据时间戳"""
            from datetime import datetime
            current_time = datetime.now().strftime("%H:%M:%S")
            return f"最后更新: {current_time}"

        # 股票搜索结果展示回调
        @self.app.callback(
            [Output("search-results-container", "children"),
             Output("search-results-collapse", "opened")],
            [Input("stock-search-input", "value"),
             Input("hot-stocks-btn", "n_clicks")],
            prevent_initial_call=True
        )
        def update_search_results(search_value, hot_clicks):
            """实时更新搜索结果"""
            ctx = callback_context
            if not ctx.triggered:
                return [], False

            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

            # 热门股票按钮点击
            if trigger_id == "hot-stocks-btn" and hot_clicks:
                hot_stocks = [
                    {"code": "000001", "name": "平安银行", "price": 12.45, "change_pct": 1.88},
                    {"code": "600519", "name": "贵州茅台", "price": 1680.50, "change_pct": -1.48},
                    {"code": "000858", "name": "五粮液", "price": 145.80, "change_pct": 2.24},
                    {"code": "600036", "name": "招商银行", "price": 35.60, "change_pct": 3.49},
                    {"code": "000002", "name": "万科A", "price": 8.90, "change_pct": -1.66}
                ]
                return self._create_search_result_items(hot_stocks), True

            # 搜索输入变化
            if search_value and len(search_value.strip()) >= 1:
                if real_data_service:
                    try:
                        search_results = real_data_service.search_stocks(search_value, limit=8)
                        if search_results:
                            return self._create_search_result_items(search_results), True
                    except Exception as e:
                        logger.error(f"❌ 搜索失败: {e}")

                # 备选搜索逻辑
                stock_data = [
                    {"code": "000001", "name": "平安银行", "price": 12.45, "change_pct": 1.88},
                    {"code": "000002", "name": "万科A", "price": 8.90, "change_pct": -1.66},
                    {"code": "600036", "name": "招商银行", "price": 35.60, "change_pct": 3.49},
                    {"code": "600519", "name": "贵州茅台", "price": 1680.50, "change_pct": -1.48},
                    {"code": "000858", "name": "五粮液", "price": 145.80, "change_pct": 2.24}
                ]

                filtered_stocks = [
                    stock for stock in stock_data
                    if search_value.upper() in stock["code"] or search_value in stock["name"]
                ]

                if filtered_stocks:
                    return self._create_search_result_items(filtered_stocks), True

            return [], False

        # 股票选择回调
        @self.app.callback(
            [Output("selected-stock-store", "data"),
             Output("stock-name", "children"),
             Output("stock-code", "children"),
             Output("stock-industry", "children"),
             Output("stock-price", "children"),
             Output("stock-change", "children"),
             Output("stock-change-pct", "children"),
             Output("stock-open", "children"),
             Output("stock-high", "children"),
             Output("stock-low", "children"),
             Output("stock-volume", "children"),
             Output("search-results-collapse", "opened", allow_duplicate=True)],
            [Input({"type": "stock-result-item", "index": ALL}, "n_clicks")],
            [State({"type": "stock-result-item", "index": ALL}, "id")],
            prevent_initial_call=True
        )
        def select_stock(n_clicks_list, ids_list):
            """选择股票并更新详细信息"""
            if not any(n_clicks_list) or not ids_list:
                raise PreventUpdate

            # 找到被点击的股票
            clicked_index = None
            for i, clicks in enumerate(n_clicks_list):
                if clicks:
                    clicked_index = i
                    break

            if clicked_index is None:
                raise PreventUpdate

            stock_code = ids_list[clicked_index]["index"]

            # 备选数据
            stock_data = {
                "000001": {"name": "平安银行", "industry": "银行业", "price": 12.45, "change": 0.23, "change_pct": 1.88},
                "000002": {"name": "万科A", "industry": "房地产", "price": 8.90, "change": -0.15, "change_pct": -1.66},
                "600036": {"name": "招商银行", "industry": "银行业", "price": 35.60, "change": 1.20, "change_pct": 3.49},
                "600519": {"name": "贵州茅台", "industry": "白酒制造", "price": 1680.50, "change": -25.30, "change_pct": -1.48},
                "000858": {"name": "五粮液", "industry": "白酒制造", "price": 145.80, "change": 3.20, "change_pct": 2.24}
            }

            stock_info = stock_data.get(stock_code, stock_data["000001"])
            change_sign = "+" if stock_info["change"] >= 0 else ""
            change_pct_sign = "+" if stock_info["change_pct"] >= 0 else ""

            return (
                {"code": stock_code, "name": stock_info["name"]},
                stock_info["name"],
                stock_code,
                stock_info["industry"],
                f"{stock_info['price']:.2f}",
                f"{change_sign}{stock_info['change']:.2f}",
                f"({change_pct_sign}{stock_info['change_pct']:.2f}%)",
                f"{stock_info['price'] - 0.23:.2f}",  # 模拟开盘价
                f"{stock_info['price'] + 0.11:.2f}",  # 模拟最高价
                f"{stock_info['price'] - 0.27:.2f}",  # 模拟最低价
                "1.2亿",  # 模拟成交量
                False  # 关闭搜索结果
            )

        # 板块页面数据更新回调
        @self.app.callback(
            Output("sector-last-update", "children"),
            Input("sector-update-interval", "n_intervals")
        )
        def update_sector_timestamp(n_intervals):
            """更新板块数据时间戳"""
            from datetime import datetime
            current_time = datetime.now().strftime("%H:%M:%S")
            return f"最后更新: {current_time}"

        # 监控模块回调函数
        @self.app.callback(
            Output("monitor-alert-notification", "children"),
            Input("create-quick-alert-btn", "n_clicks"),
            [State("quick-stock-input", "value"),
             State("quick-alert-type", "value"),
             State("quick-condition-select", "value"),
             State("quick-value-input", "value")],
            prevent_initial_call=True
        )
        def create_quick_alert(n_clicks, stock_code, alert_type, condition, value):
            """创建快速预警"""
            if n_clicks and stock_code and alert_type and condition and value:
                try:
                    # 这里可以添加真实的预警创建逻辑
                    # 目前返回成功通知
                    return dmc.Notification(
                        title="预警创建成功",
                        message=f"已为 {stock_code} 创建 {alert_type} 预警",
                        color="green",
                        action="show",
                        autoClose=3000,
                        icon=DashIconify(icon="tabler:check")
                    )
                except Exception as e:
                    return dmc.Notification(
                        title="预警创建失败",
                        message=f"错误: {str(e)}",
                        color="red",
                        action="show",
                        autoClose=5000,
                        icon=DashIconify(icon="tabler:x")
                    )
            return None

        @self.app.callback(
            Output("monitor-stats-update", "children"),
            Input("monitor-stats-interval", "n_intervals")
        )
        def update_monitor_stats(n_intervals):
            """更新监控统计数据"""
            # 这里可以添加真实的统计数据更新逻辑
            # 目前返回当前时间作为更新标识
            from datetime import datetime
            return f"统计更新: {datetime.now().strftime('%H:%M:%S')}"

    def create_dmc_home_page(self):
        """创建DMC风格的首页"""
        return dmc.Container(
            size="xl",
            children=[
                # 页面标题
                dmc.Stack(
                    gap="xl",
                    children=[
                        # 欢迎区域
                        dmc.Paper(
                            children=[
                                dmc.Stack(
                                    gap="md",
                                    children=[
                                        dmc.Group(
                                            children=[
                                                DashIconify(icon="tabler:chart-line", width=40, color="#1976d2"),
                                                dmc.Stack(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Title("A股数据可视化平台", order=1),
                                                        dmc.Text("现代化的股票数据分析和可视化平台", size="lg", c="dimmed")
                                                    ]
                                                )
                                            ]
                                        ),
                                        dmc.Divider(),
                                        dmc.SimpleGrid(
                                            cols={"base": 1, "sm": 2, "lg": 4},
                                            children=[
                                                self.components.create_metric_card(
                                                    title="实时数据",
                                                    value="99.9%",
                                                    subtitle="数据准确率",
                                                    icon="tabler:database",
                                                    color="blue"
                                                ),
                                                self.components.create_metric_card(
                                                    title="响应时间",
                                                    value="<100ms",
                                                    subtitle="平均响应",
                                                    icon="tabler:clock",
                                                    color="green"
                                                ),
                                                self.components.create_metric_card(
                                                    title="系统状态",
                                                    value="正常",
                                                    subtitle="运行稳定",
                                                    icon="tabler:server",
                                                    color="green"
                                                ),
                                                self.components.create_metric_card(
                                                    title="用户体验",
                                                    value="优秀",
                                                    subtitle="现代化界面",
                                                    icon="tabler:star",
                                                    color="yellow"
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ],
                            p="xl",
                            radius="lg",
                            withBorder=True,
                            shadow="sm"
                        ),

                        # 功能特性
                        dmc.SimpleGrid(
                            cols={"base": 1, "md": 2},
                            children=[
                                dmc.Card(
                                    children=[
                                        dmc.Stack(
                                            gap="md",
                                            children=[
                                                dmc.Group(
                                                    children=[
                                                        DashIconify(icon="tabler:trending-up", width=24, color="#1976d2"),
                                                        dmc.Title("实时市场数据", order=3)
                                                    ]
                                                ),
                                                dmc.Text("获取实时的A股市场数据，包括股价、成交量、涨跌幅等关键指标", c="dimmed"),
                                                dmc.Anchor(
                                                    dmc.Button(
                                                        "查看市场",
                                                        leftSection=DashIconify(icon="tabler:arrow-right", width=16),
                                                        variant="light"
                                                    ),
                                                    href="/market"
                                                )
                                            ]
                                        )
                                    ],
                                    withBorder=True,
                                    shadow="sm",
                                    radius="md",
                                    p="lg"
                                ),
                                dmc.Card(
                                    children=[
                                        dmc.Stack(
                                            gap="md",
                                            children=[
                                                dmc.Group(
                                                    children=[
                                                        DashIconify(icon="tabler:chart-bar", width=24, color="#1976d2"),
                                                        dmc.Title("技术分析", order=3)
                                                    ]
                                                ),
                                                dmc.Text("专业的技术指标分析，支持多种图表类型和自定义指标", c="dimmed"),
                                                dmc.Anchor(
                                                    dmc.Button(
                                                        "技术分析",
                                                        leftSection=DashIconify(icon="tabler:arrow-right", width=16),
                                                        variant="light"
                                                    ),
                                                    href="/stock"
                                                )
                                            ]
                                        )
                                    ],
                                    withBorder=True,
                                    shadow="sm",
                                    radius="md",
                                    p="lg"
                                )
                            ]
                        )
                    ]
                )
            ]
        )

    def create_dmc_market_page(self):
        """创建DMC风格的市场页面"""
        return dmc.Container(
            size="xl",
            children=[
                dmc.Stack(
                    gap="lg",
                    children=[
                        # 页面标题和控制区域
                        dmc.Paper(
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    align="center",
                                    children=[
                                        dmc.Group(
                                            children=[
                                                DashIconify(icon="tabler:chart-line", width=32, color="#1976d2"),
                                                dmc.Stack(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Title("市场概览", order=2),
                                                        dmc.Text("实时监控A股市场动态和主要指数表现", size="sm", c="dimmed")
                                                    ]
                                                )
                                            ]
                                        ),
                                        dmc.Group(
                                            children=[
                                                dmc.Badge(
                                                    "实时数据",
                                                    color="green",
                                                    variant="light",
                                                    leftSection=DashIconify(icon="tabler:live-photo", width=12)
                                                ),
                                                dmc.Text(
                                                    id="market-last-update",
                                                    children="最后更新: 未更新",
                                                    size="sm",
                                                    c="dimmed"
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ],
                            p="lg",
                            radius="md",
                            withBorder=True,
                            shadow="sm"
                        ),

                        # 主要指数卡片
                        self.create_indices_overview(),

                        # 图表和分析区域
                        dmc.SimpleGrid(
                            cols={"base": 1, "lg": 2},
                            children=[
                                # 指数走势图
                                self.create_indices_chart(),
                                # 市场情绪分析
                                self.create_market_sentiment()
                            ]
                        ),

                        # 热门板块
                        self.create_hot_sectors(),

                        # 隐藏的更新组件
                        html.Div([
                            dcc.Interval(
                                id="market-update-interval",
                                interval=30000,  # 30秒更新一次
                                n_intervals=0
                            ),
                            dcc.Store(id="market-data-store", data={})
                        ], style={"display": "none"})
                    ]
                )
            ]
        )

    def create_indices_overview(self):
        """创建主要指数概览 - 使用真实数据"""
        # 获取真实指数数据
        indices_data = []
        if real_data_service:
            try:
                index_df = real_data_service.get_index_data()
                if index_df is not None and not index_df.empty:
                    # 筛选主要指数
                    major_indices = ["上证指数", "深证成指", "创业板指", "科创50"]
                    for index_name in major_indices:
                        index_row = index_df[index_df['名称'].str.contains(index_name, na=False)]
                        if not index_row.empty:
                            row = index_row.iloc[0]
                            indices_data.append({
                                "name": row['名称'],
                                "value": float(row['最新价']) if pd.notna(row['最新价']) else 0.0,
                                "change": float(row['涨跌额']) if pd.notna(row['涨跌额']) else 0.0,
                                "change_pct": float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0.0
                            })
                        else:
                            # 如果找不到该指数，使用默认值
                            default_values = {
                                "上证指数": {"value": 3200.45, "change": 15.23, "change_pct": 0.48},
                                "深证成指": {"value": 12500.67, "change": -8.45, "change_pct": -0.07},
                                "创业板指": {"value": 2800.12, "change": 25.67, "change_pct": 0.93},
                                "科创50": {"value": 1150.89, "change": 12.34, "change_pct": 0.11}
                            }
                            if index_name in default_values:
                                data = default_values[index_name]
                                indices_data.append({
                                    "name": index_name,
                                    "value": data["value"],
                                    "change": data["change"],
                                    "change_pct": data["change_pct"]
                                })
                else:
                    logger.warning("⚠️ 指数数据为空，使用默认数据")
                    raise Exception("指数数据为空")
            except Exception as e:
                logger.error(f"❌ 获取真实指数数据失败: {e}")
                # 使用默认数据作为备选
                indices_data = [
                    {"name": "上证指数", "value": 3200.45, "change": 15.23, "change_pct": 0.48},
                    {"name": "深证成指", "value": 12500.67, "change": -8.45, "change_pct": -0.07},
                    {"name": "创业板指", "value": 2800.12, "change": 25.67, "change_pct": 0.93},
                    {"name": "科创50", "value": 1150.89, "change": 12.34, "change_pct": 0.11}
                ]
        else:
            # 如果真实数据服务不可用，使用默认数据
            indices_data = [
                {"name": "上证指数", "value": 3200.45, "change": 15.23, "change_pct": 0.48},
                {"name": "深证成指", "value": 12500.67, "change": -8.45, "change_pct": -0.07},
                {"name": "创业板指", "value": 2800.12, "change": 25.67, "change_pct": 0.93},
                {"name": "科创50", "value": 1150.89, "change": 12.34, "change_pct": 0.11}
            ]

        cards = []
        for index in indices_data:
            color = "green" if index["change"] >= 0 else "red"
            icon = "tabler:trending-up" if index["change"] >= 0 else "tabler:trending-down"

            cards.append(
                dmc.Card(
                    children=[
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    children=[
                                        dmc.Text(index["name"], size="sm", c="dimmed", fw=500),
                                        DashIconify(icon=icon, width=16, color=color)
                                    ]
                                ),
                                dmc.Text(f"{index['value']:.2f}", size="xl", fw=700),
                                dmc.Group(
                                    gap="xs",
                                    children=[
                                        dmc.Text(
                                            f"{index['change']:+.2f}",
                                            size="sm",
                                            c=color,
                                            fw=600
                                        ),
                                        dmc.Text(
                                            f"({index['change_pct']:+.2f}%)",
                                            size="sm",
                                            c=color,
                                            fw=600
                                        )
                                    ]
                                )
                            ]
                        )
                    ],
                    withBorder=True,
                    shadow="sm",
                    radius="md",
                    p="md"
                )
            )

        return dmc.Stack(
            gap="md",
            children=[
                dmc.Group(
                    children=[
                        DashIconify(icon="tabler:dashboard", width=20, color="#1976d2"),
                        dmc.Title("主要指数", order=3)
                    ]
                ),
                dmc.SimpleGrid(
                    cols={"base": 1, "sm": 2, "lg": 4},
                    children=cards
                )
            ]
        )

    def create_indices_chart(self):
        """创建指数走势图 - 使用真实数据"""
        # 获取上证指数真实历史数据
        dates = []
        prices = []

        if real_data_service:
            try:
                # 获取上证指数历史数据
                hist_data = real_data_service.get_stock_history("000001", days=60)  # 获取60天数据
                if hist_data is not None and not hist_data.empty:
                    dates = hist_data['日期'].tolist()
                    prices = hist_data['收盘'].tolist()
                    logger.info(f"✅ 成功获取上证指数{len(dates)}天历史数据")
                else:
                    raise Exception("历史数据为空")
            except Exception as e:
                logger.error(f"❌ 获取真实历史数据失败: {e}")
                # 使用模拟数据作为备选
                dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
                np.random.seed(42)
                base_price = 3200
                returns = np.random.normal(0, 0.02, len(dates))
                prices = [base_price]
                for ret in returns[1:]:
                    prices.append(prices[-1] * (1 + ret))
        else:
            # 如果真实数据服务不可用，使用模拟数据
            dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
            np.random.seed(42)
            base_price = 3200
            returns = np.random.normal(0, 0.02, len(dates))
            prices = [base_price]
            for ret in returns[1:]:
                prices.append(prices[-1] * (1 + ret))

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates,
            y=prices,
            mode='lines',
            name='上证指数',
            line=dict(color='#1976d2', width=2),
            fill='tonexty',
            fillcolor='rgba(25, 118, 210, 0.1)'
        ))

        fig.update_layout(
            title={
                'text': "上证指数走势图",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': '#1976d2'}
            },
            xaxis_title="日期",
            yaxis_title="指数点位",
            height=350,
            showlegend=False,
            hovermode='x unified',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True
            ),
            yaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True
            )
        )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:chart-area", width=20, color="#1976d2"),
                                dmc.Title("指数走势", order=4)
                            ]
                        ),
                        dcc.Graph(
                            figure=fig,
                            config={'displayModeBar': False},
                            style={'height': '350px'}
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_market_sentiment(self):
        """创建市场情绪分析 - 使用真实数据"""
        # 获取真实市场情绪数据
        sentiment_data = []
        if real_data_service:
            try:
                realtime_df = real_data_service.get_realtime_data()
                if realtime_df is not None and not realtime_df.empty:
                    # 计算市场情绪统计
                    total_stocks = len(realtime_df)
                    rising_stocks = len(realtime_df[realtime_df['涨跌幅'] > 0])
                    falling_stocks = len(realtime_df[realtime_df['涨跌幅'] < 0])
                    unchanged_stocks = len(realtime_df[realtime_df['涨跌幅'] == 0])
                    limit_up = len(realtime_df[realtime_df['涨跌幅'] >= 9.9])
                    limit_down = len(realtime_df[realtime_df['涨跌幅'] <= -9.9])

                    sentiment_data = [
                        {"label": "涨停股票", "value": limit_up, "color": "red"},
                        {"label": "跌停股票", "value": limit_down, "color": "green"},
                        {"label": "上涨股票", "value": rising_stocks, "color": "green"},
                        {"label": "下跌股票", "value": falling_stocks, "color": "red"},
                        {"label": "平盘股票", "value": unchanged_stocks, "color": "gray"}
                    ]
                    logger.info(f"✅ 成功计算市场情绪数据: 总股票{total_stocks}只")
                else:
                    raise Exception("实时数据为空")
            except Exception as e:
                logger.error(f"❌ 获取真实市场情绪数据失败: {e}")
                # 使用默认数据作为备选
                sentiment_data = [
                    {"label": "涨停股票", "value": 45, "color": "red"},
                    {"label": "跌停股票", "value": 12, "color": "green"},
                    {"label": "上涨股票", "value": 2156, "color": "green"},
                    {"label": "下跌股票", "value": 1834, "color": "red"},
                    {"label": "平盘股票", "value": 234, "color": "gray"}
                ]
        else:
            # 如果真实数据服务不可用，使用默认数据
            sentiment_data = [
                {"label": "涨停股票", "value": 45, "color": "red"},
                {"label": "跌停股票", "value": 12, "color": "green"},
                {"label": "上涨股票", "value": 2156, "color": "green"},
                {"label": "下跌股票", "value": 1834, "color": "red"},
                {"label": "平盘股票", "value": 234, "color": "gray"}
            ]

        sentiment_items = []
        for item in sentiment_data:
            sentiment_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Group(
                            gap="xs",
                            children=[
                                dmc.ThemeIcon(
                                    DashIconify(icon="tabler:circle-filled", width=8),
                                    color=item["color"],
                                    variant="light",
                                    size="sm"
                                ),
                                dmc.Text(item["label"], size="sm")
                            ]
                        ),
                        dmc.Text(
                            str(item["value"]),
                            size="sm",
                            fw=600,
                            c=item["color"]
                        )
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:heart-rate-monitor", width=20, color="#1976d2"),
                                dmc.Title("市场情绪", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=sentiment_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_hot_sectors(self):
        """创建热门板块"""
        sectors_data = [
            {"name": "新能源", "stocks_count": 156, "change_pct": 3.45, "trend": "up"},
            {"name": "人工智能", "stocks_count": 89, "change_pct": 2.87, "trend": "up"},
            {"name": "生物医药", "stocks_count": 234, "change_pct": 1.23, "trend": "up"},
            {"name": "半导体", "stocks_count": 67, "change_pct": 0.98, "trend": "up"},
            {"name": "新材料", "stocks_count": 123, "change_pct": -0.45, "trend": "down"},
            {"name": "军工", "stocks_count": 78, "change_pct": -1.23, "trend": "down"}
        ]

        sector_cards = []
        for sector in sectors_data:
            color = "green" if sector["change_pct"] >= 0 else "red"
            icon = "tabler:trending-up" if sector["change_pct"] >= 0 else "tabler:trending-down"

            sector_cards.append(
                dmc.Card(
                    children=[
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    align="center",
                                    children=[
                                        dmc.Stack(
                                            gap="xs",
                                            children=[
                                                dmc.Text(sector["name"], fw=600, size="sm"),
                                                dmc.Text(f"{sector['stocks_count']}只股票", size="xs", c="dimmed")
                                            ]
                                        ),
                                        dmc.Group(
                                            gap="xs",
                                            children=[
                                                DashIconify(icon=icon, width=14, color=color),
                                                dmc.Text(
                                                    f"{sector['change_pct']:+.2f}%",
                                                    size="sm",
                                                    fw=600,
                                                    c=color
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ]
                        )
                    ],
                    withBorder=True,
                    shadow="xs",
                    radius="sm",
                    p="sm"
                )
            )

        return dmc.Stack(
            gap="md",
            children=[
                dmc.Group(
                    children=[
                        DashIconify(icon="tabler:flame", width=20, color="#1976d2"),
                        dmc.Title("热门板块", order=3)
                    ]
                ),
                dmc.SimpleGrid(
                    cols={"base": 1, "sm": 2, "lg": 3},
                    children=sector_cards
                )
            ]
        )

    def create_stock_info_card(self):
        """创建股票基本信息卡片"""
        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Group(
                                    children=[
                                        DashIconify(icon="tabler:building-bank", width=24, color="#1976d2"),
                                        dmc.Stack(
                                            gap="xs",
                                            children=[
                                                dmc.Group(
                                                    children=[
                                                        dmc.Title(
                                                            id="stock-name",
                                                            children="平安银行",
                                                            order=3
                                                        ),
                                                        dmc.Badge(
                                                            id="stock-code",
                                                            children="000001",
                                                            color="blue",
                                                            variant="light"
                                                        )
                                                    ]
                                                ),
                                                dmc.Text(
                                                    id="stock-industry",
                                                    children="银行业",
                                                    size="sm",
                                                    c="dimmed"
                                                )
                                            ]
                                        )
                                    ]
                                ),
                                dmc.Group(
                                    children=[
                                        dmc.Stack(
                                            gap="xs",
                                            align="end",
                                            children=[
                                                dmc.Text(
                                                    id="stock-price",
                                                    children="12.45",
                                                    size="xl",
                                                    fw=700,
                                                    c="green"
                                                ),
                                                dmc.Group(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Text(
                                                            id="stock-change",
                                                            children="+0.23",
                                                            size="sm",
                                                            c="green",
                                                            fw=600
                                                        ),
                                                        dmc.Text(
                                                            id="stock-change-pct",
                                                            children="(+1.88%)",
                                                            size="sm",
                                                            c="green",
                                                            fw=600
                                                        )
                                                    ]
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ]
                        ),
                        dmc.Divider(),
                        dmc.SimpleGrid(
                            cols=4,
                            children=[
                                dmc.Stack(
                                    gap="xs",
                                    align="center",
                                    children=[
                                        dmc.Text("开盘", size="xs", c="dimmed"),
                                        dmc.Text(id="stock-open", children="12.22", size="sm", fw=600)
                                    ]
                                ),
                                dmc.Stack(
                                    gap="xs",
                                    align="center",
                                    children=[
                                        dmc.Text("最高", size="xs", c="dimmed"),
                                        dmc.Text(id="stock-high", children="12.56", size="sm", fw=600, c="red")
                                    ]
                                ),
                                dmc.Stack(
                                    gap="xs",
                                    align="center",
                                    children=[
                                        dmc.Text("最低", size="xs", c="dimmed"),
                                        dmc.Text(id="stock-low", children="12.18", size="sm", fw=600, c="green")
                                    ]
                                ),
                                dmc.Stack(
                                    gap="xs",
                                    align="center",
                                    children=[
                                        dmc.Text("成交量", size="xs", c="dimmed"),
                                        dmc.Text(id="stock-volume", children="1.2亿", size="sm", fw=600)
                                    ]
                                )
                            ]
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_candlestick_chart(self):
        """创建K线图 - 使用真实数据"""
        # 获取真实K线数据
        df = None
        if real_data_service:
            try:
                # 获取平安银行的真实历史数据
                hist_data = real_data_service.get_stock_history("000001", days=60)
                if hist_data is not None and not hist_data.empty:
                    # 重命名列以匹配K线图需要的格式
                    df = hist_data.copy()
                    df = df.rename(columns={
                        '日期': 'date',
                        '开盘': 'open',
                        '最高': 'high',
                        '最低': 'low',
                        '收盘': 'close',
                        '成交量': 'volume'
                    })
                    logger.info(f"✅ 成功获取K线数据{len(df)}条")
                else:
                    raise Exception("K线数据为空")
            except Exception as e:
                logger.error(f"❌ 获取真实K线数据失败: {e}")
                df = None

        # 如果真实数据获取失败，使用模拟数据作为备选
        if df is None:
            dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
            np.random.seed(42)

            # 生成OHLC数据
            base_price = 12.0
            prices = []
            current_price = base_price

            for i in range(min(60, len(dates))):  # 只生成60天数据
                # 生成开盘价
                open_price = current_price + np.random.normal(0, 0.1)

                # 生成最高价和最低价
                high_price = open_price + abs(np.random.normal(0, 0.2))
                low_price = open_price - abs(np.random.normal(0, 0.2))

                # 生成收盘价
                close_price = open_price + np.random.normal(0, 0.15)
                close_price = max(low_price, min(high_price, close_price))

                prices.append({
                    'date': dates[i],
                    'open': round(open_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'close': round(close_price, 2),
                    'volume': np.random.randint(50000, 200000)
                })

                current_price = close_price

            df = pd.DataFrame(prices)

        # 创建K线图
        fig = go.Figure()

        fig.add_trace(go.Candlestick(
            x=df['date'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name="K线",
            increasing_line_color='red',
            decreasing_line_color='green'
        ))

        fig.update_layout(
            title={
                'text': "股价走势图 (K线)",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': '#1976d2'}
            },
            xaxis_title="日期",
            yaxis_title="价格 (元)",
            height=400,
            showlegend=False,
            hovermode='x unified',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True,
                rangeslider=dict(visible=False)
            ),
            yaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True
            )
        )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:chart-candlestick", width=20, color="#1976d2"),
                                dmc.Title("技术分析", order=4)
                            ]
                        ),
                        dcc.Graph(
                            id="candlestick-chart",
                            figure=fig,
                            config={'displayModeBar': True},
                            style={'height': '400px'}
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_technical_indicators(self):
        """创建技术指标"""
        indicators_data = [
            {"name": "RSI (14)", "value": 65.2, "signal": "中性", "color": "yellow"},
            {"name": "MACD", "value": 0.15, "signal": "买入", "color": "green"},
            {"name": "KDJ", "value": "72,68,75", "signal": "超买", "color": "red"},
            {"name": "BOLL", "value": "上轨", "signal": "压力", "color": "orange"},
            {"name": "MA5", "value": 12.35, "signal": "支撑", "color": "blue"},
            {"name": "MA20", "value": 12.18, "signal": "支撑", "color": "blue"},
            {"name": "成交量", "value": "放量", "signal": "活跃", "color": "green"},
            {"name": "换手率", "value": "2.3%", "signal": "正常", "color": "gray"}
        ]

        indicator_items = []
        for indicator in indicators_data:
            indicator_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Group(
                            gap="xs",
                            children=[
                                dmc.Text(indicator["name"], size="sm", fw=500),
                                dmc.Text(str(indicator["value"]), size="sm", c="dimmed")
                            ]
                        ),
                        dmc.Badge(
                            indicator["signal"],
                            color=indicator["color"],
                            variant="light",
                            size="sm"
                        )
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:chart-line", width=20, color="#1976d2"),
                                dmc.Title("技术指标", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=indicator_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_financial_metrics(self):
        """创建财务指标"""
        financial_data = [
            {"name": "市盈率", "value": "8.5", "unit": "倍"},
            {"name": "市净率", "value": "0.85", "unit": "倍"},
            {"name": "净资产收益率", "value": "12.3", "unit": "%"},
            {"name": "毛利率", "value": "45.6", "unit": "%"},
            {"name": "资产负债率", "value": "65.2", "unit": "%"},
            {"name": "流动比率", "value": "1.25", "unit": "倍"}
        ]

        financial_items = []
        for item in financial_data:
            financial_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text(item["name"], size="sm"),
                        dmc.Text(f"{item['value']}{item['unit']}", size="sm", fw=600, c="blue")
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:calculator", width=20, color="#1976d2"),
                                dmc.Title("财务指标", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=financial_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_money_flow(self):
        """创建资金流向"""
        flow_data = [
            {"name": "主力净流入", "value": "+2.3亿", "color": "red"},
            {"name": "超大单", "value": "+1.5亿", "color": "red"},
            {"name": "大单", "value": "+0.8亿", "color": "red"},
            {"name": "中单", "value": "-0.5亿", "color": "green"},
            {"name": "小单", "value": "-1.8亿", "color": "green"}
        ]

        flow_items = []
        for item in flow_data:
            flow_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text(item["name"], size="sm"),
                        dmc.Text(item["value"], size="sm", fw=600, c=item["color"])
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:trending-up", width=20, color="#1976d2"),
                                dmc.Title("资金流向", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=flow_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_sector_overview(self):
        """创建板块概览统计"""
        overview_data = [
            {"title": "上涨板块", "value": "156", "change": "+12", "color": "red", "icon": "tabler:trending-up"},
            {"title": "下跌板块", "value": "89", "change": "-8", "color": "green", "icon": "tabler:trending-down"},
            {"title": "平盘板块", "value": "23", "change": "0", "color": "gray", "icon": "tabler:minus"},
            {"title": "涨停板块", "value": "8", "change": "+3", "color": "red", "icon": "tabler:arrow-up-circle"},
            {"title": "跌停板块", "value": "2", "change": "-1", "color": "green", "icon": "tabler:arrow-down-circle"},
            {"title": "活跃板块", "value": "45", "change": "+5", "color": "blue", "icon": "tabler:activity"}
        ]

        overview_cards = []
        for item in overview_data:
            overview_cards.append(
                dmc.Card(
                    children=[
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Stack(
                                    gap="xs",
                                    children=[
                                        dmc.Text(item["title"], size="sm", c="dimmed"),
                                        dmc.Text(item["value"], size="xl", fw=700),
                                        dmc.Group(
                                            gap="xs",
                                            children=[
                                                dmc.Text("较昨日", size="xs", c="dimmed"),
                                                dmc.Text(item["change"], size="sm", c=item["color"], fw=600)
                                            ]
                                        )
                                    ]
                                ),
                                DashIconify(icon=item["icon"], width=32, color=item["color"])
                            ]
                        )
                    ],
                    withBorder=True,
                    shadow="sm",
                    radius="md",
                    p="md"
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:chart-bar", width=20, color="#1976d2"),
                                dmc.Title("板块概览", order=4)
                            ]
                        ),
                        dmc.SimpleGrid(
                            cols={"base": 2, "sm": 3, "lg": 6},
                            children=overview_cards
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_sector_ranking(self):
        """创建板块涨跌排行"""
        ranking_data = [
            {"rank": 1, "name": "新能源汽车", "change": "+8.56%", "stocks": 156, "color": "red"},
            {"rank": 2, "name": "人工智能", "change": "+6.23%", "stocks": 89, "color": "red"},
            {"rank": 3, "name": "半导体", "change": "+5.78%", "stocks": 234, "color": "red"},
            {"rank": 4, "name": "生物医药", "change": "+4.12%", "stocks": 178, "color": "red"},
            {"rank": 5, "name": "新材料", "change": "+3.45%", "stocks": 123, "color": "red"},
            {"rank": 6, "name": "5G通信", "change": "+2.89%", "stocks": 67, "color": "red"},
            {"rank": 7, "name": "军工", "change": "+1.56%", "stocks": 98, "color": "red"},
            {"rank": 8, "name": "光伏", "change": "+0.78%", "stocks": 145, "color": "red"},
            {"rank": 9, "name": "锂电池", "change": "-1.23%", "stocks": 87, "color": "green"},
            {"rank": 10, "name": "房地产", "change": "-2.45%", "stocks": 156, "color": "green"}
        ]

        ranking_items = []
        for item in ranking_data:
            ranking_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Group(
                            gap="md",
                            children=[
                                dmc.Badge(
                                    str(item["rank"]),
                                    color="blue" if item["rank"] <= 3 else "gray",
                                    variant="filled" if item["rank"] <= 3 else "light",
                                    size="lg"
                                ),
                                dmc.Stack(
                                    gap="xs",
                                    children=[
                                        dmc.Text(item["name"], size="sm", fw=600),
                                        dmc.Text(f"{item['stocks']}只股票", size="xs", c="dimmed")
                                    ]
                                )
                            ]
                        ),
                        dmc.Text(item["change"], size="sm", fw=700, c=item["color"])
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:trophy", width=20, color="#1976d2"),
                                dmc.Title("板块涨跌排行", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=ranking_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_sector_money_flow(self):
        """创建板块资金流向"""
        money_flow_data = [
            {"name": "新能源汽车", "inflow": "+15.6亿", "outflow": "-8.2亿", "net": "+7.4亿", "color": "red"},
            {"name": "人工智能", "inflow": "+12.3亿", "outflow": "-6.8亿", "net": "+5.5亿", "color": "red"},
            {"name": "半导体", "inflow": "+10.8亿", "outflow": "-7.2亿", "net": "+3.6亿", "color": "red"},
            {"name": "生物医药", "inflow": "+8.9亿", "outflow": "-5.4亿", "net": "+3.5亿", "color": "red"},
            {"name": "新材料", "inflow": "+7.2亿", "outflow": "-4.8亿", "net": "+2.4亿", "color": "red"},
            {"name": "5G通信", "inflow": "+6.5亿", "outflow": "-8.9亿", "net": "-2.4亿", "color": "green"},
            {"name": "军工", "inflow": "+5.8亿", "outflow": "-9.2亿", "net": "-3.4亿", "color": "green"},
            {"name": "光伏", "inflow": "+4.2亿", "outflow": "-8.6亿", "net": "-4.4亿", "color": "green"},
            {"name": "锂电池", "inflow": "+3.8亿", "outflow": "-9.8亿", "net": "-6.0亿", "color": "green"},
            {"name": "房地产", "inflow": "+2.1亿", "outflow": "-12.5亿", "net": "-10.4亿", "color": "green"}
        ]

        flow_items = []
        for item in money_flow_data:
            flow_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text(item["name"], size="sm", fw=500),
                        dmc.Group(
                            gap="xs",
                            children=[
                                dmc.Text(item["inflow"], size="xs", c="red"),
                                dmc.Text(item["outflow"], size="xs", c="green"),
                                dmc.Text(item["net"], size="sm", fw=600, c=item["color"])
                            ]
                        )
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:cash", width=20, color="#1976d2"),
                                dmc.Title("板块资金流向", order=4)
                            ]
                        ),
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text("板块名称", size="xs", c="dimmed", fw=600),
                                dmc.Group(
                                    gap="md",
                                    children=[
                                        dmc.Text("流入", size="xs", c="dimmed", fw=600),
                                        dmc.Text("流出", size="xs", c="dimmed", fw=600),
                                        dmc.Text("净流入", size="xs", c="dimmed", fw=600)
                                    ]
                                )
                            ]
                        ),
                        dmc.Divider(),
                        dmc.Stack(gap="sm", children=flow_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_hot_sectors_detail(self):
        """创建热门板块详情"""
        import plotly.graph_objects as go
        import numpy as np

        # 生成模拟板块表现数据
        sectors = ['新能源汽车', '人工智能', '半导体', '生物医药', '新材料', '5G通信']
        performance = [8.56, 6.23, 5.78, 4.12, 3.45, 2.89]
        colors = ['#ff4757', '#ff6b81', '#ff7675', '#fd79a8', '#fdcb6e', '#6c5ce7']

        # 创建柱状图
        fig = go.Figure(data=[
            go.Bar(
                x=sectors,
                y=performance,
                marker_color=colors,
                text=[f'+{p}%' for p in performance],
                textposition='auto',
            )
        ])

        fig.update_layout(
            title={
                'text': "热门板块涨幅排行",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 16, 'color': '#1976d2'}
            },
            xaxis_title="板块名称",
            yaxis_title="涨幅 (%)",
            height=400,
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True
            ),
            yaxis=dict(
                gridcolor='rgba(128,128,128,0.2)',
                showgrid=True
            )
        )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:chart-histogram", width=20, color="#1976d2"),
                                dmc.Title("热门板块表现", order=4)
                            ]
                        ),
                        dcc.Graph(
                            id="sector-performance-chart",
                            figure=fig,
                            config={'displayModeBar': True},
                            style={'height': '400px'}
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_sector_stocks(self):
        """创建板块成分股"""
        stocks_data = [
            {"code": "300750", "name": "宁德时代", "price": "168.50", "change": "+8.56%", "volume": "2.5亿", "color": "red"},
            {"code": "002594", "name": "比亚迪", "price": "245.80", "change": "+7.23%", "volume": "3.2亿", "color": "red"},
            {"code": "300014", "name": "亿纬锂能", "price": "89.60", "change": "+6.78%", "volume": "1.8亿", "color": "red"},
            {"code": "002460", "name": "赣锋锂业", "price": "78.90", "change": "+5.45%", "volume": "2.1亿", "color": "red"},
            {"code": "300073", "name": "当升科技", "price": "56.30", "change": "+4.89%", "volume": "1.2亿", "color": "red"},
            {"code": "002812", "name": "恩捷股份", "price": "123.40", "change": "+4.12%", "volume": "1.5亿", "color": "red"},
            {"code": "300207", "name": "欣旺达", "price": "34.20", "change": "+3.67%", "volume": "0.9亿", "color": "red"},
            {"code": "002709", "name": "天赐材料", "price": "67.80", "change": "+2.89%", "volume": "1.1亿", "color": "red"},
            {"code": "300438", "name": "鹏辉能源", "price": "45.60", "change": "-1.23%", "volume": "0.8亿", "color": "green"},
            {"code": "002074", "name": "国轩高科", "price": "28.90", "change": "-2.45%", "volume": "1.3亿", "color": "green"}
        ]

        stock_items = []
        for i, stock in enumerate(stocks_data):
            stock_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Group(
                            gap="md",
                            children=[
                                dmc.Badge(
                                    str(i + 1),
                                    color="blue" if i < 3 else "gray",
                                    variant="filled" if i < 3 else "light",
                                    size="sm"
                                ),
                                dmc.Stack(
                                    gap="xs",
                                    children=[
                                        dmc.Group(
                                            gap="xs",
                                            children=[
                                                dmc.Text(stock["name"], size="sm", fw=600),
                                                dmc.Badge(stock["code"], color="gray", variant="light", size="xs")
                                            ]
                                        ),
                                        dmc.Text(f"成交量: {stock['volume']}", size="xs", c="dimmed")
                                    ]
                                )
                            ]
                        ),
                        dmc.Stack(
                            gap="xs",
                            align="end",
                            children=[
                                dmc.Text(f"¥{stock['price']}", size="sm", fw=600),
                                dmc.Text(stock["change"], size="sm", fw=600, c=stock["color"])
                            ]
                        )
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Group(
                                    children=[
                                        DashIconify(icon="tabler:list-details", width=20, color="#1976d2"),
                                        dmc.Title("新能源汽车板块成分股", order=4)
                                    ]
                                ),
                                dmc.Button(
                                    "查看更多",
                                    variant="light",
                                    size="sm",
                                    leftSection=DashIconify(icon="tabler:external-link", width=16)
                                )
                            ]
                        ),
                        dmc.Stack(gap="sm", children=stock_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_shareholder_info(self):
        """创建股东信息"""
        shareholder_data = [
            {"name": "流通股本", "value": "19.4亿股"},
            {"name": "总股本", "value": "19.4亿股"},
            {"name": "流通市值", "value": "241.5亿"},
            {"name": "总市值", "value": "241.5亿"},
            {"name": "股东户数", "value": "68.5万户"},
            {"name": "人均持股", "value": "2.83万股"}
        ]

        shareholder_items = []
        for item in shareholder_data:
            shareholder_items.append(
                dmc.Group(
                    justify="space-between",
                    children=[
                        dmc.Text(item["name"], size="sm"),
                        dmc.Text(item["value"], size="sm", fw=600)
                    ]
                )
            )

        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            children=[
                                DashIconify(icon="tabler:users", width=20, color="#1976d2"),
                                dmc.Title("股东信息", order=4)
                            ]
                        ),
                        dmc.Stack(gap="sm", children=shareholder_items)
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )

    def create_dmc_stock_page(self):
        """创建DMC风格的股票页面"""
        return dmc.Container(
            size="xl",
            children=[
                dmc.Stack(
                    gap="lg",
                    children=[
                        # 页面标题和搜索区域
                        dmc.Paper(
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    align="center",
                                    children=[
                                        dmc.Group(
                                            children=[
                                                DashIconify(icon="tabler:chart-candle", width=32, color="#1976d2"),
                                                dmc.Stack(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Title("股票分析", order=2),
                                                        dmc.Text("深度分析个股技术指标和财务数据", size="sm", c="dimmed")
                                                    ]
                                                )
                                            ]
                                        ),
                                        dmc.Stack(
                                            gap="sm",
                                            children=[
                                                dmc.Group(
                                                    children=[
                                                        dmc.TextInput(
                                                            id="stock-search-input",
                                                            placeholder="输入股票代码或名称，如：000001 或 平安银行",
                                                            leftSection=DashIconify(icon="tabler:search", width=16),
                                                            style={"width": "350px"}
                                                        ),
                                                        dmc.Button(
                                                            "搜索",
                                                            id="stock-search-btn",
                                                            leftSection=DashIconify(icon="tabler:search", width=16)
                                                        ),
                                                        dmc.Button(
                                                            "热门股票",
                                                            id="hot-stocks-btn",
                                                            variant="light",
                                                            leftSection=DashIconify(icon="tabler:flame", width=16)
                                                        )
                                                    ]
                                                ),
                                                # 搜索结果下拉列表
                                                dmc.Collapse(
                                                    id="search-results-collapse",
                                                    children=[
                                                        dmc.Paper(
                                                            id="search-results-container",
                                                            shadow="md",
                                                            p="sm",
                                                            style={"maxHeight": "300px", "overflowY": "auto"},
                                                            children=[]
                                                        )
                                                    ],
                                                    opened=False
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ],
                            p="lg",
                            radius="md",
                            withBorder=True,
                            shadow="sm"
                        ),

                        # 股票基本信息
                        self.create_stock_info_card(),

                        # 技术分析图表
                        dmc.SimpleGrid(
                            cols={"base": 1, "lg": 2},
                            children=[
                                # K线图
                                self.create_candlestick_chart(),
                                # 技术指标
                                self.create_technical_indicators()
                            ]
                        ),

                        # 财务数据和分析
                        dmc.SimpleGrid(
                            cols={"base": 1, "lg": 3},
                            children=[
                                # 财务指标
                                self.create_financial_metrics(),
                                # 资金流向
                                self.create_money_flow(),
                                # 股东信息
                                self.create_shareholder_info()
                            ]
                        ),

                        # 隐藏的更新组件
                        html.Div([
                            dcc.Interval(
                                id="stock-update-interval",
                                interval=60000,  # 60秒更新一次
                                n_intervals=0
                            ),
                            dcc.Store(id="stock-data-store", data={}),
                            dcc.Store(id="selected-stock-store", data={"code": "000001", "name": "平安银行"})
                        ], style={"display": "none"})
                    ]
                )
            ]
        )

    def create_dmc_sector_page(self):
        """创建DMC风格的板块页面"""
        return dmc.Container(
            size="xl",
            children=[
                dmc.Stack(
                    gap="lg",
                    children=[
                        # 页面标题区域
                        dmc.Paper(
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    align="center",
                                    children=[
                                        dmc.Group(
                                            children=[
                                                DashIconify(icon="tabler:chart-pie", width=32, color="#1976d2"),
                                                dmc.Stack(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Title("板块分析", order=2),
                                                        dmc.Text("深度分析各行业板块表现和资金流向", size="sm", c="dimmed")
                                                    ]
                                                )
                                            ]
                                        ),
                                        dmc.Group(
                                            children=[
                                                dmc.Badge("实时数据", color="green", variant="light"),
                                                dmc.Text(
                                                    id="sector-last-update",
                                                    children="最后更新: --:--:--",
                                                    size="sm",
                                                    c="dimmed"
                                                )
                                            ]
                                        )
                                    ]
                                )
                            ],
                            p="lg",
                            radius="md",
                            withBorder=True,
                            shadow="sm"
                        ),

                        # 板块概览统计
                        self.create_sector_overview(),

                        # 板块排行和资金流向
                        dmc.SimpleGrid(
                            cols={"base": 1, "lg": 2},
                            children=[
                                # 板块涨跌排行
                                self.create_sector_ranking(),
                                # 板块资金流向
                                self.create_sector_money_flow()
                            ]
                        ),

                        # 热门板块详情
                        self.create_hot_sectors_detail(),

                        # 板块成分股
                        self.create_sector_stocks(),

                        # 隐藏的更新组件
                        html.Div([
                            dcc.Interval(
                                id="sector-update-interval",
                                interval=60000,  # 60秒更新一次
                                n_intervals=0
                            ),
                            dcc.Store(id="sector-data-store", data={}),
                            dcc.Store(id="selected-sector-store", data={"name": "新能源", "code": "BK0493"})
                        ], style={"display": "none"})
                    ]
                )
            ]
        )

    def create_dmc_monitor_page(self):
        """创建DMC风格的监控页面"""
        return dmc.Container(
            size="xl",
            children=[
                # 页面标题和描述
                dmc.Group(
                    justify="space-between",
                    align="center",
                    mb="xl",
                    children=[
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Title("智能监控", order=2),
                                dmc.Text("实时监控股票价格变动，智能预警投资机会", size="sm", c="dimmed")
                            ]
                        ),
                        dmc.Group(
                            gap="sm",
                            children=[
                                dmc.Badge("实时数据", color="green", variant="dot"),
                                dmc.Button(
                                    "新建预警",
                                    leftSection=DashIconify(icon="tabler:plus"),
                                    id="new-alert-btn",
                                    variant="filled"
                                )
                            ]
                        )
                    ]
                ),

                # 监控概览卡片
                self.create_monitor_overview(),

                # 主要内容区域
                dmc.Grid(
                    children=[
                        # 左侧：预警列表
                        dmc.GridCol(
                            span=8,
                            children=[
                                self.create_alert_list()
                            ]
                        ),
                        # 右侧：快速设置和统计
                        dmc.GridCol(
                            span=4,
                            children=[
                                dmc.Stack(
                                    gap="md",
                                    children=[
                                        self.create_quick_alert_form(),
                                        self.create_monitor_stats()
                                    ]
                                )
                            ]
                        )
                    ],
                    gutter="md"
                ),

                # 监控图表区域
                dmc.Paper(
                    shadow="sm",
                    p="md",
                    mt="xl",
                    children=[
                        dmc.Title("预警触发趋势", order=4, mb="md"),
                        dcc.Graph(
                            id="alert-trend-chart",
                            figure=self.create_alert_trend_chart(),
                            config={'displayModeBar': False}
                        )
                    ]
                ),

                # 隐藏的组件用于回调
                html.Div(id="monitor-alert-notification"),
                html.Div(id="monitor-stats-update"),
                dcc.Interval(
                    id="monitor-stats-interval",
                    interval=30*1000,  # 30秒更新一次
                    n_intervals=0
                )
            ]
        )

    def create_monitor_overview(self):
        """创建监控概览卡片"""
        # 模拟监控统计数据
        monitor_stats = [
            {
                "title": "活跃预警",
                "value": "15",
                "description": "正在监控中",
                "icon": "tabler:bell",
                "color": "blue"
            },
            {
                "title": "今日触发",
                "value": "3",
                "description": "预警已触发",
                "icon": "tabler:alert-triangle",
                "color": "orange"
            },
            {
                "title": "风险预警",
                "value": "2",
                "description": "需要关注",
                "icon": "tabler:shield-exclamation",
                "color": "red"
            },
            {
                "title": "机会预警",
                "value": "5",
                "description": "投资机会",
                "icon": "tabler:trending-up",
                "color": "green"
            }
        ]

        cards = []
        for stat in monitor_stats:
            cards.append(
                dmc.GridCol(
                    span=3,
                    children=[
                        dmc.Paper(
                            shadow="sm",
                            p="md",
                            radius="md",
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    align="flex-start",
                                    children=[
                                        dmc.Stack(
                                            gap="xs",
                                            children=[
                                                dmc.Text(stat["title"], size="sm", c="dimmed"),
                                                dmc.Title(stat["value"], order=2, c=stat["color"]),
                                                dmc.Text(stat["description"], size="xs", c="dimmed")
                                            ]
                                        ),
                                        dmc.ThemeIcon(
                                            DashIconify(icon=stat["icon"], width=24),
                                            size="lg",
                                            variant="light",
                                            color=stat["color"]
                                        )
                                    ]
                                )
                            ]
                        )
                    ]
                )
            )

        return dmc.Grid(
            children=cards,
            gutter="md",
            mb="xl"
        )

    def create_alert_list(self):
        """创建预警列表"""
        # 模拟预警数据
        alerts_data = [
            {
                "id": 1,
                "stock_name": "平安银行",
                "stock_code": "000001",
                "alert_type": "价格预警",
                "condition": "价格 > 12.50",
                "current_value": "12.34",
                "target_value": "12.50",
                "status": "监控中",
                "created_time": "2024-01-15 09:30",
                "triggered_time": None,
                "progress": 98.8
            },
            {
                "id": 2,
                "stock_name": "万科A",
                "stock_code": "000002",
                "alert_type": "涨跌幅预警",
                "condition": "涨幅 > 5%",
                "current_value": "2.1%",
                "target_value": "5%",
                "status": "监控中",
                "created_time": "2024-01-14 14:20",
                "triggered_time": None,
                "progress": 42.0
            },
            {
                "id": 3,
                "stock_name": "招商银行",
                "stock_code": "600036",
                "alert_type": "价格预警",
                "condition": "价格 < 40.00",
                "current_value": "39.67",
                "target_value": "40.00",
                "status": "已触发",
                "created_time": "2024-01-10 11:15",
                "triggered_time": "2024-01-12 10:30",
                "progress": 100.0
            },
            {
                "id": 4,
                "stock_name": "贵州茅台",
                "stock_code": "600519",
                "alert_type": "成交量预警",
                "condition": "成交量 > 100万手",
                "current_value": "85万手",
                "target_value": "100万手",
                "status": "监控中",
                "created_time": "2024-01-13 15:45",
                "triggered_time": None,
                "progress": 85.0
            }
        ]

        alert_items = []
        for alert in alerts_data:
            # 状态颜色映射
            status_colors = {
                "监控中": "blue",
                "已触发": "orange",
                "已停止": "gray",
                "已暂停": "yellow"
            }

            # 进度条颜色
            progress_color = "green" if alert["progress"] >= 90 else "blue" if alert["progress"] >= 50 else "gray"

            alert_items.append(
                dmc.Paper(
                    shadow="xs",
                    p="md",
                    radius="md",
                    mb="sm",
                    children=[
                        dmc.Group(
                            justify="space-between",
                            align="center",
                            children=[
                                # 左侧：股票信息
                                dmc.Group(
                                    gap="md",
                                    children=[
                                        dmc.ThemeIcon(
                                            DashIconify(icon="tabler:chart-line", width=20),
                                            size="lg",
                                            variant="light",
                                            color="blue"
                                        ),
                                        dmc.Stack(
                                            gap="xs",
                                            children=[
                                                dmc.Group(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Text(alert["stock_name"], fw=600),
                                                        dmc.Badge(alert["stock_code"], size="sm", variant="light")
                                                    ]
                                                ),
                                                dmc.Text(alert["alert_type"], size="sm", c="dimmed")
                                            ]
                                        )
                                    ]
                                ),

                                # 中间：条件和进度
                                dmc.Stack(
                                    gap="xs",
                                    style={"minWidth": "200px"},
                                    children=[
                                        dmc.Text(alert["condition"], size="sm", fw=500),
                                        dmc.Group(
                                            gap="xs",
                                            children=[
                                                dmc.Text(f"当前: {alert['current_value']}", size="xs", c="dimmed"),
                                                dmc.Progress(
                                                    value=alert["progress"],
                                                    color=progress_color,
                                                    size="sm",
                                                    style={"flex": 1}
                                                )
                                            ]
                                        )
                                    ]
                                ),

                                # 右侧：状态和操作
                                dmc.Group(
                                    gap="md",
                                    children=[
                                        dmc.Stack(
                                            gap="xs",
                                            align="center",
                                            children=[
                                                dmc.Badge(
                                                    alert["status"],
                                                    color=status_colors.get(alert["status"], "gray"),
                                                    variant="light"
                                                ),
                                                dmc.Text(alert["created_time"], size="xs", c="dimmed")
                                            ]
                                        ),
                                        dmc.Menu(
                                            trigger="hover",
                                            children=[
                                                dmc.MenuTarget(
                                                    dmc.ActionIcon(
                                                        DashIconify(icon="tabler:dots-vertical"),
                                                        variant="subtle",
                                                        color="gray"
                                                    )
                                                ),
                                                dmc.MenuDropdown([
                                                    dmc.MenuItem(
                                                        "编辑预警",
                                                        leftSection=DashIconify(icon="tabler:edit")
                                                    ),
                                                    dmc.MenuItem(
                                                        "暂停监控",
                                                        leftSection=DashIconify(icon="tabler:pause")
                                                    ),
                                                    dmc.MenuDivider(),
                                                    dmc.MenuItem(
                                                        "删除预警",
                                                        leftSection=DashIconify(icon="tabler:trash"),
                                                        color="red"
                                                    )
                                                ])
                                            ]
                                        )
                                    ]
                                )
                            ]
                        )
                    ]
                )
            )

        return dmc.Paper(
            shadow="sm",
            p="md",
            radius="md",
            children=[
                dmc.Group(
                    justify="space-between",
                    align="center",
                    mb="md",
                    children=[
                        dmc.Title("预警列表", order=4),
                        dmc.Group(
                            gap="xs",
                            children=[
                                dmc.Button(
                                    "全部",
                                    variant="light",
                                    size="xs"
                                ),
                                dmc.Button(
                                    "监控中",
                                    variant="outline",
                                    size="xs"
                                ),
                                dmc.Button(
                                    "已触发",
                                    variant="outline",
                                    size="xs"
                                )
                            ]
                        )
                    ]
                ),
                dmc.Stack(
                    gap="xs",
                    children=alert_items if alert_items else [
                        dmc.Center(
                            dmc.Stack(
                                align="center",
                                gap="sm",
                                children=[
                                    DashIconify(icon="tabler:bell-off", width=48, color="gray"),
                                    dmc.Text("暂无预警规则", c="dimmed"),
                                    dmc.Button("创建第一个预警", size="sm")
                                ]
                            ),
                            style={"minHeight": "200px"}
                        )
                    ]
                )
            ]
        )

    def create_quick_alert_form(self):
        """创建快速预警设置表单"""
        return dmc.Paper(
            shadow="sm",
            p="md",
            radius="md",
            children=[
                dmc.Title("快速设置", order=4, mb="md"),
                dmc.Stack(
                    gap="md",
                    children=[
                        # 股票选择
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Text("股票代码", size="sm", fw=500),
                                dmc.TextInput(
                                    id="quick-stock-input",
                                    placeholder="输入股票代码或名称",
                                    leftSection=DashIconify(icon="tabler:search"),
                                    size="sm"
                                )
                            ]
                        ),

                        # 预警类型
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Text("预警类型", size="sm", fw=500),
                                dmc.SegmentedControl(
                                    id="quick-alert-type",
                                    data=[
                                        {"label": "价格", "value": "price"},
                                        {"label": "涨跌幅", "value": "change"},
                                        {"label": "成交量", "value": "volume"}
                                    ],
                                    value="price",
                                    size="sm"
                                )
                            ]
                        ),

                        # 条件设置
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Text("预警条件", size="sm", fw=500),
                                dmc.Group(
                                    gap="xs",
                                    children=[
                                        dmc.Select(
                                            id="quick-condition-select",
                                            data=[
                                                {"label": "大于", "value": ">"},
                                                {"label": "小于", "value": "<"},
                                                {"label": "等于", "value": "="}
                                            ],
                                            value=">",
                                            size="sm",
                                            style={"width": "80px"}
                                        ),
                                        dmc.NumberInput(
                                            id="quick-value-input",
                                            placeholder="阈值",
                                            size="sm",
                                            style={"flex": 1}
                                        )
                                    ]
                                )
                            ]
                        ),

                        # 通知方式
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Text("通知方式", size="sm", fw=500),
                                dmc.CheckboxGroup(
                                    id="quick-notification-group",
                                    children=[
                                        dmc.Checkbox(
                                            label="浏览器通知",
                                            value="browser",
                                            checked=True
                                        ),
                                        dmc.Checkbox(
                                            label="邮件通知",
                                            value="email"
                                        )
                                    ]
                                )
                            ]
                        ),

                        # 提交按钮
                        dmc.Button(
                            "创建预警",
                            id="create-quick-alert-btn",
                            leftSection=DashIconify(icon="tabler:bell-plus"),
                            fullWidth=True,
                            variant="filled"
                        )
                    ]
                )
            ]
        )

    def create_monitor_stats(self):
        """创建监控统计卡片"""
        return dmc.Paper(
            shadow="sm",
            p="md",
            radius="md",
            children=[
                dmc.Title("监控统计", order=4, mb="md"),
                dmc.Stack(
                    gap="md",
                    children=[
                        # 今日统计
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text("今日触发", size="sm", c="dimmed"),
                                dmc.Badge("3次", color="orange", variant="light")
                            ]
                        ),

                        # 本周统计
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text("本周触发", size="sm", c="dimmed"),
                                dmc.Badge("12次", color="blue", variant="light")
                            ]
                        ),

                        # 成功率
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    children=[
                                        dmc.Text("预警准确率", size="sm", c="dimmed"),
                                        dmc.Text("85.2%", size="sm", fw=600, c="green")
                                    ]
                                ),
                                dmc.Progress(value=85.2, color="green", size="sm")
                            ]
                        ),

                        # 响应时间
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text("平均响应时间", size="sm", c="dimmed"),
                                dmc.Text("< 1秒", size="sm", fw=600, c="blue")
                            ]
                        ),

                        # 分割线
                        dmc.Divider(),

                        # 热门股票
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Text("热门监控股票", size="sm", fw=500),
                                dmc.Stack(
                                    gap="xs",
                                    children=[
                                        dmc.Group(
                                            justify="space-between",
                                            children=[
                                                dmc.Text("平安银行", size="xs"),
                                                dmc.Badge("5", size="xs", variant="light")
                                            ]
                                        ),
                                        dmc.Group(
                                            justify="space-between",
                                            children=[
                                                dmc.Text("招商银行", size="xs"),
                                                dmc.Badge("3", size="xs", variant="light")
                                            ]
                                        ),
                                        dmc.Group(
                                            justify="space-between",
                                            children=[
                                                dmc.Text("万科A", size="xs"),
                                                dmc.Badge("2", size="xs", variant="light")
                                            ]
                                        )
                                    ]
                                )
                            ]
                        )
                    ]
                )
            ]
        )

    def create_alert_trend_chart(self):
        """创建预警触发趋势图表"""
        # 生成模拟数据
        dates = pd.date_range(start=datetime.now() - timedelta(days=30), end=datetime.now(), freq='D')
        np.random.seed(42)

        # 模拟不同类型的预警触发数据
        price_alerts = [max(0, np.random.poisson(1.5)) for _ in dates]
        change_alerts = [max(0, np.random.poisson(1.0)) for _ in dates]
        volume_alerts = [max(0, np.random.poisson(0.8)) for _ in dates]

        fig = go.Figure()

        # 添加价格预警线
        fig.add_trace(go.Scatter(
            x=dates,
            y=price_alerts,
            mode='lines+markers',
            name='价格预警',
            line=dict(color='#1976d2', width=2),
            marker=dict(size=4),
            hovertemplate='<b>价格预警</b><br>日期: %{x}<br>触发次数: %{y}<extra></extra>'
        ))

        # 添加涨跌幅预警线
        fig.add_trace(go.Scatter(
            x=dates,
            y=change_alerts,
            mode='lines+markers',
            name='涨跌幅预警',
            line=dict(color='#ff9800', width=2),
            marker=dict(size=4),
            hovertemplate='<b>涨跌幅预警</b><br>日期: %{x}<br>触发次数: %{y}<extra></extra>'
        ))

        # 添加成交量预警线
        fig.add_trace(go.Scatter(
            x=dates,
            y=volume_alerts,
            mode='lines+markers',
            name='成交量预警',
            line=dict(color='#4caf50', width=2),
            marker=dict(size=4),
            hovertemplate='<b>成交量预警</b><br>日期: %{x}<br>触发次数: %{y}<extra></extra>'
        ))

        # 更新布局
        fig.update_layout(
            title=None,
            xaxis=dict(
                title="日期",
                showgrid=True,
                gridcolor='rgba(128,128,128,0.2)'
            ),
            yaxis=dict(
                title="触发次数",
                showgrid=True,
                gridcolor='rgba(128,128,128,0.2)'
            ),
            height=350,
            margin=dict(l=50, r=50, t=20, b=50),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            hovermode='x unified'
        )

        return fig

    def _create_search_result_items(self, stocks):
        """创建搜索结果项"""
        items = []
        for stock in stocks:
            change_color = "green" if stock.get("change_pct", 0) >= 0 else "red"
            change_sign = "+" if stock.get("change_pct", 0) >= 0 else ""

            items.append(
                dmc.UnstyledButton(
                    id={"type": "stock-result-item", "index": stock["code"]},
                    children=[
                        dmc.Group(
                            justify="space-between",
                            align="center",
                            p="sm",
                            style={
                                "borderRadius": "8px",
                                "border": "1px solid #e9ecef",
                                "marginBottom": "4px",
                                ":hover": {"backgroundColor": "#f8f9fa"}
                            },
                            children=[
                                dmc.Group(
                                    gap="sm",
                                    children=[
                                        dmc.ThemeIcon(
                                            DashIconify(icon="tabler:chart-line", width=16),
                                            size="sm",
                                            variant="light",
                                            color="blue"
                                        ),
                                        dmc.Stack(
                                            gap="xs",
                                            children=[
                                                dmc.Group(
                                                    gap="xs",
                                                    children=[
                                                        dmc.Text(stock["name"], size="sm", fw=600),
                                                        dmc.Badge(stock["code"], size="xs", variant="light")
                                                    ]
                                                ),
                                                dmc.Text(f"¥{stock.get('price', 0):.2f}", size="xs", c="dimmed")
                                            ]
                                        )
                                    ]
                                ),
                                dmc.Text(
                                    f"{change_sign}{stock.get('change_pct', 0):.2f}%",
                                    size="sm",
                                    fw=600,
                                    c=change_color
                                )
                            ]
                        )
                    ],
                    style={"width": "100%", "textAlign": "left"}
                )
            )

        if not items:
            items.append(
                dmc.Center(
                    dmc.Text("未找到相关股票", size="sm", c="dimmed"),
                    p="md"
                )
            )

        return items

    def create_dmc_system_page(self):
        """创建DMC风格的系统状态页面"""
        return dmc.Container(
            size="xl",
            children=[
                dmc.Title("系统状态", order=2, mb="lg"),
                dmc.SimpleGrid(
                    cols={"base": 1, "md": 2, "lg": 3},
                    children=[
                        self.components.create_progress_card(
                            "CPU使用率",
                            45.2,
                            "系统运行正常",
                            "blue"
                        ),
                        self.components.create_progress_card(
                            "内存使用率",
                            67.8,
                            "内存充足",
                            "green"
                        ),
                        self.components.create_progress_card(
                            "磁盘使用率",
                            23.4,
                            "存储空间充足",
                            "cyan"
                        )
                    ]
                )
            ]
        )

    def run(self, debug=True, host="0.0.0.0", port=8057):
        """运行应用"""
        logger.info("🚀 启动A股数据可视化平台 - DMC现代版...")
        logger.info(f"📍 访问地址: http://localhost:{port}")
        logger.info("✨ 现代化界面已启用！")
        logger.info("🎯 新特性:")
        logger.info("   • 基于Dash Mantine Components")
        logger.info("   • 现代化设计语言")
        logger.info("   • 响应式布局")
        logger.info("   • 主题切换功能")
        logger.info("   • 优化的用户体验")
        logger.info("🏆 这是最现代化的版本！")

        self.app.run(debug=debug, host=host, port=port)

def main():
    """主函数"""
    app = DMCWebApp()
    app.run()

if __name__ == "__main__":
    main()
