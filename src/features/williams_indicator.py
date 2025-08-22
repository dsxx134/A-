# -*- coding: utf-8 -*-
"""
威廉指标增强模块 - Williams %R的高级实现
包含信号强度评分、可视化图表集成、历史数据测试等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class WilliamsSignalType(Enum):
    """威廉指标信号类型"""
    OVERSOLD_REVERSAL = "oversold_reversal"      # 超卖反转
    OVERBOUGHT_REVERSAL = "overbought_reversal"  # 超买反转
    MOMENTUM_SHIFT = "momentum_shift"            # 动量转换
    DIVERGENCE_BULLISH = "divergence_bullish"    # 牛市背离
    DIVERGENCE_BEARISH = "divergence_bearish"    # 熊市背离
    TREND_CONTINUATION = "trend_continuation"    # 趋势延续

@dataclass
class WilliamsSignal:
    """威廉指标信号"""
    signal_type: WilliamsSignalType
    strength: float  # 信号强度 0-1
    confidence: float  # 信号可信度 0-1
    entry_price: float  # 入场价格
    target_price: Optional[float]  # 目标价格
    stop_loss: Optional[float]  # 止损价格
    description: str
    timestamp: datetime
    williams_value: float  # 威廉指标值

@dataclass
class WilliamsAnalysis:
    """威廉指标分析结果"""
    current_value: float
    trend: str  # "bullish", "bearish", "neutral"
    market_phase: str  # "accumulation", "distribution", "trending", "consolidation"
    signals: List[WilliamsSignal]
    support_levels: List[float]
    resistance_levels: List[float]
    volatility: float
    accuracy_score: float
    parameters: Dict[str, Any]

class WilliamsIndicator:
    """威廉指标增强版"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化威廉指标
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 默认参数
        self.default_params = {
            "period": 14,
            "overbought_threshold": -20,
            "oversold_threshold": -80,
            "extreme_overbought": -10,
            "extreme_oversold": -90,
            "smoothing_period": 3,
            "min_data_points": 50
        }
        
        # 合并用户配置
        self.params = {**self.default_params, **self.config}
        
        logger.info("威廉指标增强版初始化完成")
    
    def calculate_williams_r(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> pd.Series:
        """
        计算威廉指标 %R
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期
            
        Returns:
            威廉指标序列
        """
        period = period or self.params["period"]
        
        # 计算周期内最高价和最低价
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()
        
        # 计算威廉指标
        # %R = (最高价 - 收盘价) / (最高价 - 最低价) * (-100)
        williams_r = (highest_high - close) / (highest_high - lowest_low) * (-100)
        
        return williams_r
    
    def calculate_smoothed_williams(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None,
        smoothing_period: Optional[int] = None
    ) -> pd.Series:
        """
        计算平滑威廉指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 威廉指标计算周期
            smoothing_period: 平滑周期
            
        Returns:
            平滑威廉指标序列
        """
        williams_r = self.calculate_williams_r(high, low, close, period)
        smoothing_period = smoothing_period or self.params["smoothing_period"]
        
        # 使用SMA进行平滑
        smoothed_williams = williams_r.rolling(window=smoothing_period).mean()
        
        return smoothed_williams
    
    def calculate_williams_oscillator(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        fast_period: int = 5,
        slow_period: int = 14
    ) -> Tuple[pd.Series, pd.Series]:
        """
        计算威廉振荡器（快慢威廉指标）
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            fast_period: 快速周期
            slow_period: 慢速周期
            
        Returns:
            快速威廉指标和慢速威廉指标
        """
        fast_williams = self.calculate_williams_r(high, low, close, fast_period)
        slow_williams = self.calculate_williams_r(high, low, close, slow_period)
        
        return fast_williams, slow_williams
    
    def identify_signals(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        williams_r: Optional[pd.Series] = None
    ) -> List[WilliamsSignal]:
        """
        识别威廉指标信号
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            williams_r: 威廉指标序列（可选）
            
        Returns:
            威廉指标信号列表
        """
        if williams_r is None:
            williams_r = self.calculate_williams_r(high, low, close)
        
        signals = []
        
        # 超买超卖反转信号
        signals.extend(self._identify_reversal_signals(williams_r, close))
        
        # 背离信号
        signals.extend(self._identify_divergence_signals(williams_r, close))
        
        # 动量转换信号
        signals.extend(self._identify_momentum_signals(williams_r, close))
        
        # 趋势延续信号
        signals.extend(self._identify_trend_continuation_signals(williams_r, close))
        
        return signals
    
    def _identify_reversal_signals(
        self,
        williams_r: pd.Series,
        close: pd.Series
    ) -> List[WilliamsSignal]:
        """识别反转信号"""
        signals = []
        
        overbought_threshold = self.params["overbought_threshold"]
        oversold_threshold = self.params["oversold_threshold"]
        extreme_overbought = self.params["extreme_overbought"]
        extreme_oversold = self.params["extreme_oversold"]
        
        for i in range(2, len(williams_r)):
            current_wr = williams_r.iloc[i]
            prev_wr = williams_r.iloc[i-1]
            prev2_wr = williams_r.iloc[i-2]
            current_price = close.iloc[i]
            
            # 超卖反转信号
            if (prev2_wr < oversold_threshold and 
                prev_wr < oversold_threshold and 
                current_wr > oversold_threshold):
                
                strength = min((current_wr - oversold_threshold) / (overbought_threshold - oversold_threshold), 1.0)
                confidence = 0.8 if prev_wr < extreme_oversold else 0.6
                
                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.OVERSOLD_REVERSAL,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 1.05,  # 5%上涨目标
                    stop_loss=current_price * 0.98,    # 2%止损
                    description=f"威廉指标超卖反转，当前值: {current_wr:.2f}",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))
            
            # 超买反转信号
            elif (prev2_wr > overbought_threshold and 
                  prev_wr > overbought_threshold and 
                  current_wr < overbought_threshold):
                
                strength = min((overbought_threshold - current_wr) / (overbought_threshold - oversold_threshold), 1.0)
                confidence = 0.8 if prev_wr > extreme_overbought else 0.6
                
                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.OVERBOUGHT_REVERSAL,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 0.95,  # 5%下跌目标
                    stop_loss=current_price * 1.02,    # 2%止损
                    description=f"威廉指标超买反转，当前值: {current_wr:.2f}",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))
        
        return signals
    
    def _identify_divergence_signals(
        self,
        williams_r: pd.Series,
        close: pd.Series
    ) -> List[WilliamsSignal]:
        """识别背离信号"""
        signals = []
        
        # 寻找价格和威廉指标的高点和低点
        price_peaks = self._find_peaks(close)
        price_troughs = self._find_troughs(close)
        wr_peaks = self._find_peaks(williams_r)
        wr_troughs = self._find_troughs(williams_r)
        
        # 牛市背离：价格创新低，威廉指标不创新低
        for i in range(1, min(len(price_troughs), len(wr_troughs))):
            if i < len(price_troughs) and i < len(wr_troughs):
                current_price_low = close.iloc[price_troughs[i]]
                prev_price_low = close.iloc[price_troughs[i-1]]
                current_wr_low = williams_r.iloc[wr_troughs[i]]
                prev_wr_low = williams_r.iloc[wr_troughs[i-1]]
                
                if (current_price_low < prev_price_low and 
                    current_wr_low > prev_wr_low):
                    
                    signals.append(WilliamsSignal(
                        signal_type=WilliamsSignalType.DIVERGENCE_BULLISH,
                        strength=0.8,
                        confidence=0.75,
                        entry_price=current_price_low,
                        target_price=current_price_low * 1.08,
                        stop_loss=current_price_low * 0.96,
                        description="威廉指标牛市背离信号",
                        timestamp=datetime.now(),
                        williams_value=current_wr_low
                    ))
        
        # 熊市背离：价格创新高，威廉指标不创新高
        for i in range(1, min(len(price_peaks), len(wr_peaks))):
            if i < len(price_peaks) and i < len(wr_peaks):
                current_price_high = close.iloc[price_peaks[i]]
                prev_price_high = close.iloc[price_peaks[i-1]]
                current_wr_high = williams_r.iloc[wr_peaks[i]]
                prev_wr_high = williams_r.iloc[wr_peaks[i-1]]
                
                if (current_price_high > prev_price_high and 
                    current_wr_high < prev_wr_high):
                    
                    signals.append(WilliamsSignal(
                        signal_type=WilliamsSignalType.DIVERGENCE_BEARISH,
                        strength=0.8,
                        confidence=0.75,
                        entry_price=current_price_high,
                        target_price=current_price_high * 0.92,
                        stop_loss=current_price_high * 1.04,
                        description="威廉指标熊市背离信号",
                        timestamp=datetime.now(),
                        williams_value=current_wr_high
                    ))
        
        return signals
    
    def _identify_momentum_signals(
        self,
        williams_r: pd.Series,
        close: pd.Series
    ) -> List[WilliamsSignal]:
        """识别动量转换信号"""
        signals = []
        
        # 计算威廉指标的变化率
        wr_change = williams_r.diff()
        wr_momentum = wr_change.rolling(window=3).mean()
        
        for i in range(3, len(wr_momentum)):
            current_momentum = wr_momentum.iloc[i]
            prev_momentum = wr_momentum.iloc[i-1]
            current_price = close.iloc[i]
            current_wr = williams_r.iloc[i]
            
            # 动量从负转正（上升动量）
            if prev_momentum < 0 and current_momentum > 0 and current_wr < -50:
                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.MOMENTUM_SHIFT,
                    strength=0.6,
                    confidence=0.65,
                    entry_price=current_price,
                    target_price=current_price * 1.03,
                    stop_loss=current_price * 0.99,
                    description="威廉指标动量转为正向",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))
            
            # 动量从正转负（下降动量）
            elif prev_momentum > 0 and current_momentum < 0 and current_wr > -50:
                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.MOMENTUM_SHIFT,
                    strength=0.6,
                    confidence=0.65,
                    entry_price=current_price,
                    target_price=current_price * 0.97,
                    stop_loss=current_price * 1.01,
                    description="威廉指标动量转为负向",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))
        
        return signals

    def _identify_trend_continuation_signals(
        self,
        williams_r: pd.Series,
        close: pd.Series
    ) -> List[WilliamsSignal]:
        """识别趋势延续信号"""
        signals = []

        # 计算价格趋势
        price_ma = close.rolling(window=20).mean()

        for i in range(20, len(williams_r)):
            current_wr = williams_r.iloc[i]
            current_price = close.iloc[i]
            current_ma = price_ma.iloc[i]

            # 上升趋势中的回调买入机会
            if (current_price > current_ma and
                current_wr < self.params["oversold_threshold"] and
                current_wr > -95):  # 不是极端超卖

                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.TREND_CONTINUATION,
                    strength=0.7,
                    confidence=0.7,
                    entry_price=current_price,
                    target_price=current_price * 1.04,
                    stop_loss=current_price * 0.98,
                    description="上升趋势中的威廉指标回调买入",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))

            # 下降趋势中的反弹卖出机会
            elif (current_price < current_ma and
                  current_wr > self.params["overbought_threshold"] and
                  current_wr < -5):  # 不是极端超买

                signals.append(WilliamsSignal(
                    signal_type=WilliamsSignalType.TREND_CONTINUATION,
                    strength=0.7,
                    confidence=0.7,
                    entry_price=current_price,
                    target_price=current_price * 0.96,
                    stop_loss=current_price * 1.02,
                    description="下降趋势中的威廉指标反弹卖出",
                    timestamp=datetime.now(),
                    williams_value=current_wr
                ))

        return signals

    def _find_peaks(self, series: pd.Series, min_distance: int = 5) -> List[int]:
        """寻找峰值"""
        peaks = []
        for i in range(min_distance, len(series) - min_distance):
            is_peak = True
            current_value = series.iloc[i]

            # 检查左右邻域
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

            # 检查左右邻域
            for j in range(i - min_distance, i + min_distance + 1):
                if j != i and series.iloc[j] <= current_value:
                    is_trough = False
                    break

            if is_trough:
                troughs.append(i)

        return troughs

    def calculate_signal_strength(
        self,
        williams_r: pd.Series,
        close: pd.Series,
        volume: Optional[pd.Series] = None
    ) -> pd.Series:
        """
        计算威廉指标信号强度

        Args:
            williams_r: 威廉指标序列
            close: 收盘价序列
            volume: 成交量序列（可选）

        Returns:
            信号强度序列
        """
        signal_strength = pd.Series(index=williams_r.index, dtype=float)

        overbought = self.params["overbought_threshold"]
        oversold = self.params["oversold_threshold"]

        for i in range(len(williams_r)):
            wr_value = williams_r.iloc[i]

            # 基础强度计算
            if wr_value > overbought:
                # 超买区域，卖出信号强度
                base_strength = min((wr_value - overbought) / (0 - overbought), 1.0)
                signal_strength.iloc[i] = -base_strength  # 负值表示卖出
            elif wr_value < oversold:
                # 超卖区域，买入信号强度
                base_strength = min((oversold - wr_value) / (oversold - (-100)), 1.0)
                signal_strength.iloc[i] = base_strength  # 正值表示买入
            else:
                # 中性区域
                signal_strength.iloc[i] = 0

            # 如果有成交量数据，调整信号强度
            if volume is not None and i > 0:
                volume_ratio = volume.iloc[i] / volume.iloc[i-1] if volume.iloc[i-1] > 0 else 1
                volume_factor = min(volume_ratio / 2, 1.5)  # 成交量放大因子
                signal_strength.iloc[i] *= volume_factor

        return signal_strength

    def optimize_parameters(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period_range: Tuple[int, int] = (5, 25),
        optimization_metric: str = "sharpe_ratio"
    ) -> Dict[str, Any]:
        """
        优化威廉指标参数

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period_range: 周期范围
            optimization_metric: 优化指标

        Returns:
            优化结果
        """
        best_params = {}
        best_score = -np.inf
        results = []

        for period in range(period_range[0], period_range[1] + 1):
            try:
                # 计算威廉指标
                williams_r = self.calculate_williams_r(high, low, close, period)

                # 生成交易信号
                signals = self._generate_trading_signals(williams_r, close)

                # 计算性能指标
                performance = self._calculate_performance(signals, close)

                score = performance.get(optimization_metric, 0)

                results.append({
                    "period": period,
                    "score": score,
                    "performance": performance
                })

                if score > best_score:
                    best_score = score
                    best_params = {
                        "period": period,
                        "score": score,
                        "performance": performance
                    }

            except Exception as e:
                logger.warning(f"参数优化失败 period={period}: {e}")
                continue

        return {
            "best_params": best_params,
            "all_results": results,
            "optimization_metric": optimization_metric
        }

    def _generate_trading_signals(self, williams_r: pd.Series, close: pd.Series) -> List[Dict[str, Any]]:
        """生成交易信号"""
        signals = []
        position = 0  # 0: 无仓位, 1: 多头, -1: 空头

        overbought = self.params["overbought_threshold"]
        oversold = self.params["oversold_threshold"]

        for i in range(1, len(williams_r)):
            current_wr = williams_r.iloc[i]
            prev_wr = williams_r.iloc[i-1]
            current_price = close.iloc[i]

            # 买入信号
            if position <= 0 and prev_wr < oversold and current_wr > oversold:
                signals.append({
                    "type": "buy",
                    "price": current_price,
                    "index": i,
                    "williams_r": current_wr
                })
                position = 1

            # 卖出信号
            elif position >= 0 and prev_wr > overbought and current_wr < overbought:
                signals.append({
                    "type": "sell",
                    "price": current_price,
                    "index": i,
                    "williams_r": current_wr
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

    def analyze_comprehensive(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
    ) -> WilliamsAnalysis:
        """
        综合威廉指标分析

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列

        Returns:
            威廉指标综合分析结果
        """
        # 计算威廉指标
        williams_r = self.calculate_williams_r(high, low, close)

        # 识别信号
        signals = self.identify_signals(high, low, close, williams_r)

        # 计算支撑阻力位
        support_levels, resistance_levels = self._calculate_support_resistance(close, williams_r)

        # 计算波动率
        volatility = self._calculate_volatility(williams_r)

        # 判断市场阶段
        market_phase = self._determine_market_phase(williams_r, close)

        # 判断趋势
        trend = self._determine_trend(williams_r, close)

        # 计算准确性分数
        accuracy_score = self._calculate_accuracy_score(high, low, close)

        return WilliamsAnalysis(
            current_value=williams_r.iloc[-1] if not williams_r.empty else -50,
            trend=trend,
            market_phase=market_phase,
            signals=signals,
            support_levels=support_levels,
            resistance_levels=resistance_levels,
            volatility=volatility,
            accuracy_score=accuracy_score,
            parameters=self.params
        )

    def _calculate_support_resistance(
        self,
        close: pd.Series,
        williams_r: pd.Series
    ) -> Tuple[List[float], List[float]]:
        """计算支撑阻力位"""
        support_levels = []
        resistance_levels = []

        # 基于威廉指标的关键水平位
        oversold_levels = williams_r[williams_r < self.params["oversold_threshold"]]
        overbought_levels = williams_r[williams_r > self.params["overbought_threshold"]]

        if not oversold_levels.empty:
            # 对应的价格支撑位
            oversold_indices = oversold_levels.index
            support_prices = close.loc[oversold_indices]
            support_levels = support_prices.quantile([0.25, 0.5, 0.75]).tolist()

        if not overbought_levels.empty:
            # 对应的价格阻力位
            overbought_indices = overbought_levels.index
            resistance_prices = close.loc[overbought_indices]
            resistance_levels = resistance_prices.quantile([0.25, 0.5, 0.75]).tolist()

        return support_levels, resistance_levels

    def _calculate_volatility(self, williams_r: pd.Series) -> float:
        """计算威廉指标波动率"""
        if len(williams_r) < 20:
            return 0

        wr_returns = williams_r.pct_change().dropna()
        volatility = wr_returns.std() * np.sqrt(252)  # 年化波动率

        return volatility

    def _determine_market_phase(self, williams_r: pd.Series, close: pd.Series) -> str:
        """判断市场阶段"""
        if len(williams_r) < 20:
            return "consolidation"

        recent_wr = williams_r.tail(20)
        recent_close = close.tail(20)

        # 计算威廉指标在各区间的分布
        oversold_count = len(recent_wr[recent_wr < self.params["oversold_threshold"]])
        overbought_count = len(recent_wr[recent_wr > self.params["overbought_threshold"]])

        # 计算价格趋势
        price_trend = (recent_close.iloc[-1] - recent_close.iloc[0]) / recent_close.iloc[0]

        if oversold_count > 10:
            return "accumulation"  # 积累阶段
        elif overbought_count > 10:
            return "distribution"  # 分发阶段
        elif abs(price_trend) > 0.1:
            return "trending"  # 趋势阶段
        else:
            return "consolidation"  # 整理阶段

    def _determine_trend(self, williams_r: pd.Series, close: pd.Series) -> str:
        """判断威廉指标趋势"""
        if len(williams_r) < 10:
            return "neutral"

        recent_wr = williams_r.tail(10)
        recent_close = close.tail(10)

        # 威廉指标趋势
        wr_slope = np.polyfit(range(len(recent_wr)), recent_wr, 1)[0]

        # 价格趋势
        price_slope = np.polyfit(range(len(recent_close)), recent_close, 1)[0]
        price_change = (recent_close.iloc[-1] - recent_close.iloc[0]) / recent_close.iloc[0]

        # 综合判断
        if wr_slope > 2 and price_change > 0.02:
            return "bullish"
        elif wr_slope < -2 and price_change < -0.02:
            return "bearish"
        else:
            return "neutral"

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
                return 0.5  # 数据不足，返回中性分数

            # 分割数据
            train_end = len(close) - test_period
            train_high = high.iloc[:train_end]
            train_low = low.iloc[:train_end]
            train_close = close.iloc[:train_end]

            test_high = high.iloc[train_end:]
            test_low = low.iloc[train_end:]
            test_close = close.iloc[train_end:]

            # 在测试数据上计算威廉指标
            test_williams = self.calculate_williams_r(test_high, test_low, test_close)

            # 生成交易信号
            test_signals = self._generate_trading_signals(test_williams, test_close)

            # 计算性能
            performance = self._calculate_performance(test_signals, test_close)

            # 计算准确性分数
            sharpe_score = min(max(performance.get("sharpe_ratio", 0), -2), 2) / 2
            win_rate_score = performance.get("win_rate", 0)
            return_score = min(max(performance.get("total_return", 0), -0.5), 0.5) / 0.5

            accuracy = (sharpe_score * 0.4 + win_rate_score * 0.3 + return_score * 0.3 + 1) / 2

            return max(0, min(1, accuracy))

        except Exception as e:
            logger.warning(f"计算准确性分数失败: {e}")
            return 0.5


# 便捷函数
def calculate_williams_with_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14
) -> Dict[str, Any]:
    """
    便捷的威廉指标计算和信号识别函数

    Args:
        high: 最高价序列
        low: 最低价序列
        close: 收盘价序列
        period: 计算周期

    Returns:
        威廉指标分析结果
    """
    williams_indicator = WilliamsIndicator({"period": period})
    analysis = williams_indicator.analyze_comprehensive(high, low, close)

    return {
        "williams_values": williams_indicator.calculate_williams_r(high, low, close, period).tolist(),
        "current_value": analysis.current_value,
        "trend": analysis.trend,
        "market_phase": analysis.market_phase,
        "signals": [
            {
                "type": signal.signal_type.value,
                "strength": signal.strength,
                "confidence": signal.confidence,
                "description": signal.description,
                "williams_value": signal.williams_value
            }
            for signal in analysis.signals
        ],
        "accuracy_score": analysis.accuracy_score
    }
