# -*- coding: utf-8 -*-
"""
历史数据分析 - 增强版历史数据分析功能
支持K线图、技术指标、趋势分析等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..data.sources import DataSourceManager
from ..core.exceptions import DataError, DataValidationError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

class TrendDirection(Enum):
    """趋势方向"""
    UPWARD = "upward"       # 上升趋势
    DOWNWARD = "downward"   # 下降趋势
    SIDEWAYS = "sideways"   # 横盘整理
    UNKNOWN = "unknown"     # 未知趋势

class CandlePattern(Enum):
    """K线形态"""
    DOJI = "doji"                   # 十字星
    HAMMER = "hammer"               # 锤子线
    SHOOTING_STAR = "shooting_star" # 流星线
    ENGULFING_BULL = "engulfing_bull"  # 看涨吞没
    ENGULFING_BEAR = "engulfing_bear"  # 看跌吞没
    MORNING_STAR = "morning_star"   # 启明星
    EVENING_STAR = "evening_star"   # 黄昏星

@dataclass
class TrendAnalysis:
    """趋势分析结果"""
    direction: TrendDirection
    strength: float  # 趋势强度 0-1
    duration: int    # 趋势持续天数
    start_date: str
    end_date: str
    start_price: float
    end_price: float
    total_return: float
    confidence: float  # 置信度 0-1
    description: str

@dataclass
class SupportResistance:
    """支撑阻力位"""
    level: float
    type: str  # support, resistance
    strength: float  # 强度 0-1
    touch_count: int  # 触及次数
    last_touch_date: str
    confidence: float

@dataclass
class PatternRecognition:
    """形态识别结果"""
    pattern: CandlePattern
    date: str
    confidence: float
    description: str
    bullish: bool  # 是否看涨

class HistoricalAnalysis:
    """历史数据分析器"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化历史数据分析器
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 分析参数
        self.min_data_points = self.config.get("min_data_points", 20)
        self.trend_window = self.config.get("trend_window", 20)
        self.support_resistance_window = self.config.get("support_resistance_window", 50)
        self.pattern_window = self.config.get("pattern_window", 5)
    
    @degradation_guard(degradation_manager=None, feature="historical_data")
    def get_kline_data(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "daily"
    ) -> Dict[str, Any]:
        """
        获取K线数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期
            
        Returns:
            K线数据字典
        """
        try:
            # 获取历史数据
            history_data = self.data_source_manager.get_stock_history(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                period=period
            )
            
            if not history_data or not history_data.get("data"):
                raise DataError(f"无法获取K线数据: {symbol}")
            
            # 转换为DataFrame
            df = pd.DataFrame(history_data["data"])
            
            if len(df) < self.min_data_points:
                raise DataValidationError(f"数据点不足，需要至少{self.min_data_points}个数据点")
            
            # 数据预处理
            df = self._preprocess_kline_data(df)
            
            # 计算技术指标
            df = self._calculate_basic_indicators(df)
            
            # 转换回字典格式
            kline_data = df.to_dict('records')
            
            return {
                "symbol": symbol,
                "period": period,
                "data": kline_data,
                "count": len(kline_data),
                "start_date": df.iloc[0]["date"] if not df.empty else None,
                "end_date": df.iloc[-1]["date"] if not df.empty else None,
                "source": history_data.get("source", "unknown")
            }
            
        except Exception as e:
            logger.error(f"获取K线数据失败 {symbol}: {e}")
            raise
    
    def _preprocess_kline_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        预处理K线数据
        
        Args:
            df: 原始数据DataFrame
            
        Returns:
            预处理后的DataFrame
        """
        # 确保日期列为datetime类型
        df["date"] = pd.to_datetime(df["date"])
        
        # 按日期排序
        df = df.sort_values("date").reset_index(drop=True)
        
        # 确保数值列为float类型
        numeric_columns = ["open", "high", "low", "close", "volume", "amount"]
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        
        # 删除包含NaN的行
        df = df.dropna(subset=["open", "high", "low", "close"])
        
        # 验证OHLC逻辑
        df = self._validate_ohlc_data(df)
        
        return df
    
    def _validate_ohlc_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        验证OHLC数据逻辑
        
        Args:
            df: 数据DataFrame
            
        Returns:
            验证后的DataFrame
        """
        # 检查OHLC逻辑关系
        invalid_mask = (
            (df["high"] < df["low"]) |
            (df["high"] < df["open"]) |
            (df["high"] < df["close"]) |
            (df["low"] > df["open"]) |
            (df["low"] > df["close"])
        )
        
        if invalid_mask.any():
            logger.warning(f"发现{invalid_mask.sum()}条无效OHLC数据，已删除")
            df = df[~invalid_mask]
        
        return df
    
    def _calculate_basic_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算基础技术指标
        
        Args:
            df: 数据DataFrame
            
        Returns:
            包含指标的DataFrame
        """
        # 计算移动平均线
        df["ma5"] = df["close"].rolling(window=5).mean()
        df["ma10"] = df["close"].rolling(window=10).mean()
        df["ma20"] = df["close"].rolling(window=20).mean()
        df["ma60"] = df["close"].rolling(window=60).mean()
        
        # 计算成交量移动平均
        df["vol_ma5"] = df["volume"].rolling(window=5).mean()
        df["vol_ma10"] = df["volume"].rolling(window=10).mean()
        
        # 计算价格变化
        df["price_change"] = df["close"] - df["close"].shift(1)
        df["price_change_pct"] = df["price_change"] / df["close"].shift(1) * 100
        
        # 计算振幅
        df["amplitude"] = (df["high"] - df["low"]) / df["close"].shift(1) * 100
        
        # 计算换手率（需要流通股本数据，这里用成交量/总股本的简化计算）
        # 实际应用中需要获取股本数据
        df["turnover_rate"] = df["volume"] / df["volume"].rolling(window=20).mean()
        
        return df
    
    def analyze_trend(self, df: pd.DataFrame, window: Optional[int] = None) -> TrendAnalysis:
        """
        分析价格趋势
        
        Args:
            df: K线数据DataFrame
            window: 分析窗口大小
            
        Returns:
            趋势分析结果
        """
        window = window or self.trend_window
        
        if len(df) < window:
            return TrendAnalysis(
                direction=TrendDirection.UNKNOWN,
                strength=0.0,
                duration=0,
                start_date="",
                end_date="",
                start_price=0.0,
                end_price=0.0,
                total_return=0.0,
                confidence=0.0,
                description="数据不足"
            )
        
        # 取最近的数据
        recent_data = df.tail(window).copy()
        
        # 计算线性回归斜率
        x = np.arange(len(recent_data))
        y = recent_data["close"].values
        
        # 线性回归
        slope, intercept = np.polyfit(x, y, 1)
        
        # 计算R²
        y_pred = slope * x + intercept
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        # 判断趋势方向
        if slope > 0.1:
            direction = TrendDirection.UPWARD
        elif slope < -0.1:
            direction = TrendDirection.DOWNWARD
        else:
            direction = TrendDirection.SIDEWAYS
        
        # 计算趋势强度
        strength = min(abs(slope) / (recent_data["close"].mean() * 0.01), 1.0)
        
        # 计算持续时间
        duration = self._calculate_trend_duration(df, direction)
        
        # 计算收益率
        start_price = recent_data.iloc[0]["close"]
        end_price = recent_data.iloc[-1]["close"]
        total_return = (end_price - start_price) / start_price * 100
        
        return TrendAnalysis(
            direction=direction,
            strength=strength,
            duration=duration,
            start_date=recent_data.iloc[0]["date"].strftime("%Y-%m-%d"),
            end_date=recent_data.iloc[-1]["date"].strftime("%Y-%m-%d"),
            start_price=start_price,
            end_price=end_price,
            total_return=total_return,
            confidence=r_squared,
            description=self._generate_trend_description(direction, strength, total_return)
        )
    
    def _calculate_trend_duration(self, df: pd.DataFrame, direction: TrendDirection) -> int:
        """
        计算趋势持续时间
        
        Args:
            df: 数据DataFrame
            direction: 趋势方向
            
        Returns:
            持续天数
        """
        if len(df) < 2:
            return 0
        
        duration = 1
        
        # 从最后一天开始向前计算
        for i in range(len(df) - 2, -1, -1):
            current_close = df.iloc[i + 1]["close"]
            prev_close = df.iloc[i]["close"]
            
            if direction == TrendDirection.UPWARD:
                if current_close > prev_close:
                    duration += 1
                else:
                    break
            elif direction == TrendDirection.DOWNWARD:
                if current_close < prev_close:
                    duration += 1
                else:
                    break
            else:  # SIDEWAYS
                # 横盘的判断逻辑
                change_pct = abs(current_close - prev_close) / prev_close * 100
                if change_pct < 2.0:  # 变化幅度小于2%认为是横盘
                    duration += 1
                else:
                    break
        
        return duration
    
    def _generate_trend_description(self, direction: TrendDirection, strength: float, total_return: float) -> str:
        """
        生成趋势描述
        
        Args:
            direction: 趋势方向
            strength: 趋势强度
            total_return: 总收益率
            
        Returns:
            趋势描述
        """
        if direction == TrendDirection.UPWARD:
            if strength > 0.7:
                return f"强势上涨趋势，累计涨幅{total_return:.2f}%"
            elif strength > 0.4:
                return f"温和上涨趋势，累计涨幅{total_return:.2f}%"
            else:
                return f"弱势上涨趋势，累计涨幅{total_return:.2f}%"
        elif direction == TrendDirection.DOWNWARD:
            if strength > 0.7:
                return f"强势下跌趋势，累计跌幅{abs(total_return):.2f}%"
            elif strength > 0.4:
                return f"温和下跌趋势，累计跌幅{abs(total_return):.2f}%"
            else:
                return f"弱势下跌趋势，累计跌幅{abs(total_return):.2f}%"
        else:
            return f"横盘整理，区间震荡{abs(total_return):.2f}%"
    
    def find_support_resistance(self, df: pd.DataFrame) -> List[SupportResistance]:
        """
        寻找支撑阻力位
        
        Args:
            df: K线数据DataFrame
            
        Returns:
            支撑阻力位列表
        """
        if len(df) < self.support_resistance_window:
            return []
        
        support_resistance = []
        
        # 使用最近的数据
        recent_data = df.tail(self.support_resistance_window).copy()
        
        # 寻找局部高点和低点
        highs = recent_data["high"].values
        lows = recent_data["low"].values
        dates = recent_data["date"].values
        
        # 寻找阻力位（局部高点）
        for i in range(2, len(highs) - 2):
            if (highs[i] > highs[i-1] and highs[i] > highs[i-2] and
                highs[i] > highs[i+1] and highs[i] > highs[i+2]):
                
                # 计算该价位的触及次数
                touch_count = self._count_touches(recent_data, highs[i], "resistance")
                
                if touch_count >= 2:  # 至少被触及2次才认为是有效阻力位
                    support_resistance.append(SupportResistance(
                        level=highs[i],
                        type="resistance",
                        strength=min(touch_count / 5.0, 1.0),
                        touch_count=touch_count,
                        last_touch_date=dates[i].strftime("%Y-%m-%d"),
                        confidence=0.7 + min(touch_count * 0.1, 0.3)
                    ))
        
        # 寻找支撑位（局部低点）
        for i in range(2, len(lows) - 2):
            if (lows[i] < lows[i-1] and lows[i] < lows[i-2] and
                lows[i] < lows[i+1] and lows[i] < lows[i+2]):
                
                # 计算该价位的触及次数
                touch_count = self._count_touches(recent_data, lows[i], "support")
                
                if touch_count >= 2:  # 至少被触及2次才认为是有效支撑位
                    support_resistance.append(SupportResistance(
                        level=lows[i],
                        type="support",
                        strength=min(touch_count / 5.0, 1.0),
                        touch_count=touch_count,
                        last_touch_date=dates[i].strftime("%Y-%m-%d"),
                        confidence=0.7 + min(touch_count * 0.1, 0.3)
                    ))
        
        # 按强度排序
        support_resistance.sort(key=lambda x: x.strength, reverse=True)
        
        return support_resistance[:10]  # 返回前10个最强的支撑阻力位
    
    def _count_touches(self, df: pd.DataFrame, level: float, sr_type: str) -> int:
        """
        计算价位触及次数
        
        Args:
            df: 数据DataFrame
            level: 价位水平
            sr_type: 支撑阻力类型
            
        Returns:
            触及次数
        """
        tolerance = level * 0.02  # 2%的容差
        count = 0
        
        if sr_type == "resistance":
            # 阻力位：高点接近该水平
            touches = df[abs(df["high"] - level) <= tolerance]
        else:
            # 支撑位：低点接近该水平
            touches = df[abs(df["low"] - level) <= tolerance]
        
        return len(touches)
    
    def recognize_patterns(self, df: pd.DataFrame) -> List[PatternRecognition]:
        """
        识别K线形态
        
        Args:
            df: K线数据DataFrame
            
        Returns:
            形态识别结果列表
        """
        if len(df) < self.pattern_window:
            return []
        
        patterns = []
        
        # 只分析最近的数据
        recent_data = df.tail(20).copy()
        
        for i in range(len(recent_data) - 1):
            current = recent_data.iloc[i]
            
            # 十字星形态
            if self._is_doji(current):
                patterns.append(PatternRecognition(
                    pattern=CandlePattern.DOJI,
                    date=current["date"].strftime("%Y-%m-%d"),
                    confidence=0.8,
                    description="十字星形态，市场犹豫不决",
                    bullish=False
                ))
            
            # 锤子线形态
            elif self._is_hammer(current):
                patterns.append(PatternRecognition(
                    pattern=CandlePattern.HAMMER,
                    date=current["date"].strftime("%Y-%m-%d"),
                    confidence=0.7,
                    description="锤子线形态，可能见底反弹",
                    bullish=True
                ))
            
            # 流星线形态
            elif self._is_shooting_star(current):
                patterns.append(PatternRecognition(
                    pattern=CandlePattern.SHOOTING_STAR,
                    date=current["date"].strftime("%Y-%m-%d"),
                    confidence=0.7,
                    description="流星线形态，可能见顶回落",
                    bullish=False
                ))
        
        # 双K线形态
        for i in range(len(recent_data) - 2):
            prev_candle = recent_data.iloc[i]
            current_candle = recent_data.iloc[i + 1]
            
            # 看涨吞没
            if self._is_bullish_engulfing(prev_candle, current_candle):
                patterns.append(PatternRecognition(
                    pattern=CandlePattern.ENGULFING_BULL,
                    date=current_candle["date"].strftime("%Y-%m-%d"),
                    confidence=0.8,
                    description="看涨吞没形态，强烈看涨信号",
                    bullish=True
                ))
            
            # 看跌吞没
            elif self._is_bearish_engulfing(prev_candle, current_candle):
                patterns.append(PatternRecognition(
                    pattern=CandlePattern.ENGULFING_BEAR,
                    date=current_candle["date"].strftime("%Y-%m-%d"),
                    confidence=0.8,
                    description="看跌吞没形态，强烈看跌信号",
                    bullish=False
                ))
        
        return patterns[-10:]  # 返回最近的10个形态
    
    def _is_doji(self, candle: pd.Series) -> bool:
        """判断是否为十字星"""
        body_size = abs(candle["close"] - candle["open"])
        total_range = candle["high"] - candle["low"]
        
        if total_range == 0:
            return False
        
        # 实体小于总区间的10%
        return body_size / total_range < 0.1
    
    def _is_hammer(self, candle: pd.Series) -> bool:
        """判断是否为锤子线"""
        body_size = abs(candle["close"] - candle["open"])
        lower_shadow = min(candle["open"], candle["close"]) - candle["low"]
        upper_shadow = candle["high"] - max(candle["open"], candle["close"])
        
        # 下影线长度至少是实体的2倍，上影线很短
        return (lower_shadow >= body_size * 2 and 
                upper_shadow <= body_size * 0.5 and
                body_size > 0)
    
    def _is_shooting_star(self, candle: pd.Series) -> bool:
        """判断是否为流星线"""
        body_size = abs(candle["close"] - candle["open"])
        lower_shadow = min(candle["open"], candle["close"]) - candle["low"]
        upper_shadow = candle["high"] - max(candle["open"], candle["close"])
        
        # 上影线长度至少是实体的2倍，下影线很短
        return (upper_shadow >= body_size * 2 and 
                lower_shadow <= body_size * 0.5 and
                body_size > 0)
    
    def _is_bullish_engulfing(self, prev: pd.Series, current: pd.Series) -> bool:
        """判断是否为看涨吞没"""
        # 前一根是阴线，当前是阳线
        prev_bearish = prev["close"] < prev["open"]
        current_bullish = current["close"] > current["open"]
        
        # 当前阳线完全吞没前一根阴线
        engulfing = (current["open"] < prev["close"] and 
                    current["close"] > prev["open"])
        
        return prev_bearish and current_bullish and engulfing
    
    def _is_bearish_engulfing(self, prev: pd.Series, current: pd.Series) -> bool:
        """判断是否为看跌吞没"""
        # 前一根是阳线，当前是阴线
        prev_bullish = prev["close"] > prev["open"]
        current_bearish = current["close"] < current["open"]
        
        # 当前阴线完全吞没前一根阳线
        engulfing = (current["open"] > prev["close"] and 
                    current["close"] < prev["open"])
        
        return prev_bullish and current_bearish and engulfing
    
    def comprehensive_analysis(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "daily"
    ) -> Dict[str, Any]:
        """
        综合分析
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期
            
        Returns:
            综合分析结果
        """
        try:
            # 获取K线数据
            kline_result = self.get_kline_data(symbol, start_date, end_date, period)
            df = pd.DataFrame(kline_result["data"])
            df["date"] = pd.to_datetime(df["date"])
            
            # 趋势分析
            trend_analysis = self.analyze_trend(df)
            
            # 支撑阻力位
            support_resistance = self.find_support_resistance(df)
            
            # 形态识别
            patterns = self.recognize_patterns(df)
            
            # 基本统计
            latest_data = df.iloc[-1] if not df.empty else {}
            
            return {
                "symbol": symbol,
                "period": period,
                "analysis_date": datetime.now().isoformat(),
                "data_range": {
                    "start_date": kline_result.get("start_date"),
                    "end_date": kline_result.get("end_date"),
                    "data_points": len(df)
                },
                "latest_price": {
                    "close": latest_data.get("close", 0),
                    "change": latest_data.get("price_change", 0),
                    "change_pct": latest_data.get("price_change_pct", 0),
                    "volume": latest_data.get("volume", 0)
                },
                "trend_analysis": {
                    "direction": trend_analysis.direction.value,
                    "strength": trend_analysis.strength,
                    "duration": trend_analysis.duration,
                    "total_return": trend_analysis.total_return,
                    "confidence": trend_analysis.confidence,
                    "description": trend_analysis.description
                },
                "support_resistance": [
                    {
                        "level": sr.level,
                        "type": sr.type,
                        "strength": sr.strength,
                        "touch_count": sr.touch_count,
                        "confidence": sr.confidence
                    }
                    for sr in support_resistance
                ],
                "patterns": [
                    {
                        "pattern": pattern.pattern.value,
                        "date": pattern.date,
                        "confidence": pattern.confidence,
                        "description": pattern.description,
                        "bullish": pattern.bullish
                    }
                    for pattern in patterns
                ],
                "technical_summary": self._generate_technical_summary(
                    trend_analysis, support_resistance, patterns, latest_data
                )
            }
            
        except Exception as e:
            logger.error(f"综合分析失败 {symbol}: {e}")
            raise
    
    def _generate_technical_summary(
        self,
        trend: TrendAnalysis,
        support_resistance: List[SupportResistance],
        patterns: List[PatternRecognition],
        latest_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        生成技术分析总结
        
        Args:
            trend: 趋势分析
            support_resistance: 支撑阻力位
            patterns: 形态识别
            latest_data: 最新数据
            
        Returns:
            技术分析总结
        """
        # 计算综合评分
        trend_score = trend.strength * (1 if trend.direction == TrendDirection.UPWARD else -1)
        pattern_score = sum(0.1 if p.bullish else -0.1 for p in patterns[-5:])  # 最近5个形态
        
        total_score = trend_score + pattern_score
        
        # 生成建议
        if total_score > 0.5:
            recommendation = "看涨"
            confidence = min(total_score, 1.0)
        elif total_score < -0.5:
            recommendation = "看跌"
            confidence = min(abs(total_score), 1.0)
        else:
            recommendation = "中性"
            confidence = 0.5
        
        # 找到最近的支撑阻力位
        current_price = latest_data.get("close", 0)
        nearest_support = None
        nearest_resistance = None
        
        for sr in support_resistance:
            if sr.type == "support" and sr.level < current_price:
                if nearest_support is None or sr.level > nearest_support.level:
                    nearest_support = sr
            elif sr.type == "resistance" and sr.level > current_price:
                if nearest_resistance is None or sr.level < nearest_resistance.level:
                    nearest_resistance = sr
        
        return {
            "recommendation": recommendation,
            "confidence": confidence,
            "score": total_score,
            "key_levels": {
                "nearest_support": nearest_support.level if nearest_support else None,
                "nearest_resistance": nearest_resistance.level if nearest_resistance else None
            },
            "risk_assessment": self._assess_risk(trend, current_price, nearest_support, nearest_resistance),
            "summary": self._generate_summary_text(recommendation, trend, patterns[-3:] if patterns else [])
        }
    
    def _assess_risk(
        self,
        trend: TrendAnalysis,
        current_price: float,
        nearest_support: Optional[SupportResistance],
        nearest_resistance: Optional[SupportResistance]
    ) -> str:
        """评估风险等级"""
        risk_factors = 0
        
        # 趋势风险
        if trend.direction == TrendDirection.DOWNWARD and trend.strength > 0.7:
            risk_factors += 2
        elif trend.direction == TrendDirection.UPWARD and trend.strength > 0.8:
            risk_factors += 1  # 过度上涨也有风险
        
        # 支撑阻力风险
        if nearest_support and current_price - nearest_support.level < current_price * 0.05:
            risk_factors += 1  # 接近支撑位
        
        if nearest_resistance and nearest_resistance.level - current_price < current_price * 0.05:
            risk_factors += 1  # 接近阻力位
        
        if risk_factors >= 3:
            return "高风险"
        elif risk_factors >= 2:
            return "中等风险"
        else:
            return "低风险"
    
    def _generate_summary_text(
        self,
        recommendation: str,
        trend: TrendAnalysis,
        recent_patterns: List[PatternRecognition]
    ) -> str:
        """生成总结文本"""
        summary_parts = []
        
        # 趋势描述
        summary_parts.append(trend.description)
        
        # 形态描述
        if recent_patterns:
            bullish_patterns = [p for p in recent_patterns if p.bullish]
            bearish_patterns = [p for p in recent_patterns if not p.bullish]
            
            if bullish_patterns:
                summary_parts.append(f"出现{len(bullish_patterns)}个看涨形态")
            if bearish_patterns:
                summary_parts.append(f"出现{len(bearish_patterns)}个看跌形态")
        
        # 综合建议
        summary_parts.append(f"综合技术分析建议：{recommendation}")
        
        return "；".join(summary_parts) + "。"
