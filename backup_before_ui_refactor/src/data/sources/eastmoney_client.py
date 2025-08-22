# -*- coding: utf-8 -*-
"""
东方财富客户端 - 东方财富数据源接口封装
提供统一的东方财富API调用接口和错误处理
"""

import logging
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime

from ...core.exceptions import DataError, APIError, NetworkError
from ...core.network import NetworkAdapter, retry_with_backoff

logger = logging.getLogger(__name__)

class EastMoneyClient:
    """东方财富数据客户端"""
    
    def __init__(self, network_adapter: Optional[NetworkAdapter] = None, config: Optional[Dict[str, Any]] = None):
        """
        初始化东方财富客户端
        
        Args:
            network_adapter: 网络适配器
            config: 配置字典
        """
        self.network_adapter = network_adapter
        self.config = config or {}
        self.timeout = self.config.get("timeout", 30)
        self.base_url = "https://push2.eastmoney.com"
        
        # 创建会话
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://quote.eastmoney.com",
            "Accept": "application/json, text/plain, */*"
        })
    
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
            "market_overview",
            "sector_data"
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
            # 构建请求URL
            url = f"{self.base_url}/api/qt/stock/get"
            params = {
                "secid": self._get_secid(symbol),
                "fields": "f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58",
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "fltt": "2",
                "invt": "2"
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get("data"):
                raise DataError(f"股票代码不存在: {symbol}", data_source="eastmoney")
            
            # 转换为标准格式
            result = self._format_realtime_data(data["data"], symbol)
            
            logger.debug(f"获取股票实时数据成功: {symbol}")
            return result
            
        except requests.RequestException as e:
            logger.error(f"网络请求失败 {symbol}: {e}")
            raise NetworkError(f"东方财富API请求失败: {e}")
        except Exception as e:
            logger.error(f"获取股票实时数据失败 {symbol}: {e}")
            if isinstance(e, (DataError, NetworkError)):
                raise
            raise APIError(f"东方财富API调用失败: {e}", api_name="eastmoney")
    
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
            # 获取主要指数数据
            indices_url = f"{self.base_url}/api/qt/ulist.np/get"
            indices_params = {
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": "m:1+s:2,m:0+t:5",
                "fields": "f12,f14,f2,f3,f4,f5,f6"
            }
            
            response = self.session.get(indices_url, params=indices_params, timeout=self.timeout)
            response.raise_for_status()
            
            indices_data = response.json()
            
            # 转换为标准格式
            result = {
                "indices": self._format_indices_data(indices_data.get("data", {}).get("diff", [])),
                "sectors": [],  # 东方财富板块数据需要单独接口
                "timestamp": datetime.now().isoformat(),
                "source": "eastmoney"
            }
            
            logger.debug("获取市场概览数据成功")
            return result
            
        except requests.RequestException as e:
            logger.error(f"网络请求失败: {e}")
            raise NetworkError(f"东方财富API请求失败: {e}")
        except Exception as e:
            logger.error(f"获取市场概览数据失败: {e}")
            if isinstance(e, NetworkError):
                raise
            raise APIError(f"东方财富API调用失败: {e}", api_name="eastmoney")
    
    def _get_secid(self, symbol: str) -> str:
        """
        获取东方财富的secid
        
        Args:
            symbol: 股票代码
            
        Returns:
            secid字符串
        """
        if symbol.startswith("6"):
            return f"1.{symbol}"  # 上海交易所
        elif symbol.startswith(("0", "3")):
            return f"0.{symbol}"  # 深圳交易所
        else:
            return f"1.{symbol}"  # 默认上海交易所
    
    def _format_realtime_data(self, data: Dict[str, Any], symbol: str) -> Dict[str, Any]:
        """格式化实时数据"""
        return {
            "symbol": symbol,
            "name": data.get("f58", ""),
            "price": float(data.get("f43", 0)) / 100,  # 东方财富价格需要除以100
            "change": float(data.get("f44", 0)) / 100,
            "change_pct": float(data.get("f45", 0)) / 100,
            "volume": int(data.get("f47", 0)),
            "turnover": float(data.get("f48", 0)),
            "open": float(data.get("f46", 0)) / 100,
            "high": float(data.get("f44", 0)) / 100,
            "low": float(data.get("f45", 0)) / 100,
            "pre_close": float(data.get("f60", 0)) / 100,
            "timestamp": datetime.now().isoformat(),
            "source": "eastmoney"
        }
    
    def _format_indices_data(self, data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化指数数据"""
        indices = []
        
        for item in data_list:
            indices.append({
                "code": item.get("f12", ""),
                "name": item.get("f14", ""),
                "value": float(item.get("f2", 0)),
                "change": float(item.get("f4", 0)),
                "change_pct": float(item.get("f3", 0)),
            })
        
        return indices
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            是否健康
        """
        try:
            # 尝试获取简单数据
            url = f"{self.base_url}/api/qt/ulist.np/get"
            params = {
                "fltt": "2",
                "invt": "2", 
                "fid": "f3",
                "fs": "m:1+s:2",
                "fields": "f12,f14"
            }
            
            response = self.session.get(url, params=params, timeout=10)
            return response.status_code == 200
            
        except Exception as e:
            logger.warning(f"东方财富健康检查失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        if self.session:
            self.session.close()
        logger.info("东方财富客户端已关闭")
