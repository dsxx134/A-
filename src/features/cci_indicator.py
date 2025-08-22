# -*- coding: utf-8 -*-
"""
CCI指标增强模块 - 商品通道指数的高级实现
包含参数优化、信号识别、准确性验证等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class CCISignalType(Enum):
    """CCI信号类型"""
    DIVERGENCE_BULLISH = "divergence_bullish"    # 牛市背离
    DIVERGENCE_BEARISH = "divergence_bearish"    # 熊市背离
    OVERBOUGHT = "overbought"                    # 超买
    OVERSOLD = "oversold"                        # 超卖
    TREND_REVERSAL = "trend_reversal"            # 趋势反转
    MOMENTUM_SHIFT = "momentum_shift"            # 动量转换

@dataclass
class CCISignal:
    """CCI信号"""
    signal_type: CCISignalType
    strength: float  # 信号强度 0-1
    confidence: float  # 信号可信度 0-1
    entry_price: float  # 入场价格
    target_price: Optional[float]  # 目标价格
    stop_loss: Optional[float]  # 止损价格
    description: str
    timestamp: datetime

@dataclass
class CCIAnalysis:
    """CCI分析结果"""
    current_value: float
    trend: str  # "bullish", "bearish", "neutral"
    signals: List[CCISignal]
    support_levels: List[float]
    resistance_levels: List[float]
    volatility: float
    accuracy_score: float
    parameters: Dict[str, Any]

class CCIIndicator:
    """CCI指标增强版"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化CCI指标
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 默认参数
        self.default_params = {
            "period": 14,
            "overbought_threshold": 100,
            "oversold_threshold": -100,
            "extreme_overbought": 200,
            "extreme_oversold": -200,
            "smoothing_period": 3,
            "min_data_points": 50
        }
        
        # 合并用户配置
        self.params = {**self.default_params, **self.config}
        
        logger.info("CCI指标增强版初始化完成")
    
    def calculate_cci(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> pd.Series:
        """
        计算CCI指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期
            
        Returns:
            CCI指标序列
        """
        period = period or self.params["period"]
        
        # 计算典型价格 (Typical Price)
        tp = (high + low + close) / 3
        
        # 计算典型价格的移动平均
        sma_tp = tp.rolling(window=period).mean()
        
        # 计算平均绝对偏差 (Mean Absolute Deviation)
        mad = tp.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean())), raw=True
        )
        
        # 计算CCI
        cci = (tp - sma_tp) / (0.015 * mad)
        
        return cci
    
    def calculate_smoothed_cci(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None,
        smoothing_period: Optional[int] = None
    ) -> pd.Series:
        """
        计算平滑CCI指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: CCI计算周期
            smoothing_period: 平滑周期
            
        Returns:
            平滑CCI指标序列
        """
        cci = self.calculate_cci(high, low, close, period)
        smoothing_period = smoothing_period or self.params["smoothing_period"]
        
        # 使用EMA进行平滑
        smoothed_cci = cci.ewm(span=smoothing_period).mean()
        
        return smoothed_cci
    
    def identify_signals(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        cci: Optional[pd.Series] = None
    ) -> List[CCISignal]:
        """
        识别CCI信号
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            cci: CCI指标序列（可选）
            
        Returns:
            CCI信号列表
        """
        if cci is None:
            cci = self.calculate_cci(high, low, close)
        
        signals = []
        
        # 超买超卖信号
        signals.extend(self._identify_overbought_oversold_signals(cci, close))
        
        # 背离信号
        signals.extend(self._identify_divergence_signals(cci, close))
        
        # 趋势反转信号
        signals.extend(self._identify_trend_reversal_signals(cci, close))
        
        # 动量转换信号
        signals.extend(self._identify_momentum_signals(cci, close))
        
        return signals
    
    def _identify_overbought_oversold_signals(
        self,
        cci: pd.Series,
        close: pd.Series
    ) -> List[CCISignal]:
        """识别超买超卖信号"""
        signals = []
        
        overbought_threshold = self.params["overbought_threshold"]
        oversold_threshold = self.params["oversold_threshold"]
        extreme_overbought = self.params["extreme_overbought"]
        extreme_oversold = self.params["extreme_oversold"]
        
        for i in range(1, len(cci)):
            current_cci = cci.iloc[i]
            prev_cci = cci.iloc[i-1]
            current_price = close.iloc[i]
            
            # 超买信号
            if (prev_cci <= overbought_threshold and current_cci > overbought_threshold):
                strength = min((current_cci - overbought_threshold) / 100, 1.0)
                confidence = 0.7 if current_cci < extreme_overbought else 0.9
                
                signals.append(CCISignal(
                    signal_type=CCISignalType.OVERBOUGHT,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 0.95,  # 5%下跌目标
                    stop_loss=current_price * 1.02,    # 2%止损
                    description=f"CCI超买信号，当前值: {current_cci:.2f}",
                    timestamp=datetime.now()
                ))
            
            # 超卖信号
            elif (prev_cci >= oversold_threshold and current_cci < oversold_threshold):
                strength = min((oversold_threshold - current_cci) / 100, 1.0)
                confidence = 0.7 if current_cci > extreme_oversold else 0.9
                
                signals.append(CCISignal(
                    signal_type=CCISignalType.OVERSOLD,
                    strength=strength,
                    confidence=confidence,
                    entry_price=current_price,
                    target_price=current_price * 1.05,  # 5%上涨目标
                    stop_loss=current_price * 0.98,    # 2%止损
                    description=f"CCI超卖信号，当前值: {current_cci:.2f}",
                    timestamp=datetime.now()
                ))
        
        return signals
    
    def _identify_divergence_signals(
        self,
        cci: pd.Series,
        close: pd.Series
    ) -> List[CCISignal]:
        """识别背离信号"""
        signals = []
        
        # 寻找价格和CCI的高点和低点
        price_peaks = self._find_peaks(close)
        price_troughs = self._find_troughs(close)
        cci_peaks = self._find_peaks(cci)
        cci_troughs = self._find_troughs(cci)
        
        # 牛市背离：价格创新低，CCI不创新低
        for i in range(1, len(price_troughs)):
            if i < len(cci_troughs):
                current_price_low = close.iloc[price_troughs[i]]
                prev_price_low = close.iloc[price_troughs[i-1]]
                current_cci_low = cci.iloc[cci_troughs[i]]
                prev_cci_low = cci.iloc[cci_troughs[i-1]]
                
                if (current_price_low < prev_price_low and 
                    current_cci_low > prev_cci_low):
                    
                    signals.append(CCISignal(
                        signal_type=CCISignalType.DIVERGENCE_BULLISH,
                        strength=0.8,
                        confidence=0.75,
                        entry_price=current_price_low,
                        target_price=current_price_low * 1.08,
                        stop_loss=current_price_low * 0.96,
                        description="CCI牛市背离信号",
                        timestamp=datetime.now()
                    ))
        
        # 熊市背离：价格创新高，CCI不创新高
        for i in range(1, len(price_peaks)):
            if i < len(cci_peaks):
                current_price_high = close.iloc[price_peaks[i]]
                prev_price_high = close.iloc[price_peaks[i-1]]
                current_cci_high = cci.iloc[cci_peaks[i]]
                prev_cci_high = cci.iloc[cci_peaks[i-1]]
                
                if (current_price_high > prev_price_high and 
                    current_cci_high < prev_cci_high):
                    
                    signals.append(CCISignal(
                        signal_type=CCISignalType.DIVERGENCE_BEARISH,
                        strength=0.8,
                        confidence=0.75,
                        entry_price=current_price_high,
                        target_price=current_price_high * 0.92,
                        stop_loss=current_price_high * 1.04,
                        description="CCI熊市背离信号",
                        timestamp=datetime.now()
                    ))
        
        return signals
    
    def _identify_trend_reversal_signals(
        self,
        cci: pd.Series,
        close: pd.Series
    ) -> List[CCISignal]:
        """识别趋势反转信号"""
        signals = []
        
        # 寻找CCI从极端区域回归的信号
        extreme_overbought = self.params["extreme_overbought"]
        extreme_oversold = self.params["extreme_oversold"]
        
        for i in range(2, len(cci)):
            current_cci = cci.iloc[i]
            prev_cci = cci.iloc[i-1]
            prev2_cci = cci.iloc[i-2]
            current_price = close.iloc[i]
            
            # 从极端超买区域回落
            if (prev2_cci > extreme_overbought and 
                prev_cci > extreme_overbought and 
                current_cci < extreme_overbought):
                
                signals.append(CCISignal(
                    signal_type=CCISignalType.TREND_REVERSAL,
                    strength=0.9,
                    confidence=0.8,
                    entry_price=current_price,
                    target_price=current_price * 0.93,
                    stop_loss=current_price * 1.03,
                    description="CCI从极端超买区域回落",
                    timestamp=datetime.now()
                ))
            
            # 从极端超卖区域反弹
            elif (prev2_cci < extreme_oversold and 
                  prev_cci < extreme_oversold and 
                  current_cci > extreme_oversold):
                
                signals.append(CCISignal(
                    signal_type=CCISignalType.TREND_REVERSAL,
                    strength=0.9,
                    confidence=0.8,
                    entry_price=current_price,
                    target_price=current_price * 1.07,
                    stop_loss=current_price * 0.97,
                    description="CCI从极端超卖区域反弹",
                    timestamp=datetime.now()
                ))
        
        return signals
    
    def _identify_momentum_signals(
        self,
        cci: pd.Series,
        close: pd.Series
    ) -> List[CCISignal]:
        """识别动量转换信号"""
        signals = []
        
        # 计算CCI的变化率
        cci_change = cci.diff()
        cci_momentum = cci_change.rolling(window=3).mean()
        
        for i in range(3, len(cci_momentum)):
            current_momentum = cci_momentum.iloc[i]
            prev_momentum = cci_momentum.iloc[i-1]
            current_price = close.iloc[i]
            
            # 动量从负转正
            if prev_momentum < 0 and current_momentum > 0:
                signals.append(CCISignal(
                    signal_type=CCISignalType.MOMENTUM_SHIFT,
                    strength=0.6,
                    confidence=0.65,
                    entry_price=current_price,
                    target_price=current_price * 1.03,
                    stop_loss=current_price * 0.99,
                    description="CCI动量转为正向",
                    timestamp=datetime.now()
                ))
            
            # 动量从正转负
            elif prev_momentum > 0 and current_momentum < 0:
                signals.append(CCISignal(
                    signal_type=CCISignalType.MOMENTUM_SHIFT,
                    strength=0.6,
                    confidence=0.65,
                    entry_price=current_price,
                    target_price=current_price * 0.97,
                    stop_loss=current_price * 1.01,
                    description="CCI动量转为负向",
                    timestamp=datetime.now()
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

    def optimize_parameters(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period_range: Tuple[int, int] = (10, 25),
        optimization_metric: str = "sharpe_ratio"
    ) -> Dict[str, Any]:
        """
        优化CCI参数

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
                # 计算CCI
                cci = self.calculate_cci(high, low, close, period)

                # 生成交易信号
                signals = self._generate_trading_signals(cci, close)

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

    def _generate_trading_signals(self, cci: pd.Series, close: pd.Series) -> List[Dict[str, Any]]:
        """生成交易信号"""
        signals = []
        position = 0  # 0: 无仓位, 1: 多头, -1: 空头

        overbought = self.params["overbought_threshold"]
        oversold = self.params["oversold_threshold"]

        for i in range(1, len(cci)):
            current_cci = cci.iloc[i]
            prev_cci = cci.iloc[i-1]
            current_price = close.iloc[i]

            # 买入信号
            if position <= 0 and prev_cci < oversold and current_cci > oversold:
                signals.append({
                    "type": "buy",
                    "price": current_price,
                    "index": i,
                    "cci": current_cci
                })
                position = 1

            # 卖出信号
            elif position >= 0 and prev_cci > overbought and current_cci < overbought:
                signals.append({
                    "type": "sell",
                    "price": current_price,
                    "index": i,
                    "cci": current_cci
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

    def validate_accuracy(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        test_period: int = 30
    ) -> Dict[str, Any]:
        """
        验证CCI指标准确性

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            test_period: 测试周期

        Returns:
            准确性验证结果
        """
        if len(close) < test_period + self.params["period"]:
            return {"accuracy": 0, "error": "数据不足"}

        # 分割数据
        train_end = len(close) - test_period
        train_high = high.iloc[:train_end]
        train_low = low.iloc[:train_end]
        train_close = close.iloc[:train_end]

        test_high = high.iloc[train_end:]
        test_low = low.iloc[train_end:]
        test_close = close.iloc[train_end:]

        # 在训练数据上优化参数
        optimization_result = self.optimize_parameters(train_high, train_low, train_close)
        best_period = optimization_result["best_params"]["period"]

        # 在测试数据上验证
        test_cci = self.calculate_cci(test_high, test_low, test_close, best_period)
        test_signals = self._generate_trading_signals(test_cci, test_close)
        test_performance = self._calculate_performance(test_signals, test_close)

        # 计算准确性分数
        accuracy_score = self._calculate_accuracy_score(test_performance)

        return {
            "accuracy": accuracy_score,
            "best_period": best_period,
            "test_performance": test_performance,
            "optimization_result": optimization_result
        }

    def _calculate_accuracy_score(self, performance: Dict[str, float]) -> float:
        """计算准确性分数"""
        # 综合考虑多个指标
        sharpe_weight = 0.4
        win_rate_weight = 0.3
        return_weight = 0.3

        sharpe_score = min(max(performance.get("sharpe_ratio", 0), -2), 2) / 2  # 标准化到[-1, 1]
        win_rate_score = performance.get("win_rate", 0)  # 已经在[0, 1]范围
        return_score = min(max(performance.get("total_return", 0), -0.5), 0.5) / 0.5  # 标准化到[-1, 1]

        accuracy = (
            sharpe_score * sharpe_weight +
            win_rate_score * win_rate_weight +
            return_score * return_weight
        )

        # 转换到[0, 1]范围
        return (accuracy + 1) / 2

    def analyze_comprehensive(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
    ) -> CCIAnalysis:
        """
        综合CCI分析

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列

        Returns:
            CCI综合分析结果
        """
        # 计算CCI
        cci = self.calculate_cci(high, low, close)

        # 识别信号
        signals = self.identify_signals(high, low, close, cci)

        # 计算支撑阻力位
        support_levels, resistance_levels = self._calculate_support_resistance(close, cci)

        # 计算波动率
        volatility = self._calculate_volatility(cci)

        # 验证准确性
        accuracy_result = self.validate_accuracy(high, low, close)
        accuracy_score = accuracy_result.get("accuracy", 0)

        # 判断趋势
        trend = self._determine_trend(cci)

        return CCIAnalysis(
            current_value=cci.iloc[-1] if not cci.empty else 0,
            trend=trend,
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
        cci: pd.Series
    ) -> Tuple[List[float], List[float]]:
        """计算支撑阻力位"""
        # 基于CCI的关键水平位
        support_levels = []
        resistance_levels = []

        # 寻找CCI的关键水平
        oversold_levels = cci[cci < self.params["oversold_threshold"]]
        overbought_levels = cci[cci > self.params["overbought_threshold"]]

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

    def _calculate_volatility(self, cci: pd.Series) -> float:
        """计算CCI波动率"""
        if len(cci) < 20:
            return 0

        cci_returns = cci.pct_change().dropna()
        volatility = cci_returns.std() * np.sqrt(252)  # 年化波动率

        return volatility

    def _determine_trend(self, cci: pd.Series) -> str:
        """判断CCI趋势"""
        if len(cci) < 10:
            return "neutral"

        recent_cci = cci.tail(10)
        trend_slope = np.polyfit(range(len(recent_cci)), recent_cci, 1)[0]

        if trend_slope > 5:
            return "bullish"
        elif trend_slope < -5:
            return "bearish"
        else:
            return "neutral"


# 便捷函数
def calculate_cci_with_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14
) -> Dict[str, Any]:
    """
    便捷的CCI计算和信号识别函数

    Args:
        high: 最高价序列
        low: 最低价序列
        close: 收盘价序列
        period: 计算周期

    Returns:
        CCI分析结果
    """
    cci_indicator = CCIIndicator({"period": period})
    analysis = cci_indicator.analyze_comprehensive(high, low, close)

    return {
        "cci_values": cci_indicator.calculate_cci(high, low, close, period).tolist(),
        "current_value": analysis.current_value,
        "trend": analysis.trend,
        "signals": [
            {
                "type": signal.signal_type.value,
                "strength": signal.strength,
                "confidence": signal.confidence,
                "description": signal.description
            }
            for signal in analysis.signals
        ],
        "accuracy_score": analysis.accuracy_score
    }
