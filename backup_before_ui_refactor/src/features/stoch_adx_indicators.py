# -*- coding: utf-8 -*-
"""
STOCH和ADX指标模块 - 随机指标和平均趋向指数的实现
包含参数优化、信号识别、性能优化等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class StochSignalType(Enum):
    """随机指标信号类型"""
    OVERSOLD_REVERSAL = "oversold_reversal"      # 超卖反转
    OVERBOUGHT_REVERSAL = "overbought_reversal"  # 超买反转
    GOLDEN_CROSS = "golden_cross"                # 金叉
    DEATH_CROSS = "death_cross"                  # 死叉
    DIVERGENCE_BULLISH = "divergence_bullish"    # 牛市背离
    DIVERGENCE_BEARISH = "divergence_bearish"    # 熊市背离

class ADXSignalType(Enum):
    """ADX信号类型"""
    TREND_STRENGTHENING = "trend_strengthening"  # 趋势加强
    TREND_WEAKENING = "trend_weakening"          # 趋势减弱
    STRONG_UPTREND = "strong_uptrend"            # 强上升趋势
    STRONG_DOWNTREND = "strong_downtrend"        # 强下降趋势
    SIDEWAYS_MARKET = "sideways_market"          # 横盘市场

@dataclass
class StochSignal:
    """随机指标信号"""
    signal_type: StochSignalType
    strength: float  # 信号强度 0-1
    confidence: float  # 信号可信度 0-1
    entry_price: float  # 入场价格
    target_price: Optional[float]  # 目标价格
    stop_loss: Optional[float]  # 止损价格
    description: str
    timestamp: datetime
    k_value: float  # K值
    d_value: float  # D值

@dataclass
class ADXSignal:
    """ADX信号"""
    signal_type: ADXSignalType
    strength: float  # 信号强度 0-1
    confidence: float  # 信号可信度 0-1
    entry_price: float  # 入场价格
    target_price: Optional[float]  # 目标价格
    stop_loss: Optional[float]  # 止损价格
    description: str
    timestamp: datetime
    adx_value: float  # ADX值
    di_plus: float   # DI+值
    di_minus: float  # DI-值

@dataclass
class StochAnalysis:
    """随机指标分析结果"""
    current_k: float
    current_d: float
    trend: str  # "bullish", "bearish", "neutral"
    signals: List[StochSignal]
    overbought_level: float
    oversold_level: float
    accuracy_score: float
    parameters: Dict[str, Any]

@dataclass
class ADXAnalysis:
    """ADX分析结果"""
    current_adx: float
    current_di_plus: float
    current_di_minus: float
    trend_strength: str  # "strong", "moderate", "weak"
    trend_direction: str  # "up", "down", "sideways"
    signals: List[ADXSignal]
    accuracy_score: float
    parameters: Dict[str, Any]

class StochIndicator:
    """随机指标（STOCH）"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化随机指标
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 默认参数
        self.default_params = {
            "k_period": 14,
            "d_period": 3,
            "smooth_k": 3,
            "overbought_threshold": 80,
            "oversold_threshold": 20,
            "extreme_overbought": 90,
            "extreme_oversold": 10
        }
        
        # 合并用户配置
        self.params = {**self.default_params, **self.config}
        
        logger.info("随机指标初始化完成")
    
    def calculate_stoch(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        k_period: Optional[int] = None,
        d_period: Optional[int] = None,
        smooth_k: Optional[int] = None
    ) -> Tuple[pd.Series, pd.Series]:
        """
        计算随机指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            k_period: K值计算周期
            d_period: D值计算周期
            smooth_k: K值平滑周期
            
        Returns:
            K值和D值序列
        """
        k_period = k_period or self.params["k_period"]
        d_period = d_period or self.params["d_period"]
        smooth_k = smooth_k or self.params["smooth_k"]
        
        # 计算周期内最高价和最低价
        highest_high = high.rolling(window=k_period).max()
        lowest_low = low.rolling(window=k_period).min()
        
        # 计算原始K值
        raw_k = ((close - lowest_low) / (highest_high - lowest_low)) * 100
        
        # 平滑K值
        k_values = raw_k.rolling(window=smooth_k).mean()
        
        # 计算D值（K值的移动平均）
        d_values = k_values.rolling(window=d_period).mean()
        
        return k_values, d_values
    
    def calculate_fast_stoch(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        k_period: int = 14
    ) -> Tuple[pd.Series, pd.Series]:
        """
        计算快速随机指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            k_period: K值计算周期
            
        Returns:
            快速K值和快速D值
        """
        # 计算周期内最高价和最低价
        highest_high = high.rolling(window=k_period).max()
        lowest_low = low.rolling(window=k_period).min()
        
        # 快速K值（原始K值）
        fast_k = ((close - lowest_low) / (highest_high - lowest_low)) * 100
        
        # 快速D值（快速K值的3周期移动平均）
        fast_d = fast_k.rolling(window=3).mean()
        
        return fast_k, fast_d
    
    def identify_signals(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        k_values: Optional[pd.Series] = None,
        d_values: Optional[pd.Series] = None
    ) -> List[StochSignal]:
        """
        识别随机指标信号
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            k_values: K值序列（可选）
            d_values: D值序列（可选）
            
        Returns:
            随机指标信号列表
        """
        if k_values is None or d_values is None:
            k_values, d_values = self.calculate_stoch(high, low, close)
        
        signals = []
        
        # 超买超卖反转信号
        signals.extend(self._identify_reversal_signals(k_values, d_values, close))
        
        # 金叉死叉信号
        signals.extend(self._identify_cross_signals(k_values, d_values, close))
        
        # 背离信号
        signals.extend(self._identify_divergence_signals(k_values, d_values, close))
        
        return signals
    
    def _identify_reversal_signals(
        self,
        k_values: pd.Series,
        d_values: pd.Series,
        close: pd.Series
    ) -> List[StochSignal]:
        """识别反转信号"""
        signals = []
        
        overbought = self.params["overbought_threshold"]
        oversold = self.params["oversold_threshold"]
        extreme_overbought = self.params["extreme_overbought"]
        extreme_oversold = self.params["extreme_oversold"]
        
        for i in range(2, len(k_values)):
            current_k = k_values.iloc[i]
            current_d = d_values.iloc[i]
            prev_k = k_values.iloc[i-1]
            prev_d = d_values.iloc[i-1]
            current_price = close.iloc[i]
            
            # 超卖反转信号
            if (prev_k < oversold and prev_d < oversold and 
                current_k > oversold and current_d > oversold):
                
                strength = min((current_k - oversold) / (50 - oversold), 1.0)
                confidence = 0.8 if prev_k < extreme_oversold else 0.6
                
                signals.append(StochSignal(
                    signal_type=StochSignalType.OVERSOLD_REVERSAL,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 1.05,
                    stop_loss=current_price * 0.98,
                    description=f"随机指标超卖反转，K={current_k:.1f}, D={current_d:.1f}",
                    timestamp=datetime.now(),
                    k_value=current_k,
                    d_value=current_d
                ))
            
            # 超买反转信号
            elif (prev_k > overbought and prev_d > overbought and 
                  current_k < overbought and current_d < overbought):
                
                strength = min((overbought - current_k) / (overbought - 50), 1.0)
                confidence = 0.8 if prev_k > extreme_overbought else 0.6
                
                signals.append(StochSignal(
                    signal_type=StochSignalType.OVERBOUGHT_REVERSAL,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 0.95,
                    stop_loss=current_price * 1.02,
                    description=f"随机指标超买反转，K={current_k:.1f}, D={current_d:.1f}",
                    timestamp=datetime.now(),
                    k_value=current_k,
                    d_value=current_d
                ))
        
        return signals
    
    def _identify_cross_signals(
        self,
        k_values: pd.Series,
        d_values: pd.Series,
        close: pd.Series
    ) -> List[StochSignal]:
        """识别金叉死叉信号"""
        signals = []
        
        for i in range(1, len(k_values)):
            current_k = k_values.iloc[i]
            current_d = d_values.iloc[i]
            prev_k = k_values.iloc[i-1]
            prev_d = d_values.iloc[i-1]
            current_price = close.iloc[i]
            
            # 金叉信号（K线上穿D线）
            if prev_k <= prev_d and current_k > current_d:
                # 在超卖区域的金叉更可靠
                if current_k < 50:
                    confidence = 0.8
                    strength = 0.8
                else:
                    confidence = 0.6
                    strength = 0.6
                
                signals.append(StochSignal(
                    signal_type=StochSignalType.GOLDEN_CROSS,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 1.04,
                    stop_loss=current_price * 0.98,
                    description=f"随机指标金叉，K={current_k:.1f}, D={current_d:.1f}",
                    timestamp=datetime.now(),
                    k_value=current_k,
                    d_value=current_d
                ))
            
            # 死叉信号（K线下穿D线）
            elif prev_k >= prev_d and current_k < current_d:
                # 在超买区域的死叉更可靠
                if current_k > 50:
                    confidence = 0.8
                    strength = 0.8
                else:
                    confidence = 0.6
                    strength = 0.6
                
                signals.append(StochSignal(
                    signal_type=StochSignalType.DEATH_CROSS,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 0.96,
                    stop_loss=current_price * 1.02,
                    description=f"随机指标死叉，K={current_k:.1f}, D={current_d:.1f}",
                    timestamp=datetime.now(),
                    k_value=current_k,
                    d_value=current_d
                ))
        
        return signals
    
    def _identify_divergence_signals(
        self,
        k_values: pd.Series,
        d_values: pd.Series,
        close: pd.Series
    ) -> List[StochSignal]:
        """识别背离信号"""
        signals = []
        
        # 寻找价格和指标的高点和低点
        price_peaks = self._find_peaks(close)
        price_troughs = self._find_troughs(close)
        k_peaks = self._find_peaks(k_values)
        k_troughs = self._find_troughs(k_values)
        
        # 牛市背离：价格创新低，K值不创新低
        for i in range(1, min(len(price_troughs), len(k_troughs))):
            if i < len(price_troughs) and i < len(k_troughs):
                current_price_low = close.iloc[price_troughs[i]]
                prev_price_low = close.iloc[price_troughs[i-1]]
                current_k_low = k_values.iloc[k_troughs[i]]
                prev_k_low = k_values.iloc[k_troughs[i-1]]
                current_d = d_values.iloc[k_troughs[i]]
                
                if (current_price_low < prev_price_low and 
                    current_k_low > prev_k_low):
                    
                    signals.append(StochSignal(
                        signal_type=StochSignalType.DIVERGENCE_BULLISH,
                        strength=0.8,
                        confidence=0.75,
                        entry_price=current_price_low,
                        target_price=current_price_low * 1.08,
                        stop_loss=current_price_low * 0.96,
                        description="随机指标牛市背离信号",
                        timestamp=datetime.now(),
                        k_value=current_k_low,
                        d_value=current_d
                    ))
        
        return signals
    
    def _find_peaks(self, series: pd.Series, min_distance: int = 5) -> List[int]:
        """寻找峰值"""
        peaks = []
        for i in range(min_distance, len(series) - min_distance):
            is_peak = True
            current_value = series.iloc[i]
            
            for j in range(i - min_distance, i + min_distance + 1):
                if j != i and series.iloc[j] >= current_value:
                    is_peak = False
                    break
            
            if is_peak:
                peaks.append(i)
        
        return peaks
    
    def _find_troughs(self, series: pd.Series, min_distance: int = 5) -> List[int]:
        """寻找谷值"""
        troughs = []
        for i in range(min_distance, len(series) - min_distance):
            is_trough = True
            current_value = series.iloc[i]
            
            for j in range(i - min_distance, i + min_distance + 1):
                if j != i and series.iloc[j] <= current_value:
                    is_trough = False
                    break
            
            if is_trough:
                troughs.append(i)
        
        return troughs


class ADXIndicator:
    """平均趋向指数（ADX）"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化ADX指标

        Args:
            config: 配置字典
        """
        self.config = config or {}

        # 默认参数
        self.default_params = {
            "period": 14,
            "strong_trend_threshold": 25,
            "very_strong_trend_threshold": 50,
            "weak_trend_threshold": 20,
            "smoothing_period": 14
        }

        # 合并用户配置
        self.params = {**self.default_params, **self.config}

        logger.info("ADX指标初始化完成")

    def calculate_adx(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        计算ADX指标

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期

        Returns:
            ADX值、DI+值、DI-值
        """
        period = period or self.params["period"]

        # 计算真实波幅（True Range）
        tr = self._calculate_true_range(high, low, close)

        # 计算方向性移动（Directional Movement）
        dm_plus, dm_minus = self._calculate_directional_movement(high, low)

        # 计算平滑的TR和DM
        atr = tr.rolling(window=period).mean()
        adm_plus = dm_plus.rolling(window=period).mean()
        adm_minus = dm_minus.rolling(window=period).mean()

        # 计算方向性指标（Directional Indicator）
        di_plus = (adm_plus / atr) * 100
        di_minus = (adm_minus / atr) * 100

        # 计算方向性指数（Directional Index）
        dx = (abs(di_plus - di_minus) / (di_plus + di_minus)) * 100

        # 计算ADX（DX的移动平均）
        adx = dx.rolling(window=period).mean()

        return adx, di_plus, di_minus

    def _calculate_true_range(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
    ) -> pd.Series:
        """计算真实波幅"""
        prev_close = close.shift(1)

        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)

        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        return true_range

    def _calculate_directional_movement(
        self,
        high: pd.Series,
        low: pd.Series
    ) -> Tuple[pd.Series, pd.Series]:
        """计算方向性移动"""
        high_diff = high.diff()
        low_diff = -low.diff()

        dm_plus = pd.Series(index=high.index, dtype=float)
        dm_minus = pd.Series(index=high.index, dtype=float)

        for i in range(len(high)):
            if high_diff.iloc[i] > low_diff.iloc[i] and high_diff.iloc[i] > 0:
                dm_plus.iloc[i] = high_diff.iloc[i]
                dm_minus.iloc[i] = 0
            elif low_diff.iloc[i] > high_diff.iloc[i] and low_diff.iloc[i] > 0:
                dm_plus.iloc[i] = 0
                dm_minus.iloc[i] = low_diff.iloc[i]
            else:
                dm_plus.iloc[i] = 0
                dm_minus.iloc[i] = 0

        return dm_plus, dm_minus

    def identify_signals(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        adx: Optional[pd.Series] = None,
        di_plus: Optional[pd.Series] = None,
        di_minus: Optional[pd.Series] = None
    ) -> List[ADXSignal]:
        """
        识别ADX信号

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            adx: ADX值序列（可选）
            di_plus: DI+值序列（可选）
            di_minus: DI-值序列（可选）

        Returns:
            ADX信号列表
        """
        if adx is None or di_plus is None or di_minus is None:
            adx, di_plus, di_minus = self.calculate_adx(high, low, close)

        signals = []

        # 趋势强度信号
        signals.extend(self._identify_trend_strength_signals(adx, di_plus, di_minus, close))

        # 趋势方向信号
        signals.extend(self._identify_trend_direction_signals(adx, di_plus, di_minus, close))

        return signals

    def _identify_trend_strength_signals(
        self,
        adx: pd.Series,
        di_plus: pd.Series,
        di_minus: pd.Series,
        close: pd.Series
    ) -> List[ADXSignal]:
        """识别趋势强度信号"""
        signals = []

        strong_threshold = self.params["strong_trend_threshold"]
        very_strong_threshold = self.params["very_strong_trend_threshold"]
        weak_threshold = self.params["weak_trend_threshold"]

        for i in range(1, len(adx)):
            current_adx = adx.iloc[i]
            prev_adx = adx.iloc[i-1]
            current_price = close.iloc[i]
            current_di_plus = di_plus.iloc[i]
            current_di_minus = di_minus.iloc[i]

            # 趋势加强信号
            if prev_adx < strong_threshold and current_adx >= strong_threshold:
                strength = min(current_adx / very_strong_threshold, 1.0)
                confidence = 0.8 if current_adx > strong_threshold else 0.6

                signals.append(ADXSignal(
                    signal_type=ADXSignalType.TREND_STRENGTHENING,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=None,  # 趋势跟随，无固定目标
                    stop_loss=None,
                    description=f"趋势加强，ADX={current_adx:.1f}",
                    timestamp=datetime.now(),
                    adx_value=current_adx,
                    di_plus=current_di_plus,
                    di_minus=current_di_minus
                ))

            # 趋势减弱信号
            elif prev_adx > strong_threshold and current_adx <= weak_threshold:
                strength = 0.7
                confidence = 0.7

                signals.append(ADXSignal(
                    signal_type=ADXSignalType.TREND_WEAKENING,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=None,
                    stop_loss=None,
                    description=f"趋势减弱，ADX={current_adx:.1f}",
                    timestamp=datetime.now(),
                    adx_value=current_adx,
                    di_plus=current_di_plus,
                    di_minus=current_di_minus
                ))

        return signals

    def _identify_trend_direction_signals(
        self,
        adx: pd.Series,
        di_plus: pd.Series,
        di_minus: pd.Series,
        close: pd.Series
    ) -> List[ADXSignal]:
        """识别趋势方向信号"""
        signals = []

        strong_threshold = self.params["strong_trend_threshold"]

        for i in range(1, len(adx)):
            current_adx = adx.iloc[i]
            current_price = close.iloc[i]
            current_di_plus = di_plus.iloc[i]
            current_di_minus = di_minus.iloc[i]
            prev_di_plus = di_plus.iloc[i-1]
            prev_di_minus = di_minus.iloc[i-1]

            # 强上升趋势信号
            if (current_adx > strong_threshold and
                current_di_plus > current_di_minus and
                prev_di_plus <= prev_di_minus):

                strength = min(current_adx / 50, 1.0)
                confidence = 0.8

                signals.append(ADXSignal(
                    signal_type=ADXSignalType.STRONG_UPTREND,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 1.06,
                    stop_loss=current_price * 0.97,
                    description=f"强上升趋势，ADX={current_adx:.1f}, DI+={current_di_plus:.1f}",
                    timestamp=datetime.now(),
                    adx_value=current_adx,
                    di_plus=current_di_plus,
                    di_minus=current_di_minus
                ))

            # 强下降趋势信号
            elif (current_adx > strong_threshold and
                  current_di_minus > current_di_plus and
                  prev_di_minus <= prev_di_plus):

                strength = min(current_adx / 50, 1.0)
                confidence = 0.8

                signals.append(ADXSignal(
                    signal_type=ADXSignalType.STRONG_DOWNTREND,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 0.94,
                    stop_loss=current_price * 1.03,
                    description=f"强下降趋势，ADX={current_adx:.1f}, DI-={current_di_minus:.1f}",
                    timestamp=datetime.now(),
                    adx_value=current_adx,
                    di_plus=current_di_plus,
                    di_minus=current_di_minus
                ))

            # 横盘市场信号
            elif current_adx < self.params["weak_trend_threshold"]:
                signals.append(ADXSignal(
                    signal_type=ADXSignalType.SIDEWAYS_MARKET,
                    strength=0.5,
                    confidence=0.6,
                    entry_price=current_price,
                    target_price=None,
                    stop_loss=None,
                    description=f"横盘市场，ADX={current_adx:.1f}",
                    timestamp=datetime.now(),
                    adx_value=current_adx,
                    di_plus=current_di_plus,
                    di_minus=current_di_minus
                ))

        return signals

    def analyze_comprehensive(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
    ) -> ADXAnalysis:
        """
        综合ADX分析

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列

        Returns:
            ADX综合分析结果
        """
        # 计算ADX指标
        adx, di_plus, di_minus = self.calculate_adx(high, low, close)

        # 识别信号
        signals = self.identify_signals(high, low, close, adx, di_plus, di_minus)

        # 判断趋势强度
        trend_strength = self._determine_trend_strength(adx.iloc[-1])

        # 判断趋势方向
        trend_direction = self._determine_trend_direction(di_plus.iloc[-1], di_minus.iloc[-1])

        # 计算准确性分数
        accuracy_score = self._calculate_accuracy_score(high, low, close)

        return ADXAnalysis(
            current_adx=adx.iloc[-1] if not adx.empty else 0,
            current_di_plus=di_plus.iloc[-1] if not di_plus.empty else 0,
            current_di_minus=di_minus.iloc[-1] if not di_minus.empty else 0,
            trend_strength=trend_strength,
            trend_direction=trend_direction,
            signals=signals,
            accuracy_score=accuracy_score,
            parameters=self.params
        )

    def _determine_trend_strength(self, adx_value: float) -> str:
        """判断趋势强度"""
        if adx_value > self.params["very_strong_trend_threshold"]:
            return "strong"
        elif adx_value > self.params["strong_trend_threshold"]:
            return "moderate"
        else:
            return "weak"

    def _determine_trend_direction(self, di_plus: float, di_minus: float) -> str:
        """判断趋势方向"""
        if di_plus > di_minus * 1.1:  # 10%的缓冲区
            return "up"
        elif di_minus > di_plus * 1.1:
            return "down"
        else:
            return "sideways"

    def _calculate_accuracy_score(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
    ) -> float:
        """计算准确性分数"""
        try:
            # 使用最近30天的数据进行验证
            test_period = min(30, len(close) // 3)
            if test_period < 10:
                return 0.5

            # 分割数据
            train_end = len(close) - test_period
            test_high = high.iloc[train_end:]
            test_low = low.iloc[train_end:]
            test_close = close.iloc[train_end:]

            # 计算ADX指标
            test_adx, test_di_plus, test_di_minus = self.calculate_adx(test_high, test_low, test_close)

            # 生成交易信号
            test_signals = self._generate_trading_signals(test_adx, test_di_plus, test_di_minus, test_close)

            # 计算性能
            performance = self._calculate_performance(test_signals, test_close)

            # 计算准确性分数
            sharpe_score = min(max(performance.get("sharpe_ratio", 0), -2), 2) / 2
            win_rate_score = performance.get("win_rate", 0)
            return_score = min(max(performance.get("total_return", 0), -0.5), 0.5) / 0.5

            accuracy = (sharpe_score * 0.4 + win_rate_score * 0.3 + return_score * 0.3 + 1) / 2

            return max(0, min(1, accuracy))

        except Exception as e:
            logger.warning(f"计算ADX准确性分数失败: {e}")
            return 0.5

    def _generate_trading_signals(
        self,
        adx: pd.Series,
        di_plus: pd.Series,
        di_minus: pd.Series,
        close: pd.Series
    ) -> List[Dict[str, Any]]:
        """生成交易信号"""
        signals = []
        position = 0  # 0: 无仓位, 1: 多头, -1: 空头

        strong_threshold = self.params["strong_trend_threshold"]

        for i in range(1, len(adx)):
            current_adx = adx.iloc[i]
            current_di_plus = di_plus.iloc[i]
            current_di_minus = di_minus.iloc[i]
            prev_di_plus = di_plus.iloc[i-1]
            prev_di_minus = di_minus.iloc[i-1]
            current_price = close.iloc[i]

            # 买入信号：强趋势 + DI+上穿DI-
            if (position <= 0 and current_adx > strong_threshold and
                current_di_plus > current_di_minus and prev_di_plus <= prev_di_minus):
                signals.append({
                    "type": "buy",
                    "price": current_price,
                    "index": i,
                    "adx": current_adx
                })
                position = 1

            # 卖出信号：强趋势 + DI-上穿DI+
            elif (position >= 0 and current_adx > strong_threshold and
                  current_di_minus > current_di_plus and prev_di_minus <= prev_di_plus):
                signals.append({
                    "type": "sell",
                    "price": current_price,
                    "index": i,
                    "adx": current_adx
                })
                position = -1

        return signals

    def _calculate_performance(self, signals: List[Dict[str, Any]], close: pd.Series) -> Dict[str, float]:
        """计算性能指标"""
        if len(signals) < 2:
            return {"sharpe_ratio": 0, "total_return": 0, "win_rate": 0}

        returns = []
        trades = []

        for i in range(1, len(signals)):
            prev_signal = signals[i-1]
            current_signal = signals[i]

            if prev_signal["type"] == "buy" and current_signal["type"] == "sell":
                # 多头交易
                entry_price = prev_signal["price"]
                exit_price = current_signal["price"]
                trade_return = (exit_price - entry_price) / entry_price
                returns.append(trade_return)
                trades.append(trade_return > 0)

            elif prev_signal["type"] == "sell" and current_signal["type"] == "buy":
                # 空头交易
                entry_price = prev_signal["price"]
                exit_price = current_signal["price"]
                trade_return = (entry_price - exit_price) / entry_price
                returns.append(trade_return)
                trades.append(trade_return > 0)

        if not returns:
            return {"sharpe_ratio": 0, "total_return": 0, "win_rate": 0}

        returns_array = np.array(returns)
        total_return = np.sum(returns_array)
        mean_return = np.mean(returns_array)
        std_return = np.std(returns_array)

        sharpe_ratio = mean_return / std_return if std_return > 0 else 0
        win_rate = np.sum(trades) / len(trades) if trades else 0

        return {
            "sharpe_ratio": sharpe_ratio,
            "total_return": total_return,
            "win_rate": win_rate,
            "avg_return": mean_return,
            "volatility": std_return,
            "num_trades": len(trades)
        }


# 便捷函数
def calculate_stoch_with_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    k_period: int = 14,
    d_period: int = 3
) -> Dict[str, Any]:
    """
    便捷的随机指标计算和信号识别函数

    Args:
        high: 最高价序列
        low: 最低价序列
        close: 收盘价序列
        k_period: K值计算周期
        d_period: D值计算周期

    Returns:
        随机指标分析结果
    """
    stoch_indicator = StochIndicator({"k_period": k_period, "d_period": d_period})
    k_values, d_values = stoch_indicator.calculate_stoch(high, low, close)
    signals = stoch_indicator.identify_signals(high, low, close, k_values, d_values)

    return {
        "k_values": k_values.tolist(),
        "d_values": d_values.tolist(),
        "current_k": k_values.iloc[-1] if not k_values.empty else 50,
        "current_d": d_values.iloc[-1] if not d_values.empty else 50,
        "signals": [
            {
                "type": signal.signal_type.value,
                "strength": signal.strength,
                "confidence": signal.confidence,
                "description": signal.description,
                "k_value": signal.k_value,
                "d_value": signal.d_value
            }
            for signal in signals
        ]
    }


def calculate_adx_with_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14
) -> Dict[str, Any]:
    """
    便捷的ADX计算和信号识别函数

    Args:
        high: 最高价序列
        low: 最低价序列
        close: 收盘价序列
        period: 计算周期

    Returns:
        ADX分析结果
    """
    adx_indicator = ADXIndicator({"period": period})
    analysis = adx_indicator.analyze_comprehensive(high, low, close)

    return {
        "adx_values": adx_indicator.calculate_adx(high, low, close)[0].tolist(),
        "di_plus_values": adx_indicator.calculate_adx(high, low, close)[1].tolist(),
        "di_minus_values": adx_indicator.calculate_adx(high, low, close)[2].tolist(),
        "current_adx": analysis.current_adx,
        "current_di_plus": analysis.current_di_plus,
        "current_di_minus": analysis.current_di_minus,
        "trend_strength": analysis.trend_strength,
        "trend_direction": analysis.trend_direction,
        "signals": [
            {
                "type": signal.signal_type.value,
                "strength": signal.strength,
                "confidence": signal.confidence,
                "description": signal.description,
                "adx_value": signal.adx_value,
                "di_plus": signal.di_plus,
                "di_minus": signal.di_minus
            }
            for signal in analysis.signals
        ],
        "accuracy_score": analysis.accuracy_score
    }
