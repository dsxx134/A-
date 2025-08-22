# -*- coding: utf-8 -*-
"""
股票数据处理器
专门处理股票相关数据
"""

import pandas as pd
from typing import Dict, List, Optional, Any
from .base import DataProcessor, ProcessingConfig

class StockDataProcessor(DataProcessor):
    """股票数据处理器"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        super().__init__(config)
        
        # 股票数据必需列
        self.required_columns = ['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']
    
    def process(self, data: Any) -> pd.DataFrame:
        """
        处理股票数据
        
        Args:
            data: 股票数据
            
        Returns:
            处理后的DataFrame
        """
        if isinstance(data, dict):
            df = pd.DataFrame(data.get('data', []))
        elif isinstance(data, list):
            df = pd.DataFrame(data)
        elif isinstance(data, pd.DataFrame):
            df = data.copy()
        else:
            raise ValueError(f"不支持的数据类型: {type(data)}")
        
        if df.empty:
            return df
        
        # 基础清洗
        df = self.clean_dataframe(df)
        
        # 股票特定处理
        df = self._process_stock_specific(df)
        
        return df
    
    def _process_stock_specific(self, df: pd.DataFrame) -> pd.DataFrame:
        """股票特定处理"""
        # 确保日期列存在并正确格式化
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            if self.config.sort_by_date:
                df = df.sort_values('date')
        
        # 计算基础指标
        if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            # 计算涨跌幅
            df['change'] = df['close'] - df['close'].shift(1)
            df['change_pct'] = (df['change'] / df['close'].shift(1) * 100).round(2)
            
            # 计算振幅
            df['amplitude'] = ((df['high'] - df['low']) / df['close'].shift(1) * 100).round(2)
        
        return df
