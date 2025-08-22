# -*- coding: utf-8 -*-
"""
技术指标计算 - 增强版技术指标计算模块
支持MA、MACD、RSI、BOLL等常用技术指标的计算和分析
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class IndicatorSignal(Enum):
    """指标信号"""
    STRONG_BUY = "strong_buy"       # 强烈买入
    BUY = "buy"                     # 买入
    NEUTRAL = "neutral"             # 中性
    SELL = "sell"                   # 卖出
    STRONG_SELL = "strong_sell"     # 强烈卖出

@dataclass
class IndicatorResult:
    """指标计算结果"""
    name: str
    values: List[float]
    signal: IndicatorSignal
    signal_strength: float  # 信号强度 0-1
    description: str
    parameters: Dict[str, Any]

@dataclass
class TechnicalAnalysis:
    """技术分析结果"""
    symbol: str
    indicators: Dict[str, IndicatorResult]
    overall_signal: IndicatorSignal
    overall_score: float
    summary: str
    timestamp: str

class TechnicalIndicators:
    """技术指标计算器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化技术指标计算器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 默认参数
        self.default_params = {
            "ma_periods": [5, 10, 20, 60],
            "ema_periods": [12, 26],
            "rsi_period": 14,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "bollinger_period": 20,
            "bollinger_std": 2,
            "kdj_period": 9,
            "kdj_m1": 3,
            "kdj_m2": 3,
            "williams_period": 14,
            "cci_period": 14,
            "atr_period": 14,
            "stoch_k_period": 14,
            "stoch_d_period": 3,
            "stoch_smooth_k": 3,
            "adx_period": 14
        }
        
        # 合并用户配置
        self.params = {**self.default_params, **self.config}
    
    def calculate_ma(self, prices: pd.Series, periods: Optional[List[int]] = None) -> Dict[str, IndicatorResult]:
        """
        计算移动平均线
        
        Args:
            prices: 价格序列
            periods: 周期列表
            
        Returns:
            MA指标结果字典
        """
        periods = periods or self.params["ma_periods"]
        results = {}
        
        for period in periods:
            if len(prices) < period:
                continue
            
            ma_values = prices.rolling(window=period).mean()
            
            # 生成信号
            current_price = prices.iloc[-1]
            current_ma = ma_values.iloc[-1]
            
            if current_price > current_ma * 1.02:
                signal = IndicatorSignal.BUY
                signal_strength = min((current_price / current_ma - 1) * 10, 1.0)
            elif current_price < current_ma * 0.98:
                signal = IndicatorSignal.SELL
                signal_strength = min((1 - current_price / current_ma) * 10, 1.0)
            else:
                signal = IndicatorSignal.NEUTRAL
                signal_strength = 0.5
            
            description = f"MA{period}: {current_ma:.2f}, 当前价格{'高于' if current_price > current_ma else '低于'}均线"
            
            results[f"MA{period}"] = IndicatorResult(
                name=f"MA{period}",
                values=ma_values.fillna(0).tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description=description,
                parameters={"period": period}
            )
        
        return results
    
    def calculate_ema(self, prices: pd.Series, periods: Optional[List[int]] = None) -> Dict[str, IndicatorResult]:
        """
        计算指数移动平均线
        
        Args:
            prices: 价格序列
            periods: 周期列表
            
        Returns:
            EMA指标结果字典
        """
        periods = periods or self.params["ema_periods"]
        results = {}
        
        for period in periods:
            if len(prices) < period:
                continue
            
            ema_values = prices.ewm(span=period).mean()
            
            # 生成信号
            current_price = prices.iloc[-1]
            current_ema = ema_values.iloc[-1]
            
            if current_price > current_ema * 1.02:
                signal = IndicatorSignal.BUY
                signal_strength = min((current_price / current_ema - 1) * 10, 1.0)
            elif current_price < current_ema * 0.98:
                signal = IndicatorSignal.SELL
                signal_strength = min((1 - current_price / current_ema) * 10, 1.0)
            else:
                signal = IndicatorSignal.NEUTRAL
                signal_strength = 0.5
            
            description = f"EMA{period}: {current_ema:.2f}, 当前价格{'高于' if current_price > current_ema else '低于'}指数均线"
            
            results[f"EMA{period}"] = IndicatorResult(
                name=f"EMA{period}",
                values=ema_values.fillna(0).tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description=description,
                parameters={"period": period}
            )
        
        return results
    
    def calculate_rsi(self, prices: pd.Series, period: Optional[int] = None) -> IndicatorResult:
        """
        计算RSI相对强弱指标
        
        Args:
            prices: 价格序列
            period: 计算周期
            
        Returns:
            RSI指标结果
        """
        period = period or self.params["rsi_period"]
        
        if len(prices) < period + 1:
            return IndicatorResult("RSI", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {"period": period})
        
        # 计算价格变化
        delta = prices.diff()
        
        # 计算上涨和下跌
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        # 计算平均收益和损失
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        # 计算RS和RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        # 生成信号
        current_rsi = rsi.iloc[-1]
        
        if current_rsi > 80:
            signal = IndicatorSignal.STRONG_SELL
            signal_strength = min((current_rsi - 70) / 30, 1.0)
            description = f"RSI: {current_rsi:.2f}, 严重超买"
        elif current_rsi > 70:
            signal = IndicatorSignal.SELL
            signal_strength = min((current_rsi - 50) / 30, 1.0)
            description = f"RSI: {current_rsi:.2f}, 超买"
        elif current_rsi < 20:
            signal = IndicatorSignal.STRONG_BUY
            signal_strength = min((30 - current_rsi) / 30, 1.0)
            description = f"RSI: {current_rsi:.2f}, 严重超卖"
        elif current_rsi < 30:
            signal = IndicatorSignal.BUY
            signal_strength = min((50 - current_rsi) / 30, 1.0)
            description = f"RSI: {current_rsi:.2f}, 超卖"
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = f"RSI: {current_rsi:.2f}, 正常区间"
        
        return IndicatorResult(
            name="RSI",
            values=rsi.fillna(50).tolist(),
            signal=signal,
            signal_strength=signal_strength,
            description=description,
            parameters={"period": period}
        )
    
    def calculate_macd(
        self,
        prices: pd.Series,
        fast: Optional[int] = None,
        slow: Optional[int] = None,
        signal: Optional[int] = None
    ) -> Dict[str, IndicatorResult]:
        """
        计算MACD指标
        
        Args:
            prices: 价格序列
            fast: 快线周期
            slow: 慢线周期
            signal: 信号线周期
            
        Returns:
            MACD指标结果字典
        """
        fast = fast or self.params["macd_fast"]
        slow = slow or self.params["macd_slow"]
        signal_period = signal or self.params["macd_signal"]
        
        if len(prices) < slow + signal_period:
            empty_result = IndicatorResult("MACD", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"MACD": empty_result, "Signal": empty_result, "Histogram": empty_result}
        
        # 计算EMA
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        
        # 计算MACD线
        macd_line = ema_fast - ema_slow
        
        # 计算信号线
        signal_line = macd_line.ewm(span=signal_period).mean()
        
        # 计算柱状图
        histogram = macd_line - signal_line
        
        # 生成信号
        current_macd = macd_line.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_histogram = histogram.iloc[-1]
        prev_histogram = histogram.iloc[-2] if len(histogram) > 1 else 0
        
        if current_macd > current_signal and current_histogram > prev_histogram:
            signal_type = IndicatorSignal.BUY
            signal_strength = min(abs(current_histogram) / abs(current_macd) if current_macd != 0 else 0, 1.0)
            description = "MACD金叉，看涨信号"
        elif current_macd < current_signal and current_histogram < prev_histogram:
            signal_type = IndicatorSignal.SELL
            signal_strength = min(abs(current_histogram) / abs(current_macd) if current_macd != 0 else 0, 1.0)
            description = "MACD死叉，看跌信号"
        else:
            signal_type = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = "MACD中性"
        
        return {
            "MACD": IndicatorResult(
                name="MACD",
                values=macd_line.fillna(0).tolist(),
                signal=signal_type,
                signal_strength=signal_strength,
                description=description,
                parameters={"fast": fast, "slow": slow, "signal": signal_period}
            ),
            "Signal": IndicatorResult(
                name="MACD_Signal",
                values=signal_line.fillna(0).tolist(),
                signal=signal_type,
                signal_strength=signal_strength,
                description="MACD信号线",
                parameters={"period": signal_period}
            ),
            "Histogram": IndicatorResult(
                name="MACD_Histogram",
                values=histogram.fillna(0).tolist(),
                signal=signal_type,
                signal_strength=signal_strength,
                description="MACD柱状图",
                parameters={}
            )
        }
    
    def calculate_bollinger_bands(
        self,
        prices: pd.Series,
        period: Optional[int] = None,
        std_dev: Optional[float] = None
    ) -> Dict[str, IndicatorResult]:
        """
        计算布林带
        
        Args:
            prices: 价格序列
            period: 计算周期
            std_dev: 标准差倍数
            
        Returns:
            布林带指标结果字典
        """
        period = period or self.params["bollinger_period"]
        std_dev = std_dev or self.params["bollinger_std"]
        
        if len(prices) < period:
            empty_result = IndicatorResult("BOLL", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"Upper": empty_result, "Middle": empty_result, "Lower": empty_result}
        
        # 计算中轨（移动平均）
        middle = prices.rolling(window=period).mean()
        
        # 计算标准差
        std = prices.rolling(window=period).std()
        
        # 计算上轨和下轨
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        # 生成信号
        current_price = prices.iloc[-1]
        current_upper = upper.iloc[-1]
        current_middle = middle.iloc[-1]
        current_lower = lower.iloc[-1]
        
        # 计算布林带位置
        bb_position = (current_price - current_lower) / (current_upper - current_lower) if current_upper != current_lower else 0.5
        
        if bb_position > 0.8:
            signal = IndicatorSignal.SELL
            signal_strength = min((bb_position - 0.5) * 2, 1.0)
            description = f"价格接近上轨，布林带位置: {bb_position:.2f}"
        elif bb_position < 0.2:
            signal = IndicatorSignal.BUY
            signal_strength = min((0.5 - bb_position) * 2, 1.0)
            description = f"价格接近下轨，布林带位置: {bb_position:.2f}"
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = f"价格在布林带中部，位置: {bb_position:.2f}"
        
        return {
            "Upper": IndicatorResult(
                name="BOLL_Upper",
                values=upper.fillna(0).tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="布林带上轨",
                parameters={"period": period, "std_dev": std_dev}
            ),
            "Middle": IndicatorResult(
                name="BOLL_Middle",
                values=middle.fillna(0).tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="布林带中轨",
                parameters={"period": period}
            ),
            "Lower": IndicatorResult(
                name="BOLL_Lower",
                values=lower.fillna(0).tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="布林带下轨",
                parameters={"period": period, "std_dev": std_dev}
            )
        }
    
    def calculate_kdj(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None,
        m1: Optional[int] = None,
        m2: Optional[int] = None
    ) -> Dict[str, IndicatorResult]:
        """
        计算KDJ指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期
            m1: K值平滑参数
            m2: D值平滑参数
            
        Returns:
            KDJ指标结果字典
        """
        period = period or self.params["kdj_period"]
        m1 = m1 or self.params["kdj_m1"]
        m2 = m2 or self.params["kdj_m2"]
        
        if len(close) < period:
            empty_result = IndicatorResult("KDJ", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"K": empty_result, "D": empty_result, "J": empty_result}
        
        # 计算RSV
        lowest_low = low.rolling(window=period).min()
        highest_high = high.rolling(window=period).max()
        rsv = (close - lowest_low) / (highest_high - lowest_low) * 100
        rsv = rsv.fillna(50)
        
        # 计算K值
        k = pd.Series(index=rsv.index, dtype=float)
        k.iloc[0] = 50
        for i in range(1, len(rsv)):
            k.iloc[i] = (rsv.iloc[i] + (m1 - 1) * k.iloc[i - 1]) / m1
        
        # 计算D值
        d = pd.Series(index=k.index, dtype=float)
        d.iloc[0] = 50
        for i in range(1, len(k)):
            d.iloc[i] = (k.iloc[i] + (m2 - 1) * d.iloc[i - 1]) / m2
        
        # 计算J值
        j = 3 * k - 2 * d
        
        # 生成信号
        current_k = k.iloc[-1]
        current_d = d.iloc[-1]
        current_j = j.iloc[-1]
        
        if current_k > 80 and current_d > 80:
            signal = IndicatorSignal.SELL
            signal_strength = min((current_k - 50) / 50, 1.0)
            description = f"KDJ超买，K:{current_k:.2f}, D:{current_d:.2f}"
        elif current_k < 20 and current_d < 20:
            signal = IndicatorSignal.BUY
            signal_strength = min((50 - current_k) / 50, 1.0)
            description = f"KDJ超卖，K:{current_k:.2f}, D:{current_d:.2f}"
        elif current_k > current_d:
            signal = IndicatorSignal.BUY
            signal_strength = 0.6
            description = f"KDJ金叉，K:{current_k:.2f}, D:{current_d:.2f}"
        elif current_k < current_d:
            signal = IndicatorSignal.SELL
            signal_strength = 0.6
            description = f"KDJ死叉，K:{current_k:.2f}, D:{current_d:.2f}"
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = f"KDJ中性，K:{current_k:.2f}, D:{current_d:.2f}"
        
        return {
            "K": IndicatorResult(
                name="KDJ_K",
                values=k.tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="KDJ K线",
                parameters={"period": period, "m1": m1}
            ),
            "D": IndicatorResult(
                name="KDJ_D",
                values=d.tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="KDJ D线",
                parameters={"period": period, "m2": m2}
            ),
            "J": IndicatorResult(
                name="KDJ_J",
                values=j.tolist(),
                signal=signal,
                signal_strength=signal_strength,
                description="KDJ J线",
                parameters={}
            )
        }
    
    def calculate_williams_r(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> IndicatorResult:
        """
        计算威廉指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期
            
        Returns:
            威廉指标结果
        """
        period = period or self.params["williams_period"]
        
        if len(close) < period:
            return IndicatorResult("WR", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {"period": period})
        
        # 计算威廉指标
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()
        wr = (highest_high - close) / (highest_high - lowest_low) * (-100)
        
        # 生成信号
        current_wr = wr.iloc[-1]
        
        if current_wr > -20:
            signal = IndicatorSignal.SELL
            signal_strength = min((current_wr + 20) / 30, 1.0)
            description = f"WR: {current_wr:.2f}, 超买"
        elif current_wr < -80:
            signal = IndicatorSignal.BUY
            signal_strength = min((-80 - current_wr) / 20, 1.0)
            description = f"WR: {current_wr:.2f}, 超卖"
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = f"WR: {current_wr:.2f}, 正常"
        
        return IndicatorResult(
            name="WR",
            values=wr.fillna(-50).tolist(),
            signal=signal,
            signal_strength=signal_strength,
            description=description,
            parameters={"period": period}
        )

    def calculate_cci(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> IndicatorResult:
        """
        计算CCI商品通道指数

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期

        Returns:
            CCI指标结果
        """
        period = period or self.params["cci_period"]

        if len(close) < period:
            return IndicatorResult("CCI", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {"period": period})

        # 计算典型价格 (Typical Price)
        tp = (high + low + close) / 3

        # 计算典型价格的移动平均
        sma_tp = tp.rolling(window=period).mean()

        # 计算平均绝对偏差 (Mean Absolute Deviation)
        mad = tp.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean())), raw=True
        )

        # 计算CCI
        # CCI = (典型价格 - 典型价格移动平均) / (0.015 * 平均绝对偏差)
        cci = (tp - sma_tp) / (0.015 * mad)

        # 生成信号
        current_cci = cci.iloc[-1]

        if current_cci > 100:
            # 超买区域
            if current_cci > 200:
                signal = IndicatorSignal.STRONG_SELL
                signal_strength = min((current_cci - 200) / 100, 1.0)
                description = f"CCI: {current_cci:.2f}, 强烈超买"
            else:
                signal = IndicatorSignal.SELL
                signal_strength = min((current_cci - 100) / 100, 1.0)
                description = f"CCI: {current_cci:.2f}, 超买"
        elif current_cci < -100:
            # 超卖区域
            if current_cci < -200:
                signal = IndicatorSignal.STRONG_BUY
                signal_strength = min((-200 - current_cci) / 100, 1.0)
                description = f"CCI: {current_cci:.2f}, 强烈超卖"
            else:
                signal = IndicatorSignal.BUY
                signal_strength = min((-100 - current_cci) / 100, 1.0)
                description = f"CCI: {current_cci:.2f}, 超卖"
        else:
            # 正常区域
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
            description = f"CCI: {current_cci:.2f}, 正常区间"

        return IndicatorResult(
            name="CCI",
            values=cci.fillna(0).tolist(),
            signal=signal,
            signal_strength=signal_strength,
            description=description,
            parameters={"period": period}
        )

    def calculate_stoch(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        k_period: Optional[int] = None,
        d_period: Optional[int] = None,
        smooth_k: Optional[int] = None
    ) -> Dict[str, IndicatorResult]:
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
            STOCH指标结果字典
        """
        k_period = k_period or self.params["stoch_k_period"]
        d_period = d_period or self.params["stoch_d_period"]
        smooth_k = smooth_k or self.params["stoch_smooth_k"]

        if len(close) < k_period:
            empty_result = IndicatorResult("STOCH", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"STOCH_K": empty_result, "STOCH_D": empty_result}

        # 计算周期内最高价和最低价
        highest_high = high.rolling(window=k_period).max()
        lowest_low = low.rolling(window=k_period).min()

        # 计算原始K值
        raw_k = ((close - lowest_low) / (highest_high - lowest_low)) * 100

        # 平滑K值
        k_values = raw_k.rolling(window=smooth_k).mean()

        # 计算D值（K值的移动平均）
        d_values = k_values.rolling(window=d_period).mean()

        # 生成信号
        current_k = k_values.iloc[-1]
        current_d = d_values.iloc[-1]

        # K值信号
        if current_k > 80:
            k_signal = IndicatorSignal.SELL
            k_signal_strength = min((current_k - 80) / 20, 1.0)
            k_description = f"STOCH K: {current_k:.2f}, 超买"
        elif current_k < 20:
            k_signal = IndicatorSignal.BUY
            k_signal_strength = min((20 - current_k) / 20, 1.0)
            k_description = f"STOCH K: {current_k:.2f}, 超卖"
        else:
            k_signal = IndicatorSignal.NEUTRAL
            k_signal_strength = 0.5
            k_description = f"STOCH K: {current_k:.2f}, 正常"

        # D值信号
        if current_d > 80:
            d_signal = IndicatorSignal.SELL
            d_signal_strength = min((current_d - 80) / 20, 1.0)
            d_description = f"STOCH D: {current_d:.2f}, 超买"
        elif current_d < 20:
            d_signal = IndicatorSignal.BUY
            d_signal_strength = min((20 - current_d) / 20, 1.0)
            d_description = f"STOCH D: {current_d:.2f}, 超卖"
        else:
            d_signal = IndicatorSignal.NEUTRAL
            d_signal_strength = 0.5
            d_description = f"STOCH D: {current_d:.2f}, 正常"

        return {
            "STOCH_K": IndicatorResult(
                name="STOCH_K",
                values=k_values.fillna(50).tolist(),
                signal=k_signal,
                signal_strength=k_signal_strength,
                description=k_description,
                parameters={"k_period": k_period, "smooth_k": smooth_k}
            ),
            "STOCH_D": IndicatorResult(
                name="STOCH_D",
                values=d_values.fillna(50).tolist(),
                signal=d_signal,
                signal_strength=d_signal_strength,
                description=d_description,
                parameters={"d_period": d_period}
            )
        }

    def calculate_adx(
        self,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: Optional[int] = None
    ) -> Dict[str, IndicatorResult]:
        """
        计算ADX指标

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 计算周期

        Returns:
            ADX指标结果字典
        """
        period = period or self.params["adx_period"]

        if len(close) < period * 2:
            empty_result = IndicatorResult("ADX", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"ADX": empty_result, "DI_PLUS": empty_result, "DI_MINUS": empty_result}

        # 计算真实波幅（True Range）
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 计算方向性移动（Directional Movement）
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

        # 计算平滑的TR和DM
        atr = true_range.rolling(window=period).mean()
        adm_plus = dm_plus.rolling(window=period).mean()
        adm_minus = dm_minus.rolling(window=period).mean()

        # 计算方向性指标（Directional Indicator）
        di_plus = (adm_plus / atr) * 100
        di_minus = (adm_minus / atr) * 100

        # 计算方向性指数（Directional Index）
        dx = (abs(di_plus - di_minus) / (di_plus + di_minus)) * 100

        # 计算ADX（DX的移动平均）
        adx = dx.rolling(window=period).mean()

        # 生成信号
        current_adx = adx.iloc[-1]
        current_di_plus = di_plus.iloc[-1]
        current_di_minus = di_minus.iloc[-1]

        # ADX信号
        if current_adx > 50:
            adx_signal = IndicatorSignal.STRONG_BUY if current_di_plus > current_di_minus else IndicatorSignal.STRONG_SELL
            adx_signal_strength = min(current_adx / 100, 1.0)
            adx_description = f"ADX: {current_adx:.2f}, 强趋势"
        elif current_adx > 25:
            adx_signal = IndicatorSignal.BUY if current_di_plus > current_di_minus else IndicatorSignal.SELL
            adx_signal_strength = min(current_adx / 50, 1.0)
            adx_description = f"ADX: {current_adx:.2f}, 中等趋势"
        else:
            adx_signal = IndicatorSignal.NEUTRAL
            adx_signal_strength = 0.5
            adx_description = f"ADX: {current_adx:.2f}, 弱趋势"

        return {
            "ADX": IndicatorResult(
                name="ADX",
                values=adx.fillna(0).tolist(),
                signal=adx_signal,
                signal_strength=adx_signal_strength,
                description=adx_description,
                parameters={"period": period}
            ),
            "DI_PLUS": IndicatorResult(
                name="DI_PLUS",
                values=di_plus.fillna(0).tolist(),
                signal=IndicatorSignal.NEUTRAL,
                signal_strength=0.5,
                description=f"DI+: {current_di_plus:.2f}",
                parameters={"period": period}
            ),
            "DI_MINUS": IndicatorResult(
                name="DI_MINUS",
                values=di_minus.fillna(0).tolist(),
                signal=IndicatorSignal.NEUTRAL,
                signal_strength=0.5,
                description=f"DI-: {current_di_minus:.2f}",
                parameters={"period": period}
            )
        }
    
    def calculate_all_indicators(
        self,
        df: pd.DataFrame,
        symbol: str = ""
    ) -> TechnicalAnalysis:
        """
        计算所有技术指标
        
        Args:
            df: 包含OHLCV数据的DataFrame
            symbol: 股票代码
            
        Returns:
            技术分析结果
        """
        try:
            indicators = {}
            
            # 确保数据列存在
            required_columns = ["open", "high", "low", "close", "volume"]
            for col in required_columns:
                if col not in df.columns:
                    raise ValueError(f"缺少必需列: {col}")
            
            # 计算各种指标
            # 移动平均线
            ma_results = self.calculate_ma(df["close"])
            indicators.update(ma_results)
            
            # 指数移动平均线
            ema_results = self.calculate_ema(df["close"])
            indicators.update(ema_results)
            
            # RSI
            rsi_result = self.calculate_rsi(df["close"])
            indicators["RSI"] = rsi_result
            
            # MACD
            macd_results = self.calculate_macd(df["close"])
            indicators.update(macd_results)
            
            # 布林带
            boll_results = self.calculate_bollinger_bands(df["close"])
            indicators.update(boll_results)
            
            # KDJ
            kdj_results = self.calculate_kdj(df["high"], df["low"], df["close"])
            indicators.update(kdj_results)
            
            # 威廉指标
            wr_result = self.calculate_williams_r(df["high"], df["low"], df["close"])
            indicators["WR"] = wr_result

            # CCI指标
            cci_result = self.calculate_cci(df["high"], df["low"], df["close"])
            indicators["CCI"] = cci_result

            # STOCH指标
            stoch_results = self.calculate_stoch(df["high"], df["low"], df["close"])
            indicators.update(stoch_results)

            # ADX指标
            adx_results = self.calculate_adx(df["high"], df["low"], df["close"])
            indicators.update(adx_results)

            # 计算综合信号
            overall_signal, overall_score = self._calculate_overall_signal(indicators)
            
            # 生成总结
            summary = self._generate_summary(indicators, overall_signal, overall_score)
            
            return TechnicalAnalysis(
                symbol=symbol,
                indicators=indicators,
                overall_signal=overall_signal,
                overall_score=overall_score,
                summary=summary,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            raise
    
    def _calculate_overall_signal(self, indicators: Dict[str, IndicatorResult]) -> Tuple[IndicatorSignal, float]:
        """
        计算综合信号
        
        Args:
            indicators: 指标结果字典
            
        Returns:
            综合信号和评分
        """
        signal_scores = {
            IndicatorSignal.STRONG_BUY: 2,
            IndicatorSignal.BUY: 1,
            IndicatorSignal.NEUTRAL: 0,
            IndicatorSignal.SELL: -1,
            IndicatorSignal.STRONG_SELL: -2
        }
        
        total_score = 0
        total_weight = 0
        
        # 主要指标权重
        weights = {
            "RSI": 0.15,
            "MACD": 0.15,
            "MA20": 0.12,
            "BOLL_Middle": 0.12,
            "KDJ_K": 0.10,
            "WR": 0.10,
            "CCI": 0.10,
            "STOCH_K": 0.08,
            "ADX": 0.08
        }
        
        for name, indicator in indicators.items():
            weight = weights.get(name, 0.1)
            score = signal_scores.get(indicator.signal, 0)
            weighted_score = score * weight * indicator.signal_strength
            
            total_score += weighted_score
            total_weight += weight
        
        # 标准化评分
        if total_weight > 0:
            normalized_score = total_score / total_weight
        else:
            normalized_score = 0
        
        # 确定综合信号
        if normalized_score > 1.0:
            overall_signal = IndicatorSignal.STRONG_BUY
        elif normalized_score > 0.3:
            overall_signal = IndicatorSignal.BUY
        elif normalized_score > -0.3:
            overall_signal = IndicatorSignal.NEUTRAL
        elif normalized_score > -1.0:
            overall_signal = IndicatorSignal.SELL
        else:
            overall_signal = IndicatorSignal.STRONG_SELL
        
        return overall_signal, normalized_score
    
    def _generate_summary(
        self,
        indicators: Dict[str, IndicatorResult],
        overall_signal: IndicatorSignal,
        overall_score: float
    ) -> str:
        """
        生成技术分析总结
        
        Args:
            indicators: 指标结果字典
            overall_signal: 综合信号
            overall_score: 综合评分
            
        Returns:
            总结文本
        """
        summary_parts = []
        
        # 综合信号描述
        signal_descriptions = {
            IndicatorSignal.STRONG_BUY: "强烈看涨",
            IndicatorSignal.BUY: "看涨",
            IndicatorSignal.NEUTRAL: "中性",
            IndicatorSignal.SELL: "看跌",
            IndicatorSignal.STRONG_SELL: "强烈看跌"
        }
        
        summary_parts.append(f"技术分析综合信号：{signal_descriptions[overall_signal]}")
        summary_parts.append(f"综合评分：{overall_score:.2f}")
        
        # 主要指标状态
        key_indicators = ["RSI", "MACD", "MA20"]
        for name in key_indicators:
            if name in indicators:
                indicator = indicators[name]
                summary_parts.append(f"{name}: {indicator.description}")
        
        return "；".join(summary_parts) + "。"
