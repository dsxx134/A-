# -*- coding: utf-8 -*-
"""
技术指标处理器
专门处理技术指标计算
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from .base import DataProcessor, ProcessingConfig

class TechnicalIndicatorProcessor(DataProcessor):
    """技术指标处理器"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        super().__init__(config)
    
    def process(self, data: Any) -> pd.DataFrame:
        """
        处理并计算技术指标
        
        Args:
            data: 股票数据
            
        Returns:
            包含技术指标的DataFrame
        """
        if isinstance(data, pd.DataFrame):
            df = data.copy()
        else:
            df = pd.DataFrame(data)
        
        if df.empty:
            return df
        
        # 计算各种技术指标
        df = self._calculate_moving_averages(df)
        df = self._calculate_macd(df)
        df = self._calculate_rsi(df)
        df = self._calculate_bollinger_bands(df)
        
        return df
    
    def _calculate_moving_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算移动平均线"""
        if 'close' not in df.columns:
            return df
        
        periods = [5, 10, 20, 60]
        for period in periods:
            if len(df) >= period:
                df[f'ma{period}'] = df['close'].rolling(window=period).mean()
        
        return df
    
    def _calculate_macd(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算MACD指标"""
        if 'close' not in df.columns or len(df) < 26:
            return df
        
        # 计算EMA
        ema12 = df['close'].ewm(span=12).mean()
        ema26 = df['close'].ewm(span=26).mean()
        
        # MACD线
        df['macd'] = ema12 - ema26
        
        # 信号线
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        
        # 柱状图
        df['macd_histogram'] = df['macd'] - df['macd_signal']
        
        return df
    
    def _calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """计算RSI指标"""
        if 'close' not in df.columns or len(df) < period + 1:
            return df
        
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        return df
    
    def _calculate_bollinger_bands(self, df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.DataFrame:
        """计算布林带"""
        if 'close' not in df.columns or len(df) < period:
            return df
        
        # 中轨（移动平均线）
        df['bb_middle'] = df['close'].rolling(window=period).mean()
        
        # 标准差
        std = df['close'].rolling(window=period).std()
        
        # 上轨和下轨
        df['bb_upper'] = df['bb_middle'] + (std * std_dev)
        df['bb_lower'] = df['bb_middle'] - (std * std_dev)
        
        return df
