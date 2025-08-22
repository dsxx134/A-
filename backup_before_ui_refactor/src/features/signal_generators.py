# -*- coding: utf-8 -*-
"""
信号生成器模块 - 提供各种交易信号生成策略
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from .backtesting_engine import SignalGenerator
from .technical_indicators import TechnicalIndicators
from .optimized_indicators import OptimizedTechnicalIndicators

logger = logging.getLogger(__name__)

class MovingAverageCrossoverSignal(SignalGenerator):
    """移动平均线交叉信号生成器"""
    
    def __init__(self, fast_period: int = 5, slow_period: int = 20):
        """
        初始化移动平均线交叉信号生成器
        
        Args:
            fast_period: 快速移动平均周期
            slow_period: 慢速移动平均周期
        """
        super().__init__(f"MA_Cross_{fast_period}_{slow_period}")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.indicators = OptimizedTechnicalIndicators()
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成移动平均线交叉信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if len(data) < self.slow_period:
            return pd.Series(0, index=data.index)
        
        # 计算快慢移动平均线
        fast_ma = self.indicators.calculate_ma_optimized(data['close'], self.fast_period)
        slow_ma = self.indicators.calculate_ma_optimized(data['close'], self.slow_period)
        
        fast_values = pd.Series(fast_ma.values, index=data.index)
        slow_values = pd.Series(slow_ma.values, index=data.index)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        
        for i in range(1, len(data)):
            if i >= self.slow_period:
                # 金叉：快线上穿慢线
                if (fast_values.iloc[i] > slow_values.iloc[i] and 
                    fast_values.iloc[i-1] <= slow_values.iloc[i-1]):
                    signals.iloc[i] = 1.0
                
                # 死叉：快线下穿慢线
                elif (fast_values.iloc[i] < slow_values.iloc[i] and 
                      fast_values.iloc[i-1] >= slow_values.iloc[i-1]):
                    signals.iloc[i] = -1.0
        
        return signals

class RSISignal(SignalGenerator):
    """RSI信号生成器"""
    
    def __init__(self, period: int = 14, overbought: float = 70, oversold: float = 30):
        """
        初始化RSI信号生成器
        
        Args:
            period: RSI计算周期
            overbought: 超买阈值
            oversold: 超卖阈值
        """
        super().__init__(f"RSI_{period}")
        self.period = period
        self.overbought = overbought
        self.oversold = oversold
        self.indicators = OptimizedTechnicalIndicators()
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成RSI信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if len(data) < self.period:
            return pd.Series(0, index=data.index)
        
        # 计算RSI
        rsi_result = self.indicators.calculate_rsi(data['close'], self.period)
        rsi_values = pd.Series(rsi_result.values, index=data.index)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        
        for i in range(1, len(data)):
            if i >= self.period:
                current_rsi = rsi_values.iloc[i]
                prev_rsi = rsi_values.iloc[i-1]
                
                # 超卖反转信号
                if prev_rsi <= self.oversold and current_rsi > self.oversold:
                    signals.iloc[i] = 0.8
                
                # 超买反转信号
                elif prev_rsi >= self.overbought and current_rsi < self.overbought:
                    signals.iloc[i] = -0.8
        
        return signals

class MACDSignal(SignalGenerator):
    """MACD信号生成器"""
    
    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9):
        """
        初始化MACD信号生成器
        
        Args:
            fast: 快速EMA周期
            slow: 慢速EMA周期
            signal: 信号线周期
        """
        super().__init__(f"MACD_{fast}_{slow}_{signal}")
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self.indicators = OptimizedTechnicalIndicators()
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成MACD信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if len(data) < self.slow + self.signal:
            return pd.Series(0, index=data.index)
        
        # 计算MACD
        macd_results = self.indicators.calculate_macd(data['close'], self.fast, self.slow, self.signal)
        
        macd_line = pd.Series(macd_results['MACD_Line'].values, index=data.index)
        signal_line = pd.Series(macd_results['MACD_Signal'].values, index=data.index)
        histogram = pd.Series(macd_results['MACD_Histogram'].values, index=data.index)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        
        for i in range(1, len(data)):
            if i >= self.slow + self.signal:
                # MACD线上穿信号线
                if (macd_line.iloc[i] > signal_line.iloc[i] and 
                    macd_line.iloc[i-1] <= signal_line.iloc[i-1]):
                    # 根据MACD位置调整信号强度
                    if macd_line.iloc[i] < 0:
                        signals.iloc[i] = 0.9  # 零轴下方金叉更强
                    else:
                        signals.iloc[i] = 0.7
                
                # MACD线下穿信号线
                elif (macd_line.iloc[i] < signal_line.iloc[i] and 
                      macd_line.iloc[i-1] >= signal_line.iloc[i-1]):
                    # 根据MACD位置调整信号强度
                    if macd_line.iloc[i] > 0:
                        signals.iloc[i] = -0.9  # 零轴上方死叉更强
                    else:
                        signals.iloc[i] = -0.7
        
        return signals

class BollingerBandsSignal(SignalGenerator):
    """布林带信号生成器"""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0):
        """
        初始化布林带信号生成器
        
        Args:
            period: 计算周期
            std_dev: 标准差倍数
        """
        super().__init__(f"BOLL_{period}_{std_dev}")
        self.period = period
        self.std_dev = std_dev
        self.indicators = OptimizedTechnicalIndicators()
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成布林带信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if len(data) < self.period:
            return pd.Series(0, index=data.index)
        
        # 计算布林带
        boll_results = self.indicators.calculate_bollinger_bands_optimized(
            data['close'], self.period, self.std_dev
        )
        
        upper = pd.Series(boll_results['BOLL_Upper'].values, index=data.index)
        middle = pd.Series(boll_results['BOLL_Middle'].values, index=data.index)
        lower = pd.Series(boll_results['BOLL_Lower'].values, index=data.index)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        close_prices = data['close']
        
        for i in range(1, len(data)):
            if i >= self.period:
                current_price = close_prices.iloc[i]
                prev_price = close_prices.iloc[i-1]
                
                # 价格从下轨反弹
                if (prev_price <= lower.iloc[i-1] and 
                    current_price > lower.iloc[i]):
                    signals.iloc[i] = 0.8
                
                # 价格从上轨回落
                elif (prev_price >= upper.iloc[i-1] and 
                      current_price < upper.iloc[i]):
                    signals.iloc[i] = -0.8
                
                # 价格向中轨回归
                elif current_price < middle.iloc[i] and prev_price >= middle.iloc[i]:
                    signals.iloc[i] = -0.3
                elif current_price > middle.iloc[i] and prev_price <= middle.iloc[i]:
                    signals.iloc[i] = 0.3
        
        return signals

class KDJSignal(SignalGenerator):
    """KDJ信号生成器"""
    
    def __init__(self, period: int = 9, m1: int = 3, m2: int = 3):
        """
        初始化KDJ信号生成器
        
        Args:
            period: 计算周期
            m1: K值平滑参数
            m2: D值平滑参数
        """
        super().__init__(f"KDJ_{period}_{m1}_{m2}")
        self.period = period
        self.m1 = m1
        self.m2 = m2
        self.indicators = OptimizedTechnicalIndicators()
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成KDJ信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if len(data) < self.period:
            return pd.Series(0, index=data.index)
        
        # 计算KDJ
        kdj_results = self.indicators.calculate_kdj(
            data['high'], data['low'], data['close'], 
            self.period, self.m1, self.m2
        )
        
        k_values = pd.Series(kdj_results['KDJ_K'].values, index=data.index)
        d_values = pd.Series(kdj_results['KDJ_D'].values, index=data.index)
        j_values = pd.Series(kdj_results['KDJ_J'].values, index=data.index)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        
        for i in range(1, len(data)):
            if i >= self.period:
                current_k = k_values.iloc[i]
                current_d = d_values.iloc[i]
                prev_k = k_values.iloc[i-1]
                prev_d = d_values.iloc[i-1]
                
                # K线上穿D线（金叉）
                if prev_k <= prev_d and current_k > current_d:
                    if current_k < 20:  # 低位金叉
                        signals.iloc[i] = 0.9
                    elif current_k < 50:
                        signals.iloc[i] = 0.7
                    else:
                        signals.iloc[i] = 0.5
                
                # K线下穿D线（死叉）
                elif prev_k >= prev_d and current_k < current_d:
                    if current_k > 80:  # 高位死叉
                        signals.iloc[i] = -0.9
                    elif current_k > 50:
                        signals.iloc[i] = -0.7
                    else:
                        signals.iloc[i] = -0.5
        
        return signals

class CompositeSignal(SignalGenerator):
    """复合信号生成器"""
    
    def __init__(self, generators: List[SignalGenerator], weights: Optional[List[float]] = None):
        """
        初始化复合信号生成器
        
        Args:
            generators: 信号生成器列表
            weights: 权重列表
        """
        super().__init__("Composite_" + "_".join([g.name for g in generators]))
        self.generators = generators
        self.weights = weights or [1.0] * len(generators)
        
        if len(self.weights) != len(self.generators):
            raise ValueError("权重数量必须与信号生成器数量相同")
        
        # 标准化权重
        total_weight = sum(self.weights)
        self.weights = [w / total_weight for w in self.weights]
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成复合信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列
        """
        if not self.generators:
            return pd.Series(0, index=data.index)
        
        # 生成所有子信号
        all_signals = []
        for generator in self.generators:
            try:
                signals = generator.generate_signals(data)
                all_signals.append(signals)
            except Exception as e:
                logger.error(f"信号生成失败 {generator.name}: {e}")
                all_signals.append(pd.Series(0, index=data.index))
        
        # 加权合并信号
        composite_signals = pd.Series(0, index=data.index)
        for signals, weight in zip(all_signals, self.weights):
            composite_signals += signals * weight
        
        # 限制信号范围在[-1, 1]
        composite_signals = composite_signals.clip(-1, 1)
        
        return composite_signals


# 预定义的信号生成器工厂函数
def create_ma_crossover_signal(fast_period: int = 5, slow_period: int = 20) -> MovingAverageCrossoverSignal:
    """创建移动平均线交叉信号生成器"""
    return MovingAverageCrossoverSignal(fast_period, slow_period)

def create_rsi_signal(period: int = 14, overbought: float = 70, oversold: float = 30) -> RSISignal:
    """创建RSI信号生成器"""
    return RSISignal(period, overbought, oversold)

def create_macd_signal(fast: int = 12, slow: int = 26, signal: int = 9) -> MACDSignal:
    """创建MACD信号生成器"""
    return MACDSignal(fast, slow, signal)

def create_bollinger_signal(period: int = 20, std_dev: float = 2.0) -> BollingerBandsSignal:
    """创建布林带信号生成器"""
    return BollingerBandsSignal(period, std_dev)

def create_kdj_signal(period: int = 9, m1: int = 3, m2: int = 3) -> KDJSignal:
    """创建KDJ信号生成器"""
    return KDJSignal(period, m1, m2)

class TrendFollowingSignal(SignalGenerator):
    """趋势跟踪信号生成器"""

    def __init__(
        self,
        short_ma: int,
        medium_ma: int,
        long_ma: int,
        atr_period: int,
        atr_multiplier: float
    ):
        """
        初始化趋势跟踪信号生成器

        Args:
            short_ma: 短期移动平均
            medium_ma: 中期移动平均
            long_ma: 长期移动平均
            atr_period: ATR周期
            atr_multiplier: ATR倍数
        """
        super().__init__(f"TrendFollowing_{short_ma}_{medium_ma}_{long_ma}")
        self.short_ma = short_ma
        self.medium_ma = medium_ma
        self.long_ma = long_ma
        self.atr_period = atr_period
        self.atr_multiplier = atr_multiplier
        self.indicators = OptimizedTechnicalIndicators()

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成趋势跟踪信号

        Args:
            data: 市场数据

        Returns:
            信号序列
        """
        if len(data) < self.long_ma:
            return pd.Series(0, index=data.index)

        # 计算移动平均线
        short_ma = self.indicators.calculate_ma_optimized(data['close'], self.short_ma)
        medium_ma = self.indicators.calculate_ma_optimized(data['close'], self.medium_ma)
        long_ma = self.indicators.calculate_ma_optimized(data['close'], self.long_ma)

        # 计算ATR
        atr = self.indicators.calculate_atr_optimized(data, self.atr_period)

        # 初始化信号
        signals = pd.Series(0, index=data.index)

        for i in range(self.long_ma, len(data)):
            # 趋势判断：短期 > 中期 > 长期为上升趋势
            uptrend = (short_ma.iloc[i] > medium_ma.iloc[i] > long_ma.iloc[i])
            downtrend = (short_ma.iloc[i] < medium_ma.iloc[i] < long_ma.iloc[i])

            current_price = data['close'].iloc[i]
            current_atr = atr.iloc[i]

            if uptrend:
                # 上升趋势中，价格回调到中期均线附近时买入
                if (current_price <= medium_ma.iloc[i] + current_atr * 0.5 and
                    current_price >= medium_ma.iloc[i] - current_atr * 0.5):
                    signals.iloc[i] = 0.8

            elif downtrend:
                # 下降趋势中，价格反弹到中期均线附近时卖出
                if (current_price >= medium_ma.iloc[i] - current_atr * 0.5 and
                    current_price <= medium_ma.iloc[i] + current_atr * 0.5):
                    signals.iloc[i] = -0.8

        return signals


def create_default_composite_signal() -> CompositeSignal:
    """创建默认复合信号生成器"""
    generators = [
        create_ma_crossover_signal(5, 20),
        create_rsi_signal(14),
        create_macd_signal(12, 26, 9),
        create_bollinger_signal(20, 2.0),
        create_kdj_signal(9, 3, 3)
    ]

    weights = [0.25, 0.2, 0.25, 0.15, 0.15]  # 权重分配

    return CompositeSignal(generators, weights)
