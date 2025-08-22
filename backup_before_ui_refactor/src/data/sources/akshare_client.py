# -*- coding: utf-8 -*-
"""
AKShare客户端 - AKShare数据源接口封装
提供统一的AKShare API调用接口和错误处理
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta

from ...core.exceptions import DataError, APIError, NetworkError
from ...core.network import NetworkAdapter, retry_with_backoff

logger = logging.getLogger(__name__)

class AKShareClient:
    """AKShare数据客户端"""

    def __init__(self, network_adapter: Optional[NetworkAdapter] = None, config: Optional[Dict[str, Any]] = None):
        """
        初始化AKShare客户端

        Args:
            network_adapter: 网络适配器
            config: 配置字典
        """
        self.network_adapter = network_adapter
        self.config = config or {}
        self.timeout = self.config.get("timeout", 30)
        self.max_retries = self.config.get("max_retries", 3)
        self.rate_limit = self.config.get("rate_limit", 10)  # 每秒最大请求数

        # 请求统计
        self.request_count = 0
        self.success_count = 0
        self.error_count = 0
        self.last_request_time = 0

        # 连接池配置
        self.pool_size = self.config.get("pool_size", 10)
        self.pool_maxsize = self.config.get("pool_maxsize", 20)

        # 延迟导入AKShare
        self.akshare = None
        self._initialize_akshare()
        self._setup_connection_pool()
    
    def _initialize_akshare(self):
        """初始化AKShare库"""
        try:
            import akshare as ak
            self.akshare = ak
            logger.info("AKShare库初始化成功")
        except ImportError:
            logger.error("AKShare库未安装，请安装akshare包")
            raise APIError("AKShare库未安装", api_name="akshare")
        except Exception as e:
            logger.error(f"AKShare库初始化失败: {e}")
            raise APIError(f"AKShare初始化失败: {e}", api_name="akshare")

    def _setup_connection_pool(self):
        """设置连接池"""
        try:
            import requests
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry

            # 创建会话
            self.session = requests.Session()

            # 配置重试策略
            retry_strategy = Retry(
                total=self.max_retries,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["HEAD", "GET", "OPTIONS"]  # 使用新的参数名
            )

            # 配置HTTP适配器
            adapter = HTTPAdapter(
                pool_connections=self.pool_size,
                pool_maxsize=self.pool_maxsize,
                max_retries=retry_strategy
            )

            # 挂载适配器
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)

            # 设置请求头
            self.session.headers.update({
                "User-Agent": "A股数据可视化平台/1.1.0",
                "Accept": "application/json, text/html, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Connection": "keep-alive"
            })

            logger.info("AKShare连接池设置成功")

        except Exception as e:
            logger.warning(f"连接池设置失败，将使用默认配置: {e}")
            self.session = None

    def _rate_limit_check(self):
        """速率限制检查"""
        import time

        current_time = time.time()
        time_diff = current_time - self.last_request_time

        # 如果距离上次请求时间太短，等待
        min_interval = 1.0 / self.rate_limit
        if time_diff < min_interval:
            sleep_time = min_interval - time_diff
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def _record_request_stats(self, success: bool):
        """记录请求统计"""
        self.request_count += 1
        if success:
            self.success_count += 1
        else:
            self.error_count += 1
    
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
            "stock_info",
            "market_overview",
            "index_data",
            "sector_data",
            "financial_data"
        ]
        return data_type in supported_types
    
    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_stock_realtime(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """
        获取股票实时数据

        Args:
            symbol: 股票代码
            **kwargs: 其他参数

        Returns:
            实时数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")

            # 速率限制检查
            self._rate_limit_check()

            # 获取实时数据
            df = self.akshare.stock_zh_a_spot_em()

            if df is None or df.empty:
                self._record_request_stats(False)
                raise DataError("获取实时数据为空", data_source="akshare")

            # 筛选指定股票
            stock_data = df[df['代码'] == symbol]

            if stock_data.empty:
                self._record_request_stats(False)
                raise DataError(f"股票代码不存在: {symbol}", data_source="akshare")

            # 转换为标准格式
            result = self._format_realtime_data(stock_data.iloc[0])

            self._record_request_stats(True)
            logger.debug(f"获取股票实时数据成功: {symbol}")
            return result

        except Exception as e:
            self._record_request_stats(False)
            logger.error(f"获取股票实时数据失败 {symbol}: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"AKShare API调用失败: {e}", api_name="akshare")
    
    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_stock_history(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "daily",
        adjust: str = "qfq",
        **kwargs
    ) -> Dict[str, Any]:
        """
        获取股票历史数据

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期 (daily, weekly, monthly)
            adjust: 复权类型 (qfq, hfq, none)
            **kwargs: 其他参数

        Returns:
            历史数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")

            # 速率限制检查
            self._rate_limit_check()

            # 设置默认日期范围
            if not end_date:
                end_date = datetime.now().strftime("%Y%m%d")
            if not start_date:
                start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

            # 根据周期选择API
            if period == "daily":
                df = self.akshare.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=adjust
                )
            elif period == "weekly":
                df = self.akshare.stock_zh_a_hist(
                    symbol=symbol,
                    period="weekly",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=adjust
                )
            elif period == "monthly":
                df = self.akshare.stock_zh_a_hist(
                    symbol=symbol,
                    period="monthly",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=adjust
                )
            else:
                self._record_request_stats(False)
                raise DataError(f"不支持的周期: {period}", data_source="akshare")

            if df is None or df.empty:
                self._record_request_stats(False)
                raise DataError(f"获取历史数据为空: {symbol}", data_source="akshare")

            # 转换为标准格式
            result = self._format_history_data(df, symbol)

            self._record_request_stats(True)
            logger.debug(f"获取股票历史数据成功: {symbol}, 记录数: {len(df)}")
            return result

        except Exception as e:
            self._record_request_stats(False)
            logger.error(f"获取股票历史数据失败 {symbol}: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"AKShare API调用失败: {e}", api_name="akshare")
    
    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_market_overview(self, **kwargs) -> Dict[str, Any]:
        """
        获取市场概览数据
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            市场概览数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")
            
            # 获取主要指数数据
            indices_data = self.akshare.stock_zh_index_spot_em()
            
            # 获取板块数据
            sector_data = self.akshare.stock_board_industry_name_em()
            
            # 转换为标准格式
            result = {
                "indices": self._format_indices_data(indices_data),
                "sectors": self._format_sector_data(sector_data),
                "timestamp": datetime.now().isoformat(),
                "source": "akshare"
            }
            
            logger.debug("获取市场概览数据成功")
            return result

        except Exception as e:
            logger.error(f"获取市场概览数据失败: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"AKShare API调用失败: {e}", api_name="akshare")

    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_index_data(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """
        获取指数数据

        Args:
            symbol: 指数代码
            **kwargs: 其他参数

        Returns:
            指数数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")

            # 获取指数实时数据
            index_data = self.akshare.stock_zh_index_spot_em()

            # 筛选指定指数
            if not index_data.empty:
                filtered_data = index_data[index_data['代码'] == symbol]
                if not filtered_data.empty:
                    row = filtered_data.iloc[0]
                    result = {
                        'code': symbol,
                        'name': row.get('名称', ''),
                        'close': float(row.get('最新价', 0)),
                        'change': float(row.get('涨跌额', 0)),
                        'change_pct': float(row.get('涨跌幅', 0)),
                        'volume': float(row.get('成交量', 0)),
                        'amount': float(row.get('成交额', 0)),
                        'timestamp': datetime.now().isoformat(),
                        'source': 'akshare'
                    }
                    return result

            # 如果没有找到数据，返回空结果
            return {
                'code': symbol,
                'name': '',
                'close': 0,
                'change': 0,
                'change_pct': 0,
                'volume': 0,
                'amount': 0,
                'timestamp': datetime.now().isoformat(),
                'source': 'akshare'
            }

        except Exception as e:
            logger.error(f"获取指数{symbol}数据失败: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"AKShare API调用失败: {e}", api_name="akshare")

    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_sector_data(self, **kwargs) -> Dict[str, Any]:
        """
        获取板块数据

        Args:
            **kwargs: 其他参数

        Returns:
            板块数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")

            # 获取板块数据
            sector_data = self.akshare.stock_board_industry_name_em()

            # 转换为标准格式
            sectors = []
            for _, row in sector_data.head(20).iterrows():
                sectors.append({
                    'name': str(row.get('板块名称', '')),
                    'change_pct': float(row.get('涨跌幅', 0)),
                    'stocks_count': int(row.get('成份股数量', 0)),
                    'leader_stock': str(row.get('龙头股票', '')),
                    'leader_change_pct': float(row.get('龙头股票涨跌幅', 0))
                })

            result = {
                'sectors': sectors,
                'timestamp': datetime.now().isoformat(),
                'source': 'akshare'
            }

            logger.debug("获取板块数据成功")
            return result

        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"AKShare API调用失败: {e}", api_name="akshare")

    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_market_statistics(self, **kwargs) -> Dict[str, Any]:
        """
        获取市场统计数据

        Args:
            **kwargs: 其他参数

        Returns:
            市场统计数据字典
        """
        try:
            if not self.akshare:
                raise APIError("AKShare未初始化", api_name="akshare")

            # 获取A股实时行情数据来计算统计
            stock_data = self.akshare.stock_zh_a_spot_em()

            if stock_data.empty:
                return self._get_default_market_statistics()

            # 计算统计数据
            total_stocks = len(stock_data)
            rising_stocks = len(stock_data[stock_data['涨跌幅'] > 0])
            falling_stocks = len(stock_data[stock_data['涨跌幅'] < 0])
            unchanged_stocks = len(stock_data[stock_data['涨跌幅'] == 0])
            limit_up = len(stock_data[stock_data['涨跌幅'] >= 9.9])
            limit_down = len(stock_data[stock_data['涨跌幅'] <= -9.9])

            # 计算总成交额
            total_amount = stock_data['成交额'].sum() if '成交额' in stock_data.columns else 0

            result = {
                'total_stocks': total_stocks,
                'rising_stocks': rising_stocks,
                'falling_stocks': falling_stocks,
                'unchanged_stocks': unchanged_stocks,
                'limit_up': limit_up,
                'limit_down': limit_down,
                'turnover_rate': 0,  # 需要额外计算
                'total_amount': float(total_amount),
                'timestamp': datetime.now().isoformat(),
                'source': 'akshare'
            }

            logger.debug("获取市场统计数据成功")
            return result

        except Exception as e:
            logger.error(f"获取市场统计数据失败: {e}")
            return self._get_default_market_statistics()

    def _get_default_market_statistics(self) -> Dict[str, Any]:
        """获取默认市场统计数据"""
        return {
            'total_stocks': 0,
            'rising_stocks': 0,
            'falling_stocks': 0,
            'unchanged_stocks': 0,
            'limit_up': 0,
            'limit_down': 0,
            'turnover_rate': 0,
            'total_amount': 0,
            'timestamp': datetime.now().isoformat(),
            'source': 'akshare'
        }
    
    def _format_realtime_data(self, data: pd.Series) -> Dict[str, Any]:
        """格式化实时数据"""
        return {
            "symbol": data.get("代码", ""),
            "name": data.get("名称", ""),
            "price": float(data.get("最新价", 0)),
            "change": float(data.get("涨跌额", 0)),
            "change_pct": float(data.get("涨跌幅", 0)),
            "volume": int(data.get("成交量", 0)),
            "turnover": float(data.get("成交额", 0)),
            "open": float(data.get("今开", 0)),
            "high": float(data.get("最高", 0)),
            "low": float(data.get("最低", 0)),
            "pre_close": float(data.get("昨收", 0)),
            "timestamp": datetime.now().isoformat(),
            "source": "akshare"
        }
    
    def _format_history_data(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """格式化历史数据"""
        data_list = []
        
        for _, row in df.iterrows():
            data_list.append({
                "date": row["日期"].strftime("%Y-%m-%d") if hasattr(row["日期"], 'strftime') else str(row["日期"]),
                "open": float(row.get("开盘", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "close": float(row.get("收盘", 0)),
                "volume": int(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "change_pct": float(row.get("涨跌幅", 0)) if "涨跌幅" in row else 0,
            })
        
        return {
            "symbol": symbol,
            "data": data_list,
            "count": len(data_list),
            "source": "akshare"
        }
    
    def _format_indices_data(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """格式化指数数据"""
        indices = []
        
        # 主要指数代码
        major_indices = ["000001", "399001", "399006"]  # 上证指数、深证成指、创业板指
        
        for _, row in df.iterrows():
            code = row.get("代码", "")
            if code in major_indices:
                indices.append({
                    "code": code,
                    "name": row.get("名称", ""),
                    "value": float(row.get("最新价", 0)),
                    "change": float(row.get("涨跌额", 0)),
                    "change_pct": float(row.get("涨跌幅", 0)),
                })
        
        return indices
    
    def _format_sector_data(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """格式化板块数据"""
        sectors = []
        
        for _, row in df.iterrows():
            sectors.append({
                "name": row.get("板块名称", ""),
                "change_pct": float(row.get("涨跌幅", 0)) if "涨跌幅" in row else 0,
                "stocks_count": int(row.get("成份股数量", 0)) if "成份股数量" in row else 0,
            })
        
        return sectors[:10]  # 返回前10个板块
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            是否健康
        """
        try:
            if not self.akshare:
                return False
            
            # 尝试获取简单数据
            df = self.akshare.stock_zh_index_spot_em()
            return df is not None and not df.empty
            
        except Exception as e:
            logger.warning(f"AKShare健康检查失败: {e}")
            return False
    
    def get_request_stats(self) -> Dict[str, Any]:
        """
        获取请求统计信息

        Returns:
            统计信息字典
        """
        success_rate = 0.0
        if self.request_count > 0:
            success_rate = self.success_count / self.request_count

        return {
            "total_requests": self.request_count,
            "successful_requests": self.success_count,
            "failed_requests": self.error_count,
            "success_rate": success_rate,
            "rate_limit": self.rate_limit,
            "pool_size": self.pool_size,
            "pool_maxsize": self.pool_maxsize
        }

    def reset_stats(self):
        """重置统计信息"""
        self.request_count = 0
        self.success_count = 0
        self.error_count = 0
        logger.info("AKShare客户端统计信息已重置")

    def close(self):
        """关闭连接"""
        try:
            if hasattr(self, 'session') and self.session:
                self.session.close()
                logger.info("AKShare会话已关闭")
        except Exception as e:
            logger.warning(f"关闭AKShare会话失败: {e}")

        logger.info("AKShare客户端已关闭")
