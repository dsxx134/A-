# -*- coding: utf-8 -*-
"""
优化后的技术指标计算器 - 集成性能优化、缓存、并发计算等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime
import threading

from .technical_indicators import TechnicalIndicators, IndicatorResult, IndicatorSignal
from .indicator_optimization import (
    IndicatorOptimizer,
    OptimizationConfig,
    OptimizationLevel,
    VectorizedCalculator,
    global_optimizer
)

logger = logging.getLogger(__name__)

class OptimizedTechnicalIndicators(TechnicalIndicators):
    """优化后的技术指标计算器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, optimization_config: Optional[OptimizationConfig] = None):
        """
        初始化优化后的技术指标计算器
        
        Args:
            config: 指标配置
            optimization_config: 优化配置
        """
        super().__init__(config)
        
        # 初始化优化器
        self.optimization_config = optimization_config or OptimizationConfig()
        self.optimizer = IndicatorOptimizer(self.optimization_config)
        self.vectorized_calc = VectorizedCalculator()
        
        # 线程锁
        self._calculation_lock = threading.Lock()
        
        logger.info(f"优化后的技术指标计算器初始化完成，优化级别: {self.optimization_config.level.value}")
    
    @property
    def performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        return self.optimizer.get_performance_summary()
    
    def set_optimization_level(self, level: OptimizationLevel):
        """设置优化级别"""
        self.optimization_config.level = level
        
        # 根据优化级别调整配置
        if level == OptimizationLevel.LOW:
            self.optimization_config.enable_parallel = False
            self.optimization_config.enable_vectorization = False
            self.optimization_config.chunk_size = 500
        elif level == OptimizationLevel.MEDIUM:
            self.optimization_config.enable_parallel = True
            self.optimization_config.enable_vectorization = True
            self.optimization_config.chunk_size = 1000
        elif level == OptimizationLevel.HIGH:
            self.optimization_config.enable_parallel = True
            self.optimization_config.enable_vectorization = True
            self.optimization_config.chunk_size = 2000
            self.optimization_config.max_workers = 6
        elif level == OptimizationLevel.AGGRESSIVE:
            self.optimization_config.enable_parallel = True
            self.optimization_config.enable_vectorization = True
            self.optimization_config.chunk_size = 5000
            self.optimization_config.max_workers = 8
            self.optimization_config.enable_memory_mapping = True
        
        logger.info(f"优化级别已设置为: {level.value}")
    
    @global_optimizer.performance_monitor
    @global_optimizer.cached_calculation
    def calculate_ma_optimized(
        self,
        close: pd.Series,
        period: int = 20
    ) -> IndicatorResult:
        """
        优化的移动平均计算
        
        Args:
            close: 收盘价序列
            period: 计算周期
            
        Returns:
            MA指标结果
        """
        if len(close) < period:
            return IndicatorResult("MA", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {"period": period})
        
        # 使用向量化计算
        if self.optimization_config.enable_vectorization:
            ma_values = self.vectorized_calc.rolling_mean_optimized(close, period)
        else:
            ma_values = close.rolling(window=period).mean()
        
        # 生成信号
        current_price = close.iloc[-1]
        current_ma = ma_values.iloc[-1]
        
        if current_price > current_ma * 1.02:
            signal = IndicatorSignal.BUY
            signal_strength = min((current_price - current_ma) / current_ma, 0.1) * 10
        elif current_price < current_ma * 0.98:
            signal = IndicatorSignal.SELL
            signal_strength = min((current_ma - current_price) / current_ma, 0.1) * 10
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
        
        return IndicatorResult(
            name="MA",
            values=ma_values.fillna(0).tolist(),
            signal=signal,
            signal_strength=signal_strength,
            description=f"MA{period}: {current_ma:.2f}",
            parameters={"period": period}
        )
    
    @global_optimizer.performance_monitor
    @global_optimizer.cached_calculation
    def calculate_ema_optimized(
        self,
        close: pd.Series,
        period: int = 20
    ) -> IndicatorResult:
        """
        优化的指数移动平均计算
        
        Args:
            close: 收盘价序列
            period: 计算周期
            
        Returns:
            EMA指标结果
        """
        if len(close) < period:
            return IndicatorResult("EMA", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {"period": period})
        
        # 使用向量化计算
        if self.optimization_config.enable_vectorization:
            ema_values = self.vectorized_calc.ema_optimized(close, period)
        else:
            ema_values = close.ewm(span=period).mean()
        
        # 生成信号
        current_price = close.iloc[-1]
        current_ema = ema_values.iloc[-1]
        
        if current_price > current_ema * 1.015:
            signal = IndicatorSignal.BUY
            signal_strength = min((current_price - current_ema) / current_ema, 0.1) * 10
        elif current_price < current_ema * 0.985:
            signal = IndicatorSignal.SELL
            signal_strength = min((current_ema - current_price) / current_ema, 0.1) * 10
        else:
            signal = IndicatorSignal.NEUTRAL
            signal_strength = 0.5
        
        return IndicatorResult(
            name="EMA",
            values=ema_values.fillna(0).tolist(),
            signal=signal,
            signal_strength=signal_strength,
            description=f"EMA{period}: {current_ema:.2f}",
            parameters={"period": period}
        )
    
    @global_optimizer.performance_monitor
    @global_optimizer.cached_calculation
    def calculate_bollinger_bands_optimized(
        self,
        close: pd.Series,
        period: int = 20,
        std_dev: float = 2.0
    ) -> Dict[str, IndicatorResult]:
        """
        优化的布林带计算
        
        Args:
            close: 收盘价序列
            period: 计算周期
            std_dev: 标准差倍数
            
        Returns:
            布林带指标结果字典
        """
        if len(close) < period:
            empty_result = IndicatorResult("BOLL", [], IndicatorSignal.NEUTRAL, 0.5, "数据不足", {})
            return {"BOLL_Upper": empty_result, "BOLL_Middle": empty_result, "BOLL_Lower": empty_result}
        
        # 使用向量化计算
        if self.optimization_config.enable_vectorization:
            middle = self.vectorized_calc.rolling_mean_optimized(close, period)
            std = self.vectorized_calc.rolling_std_optimized(close, period)
        else:
            middle = close.rolling(window=period).mean()
            std = close.rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        # 生成信号
        current_price = close.iloc[-1]
        current_upper = upper.iloc[-1]
        current_middle = middle.iloc[-1]
        current_lower = lower.iloc[-1]
        
        # 上轨信号
        if current_price > current_upper:
            upper_signal = IndicatorSignal.SELL
            upper_strength = min((current_price - current_upper) / (current_upper - current_middle), 1.0)
        elif current_price < current_lower:
            upper_signal = IndicatorSignal.BUY
            upper_strength = min((current_lower - current_price) / (current_middle - current_lower), 1.0)
        else:
            upper_signal = IndicatorSignal.NEUTRAL
            upper_strength = 0.5
        
        return {
            "BOLL_Upper": IndicatorResult(
                name="BOLL_Upper",
                values=upper.fillna(0).tolist(),
                signal=upper_signal,
                signal_strength=upper_strength,
                description=f"布林上轨: {current_upper:.2f}",
                parameters={"period": period, "std_dev": std_dev}
            ),
            "BOLL_Middle": IndicatorResult(
                name="BOLL_Middle",
                values=middle.fillna(0).tolist(),
                signal=IndicatorSignal.NEUTRAL,
                signal_strength=0.5,
                description=f"布林中轨: {current_middle:.2f}",
                parameters={"period": period}
            ),
            "BOLL_Lower": IndicatorResult(
                name="BOLL_Lower",
                values=lower.fillna(0).tolist(),
                signal=IndicatorSignal.NEUTRAL,
                signal_strength=0.5,
                description=f"布林下轨: {current_lower:.2f}",
                parameters={"period": period, "std_dev": std_dev}
            )
        }
    
    def calculate_all_indicators_optimized(self, df: pd.DataFrame) -> Dict[str, IndicatorResult]:
        """
        优化的批量指标计算
        
        Args:
            df: 股票数据DataFrame
            
        Returns:
            所有指标结果字典
        """
        with self._calculation_lock:
            # 数据预处理和优化
            df = self.optimizer.optimize_dataframe_operations(df.copy())
            
            if len(df) < 20:
                logger.warning("数据量不足，无法计算指标")
                return {}
            
            indicators = {}
            
            # 定义指标计算函数列表
            indicator_functions = []
            
            # 基础指标
            indicator_functions.extend([
                lambda data: self.calculate_ma_optimized(data["close"], 5),
                lambda data: self.calculate_ma_optimized(data["close"], 10),
                lambda data: self.calculate_ma_optimized(data["close"], 20),
                lambda data: self.calculate_ma_optimized(data["close"], 60),
                lambda data: self.calculate_ema_optimized(data["close"], 12),
                lambda data: self.calculate_ema_optimized(data["close"], 26),
            ])
            
            # 如果启用并行计算
            if self.optimization_config.enable_parallel and len(indicator_functions) > 3:
                try:
                    # 并行计算基础指标
                    basic_results = self.optimizer.parallel_processor.process_indicators_parallel(
                        df, indicator_functions[:6], use_threads=True
                    )
                    
                    # 处理结果
                    indicators["MA5"] = basic_results[0] if basic_results[0] else IndicatorResult("MA5", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    indicators["MA10"] = basic_results[1] if basic_results[1] else IndicatorResult("MA10", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    indicators["MA20"] = basic_results[2] if basic_results[2] else IndicatorResult("MA20", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    indicators["MA60"] = basic_results[3] if basic_results[3] else IndicatorResult("MA60", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    indicators["EMA12"] = basic_results[4] if basic_results[4] else IndicatorResult("EMA12", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    indicators["EMA26"] = basic_results[5] if basic_results[5] else IndicatorResult("EMA26", [], IndicatorSignal.NEUTRAL, 0.5, "计算失败", {})
                    
                except Exception as e:
                    logger.error(f"并行计算失败，回退到串行计算: {e}")
                    # 回退到串行计算
                    for i, func in enumerate(indicator_functions[:6]):
                        try:
                            result = func(df)
                            indicators[f"MA{[5,10,20,60,12,26][i]}"] = result
                        except Exception as func_e:
                            logger.error(f"指标计算失败: {func_e}")
            else:
                # 串行计算
                indicators["MA5"] = self.calculate_ma_optimized(df["close"], 5)
                indicators["MA10"] = self.calculate_ma_optimized(df["close"], 10)
                indicators["MA20"] = self.calculate_ma_optimized(df["close"], 20)
                indicators["MA60"] = self.calculate_ma_optimized(df["close"], 60)
                indicators["EMA12"] = self.calculate_ema_optimized(df["close"], 12)
                indicators["EMA26"] = self.calculate_ema_optimized(df["close"], 26)
            
            # 复合指标（需要依赖基础指标）
            try:
                # 布林带
                boll_results = self.calculate_bollinger_bands_optimized(df["close"])
                indicators.update(boll_results)
                
                # RSI
                indicators["RSI"] = self.calculate_rsi(df["close"])
                
                # MACD
                macd_results = self.calculate_macd(df["close"])
                indicators.update(macd_results)
                
                # KDJ
                kdj_results = self.calculate_kdj(df["high"], df["low"], df["close"])
                indicators.update(kdj_results)
                
                # 威廉指标
                indicators["WR"] = self.calculate_williams_r(df["high"], df["low"], df["close"])
                
                # CCI
                indicators["CCI"] = self.calculate_cci(df["high"], df["low"], df["close"])
                
                # STOCH
                stoch_results = self.calculate_stoch(df["high"], df["low"], df["close"])
                indicators.update(stoch_results)
                
                # ADX
                adx_results = self.calculate_adx(df["high"], df["low"], df["close"])
                indicators.update(adx_results)
                
            except Exception as e:
                logger.error(f"复合指标计算失败: {e}")
            
            # 计算综合信号
            try:
                overall_signal, overall_score = self._calculate_overall_signal(indicators)
                indicators["Overall"] = IndicatorResult(
                    name="Overall",
                    values=[overall_score],
                    signal=overall_signal,
                    signal_strength=abs(overall_score - 0.5) * 2,
                    description=f"综合信号: {overall_signal.value}, 得分: {overall_score:.2f}",
                    parameters={}
                )
            except Exception as e:
                logger.error(f"综合信号计算失败: {e}")
            
            return indicators
    
    def clear_cache(self):
        """清空缓存"""
        self.optimizer.clear_all_caches()
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """获取优化统计信息"""
        return {
            "performance_summary": self.performance_summary,
            "optimization_config": {
                "level": self.optimization_config.level.value,
                "enable_caching": self.optimization_config.enable_caching,
                "enable_parallel": self.optimization_config.enable_parallel,
                "enable_vectorization": self.optimization_config.enable_vectorization,
                "max_workers": self.optimization_config.max_workers,
                "chunk_size": self.optimization_config.chunk_size,
                "memory_limit_mb": self.optimization_config.memory_limit_mb
            }
        }


# 全局优化后的指标计算器实例
optimized_indicators = OptimizedTechnicalIndicators()
