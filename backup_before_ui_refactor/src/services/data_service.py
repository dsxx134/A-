# -*- coding: utf-8 -*-
"""
数据服务层 - 业务逻辑核心
整合数据访问和处理，提供高级业务功能
严格确保所有业务逻辑都基于验证过的真实数据
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional, Tuple, Any
import sys
import os

# 添加路径以便导入其他模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.akshare_client import AKShareClient
from data.data_processor import DataProcessor
from utils.api_validator import (
    verify_real_api_call, 
    cross_validate_data,
    APIValidationError
)

logger = logging.getLogger(__name__)

class DataService:
    """
    数据服务类
    提供高级数据分析和业务功能
    """
    
    def __init__(self):
        """初始化数据服务"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.client = AKShareClient()
        self.processor = DataProcessor()
        
        self.logger.info("🔧 数据服务初始化完成")
    
    def get_market_overview(self) -> Tuple[Dict, pd.DataFrame]:
        """
        获取市场概览 - 必须是真实数据
        
        Returns:
            Tuple[Dict, pd.DataFrame]: (市场概览摘要, 实时行情数据)
            
        Raises:
            APIValidationError: 无法获取真实数据
        """
        try:
            self.logger.info("📊 获取市场概览数据...")
            
            # 获取实时行情数据
            raw_data = self.client.get_realtime_data()
            
            # 二次验证数据真实性（额外安全检查）
            verify_real_api_call(raw_data, "市场概览二次验证", min_records=1000)
            
            # 清洗数据
            cleaned_data = self.processor.clean_realtime_data(raw_data)
            
            # 生成市场摘要
            market_summary = self.processor.get_market_summary(cleaned_data)
            
            # 添加验证信息
            market_summary.update({
                'validation_status': '✅ 真实数据验证通过',
                'data_source': 'AKShare真实API',
                'validation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'total_records': len(cleaned_data)
            })
            
            self.logger.info(f"✅ 市场概览获取成功: {len(cleaned_data)}只股票")
            return market_summary, cleaned_data
            
        except APIValidationError:
            # 重新抛出验证异常
            raise
        except Exception as e:
            self.logger.error(f"❌ 获取市场概览失败: {e}")
            raise APIValidationError(f"无法获取真实市场数据，需要人工介入: {str(e)}")
    
    def get_stock_analysis(self, symbol: str, days: int = 30) -> Dict[str, Any]:
        """
        获取个股分析 - 必须是真实数据
        
        Args:
            symbol: 股票代码
            days: 分析天数
            
        Returns:
            Dict: 个股分析结果
            
        Raises:
            APIValidationError: 无法获取真实数据
        """
        try:
            self.logger.info(f"🔍 分析股票 {symbol}...")
            
            # 计算日期范围
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
            
            # 获取历史数据
            hist_data = self.client.get_stock_history(
                symbol=symbol, 
                start_date=start_date, 
                end_date=end_date
            )
            
            # 获取个股信息
            stock_info = self.client.get_stock_info(symbol)
            
            # 交叉验证数据一致性（关键安全检查）
            if not self.client.validate_data_consistency(symbol):
                raise APIValidationError(f"{symbol} 数据源不一致，疑似Mock数据")
            
            # 清洗和处理历史数据
            cleaned_hist_data = self.processor.clean_historical_data(hist_data)
            
            # 计算技术指标
            technical_data = self.processor.calculate_technical_indicators(cleaned_hist_data)
            
            # 生成分析结果
            analysis_result = self._generate_stock_analysis(symbol, technical_data, stock_info)
            
            self.logger.info(f"✅ {symbol} 分析完成")
            return analysis_result
            
        except APIValidationError:
            # 重新抛出验证异常
            raise
        except Exception as e:
            self.logger.error(f"❌ 分析{symbol}失败: {e}")
            raise APIValidationError(f"无法分析{symbol}，需要人工介入: {str(e)}")
    
    def _generate_stock_analysis(self, symbol: str, 
                               technical_data: pd.DataFrame, 
                               stock_info: pd.DataFrame) -> Dict[str, Any]:
        """
        生成股票分析结果
        
        Args:
            symbol: 股票代码
            technical_data: 技术指标数据
            stock_info: 股票信息
            
        Returns:
            Dict: 分析结果
        """
        if technical_data.empty:
            raise APIValidationError(f"{symbol} 技术数据为空")
        
        # 获取最新数据
        latest = technical_data.iloc[-1]
        previous = technical_data.iloc[-2] if len(technical_data) > 1 else latest
        
        # 基础价格信息
        latest_price = float(latest['close'])
        price_change = float(latest_price - previous['close']) if len(technical_data) > 1 else 0
        price_change_pct = (price_change / previous['close'] * 100) if previous['close'] != 0 else 0
        
        # 技术指标分析
        technical_analysis = {}
        
        # 移动平均线分析
        ma_analysis = {}
        for period in [5, 10, 20]:
            ma_col = f'MA{period}'
            if ma_col in technical_data.columns and not pd.isna(latest[ma_col]):
                ma_value = float(latest[ma_col])
                ma_analysis[f'ma{period}'] = ma_value
                ma_analysis[f'ma{period}_signal'] = '多头' if latest_price > ma_value else '空头'
        
        # RSI分析
        rsi_analysis = {}
        if 'RSI' in technical_data.columns and not pd.isna(latest['RSI']):
            rsi_value = float(latest['RSI'])
            rsi_analysis['rsi'] = rsi_value
            if rsi_value > 70:
                rsi_analysis['signal'] = '超买'
            elif rsi_value < 30:
                rsi_analysis['signal'] = '超卖'
            else:
                rsi_analysis['signal'] = '正常'
        
        # MACD分析
        macd_analysis = {}
        if all(col in technical_data.columns for col in ['MACD', 'MACD_Signal']):
            if not pd.isna(latest['MACD']) and not pd.isna(latest['MACD_Signal']):
                macd_value = float(latest['MACD'])
                signal_value = float(latest['MACD_Signal'])
                macd_analysis['macd'] = macd_value
                macd_analysis['signal'] = signal_value
                macd_analysis['trend'] = '多头' if macd_value > signal_value else '空头'
        
        # 成交量分析
        volume_analysis = {}
        if 'volume' in technical_data.columns:
            latest_volume = int(latest['volume'])
            avg_volume = int(technical_data['volume'].tail(20).mean())
            volume_analysis['latest_volume'] = latest_volume
            volume_analysis['avg_volume'] = avg_volume
            volume_analysis['volume_ratio'] = latest_volume / avg_volume if avg_volume > 0 else 1
        
        # 综合分析结果
        analysis_result = {
            'symbol': symbol,
            'data': technical_data,
            'basic_info': {
                'latest_price': latest_price,
                'price_change': price_change,
                'price_change_pct': price_change_pct,
                'latest_volume': volume_analysis.get('latest_volume', 0),
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            'technical_indicators': {
                'ma_analysis': ma_analysis,
                'rsi_analysis': rsi_analysis,
                'macd_analysis': macd_analysis,
                'volume_analysis': volume_analysis
            },
            'stock_info': stock_info,
            'validation_info': {
                'data_source': 'AKShare真实API',
                'validation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'cross_validation': '✅ 通过',
                'data_records': len(technical_data)
            }
        }
        
        return analysis_result
    
    def get_top_gainers_losers(self, limit: int = 20) -> Dict[str, pd.DataFrame]:
        """
        获取涨跌幅排行榜
        
        Args:
            limit: 返回数量限制
            
        Returns:
            Dict: 包含涨幅榜和跌幅榜的字典
        """
        try:
            self.logger.info("📈 获取涨跌幅排行榜...")
            
            # 获取实时数据
            _, realtime_data = self.get_market_overview()
            
            # 获取涨幅榜
            top_gainers = self.processor.filter_top_stocks(
                realtime_data, 
                sort_by='涨跌幅', 
                ascending=False, 
                limit=limit
            )
            
            # 获取跌幅榜
            top_losers = self.processor.filter_top_stocks(
                realtime_data, 
                sort_by='涨跌幅', 
                ascending=True, 
                limit=limit
            )
            
            result = {
                'top_gainers': top_gainers,
                'top_losers': top_losers,
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'data_source': 'AKShare真实API'
            }
            
            self.logger.info("✅ 涨跌幅排行榜获取成功")
            return result
            
        except Exception as e:
            self.logger.error(f"❌ 获取排行榜失败: {e}")
            raise APIValidationError(f"无法获取排行榜数据: {str(e)}")
    
    def compare_stocks(self, symbols: List[str], days: int = 30) -> Dict[str, Any]:
        """
        多股对比分析
        
        Args:
            symbols: 股票代码列表
            days: 对比天数
            
        Returns:
            Dict: 对比分析结果
        """
        try:
            self.logger.info(f"🔄 对比分析股票: {symbols}")
            
            if len(symbols) > 10:
                raise ValueError("最多支持10只股票对比")
            
            comparison_data = {}
            historical_data = {}
            
            # 获取每只股票的数据
            for symbol in symbols:
                try:
                    analysis = self.get_stock_analysis(symbol, days)
                    comparison_data[symbol] = analysis['basic_info']
                    historical_data[symbol] = analysis['data']
                except Exception as e:
                    self.logger.warning(f"⚠️ 获取{symbol}数据失败: {e}")
                    continue
            
            # 计算相关性矩阵
            correlation_matrix = self.processor.calculate_correlation_matrix(
                list(comparison_data.keys()), 
                historical_data
            )
            
            result = {
                'symbols': list(comparison_data.keys()),
                'comparison_data': comparison_data,
                'historical_data': historical_data,
                'correlation_matrix': correlation_matrix,
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'data_source': 'AKShare真实API'
            }
            
            self.logger.info(f"✅ 股票对比分析完成: {len(comparison_data)}只股票")
            return result
            
        except Exception as e:
            self.logger.error(f"❌ 股票对比失败: {e}")
            raise APIValidationError(f"无法进行股票对比: {str(e)}")
    
    def get_service_status(self) -> Dict[str, Any]:
        """
        获取服务状态信息
        
        Returns:
            Dict: 服务状态
        """
        try:
            cache_stats = self.client.get_cache_stats()
            
            status = {
                'service_status': '✅ 正常运行',
                'data_source': 'AKShare真实API',
                'cache_stats': cache_stats,
                'last_check': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'validation_enabled': True,
                'mock_mode': False  # 严格禁止Mock模式
            }
            
            return status
            
        except Exception as e:
            self.logger.error(f"❌ 获取服务状态失败: {e}")
            return {
                'service_status': '❌ 异常',
                'error': str(e),
                'last_check': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
