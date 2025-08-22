# -*- coding: utf-8 -*-
"""
市场服务模块
提供市场概览、板块分析等业务功能
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from ..data.sources import DataSourceManager
from ..data.processors import MarketDataProcessor
from ..core.exceptions import BusinessLogicError, DataError

logger = logging.getLogger(__name__)

class MarketService:
    """市场服务类"""
    
    def __init__(self):
        """初始化市场服务"""
        self.data_manager = DataSourceManager()
        self.processor = MarketDataProcessor()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def get_market_overview(self) -> Dict[str, Any]:
        """
        获取市场概览
        
        Returns:
            市场概览数据
        """
        try:
            # 获取主要指数数据
            indices = self._get_major_indices()
            
            # 获取板块数据
            sectors = self._get_sector_data()
            
            # 获取市场统计
            market_stats = self._get_market_statistics()
            
            # 组装数据
            overview = {
                'indices': indices,
                'sectors': sectors,
                'statistics': market_stats,
                'update_time': datetime.now().isoformat()
            }
            
            # 处理数据
            processed_data = self.processor.process(overview)
            
            self.logger.info("成功获取市场概览数据")
            return processed_data
            
        except Exception as e:
            self.logger.error(f"获取市场概览失败: {e}")
            raise BusinessLogicError(f"获取市场概览失败: {e}", operation="get_market_overview")
    
    def _get_major_indices(self) -> List[Dict[str, Any]]:
        """获取主要指数数据"""
        try:
            # 主要指数代码
            index_codes = ['000001', '399001', '399006']  # 上证指数、深证成指、创业板指
            indices = []

            for code in index_codes:
                try:
                    data = self.data_manager.get_index_data(code)
                    if data and isinstance(data, dict):
                        index_info = {
                            'code': code,
                            'name': data.get('name', self._get_index_name(code)),
                            'current': float(data.get('close', 0)),
                            'change': float(data.get('change', 0)),
                            'change_pct': float(data.get('change_pct', 0)),
                            'volume': float(data.get('volume', 0)),
                            'amount': float(data.get('amount', 0))
                        }
                        indices.append(index_info)
                except Exception as e:
                    self.logger.warning(f"获取指数{code}数据失败: {e}")
                    continue

            return indices

        except Exception as e:
            self.logger.error(f"获取主要指数数据失败: {e}")
            return []
    
    def _get_sector_data(self) -> List[Dict[str, Any]]:
        """获取板块数据"""
        try:
            # 获取板块涨跌幅数据
            sector_data = self.data_manager.get_sector_data()

            if sector_data is None:
                return []

            # 处理板块数据
            if isinstance(sector_data, dict) and 'sectors' in sector_data:
                return sector_data['sectors']

            return []

        except Exception as e:
            self.logger.error(f"获取板块数据失败: {e}")
            return []
    
    def _get_market_statistics(self) -> Dict[str, Any]:
        """获取市场统计数据"""
        try:
            # 获取涨跌分布
            market_stats = self.data_manager.get_market_statistics()

            if market_stats is None:
                return self._get_default_statistics()

            return {
                'total_stocks': market_stats.get('total_stocks', 0),
                'rising_stocks': market_stats.get('rising_stocks', 0),
                'falling_stocks': market_stats.get('falling_stocks', 0),
                'unchanged_stocks': market_stats.get('unchanged_stocks', 0),
                'limit_up': market_stats.get('limit_up', 0),
                'limit_down': market_stats.get('limit_down', 0),
                'turnover_rate': market_stats.get('turnover_rate', 0),
                'total_amount': market_stats.get('total_amount', 0)
            }

        except Exception as e:
            self.logger.error(f"获取市场统计失败: {e}")
            return self._get_default_statistics()
    
    def _get_index_name(self, code: str) -> str:
        """获取指数名称"""
        index_names = {
            '000001': '上证指数',
            '399001': '深证成指',
            '399006': '创业板指'
        }
        return index_names.get(code, f'指数{code}')
    
    def _get_default_statistics(self) -> Dict[str, Any]:
        """获取默认统计数据"""
        return {
            'total_stocks': 0,
            'rising_stocks': 0,
            'falling_stocks': 0,
            'unchanged_stocks': 0,
            'limit_up': 0,
            'limit_down': 0,
            'turnover_rate': 0,
            'total_amount': 0
        }
    
    def get_sector_analysis(self, sector_name: Optional[str] = None) -> Dict[str, Any]:
        """
        获取板块分析
        
        Args:
            sector_name: 板块名称，为空时返回所有板块
            
        Returns:
            板块分析数据
        """
        try:
            if sector_name:
                # 获取特定板块数据
                sector_data = self.data_manager.get_sector_stocks(sector_name)
            else:
                # 获取所有板块数据
                sector_data = self.data_manager.get_all_sectors()
            
            if sector_data is None or sector_data.empty:
                return {'sectors': [], 'total': 0}
            
            # 处理数据
            processed_data = self.processor.process(sector_data)
            
            return {
                'sectors': processed_data.get('data', []),
                'total': len(processed_data.get('data', [])),
                'update_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"获取板块分析失败: {e}")
            raise BusinessLogicError(f"获取板块分析失败: {e}", operation="get_sector_analysis")
    
    def get_market_sentiment(self) -> Dict[str, Any]:
        """
        获取市场情绪分析
        
        Returns:
            市场情绪数据
        """
        try:
            # 获取市场情绪指标
            sentiment_data = self.data_manager.get_market_sentiment()
            
            if sentiment_data is None:
                return self._get_default_sentiment()
            
            return {
                'fear_greed_index': sentiment_data.get('fear_greed_index', 50),
                'volatility_index': sentiment_data.get('volatility_index', 0),
                'momentum_score': sentiment_data.get('momentum_score', 0),
                'sentiment_level': sentiment_data.get('sentiment_level', 'neutral'),
                'update_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"获取市场情绪失败: {e}")
            return self._get_default_sentiment()
    
    def _get_default_sentiment(self) -> Dict[str, Any]:
        """获取默认情绪数据"""
        return {
            'fear_greed_index': 50,
            'volatility_index': 0,
            'momentum_score': 0,
            'sentiment_level': 'neutral',
            'update_time': datetime.now().isoformat()
        }
