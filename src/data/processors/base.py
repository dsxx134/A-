# -*- coding: utf-8 -*-
"""
数据处理器基类
提供数据处理的基础功能和接口
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any, Union
from abc import ABC, abstractmethod
from datetime import datetime

logger = logging.getLogger(__name__)

class ProcessingConfig:
    """数据处理配置"""
    
    def __init__(self):
        self.remove_duplicates = True
        self.fill_missing_values = True
        self.validate_data_types = True
        self.normalize_column_names = True
        self.sort_by_date = True

class DataProcessor(ABC):
    """数据处理器基类"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        """
        初始化数据处理器
        
        Args:
            config: 处理配置
        """
        self.config = config or ProcessingConfig()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def process(self, data: Any) -> Any:
        """
        处理数据的抽象方法
        
        Args:
            data: 输入数据
            
        Returns:
            处理后的数据
        """
        pass
    
    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        清洗DataFrame数据
        
        Args:
            df: 输入DataFrame
            
        Returns:
            清洗后的DataFrame
        """
        if df is None or df.empty:
            return df
        
        # 移除重复行
        if self.config.remove_duplicates:
            df = df.drop_duplicates()
        
        # 标准化列名
        if self.config.normalize_column_names:
            df.columns = df.columns.str.lower().str.strip()
        
        # 数据类型验证和转换
        if self.config.validate_data_types:
            df = self._validate_data_types(df)
        
        # 填充缺失值
        if self.config.fill_missing_values:
            df = self._fill_missing_values(df)
        
        return df
    
    def _validate_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """验证和转换数据类型"""
        for col in df.columns:
            if 'date' in col.lower() or 'time' in col.lower():
                try:
                    df[col] = pd.to_datetime(df[col])
                except:
                    pass
            elif any(keyword in col.lower() for keyword in ['price', 'amount', 'volume', 'pct']):
                try:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                except:
                    pass
        
        return df
    
    def _fill_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """填充缺失值"""
        # 数值列用前向填充
        numeric_cols = df.select_dtypes(include=['number']).columns
        df[numeric_cols] = df[numeric_cols].fillna(method='ffill')
        
        # 字符串列用空字符串填充
        string_cols = df.select_dtypes(include=['object']).columns
        df[string_cols] = df[string_cols].fillna('')
        
        return df
    
    def validate_required_columns(self, df: pd.DataFrame, required_columns: List[str]) -> bool:
        """
        验证必需列是否存在
        
        Args:
            df: DataFrame
            required_columns: 必需列列表
            
        Returns:
            是否包含所有必需列
        """
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            self.logger.warning(f"缺少必需列: {missing_columns}")
            return False
        return True
    
    def log_processing_info(self, operation: str, input_size: int, output_size: int):
        """记录处理信息"""
        self.logger.info(f"{operation}: 输入{input_size}条记录，输出{output_size}条记录")
