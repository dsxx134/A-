# -*- coding: utf-8 -*-
"""
AKShare客户端 - 数据访问层
严格确保所有API调用都是真实的，绝不允许Mock数据
这是与AKShare API交互的唯一入口，所有数据都必须经过验证
"""

import akshare as ak
import pandas as pd
import logging
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import sys
import os

# 添加父目录到路径以便导入utils模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.api_validator import (
    verify_real_api_call, 
    verify_network_connection,
    cross_validate_data,
    increment_error_count,
    reset_error_count,
    APIValidationError,
    MockDataDetectedError,
    DataFreshnessError
)

# 配置日志
logger = logging.getLogger(__name__)

class AKShareClient:
    """
    AKShare客户端类
    负责所有与AKShare API的交互，确保数据真实性
    """
    
    def __init__(self):
        """初始化AKShare客户端"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.cache = {}  # 简单的内存缓存
        self.cache_ttl = 300  # 缓存5分钟
        
        # 启动时验证网络连接
        self.logger.info("🚀 初始化AKShare客户端...")
        if not verify_network_connection():
            error_msg = "AKShare服务不可用，需要人工介入"
            self.logger.error(f"❌ {error_msg}")
            increment_error_count('network_failures')
            raise ConnectionError(error_msg)
        
        self.logger.info("✅ AKShare客户端初始化成功")
    
    def _get_cache_key(self, method: str, **kwargs) -> str:
        """生成缓存键"""
        key_parts = [method]
        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}={v}")
        return "|".join(key_parts)
    
    def _get_from_cache(self, cache_key: str) -> Optional[pd.DataFrame]:
        """从缓存获取数据"""
        if cache_key in self.cache:
            data, timestamp = self.cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                self.logger.debug(f"📦 从缓存获取数据: {cache_key}")
                return data
            else:
                # 缓存过期，删除
                del self.cache[cache_key]
        return None
    
    def _save_to_cache(self, cache_key: str, data: pd.DataFrame):
        """保存数据到缓存"""
        self.cache[cache_key] = (data.copy(), time.time())
        self.logger.debug(f"💾 数据已缓存: {cache_key}")
    
    def get_realtime_data(self) -> pd.DataFrame:
        """
        获取实时行情数据 - 必须是真实数据
        
        Returns:
            pd.DataFrame: 验证过的真实实时行情数据
            
        Raises:
            APIValidationError: 无法获取真实数据
        """
        cache_key = self._get_cache_key("realtime_data")
        
        # 尝试从缓存获取
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data
        
        try:
            self.logger.info("📡 获取实时行情数据...")
            
            # 调用AKShare真实API
            data = ak.stock_zh_a_spot_em()
            
            # 严格验证数据真实性
            verify_real_api_call(
                data, 
                "实时行情",
                min_records=1000,  # 实时数据应该有足够多的股票
                required_columns=['代码', '名称', '最新价', '涨跌幅']
            )
            
            # 验证通过，保存到缓存
            self._save_to_cache(cache_key, data)
            
            # 重置错误计数
            reset_error_count('api_failures')
            
            self.logger.info(f"✅ 成功获取{len(data)}条实时行情数据")
            return data
            
        except (MockDataDetectedError, DataFreshnessError, APIValidationError) as e:
            self.logger.error(f"❌ 实时数据验证失败: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"无法获取真实实时数据: {str(e)}")
        except Exception as e:
            self.logger.error(f"❌ 获取实时数据异常: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"获取实时数据失败，需要人工介入: {str(e)}")
    
    def get_stock_history(self, symbol: str, period: str = "daily", 
                         start_date: Optional[str] = None, 
                         end_date: Optional[str] = None,
                         adjust: str = "") -> pd.DataFrame:
        """
        获取历史数据 - 必须是真实数据
        
        Args:
            symbol: 股票代码
            period: 周期 (daily, weekly, monthly)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            adjust: 复权类型
            
        Returns:
            pd.DataFrame: 验证过的真实历史数据
            
        Raises:
            APIValidationError: 无法获取真实数据
        """
        cache_key = self._get_cache_key(
            "stock_history", 
            symbol=symbol, 
            period=period,
            start_date=start_date,
            end_date=end_date,
            adjust=adjust
        )
        
        # 尝试从缓存获取
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data
        
        try:
            self.logger.info(f"📈 获取{symbol}历史数据...")
            
            # 调用AKShare真实API
            data = ak.stock_zh_a_hist(
                symbol=symbol, 
                period=period,
                start_date=start_date,
                end_date=end_date,
                adjust=adjust
            )
            
            # 严格验证数据真实性
            verify_real_api_call(
                data, 
                f"历史数据-{symbol}",
                min_records=10,
                required_columns=['日期', '开盘', '收盘', '最高', '最低', '成交量'],
                max_age_days=7  # 历史数据允许稍微宽松一些
            )
            
            # 验证通过，保存到缓存
            self._save_to_cache(cache_key, data)
            
            # 重置错误计数
            reset_error_count('api_failures')
            
            self.logger.info(f"✅ 成功获取{symbol}的{len(data)}条历史数据")
            return data
            
        except (MockDataDetectedError, DataFreshnessError, APIValidationError) as e:
            self.logger.error(f"❌ {symbol}历史数据验证失败: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"无法获取{symbol}真实历史数据: {str(e)}")
        except Exception as e:
            self.logger.error(f"❌ 获取{symbol}历史数据异常: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"获取{symbol}历史数据失败，需要人工介入: {str(e)}")
    
    def get_stock_info(self, symbol: str) -> pd.DataFrame:
        """
        获取个股信息 - 必须是真实数据
        
        Args:
            symbol: 股票代码
            
        Returns:
            pd.DataFrame: 验证过的真实个股信息
            
        Raises:
            APIValidationError: 无法获取真实数据
        """
        cache_key = self._get_cache_key("stock_info", symbol=symbol)
        
        # 尝试从缓存获取
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data
        
        try:
            self.logger.info(f"ℹ️ 获取{symbol}个股信息...")
            
            # 调用AKShare真实API
            data = ak.stock_individual_info_em(symbol=symbol)
            
            # 严格验证数据真实性
            verify_real_api_call(
                data, 
                f"个股信息-{symbol}",
                min_records=5,
                required_columns=['item', 'value']
            )
            
            # 验证通过，保存到缓存
            self._save_to_cache(cache_key, data)
            
            # 重置错误计数
            reset_error_count('api_failures')
            
            self.logger.info(f"✅ 成功获取{symbol}个股信息")
            return data
            
        except (MockDataDetectedError, DataFreshnessError, APIValidationError) as e:
            self.logger.error(f"❌ {symbol}个股信息验证失败: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"无法获取{symbol}真实信息: {str(e)}")
        except Exception as e:
            self.logger.error(f"❌ 获取{symbol}个股信息异常: {e}")
            increment_error_count('api_failures')
            raise APIValidationError(f"获取{symbol}个股信息失败，需要人工介入: {str(e)}")
    
    def validate_data_consistency(self, symbol: str) -> bool:
        """
        验证数据一致性
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 验证通过返回True
        """
        try:
            result = cross_validate_data(symbol)
            if result:
                reset_error_count('data_inconsistencies')
            return result
        except Exception as e:
            self.logger.error(f"❌ {symbol}数据一致性验证失败: {e}")
            increment_error_count('data_inconsistencies')
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            'cache_size': len(self.cache),
            'cache_keys': list(self.cache.keys()),
            'cache_ttl': self.cache_ttl
        }
