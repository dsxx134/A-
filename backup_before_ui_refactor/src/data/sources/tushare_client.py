# -*- coding: utf-8 -*-
"""
Tushare客户端 - Tushare数据源接口封装
提供统一的Tushare API调用接口和错误处理
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from ...core.exceptions import DataError, APIError, ConfigError
from ...core.network import NetworkAdapter, retry_with_backoff

logger = logging.getLogger(__name__)

class TushareClient:
    """Tushare数据客户端"""
    
    def __init__(self, network_adapter: Optional[NetworkAdapter] = None, config: Optional[Dict[str, Any]] = None):
        """
        初始化Tushare客户端
        
        Args:
            network_adapter: 网络适配器
            config: 配置字典
        """
        self.network_adapter = network_adapter
        self.config = config or {}
        self.token = self.config.get("token")
        self.timeout = self.config.get("timeout", 30)
        
        if not self.token:
            raise ConfigError("Tushare token未配置", config_key="tushare.token")
        
        # 延迟导入Tushare
        self.tushare = None
        self.pro = None
        self._initialize_tushare()
    
    def _initialize_tushare(self):
        """初始化Tushare库"""
        try:
            import tushare as ts
            self.tushare = ts
            self.pro = ts.pro_api(self.token)
            logger.info("Tushare库初始化成功")
        except ImportError:
            logger.error("Tushare库未安装，请安装tushare包")
            raise APIError("Tushare库未安装", api_name="tushare")
        except Exception as e:
            logger.error(f"Tushare库初始化失败: {e}")
            raise APIError(f"Tushare初始化失败: {e}", api_name="tushare")
    
    def supports_data_type(self, data_type: str) -> bool:
        """
        检查是否支持指定的数据类型
        
        Args:
            data_type: 数据类型
            
        Returns:
            是否支持
        """
        supported_types = [
            "stock_history",
            "stock_info", 
            "financial_data",
            "index_data",
            "fund_data"
        ]
        return data_type in supported_types
    
    @retry_with_backoff(max_retries=3, base_delay=2, max_delay=60)
    def get_stock_history(
        self, 
        symbol: str, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "daily",
        **kwargs
    ) -> Dict[str, Any]:
        """
        获取股票历史数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期
            **kwargs: 其他参数
            
        Returns:
            历史数据字典
        """
        try:
            if not self.pro:
                raise APIError("Tushare未初始化", api_name="tushare")
            
            # 转换股票代码格式
            ts_symbol = self._convert_symbol(symbol)
            
            # 设置默认日期范围
            if not end_date:
                end_date = datetime.now().strftime("%Y%m%d")
            if not start_date:
                start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
            
            # 获取日线数据
            df = self.pro.daily(
                ts_code=ts_symbol,
                start_date=start_date,
                end_date=end_date
            )
            
            if df is None or df.empty:
                raise DataError(f"获取历史数据为空: {symbol}", data_source="tushare")
            
            # 转换为标准格式
            result = self._format_history_data(df, symbol)
            
            logger.debug(f"获取股票历史数据成功: {symbol}, 记录数: {len(df)}")
            return result
            
        except Exception as e:
            logger.error(f"获取股票历史数据失败 {symbol}: {e}")
            if isinstance(e, (DataError, APIError)):
                raise
            raise APIError(f"Tushare API调用失败: {e}", api_name="tushare")
    
    def _convert_symbol(self, symbol: str) -> str:
        """
        转换股票代码格式
        
        Args:
            symbol: 原始股票代码
            
        Returns:
            Tushare格式的股票代码
        """
        # 如果已经是Tushare格式，直接返回
        if "." in symbol:
            return symbol
        
        # 根据代码判断交易所
        if symbol.startswith("6"):
            return f"{symbol}.SH"  # 上海交易所
        elif symbol.startswith(("0", "3")):
            return f"{symbol}.SZ"  # 深圳交易所
        else:
            # 默认上海交易所
            return f"{symbol}.SH"
    
    def _format_history_data(self, df, symbol: str) -> Dict[str, Any]:
        """格式化历史数据"""
        data_list = []
        
        # 按日期排序
        df = df.sort_values("trade_date")
        
        for _, row in df.iterrows():
            data_list.append({
                "date": datetime.strptime(str(row["trade_date"]), "%Y%m%d").strftime("%Y-%m-%d"),
                "open": float(row.get("open", 0)),
                "high": float(row.get("high", 0)),
                "low": float(row.get("low", 0)),
                "close": float(row.get("close", 0)),
                "volume": int(row.get("vol", 0)) * 100,  # Tushare的成交量单位是手，转换为股
                "amount": float(row.get("amount", 0)) * 1000,  # Tushare的成交额单位是千元，转换为元
                "change_pct": float(row.get("pct_chg", 0)),
            })
        
        return {
            "symbol": symbol,
            "data": data_list,
            "count": len(data_list),
            "source": "tushare"
        }
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            是否健康
        """
        try:
            if not self.pro:
                return False
            
            # 尝试获取简单数据
            df = self.pro.trade_cal(start_date="20240101", end_date="20240102")
            return df is not None and not df.empty
            
        except Exception as e:
            logger.warning(f"Tushare健康检查失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        # Tushare不需要显式关闭连接
        logger.info("Tushare客户端已关闭")
