# -*- coding: utf-8 -*-
"""
分析服务模块
提供技术分析、基本面分析等功能
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from ..data.sources import DataSourceManager
from ..data.processors import TechnicalIndicatorProcessor
from ..features.optimized_indicators import OptimizedTechnicalIndicators
from ..core.exceptions import BusinessLogicError, DataError

logger = logging.getLogger(__name__)

class AnalysisService:
    """分析服务类"""
    
    def __init__(self):
        """初始化分析服务"""
        self.data_manager = DataSourceManager()
        self.processor = TechnicalIndicatorProcessor()
        self.indicators = OptimizedTechnicalIndicators()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def get_technical_analysis(self, symbol: str, period: str = "1d") -> Dict[str, Any]:
        """
        获取技术分析
        
        Args:
            symbol: 股票代码
            period: 时间周期
            
        Returns:
            技术分析结果
        """
        try:
            # 获取股票数据
            stock_data = self.data_manager.get_stock_data(symbol, period=period)
            
            if stock_data is None or stock_data.empty:
                raise DataError(f"无法获取股票{symbol}的数据")
            
            # 计算技术指标
            technical_data = self.processor.process(stock_data)
            
            # 生成分析结果
            analysis = self._generate_technical_analysis(technical_data)
            
            self.logger.info(f"成功生成股票{symbol}的技术分析")
            return analysis
            
        except Exception as e:
            self.logger.error(f"技术分析失败: {e}")
            raise BusinessLogicError(f"技术分析失败: {e}", operation="get_technical_analysis")
    
    def _generate_technical_analysis(self, data: pd.DataFrame) -> Dict[str, Any]:
        """生成技术分析结果"""
        if data.empty:
            return self._get_default_analysis()
        
        latest = data.iloc[-1]
        
        # 趋势分析
        trend_analysis = self._analyze_trend(data)
        
        # 支撑阻力分析
        support_resistance = self._analyze_support_resistance(data)
        
        # 技术指标分析
        indicator_analysis = self._analyze_indicators(data)
        
        # 综合评分
        overall_score = self._calculate_overall_score(trend_analysis, indicator_analysis)
        
        return {
            'trend': trend_analysis,
            'support_resistance': support_resistance,
            'indicators': indicator_analysis,
            'overall_score': overall_score,
            'recommendation': self._get_recommendation(overall_score),
            'update_time': datetime.now().isoformat()
        }
    
    def _analyze_trend(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析趋势"""
        if len(data) < 20:
            return {'direction': 'unknown', 'strength': 0, 'confidence': 0}
        
        # 使用移动平均线判断趋势
        ma5 = data['close'].rolling(5).mean().iloc[-1]
        ma20 = data['close'].rolling(20).mean().iloc[-1]
        current_price = data['close'].iloc[-1]
        
        # 趋势方向
        if ma5 > ma20 and current_price > ma5:
            direction = 'up'
            strength = min(((ma5 - ma20) / ma20) * 100, 100)
        elif ma5 < ma20 and current_price < ma5:
            direction = 'down'
            strength = min(((ma20 - ma5) / ma20) * 100, 100)
        else:
            direction = 'sideways'
            strength = 0
        
        # 置信度
        confidence = min(abs(strength) * 2, 100)
        
        return {
            'direction': direction,
            'strength': round(strength, 2),
            'confidence': round(confidence, 2)
        }
    
    def _analyze_support_resistance(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析支撑阻力位"""
        if len(data) < 20:
            return {'support': 0, 'resistance': 0}
        
        # 简单的支撑阻力计算
        recent_data = data.tail(20)
        current_price = data['close'].iloc[-1]
        
        # 支撑位：近期最低价
        support = recent_data['low'].min()
        
        # 阻力位：近期最高价
        resistance = recent_data['high'].max()
        
        return {
            'support': round(support, 2),
            'resistance': round(resistance, 2),
            'current': round(current_price, 2)
        }
    
    def _analyze_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析技术指标"""
        indicators = {}
        
        if len(data) < 14:
            return indicators
        
        latest = data.iloc[-1]
        
        # MACD分析
        if 'macd' in data.columns and 'macd_signal' in data.columns:
            macd_signal = 'buy' if latest['macd'] > latest['macd_signal'] else 'sell'
            indicators['macd'] = {
                'signal': macd_signal,
                'value': round(latest['macd'], 4),
                'signal_line': round(latest['macd_signal'], 4)
            }
        
        # RSI分析
        if 'rsi' in data.columns:
            rsi_value = latest['rsi']
            if rsi_value > 70:
                rsi_signal = 'overbought'
            elif rsi_value < 30:
                rsi_signal = 'oversold'
            else:
                rsi_signal = 'neutral'
            
            indicators['rsi'] = {
                'signal': rsi_signal,
                'value': round(rsi_value, 2)
            }
        
        # 布林带分析
        if all(col in data.columns for col in ['bb_upper', 'bb_lower', 'bb_middle']):
            current_price = latest['close']
            bb_upper = latest['bb_upper']
            bb_lower = latest['bb_lower']
            
            if current_price > bb_upper:
                bb_signal = 'overbought'
            elif current_price < bb_lower:
                bb_signal = 'oversold'
            else:
                bb_signal = 'normal'
            
            indicators['bollinger'] = {
                'signal': bb_signal,
                'upper': round(bb_upper, 2),
                'lower': round(bb_lower, 2),
                'position': round((current_price - bb_lower) / (bb_upper - bb_lower) * 100, 2)
            }
        
        return indicators
    
    def _calculate_overall_score(self, trend: Dict, indicators: Dict) -> int:
        """计算综合评分"""
        score = 50  # 基础分数
        
        # 趋势评分
        if trend['direction'] == 'up':
            score += trend['strength'] * 0.3
        elif trend['direction'] == 'down':
            score -= trend['strength'] * 0.3
        
        # 指标评分
        for indicator_name, indicator_data in indicators.items():
            signal = indicator_data.get('signal', 'neutral')
            
            if signal in ['buy', 'oversold']:
                score += 10
            elif signal in ['sell', 'overbought']:
                score -= 10
        
        return max(0, min(100, int(score)))
    
    def _get_recommendation(self, score: int) -> str:
        """获取投资建议"""
        if score >= 70:
            return 'strong_buy'
        elif score >= 60:
            return 'buy'
        elif score >= 40:
            return 'hold'
        elif score >= 30:
            return 'sell'
        else:
            return 'strong_sell'
    
    def _get_default_analysis(self) -> Dict[str, Any]:
        """获取默认分析结果"""
        return {
            'trend': {'direction': 'unknown', 'strength': 0, 'confidence': 0},
            'support_resistance': {'support': 0, 'resistance': 0, 'current': 0},
            'indicators': {},
            'overall_score': 50,
            'recommendation': 'hold',
            'update_time': datetime.now().isoformat()
        }
    
    def compare_stocks(self, symbols: List[str], period: str = "1d") -> Dict[str, Any]:
        """
        比较多只股票
        
        Args:
            symbols: 股票代码列表
            period: 时间周期
            
        Returns:
            比较结果
        """
        try:
            comparisons = []
            
            for symbol in symbols:
                try:
                    analysis = self.get_technical_analysis(symbol, period)
                    comparisons.append({
                        'symbol': symbol,
                        'score': analysis['overall_score'],
                        'recommendation': analysis['recommendation'],
                        'trend': analysis['trend']['direction']
                    })
                except Exception as e:
                    self.logger.warning(f"分析股票{symbol}失败: {e}")
                    continue
            
            # 按评分排序
            comparisons.sort(key=lambda x: x['score'], reverse=True)
            
            return {
                'comparisons': comparisons,
                'best_pick': comparisons[0] if comparisons else None,
                'total_analyzed': len(comparisons),
                'update_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"股票比较失败: {e}")
            raise BusinessLogicError(f"股票比较失败: {e}", operation="compare_stocks")
