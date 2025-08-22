# -*- coding: utf-8 -*-
"""
市场数据处理器
专门处理市场概览数据
"""

import pandas as pd
from typing import Dict, List, Optional, Any
from .base import DataProcessor, ProcessingConfig

class MarketDataProcessor(DataProcessor):
    """市场数据处理器"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        super().__init__(config)
    
    def process(self, data: Any) -> Dict[str, Any]:
        """
        处理市场数据
        
        Args:
            data: 市场数据
            
        Returns:
            处理后的数据字典
        """
        if isinstance(data, dict):
            return self._process_market_dict(data)
        elif isinstance(data, pd.DataFrame):
            return self._process_market_dataframe(data)
        else:
            raise ValueError(f"不支持的数据类型: {type(data)}")
    
    def _process_market_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理字典格式的市场数据"""
        result = {}
        
        # 处理指数数据
        if 'indices' in data:
            result['indices'] = self._process_indices(data['indices'])
        
        # 处理板块数据
        if 'sectors' in data:
            result['sectors'] = self._process_sectors(data['sectors'])
        
        # 保留其他字段
        for key, value in data.items():
            if key not in ['indices', 'sectors']:
                result[key] = value
        
        return result
    
    def _process_market_dataframe(self, df: pd.DataFrame) -> Dict[str, Any]:
        """处理DataFrame格式的市场数据"""
        df = self.clean_dataframe(df)
        
        # 生成市场摘要
        summary = {
            'total_stocks': len(df),
            'rising_stocks': len(df[df.get('change_pct', 0) > 0]),
            'falling_stocks': len(df[df.get('change_pct', 0) < 0]),
            'unchanged_stocks': len(df[df.get('change_pct', 0) == 0])
        }
        
        return {
            'data': df.to_dict('records'),
            'summary': summary
        }
    
    def _process_indices(self, indices: List[Dict]) -> List[Dict]:
        """处理指数数据"""
        if not indices:
            return []
        
        df = pd.DataFrame(indices)
        df = self.clean_dataframe(df)
        
        return df.to_dict('records')
    
    def _process_sectors(self, sectors: List[Dict]) -> List[Dict]:
        """处理板块数据"""
        if not sectors:
            return []
        
        df = pd.DataFrame(sectors)
        df = self.clean_dataframe(df)
        
        return df.to_dict('records')
