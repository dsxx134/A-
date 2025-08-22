# -*- coding: utf-8 -*-
"""
策略模板模块 - 提供各种预定义的交易策略模板
包括双均线交叉、RSI反转、布林带突破、MACD背离等经典策略
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass
from abc import ABC, abstractmethod

from .backtesting_engine import SignalGenerator, BacktestingEngine, BacktestConfig
from .signal_generators import (
    MovingAverageCrossoverSignal, RSISignal, MACDSignal, 
    BollingerBandsSignal, KDJSignal, CompositeSignal
)
from .technical_indicators import TechnicalIndicators
from .optimized_indicators import OptimizedTechnicalIndicators

logger = logging.getLogger(__name__)

@dataclass
class StrategyConfig:
    """策略配置"""
    name: str
    description: str
    parameters: Dict[str, Any]
    risk_level: str = "medium"  # low, medium, high
    expected_return: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    sharpe_ratio: float = 0.0

class BaseStrategy(ABC):
    """策略基类"""
    
    def __init__(self, config: StrategyConfig):
        """
        初始化策略
        
        Args:
            config: 策略配置
        """
        self.config = config
        self.indicators = OptimizedTechnicalIndicators()
        self.signal_generators: List[SignalGenerator] = []
        
    @abstractmethod
    def initialize_signals(self):
        """初始化信号生成器"""
        pass
    
    def get_signal_generators(self) -> List[SignalGenerator]:
        """获取信号生成器列表"""
        if not self.signal_generators:
            self.initialize_signals()
        return self.signal_generators
    
    def create_backtest_engine(self, backtest_config: BacktestConfig) -> BacktestingEngine:
        """
        创建回测引擎
        
        Args:
            backtest_config: 回测配置
            
        Returns:
            配置好的回测引擎
        """
        engine = BacktestingEngine(backtest_config)
        
        # 添加信号生成器
        for generator in self.get_signal_generators():
            engine.add_signal_generator(generator)
        
        return engine

class DualMovingAverageStrategy(BaseStrategy):
    """双均线交叉策略"""
    
    def __init__(self, fast_period: int = 5, slow_period: int = 20):
        """
        初始化双均线交叉策略
        
        Args:
            fast_period: 快速移动平均周期
            slow_period: 慢速移动平均周期
        """
        config = StrategyConfig(
            name="双均线交叉策略",
            description=f"基于{fast_period}日和{slow_period}日移动平均线的交叉信号进行交易",
            parameters={
                "fast_period": fast_period,
                "slow_period": slow_period
            },
            risk_level="low",
            expected_return=0.08,
            max_drawdown=0.15,
            win_rate=0.45,
            sharpe_ratio=0.6
        )
        super().__init__(config)
        self.fast_period = fast_period
        self.slow_period = slow_period
    
    def initialize_signals(self):
        """初始化信号生成器"""
        self.signal_generators = [
            MovingAverageCrossoverSignal(self.fast_period, self.slow_period)
        ]

class RSIReversalStrategy(BaseStrategy):
    """RSI反转策略"""
    
    def __init__(self, rsi_period: int = 14, overbought: float = 70, oversold: float = 30):
        """
        初始化RSI反转策略
        
        Args:
            rsi_period: RSI计算周期
            overbought: 超买阈值
            oversold: 超卖阈值
        """
        config = StrategyConfig(
            name="RSI反转策略",
            description=f"基于RSI({rsi_period})超买({overbought})超卖({oversold})信号的反转交易策略",
            parameters={
                "rsi_period": rsi_period,
                "overbought": overbought,
                "oversold": oversold
            },
            risk_level="medium",
            expected_return=0.12,
            max_drawdown=0.20,
            win_rate=0.55,
            sharpe_ratio=0.8
        )
        super().__init__(config)
        self.rsi_period = rsi_period
        self.overbought = overbought
        self.oversold = oversold
    
    def initialize_signals(self):
        """初始化信号生成器"""
        self.signal_generators = [
            RSISignal(self.rsi_period, self.overbought, self.oversold)
        ]

class BollingerBreakoutStrategy(BaseStrategy):
    """布林带突破策略"""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0):
        """
        初始化布林带突破策略
        
        Args:
            period: 布林带计算周期
            std_dev: 标准差倍数
        """
        config = StrategyConfig(
            name="布林带突破策略",
            description=f"基于布林带({period}, {std_dev})的突破和回归信号进行交易",
            parameters={
                "period": period,
                "std_dev": std_dev
            },
            risk_level="medium",
            expected_return=0.10,
            max_drawdown=0.18,
            win_rate=0.50,
            sharpe_ratio=0.7
        )
        super().__init__(config)
        self.period = period
        self.std_dev = std_dev
    
    def initialize_signals(self):
        """初始化信号生成器"""
        self.signal_generators = [
            BollingerBandsSignal(self.period, self.std_dev)
        ]

class MACDDivergenceStrategy(BaseStrategy):
    """MACD背离策略"""
    
    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9):
        """
        初始化MACD背离策略
        
        Args:
            fast: 快速EMA周期
            slow: 慢速EMA周期
            signal: 信号线周期
        """
        config = StrategyConfig(
            name="MACD背离策略",
            description=f"基于MACD({fast}, {slow}, {signal})的金叉死叉和背离信号进行交易",
            parameters={
                "fast": fast,
                "slow": slow,
                "signal": signal
            },
            risk_level="medium",
            expected_return=0.15,
            max_drawdown=0.22,
            win_rate=0.52,
            sharpe_ratio=0.9
        )
        super().__init__(config)
        self.fast = fast
        self.slow = slow
        self.signal = signal
    
    def initialize_signals(self):
        """初始化信号生成器"""
        self.signal_generators = [
            MACDSignal(self.fast, self.slow, self.signal)
        ]

class KDJOscillatorStrategy(BaseStrategy):
    """KDJ振荡器策略"""
    
    def __init__(self, period: int = 9, m1: int = 3, m2: int = 3):
        """
        初始化KDJ振荡器策略
        
        Args:
            period: KDJ计算周期
            m1: K值平滑参数
            m2: D值平滑参数
        """
        config = StrategyConfig(
            name="KDJ振荡器策略",
            description=f"基于KDJ({period}, {m1}, {m2})的金叉死叉信号进行交易",
            parameters={
                "period": period,
                "m1": m1,
                "m2": m2
            },
            risk_level="high",
            expected_return=0.18,
            max_drawdown=0.25,
            win_rate=0.48,
            sharpe_ratio=0.85
        )
        super().__init__(config)
        self.period = period
        self.m1 = m1
        self.m2 = m2
    
    def initialize_signals(self):
        """初始化信号生成器"""
        self.signal_generators = [
            KDJSignal(self.period, self.m1, self.m2)
        ]

class MultiIndicatorStrategy(BaseStrategy):
    """多指标综合策略"""
    
    def __init__(
        self,
        ma_fast: int = 5,
        ma_slow: int = 20,
        rsi_period: int = 14,
        macd_fast: int = 12,
        macd_slow: int = 26,
        macd_signal: int = 9,
        weights: Optional[List[float]] = None
    ):
        """
        初始化多指标综合策略
        
        Args:
            ma_fast: 快速移动平均周期
            ma_slow: 慢速移动平均周期
            rsi_period: RSI周期
            macd_fast: MACD快线周期
            macd_slow: MACD慢线周期
            macd_signal: MACD信号线周期
            weights: 各指标权重
        """
        config = StrategyConfig(
            name="多指标综合策略",
            description="综合移动平均线、RSI、MACD等多个指标的信号进行交易决策",
            parameters={
                "ma_fast": ma_fast,
                "ma_slow": ma_slow,
                "rsi_period": rsi_period,
                "macd_fast": macd_fast,
                "macd_slow": macd_slow,
                "macd_signal": macd_signal,
                "weights": weights or [0.3, 0.25, 0.25, 0.2]
            },
            risk_level="medium",
            expected_return=0.14,
            max_drawdown=0.19,
            win_rate=0.58,
            sharpe_ratio=1.1
        )
        super().__init__(config)
        self.ma_fast = ma_fast
        self.ma_slow = ma_slow
        self.rsi_period = rsi_period
        self.macd_fast = macd_fast
        self.macd_slow = macd_slow
        self.macd_signal = macd_signal
        self.weights = weights or [0.3, 0.25, 0.25, 0.2]
    
    def initialize_signals(self):
        """初始化信号生成器"""
        generators = [
            MovingAverageCrossoverSignal(self.ma_fast, self.ma_slow),
            RSISignal(self.rsi_period),
            MACDSignal(self.macd_fast, self.macd_slow, self.macd_signal),
            BollingerBandsSignal(20, 2.0)
        ]
        
        self.signal_generators = [
            CompositeSignal(generators, self.weights)
        ]

class TrendFollowingStrategy(BaseStrategy):
    """趋势跟踪策略"""
    
    def __init__(
        self,
        short_ma: int = 10,
        medium_ma: int = 20,
        long_ma: int = 50,
        atr_period: int = 14,
        atr_multiplier: float = 2.0
    ):
        """
        初始化趋势跟踪策略
        
        Args:
            short_ma: 短期移动平均
            medium_ma: 中期移动平均
            long_ma: 长期移动平均
            atr_period: ATR周期
            atr_multiplier: ATR倍数
        """
        config = StrategyConfig(
            name="趋势跟踪策略",
            description="基于多重移动平均线和ATR的趋势跟踪策略",
            parameters={
                "short_ma": short_ma,
                "medium_ma": medium_ma,
                "long_ma": long_ma,
                "atr_period": atr_period,
                "atr_multiplier": atr_multiplier
            },
            risk_level="low",
            expected_return=0.11,
            max_drawdown=0.16,
            win_rate=0.42,
            sharpe_ratio=0.75
        )
        super().__init__(config)
        self.short_ma = short_ma
        self.medium_ma = medium_ma
        self.long_ma = long_ma
        self.atr_period = atr_period
        self.atr_multiplier = atr_multiplier
    
    def initialize_signals(self):
        """初始化信号生成器"""
        # 创建自定义趋势跟踪信号生成器
        self.signal_generators = [
            TrendFollowingSignal(
                self.short_ma, self.medium_ma, self.long_ma,
                self.atr_period, self.atr_multiplier
            )
        ]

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
        short_ma_result = self.indicators.calculate_ma_optimized(data['close'], self.short_ma)
        medium_ma_result = self.indicators.calculate_ma_optimized(data['close'], self.medium_ma)
        long_ma_result = self.indicators.calculate_ma_optimized(data['close'], self.long_ma)
        
        short_ma = pd.Series(short_ma_result.values, index=data.index)
        medium_ma = pd.Series(medium_ma_result.values, index=data.index)
        long_ma = pd.Series(long_ma_result.values, index=data.index)
        
        # 计算ATR
        atr_result = self.indicators.calculate_atr(data['high'], data['low'], data['close'], self.atr_period)
        atr = pd.Series(atr_result.values, index=data.index)
        
        # 生成信号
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


class StrategyManager:
    """策略管理器"""

    def __init__(self):
        """初始化策略管理器"""
        self.strategies: Dict[str, BaseStrategy] = {}
        self.strategy_classes: Dict[str, type] = {
            "dual_ma": DualMovingAverageStrategy,
            "rsi_reversal": RSIReversalStrategy,
            "bollinger_breakout": BollingerBreakoutStrategy,
            "macd_divergence": MACDDivergenceStrategy,
            "kdj_oscillator": KDJOscillatorStrategy,
            "multi_indicator": MultiIndicatorStrategy,
            "trend_following": TrendFollowingStrategy
        }

        logger.info("策略管理器初始化完成")

    def create_strategy(self, strategy_type: str, **kwargs) -> Optional[BaseStrategy]:
        """
        创建策略实例

        Args:
            strategy_type: 策略类型
            **kwargs: 策略参数

        Returns:
            策略实例或None
        """
        if strategy_type not in self.strategy_classes:
            logger.error(f"未知策略类型: {strategy_type}")
            return None

        try:
            strategy_class = self.strategy_classes[strategy_type]
            strategy = strategy_class(**kwargs)
            self.strategies[strategy.config.name] = strategy
            logger.info(f"成功创建策略: {strategy.config.name}")
            return strategy
        except Exception as e:
            logger.error(f"创建策略失败: {e}")
            return None

    def get_strategy(self, name: str) -> Optional[BaseStrategy]:
        """
        获取策略实例

        Args:
            name: 策略名称

        Returns:
            策略实例或None
        """
        return self.strategies.get(name)

    def list_strategies(self) -> List[StrategyConfig]:
        """
        列出所有策略配置

        Returns:
            策略配置列表
        """
        return [strategy.config for strategy in self.strategies.values()]

    def list_available_strategy_types(self) -> List[Dict[str, str]]:
        """
        列出可用的策略类型

        Returns:
            策略类型列表
        """
        return [
            {
                "type": "dual_ma",
                "name": "双均线交叉策略",
                "description": "基于快慢移动平均线交叉的经典趋势跟踪策略"
            },
            {
                "type": "rsi_reversal",
                "name": "RSI反转策略",
                "description": "基于RSI超买超卖的反转交易策略"
            },
            {
                "type": "bollinger_breakout",
                "name": "布林带突破策略",
                "description": "基于布林带突破和回归的交易策略"
            },
            {
                "type": "macd_divergence",
                "name": "MACD背离策略",
                "description": "基于MACD金叉死叉和背离的交易策略"
            },
            {
                "type": "kdj_oscillator",
                "name": "KDJ振荡器策略",
                "description": "基于KDJ指标的振荡交易策略"
            },
            {
                "type": "multi_indicator",
                "name": "多指标综合策略",
                "description": "综合多个技术指标的复合交易策略"
            },
            {
                "type": "trend_following",
                "name": "趋势跟踪策略",
                "description": "基于多重移动平均线的趋势跟踪策略"
            }
        ]

    def remove_strategy(self, name: str) -> bool:
        """
        移除策略

        Args:
            name: 策略名称

        Returns:
            是否移除成功
        """
        if name in self.strategies:
            del self.strategies[name]
            logger.info(f"成功移除策略: {name}")
            return True
        else:
            logger.warning(f"策略不存在: {name}")
            return False


class StrategyFactory:
    """策略工厂"""

    @staticmethod
    def create_dual_ma_strategy(fast_period: int = 5, slow_period: int = 20) -> DualMovingAverageStrategy:
        """创建双均线交叉策略"""
        return DualMovingAverageStrategy(fast_period, slow_period)

    @staticmethod
    def create_rsi_reversal_strategy(
        rsi_period: int = 14,
        overbought: float = 70,
        oversold: float = 30
    ) -> RSIReversalStrategy:
        """创建RSI反转策略"""
        return RSIReversalStrategy(rsi_period, overbought, oversold)

    @staticmethod
    def create_bollinger_breakout_strategy(
        period: int = 20,
        std_dev: float = 2.0
    ) -> BollingerBreakoutStrategy:
        """创建布林带突破策略"""
        return BollingerBreakoutStrategy(period, std_dev)

    @staticmethod
    def create_macd_divergence_strategy(
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> MACDDivergenceStrategy:
        """创建MACD背离策略"""
        return MACDDivergenceStrategy(fast, slow, signal)

    @staticmethod
    def create_kdj_oscillator_strategy(
        period: int = 9,
        m1: int = 3,
        m2: int = 3
    ) -> KDJOscillatorStrategy:
        """创建KDJ振荡器策略"""
        return KDJOscillatorStrategy(period, m1, m2)

    @staticmethod
    def create_multi_indicator_strategy(
        ma_fast: int = 5,
        ma_slow: int = 20,
        rsi_period: int = 14,
        macd_fast: int = 12,
        macd_slow: int = 26,
        macd_signal: int = 9,
        weights: Optional[List[float]] = None
    ) -> MultiIndicatorStrategy:
        """创建多指标综合策略"""
        return MultiIndicatorStrategy(
            ma_fast, ma_slow, rsi_period,
            macd_fast, macd_slow, macd_signal, weights
        )

    @staticmethod
    def create_trend_following_strategy(
        short_ma: int = 10,
        medium_ma: int = 20,
        long_ma: int = 50,
        atr_period: int = 14,
        atr_multiplier: float = 2.0
    ) -> TrendFollowingStrategy:
        """创建趋势跟踪策略"""
        return TrendFollowingStrategy(
            short_ma, medium_ma, long_ma,
            atr_period, atr_multiplier
        )

    @staticmethod
    def create_conservative_strategy() -> MultiIndicatorStrategy:
        """创建保守型策略"""
        return StrategyFactory.create_multi_indicator_strategy(
            ma_fast=10, ma_slow=30, rsi_period=21,
            weights=[0.4, 0.2, 0.2, 0.2]
        )

    @staticmethod
    def create_aggressive_strategy() -> MultiIndicatorStrategy:
        """创建激进型策略"""
        return StrategyFactory.create_multi_indicator_strategy(
            ma_fast=3, ma_slow=10, rsi_period=7,
            weights=[0.2, 0.3, 0.3, 0.2]
        )

    @staticmethod
    def create_balanced_strategy() -> MultiIndicatorStrategy:
        """创建平衡型策略"""
        return StrategyFactory.create_multi_indicator_strategy(
            ma_fast=5, ma_slow=20, rsi_period=14,
            weights=[0.25, 0.25, 0.25, 0.25]
        )


# 全局策略管理器实例
global_strategy_manager = StrategyManager()


# 便捷函数
def create_strategy(strategy_type: str, **kwargs) -> Optional[BaseStrategy]:
    """
    创建策略的便捷函数

    Args:
        strategy_type: 策略类型
        **kwargs: 策略参数

    Returns:
        策略实例或None
    """
    return global_strategy_manager.create_strategy(strategy_type, **kwargs)


def get_available_strategies() -> List[Dict[str, str]]:
    """
    获取可用策略列表的便捷函数

    Returns:
        策略类型列表
    """
    return global_strategy_manager.list_available_strategy_types()


def run_strategy_backtest(
    strategy: BaseStrategy,
    data: pd.DataFrame,
    backtest_config: Optional[BacktestConfig] = None,
    symbol: str = "default"
) -> Dict[str, Any]:
    """
    运行策略回测的便捷函数

    Args:
        strategy: 策略实例
        data: 市场数据
        backtest_config: 回测配置
        symbol: 股票代码

    Returns:
        回测结果
    """
    if backtest_config is None:
        backtest_config = BacktestConfig()

    # 创建回测引擎
    engine = strategy.create_backtest_engine(backtest_config)

    # 加载数据
    if not engine.load_data(data):
        logger.error("数据加载失败")
        return {}

    # 运行回测
    result = engine.run_backtest(symbol)

    # 添加策略信息
    result["strategy_config"] = strategy.config

    return result
