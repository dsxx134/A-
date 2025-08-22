# -*- coding: utf-8 -*-
"""
数据处理器
对验证过的真实数据进行清洗、转换和预处理
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

class DataProcessor:
    """数据处理器类"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def clean_realtime_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        清洗实时行情数据
        
        Args:
            data: 原始实时数据
            
        Returns:
            pd.DataFrame: 清洗后的数据
        """
        self.logger.debug("🧹 清洗实时行情数据...")
        
        # 复制数据避免修改原始数据
        cleaned_data = data.copy()
        
        # 数据类型转换
        numeric_columns = ['最新价', '涨跌额', '涨跌幅', '成交量', '成交额', '换手率']
        for col in numeric_columns:
            if col in cleaned_data.columns:
                cleaned_data[col] = pd.to_numeric(cleaned_data[col], errors='coerce')
        
        # 移除异常数据
        cleaned_data = cleaned_data.dropna(subset=['最新价'])
        cleaned_data = cleaned_data[cleaned_data['最新价'] > 0]
        
        # 添加计算字段
        if '涨跌幅' in cleaned_data.columns:
            cleaned_data['涨跌状态'] = cleaned_data['涨跌幅'].apply(
                lambda x: '上涨' if x > 0 else ('下跌' if x < 0 else '平盘')
            )
        
        self.logger.debug(f"✅ 实时数据清洗完成，保留{len(cleaned_data)}条记录")
        return cleaned_data
    
    def clean_historical_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        清洗历史数据
        
        Args:
            data: 原始历史数据
            
        Returns:
            pd.DataFrame: 清洗后的数据
        """
        self.logger.debug("🧹 清洗历史数据...")
        
        # 复制数据
        cleaned_data = data.copy()
        
        # 重命名列为英文（便于后续处理）
        column_mapping = {
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '涨跌幅': 'pct_change',
            '涨跌额': 'change'
        }
        
        for chinese_col, english_col in column_mapping.items():
            if chinese_col in cleaned_data.columns:
                cleaned_data[english_col] = cleaned_data[chinese_col]
        
        # 数据类型转换
        if 'date' in cleaned_data.columns:
            cleaned_data['date'] = pd.to_datetime(cleaned_data['date'])
        
        numeric_columns = ['open', 'close', 'high', 'low', 'volume', 'amount']
        for col in numeric_columns:
            if col in cleaned_data.columns:
                cleaned_data[col] = pd.to_numeric(cleaned_data[col], errors='coerce')
        
        # 数据验证和清洗
        cleaned_data = cleaned_data.dropna(subset=['close'])
        cleaned_data = cleaned_data[cleaned_data['close'] > 0]
        
        # 按日期排序
        if 'date' in cleaned_data.columns:
            cleaned_data = cleaned_data.sort_values('date')
            cleaned_data = cleaned_data.reset_index(drop=True)
        
        self.logger.debug(f"✅ 历史数据清洗完成，保留{len(cleaned_data)}条记录")
        return cleaned_data
    
    def calculate_technical_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算技术指标
        
        Args:
            data: 清洗后的历史数据
            
        Returns:
            pd.DataFrame: 包含技术指标的数据
        """
        self.logger.debug("📊 计算技术指标...")
        
        # 复制数据
        result_data = data.copy()
        
        if 'close' not in result_data.columns:
            self.logger.warning("⚠️ 缺少收盘价数据，无法计算技术指标")
            return result_data
        
        # 计算移动平均线
        for period in [5, 10, 20, 60]:
            if len(result_data) >= period:
                result_data[f'MA{period}'] = result_data['close'].rolling(window=period).mean()
        
        # 计算MACD
        if len(result_data) >= 26:
            exp1 = result_data['close'].ewm(span=12).mean()
            exp2 = result_data['close'].ewm(span=26).mean()
            result_data['MACD'] = exp1 - exp2
            result_data['MACD_Signal'] = result_data['MACD'].ewm(span=9).mean()
            result_data['MACD_Histogram'] = result_data['MACD'] - result_data['MACD_Signal']
        
        # 计算RSI
        if len(result_data) >= 14:
            delta = result_data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            result_data['RSI'] = 100 - (100 / (1 + rs))
        
        # 计算布林带
        if len(result_data) >= 20:
            ma20 = result_data['close'].rolling(window=20).mean()
            std20 = result_data['close'].rolling(window=20).std()
            result_data['BOLL_Upper'] = ma20 + (std20 * 2)
            result_data['BOLL_Lower'] = ma20 - (std20 * 2)
            result_data['BOLL_Middle'] = ma20
        
        # 计算KDJ
        if len(result_data) >= 9 and all(col in result_data.columns for col in ['high', 'low', 'close']):
            low_min = result_data['low'].rolling(window=9).min()
            high_max = result_data['high'].rolling(window=9).max()
            rsv = (result_data['close'] - low_min) / (high_max - low_min) * 100
            result_data['K'] = rsv.ewm(com=2).mean()
            result_data['D'] = result_data['K'].ewm(com=2).mean()
            result_data['J'] = 3 * result_data['K'] - 2 * result_data['D']
        
        self.logger.debug("✅ 技术指标计算完成")
        return result_data
    
    def get_market_summary(self, realtime_data: pd.DataFrame) -> Dict:
        """
        生成市场概览摘要
        
        Args:
            realtime_data: 实时行情数据
            
        Returns:
            Dict: 市场摘要信息
        """
        self.logger.debug("📋 生成市场概览...")
        
        if realtime_data.empty:
            return {}
        
        # 基础统计
        total_stocks = len(realtime_data)
        rising_stocks = len(realtime_data[realtime_data['涨跌幅'] > 0])
        falling_stocks = len(realtime_data[realtime_data['涨跌幅'] < 0])
        flat_stocks = total_stocks - rising_stocks - falling_stocks
        
        # 涨跌幅统计
        avg_change = realtime_data['涨跌幅'].mean()
        max_gain = realtime_data['涨跌幅'].max()
        max_loss = realtime_data['涨跌幅'].min()
        
        # 成交量统计
        total_volume = realtime_data['成交量'].sum() if '成交量' in realtime_data.columns else 0
        total_amount = realtime_data['成交额'].sum() if '成交额' in realtime_data.columns else 0
        
        # 涨停跌停统计
        limit_up = len(realtime_data[realtime_data['涨跌幅'] >= 9.9])
        limit_down = len(realtime_data[realtime_data['涨跌幅'] <= -9.9])
        
        summary = {
            'total_stocks': total_stocks,
            'rising_stocks': rising_stocks,
            'falling_stocks': falling_stocks,
            'flat_stocks': flat_stocks,
            'rising_ratio': rising_stocks / total_stocks * 100 if total_stocks > 0 else 0,
            'falling_ratio': falling_stocks / total_stocks * 100 if total_stocks > 0 else 0,
            'avg_change': avg_change,
            'max_gain': max_gain,
            'max_loss': max_loss,
            'total_volume': total_volume,
            'total_amount': total_amount,
            'limit_up': limit_up,
            'limit_down': limit_down,
            'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'data_source': 'AKShare真实数据'
        }
        
        self.logger.debug("✅ 市场概览生成完成")
        return summary
    
    def filter_top_stocks(self, data: pd.DataFrame, 
                         sort_by: str = '涨跌幅', 
                         ascending: bool = False, 
                         limit: int = 50) -> pd.DataFrame:
        """
        筛选排行榜股票
        
        Args:
            data: 股票数据
            sort_by: 排序字段
            ascending: 是否升序
            limit: 返回数量限制
            
        Returns:
            pd.DataFrame: 筛选后的股票数据
        """
        if sort_by not in data.columns:
            self.logger.warning(f"⚠️ 排序字段{sort_by}不存在")
            return data.head(limit)
        
        sorted_data = data.sort_values(sort_by, ascending=ascending)
        return sorted_data.head(limit)
    
    def calculate_correlation_matrix(self, symbols: List[str], 
                                   historical_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        计算股票相关性矩阵
        
        Args:
            symbols: 股票代码列表
            historical_data: 历史数据字典
            
        Returns:
            pd.DataFrame: 相关性矩阵
        """
        self.logger.debug("🔗 计算股票相关性...")
        
        # 提取收盘价数据
        price_data = {}
        for symbol in symbols:
            if symbol in historical_data and 'close' in historical_data[symbol].columns:
                price_data[symbol] = historical_data[symbol]['close']
        
        if not price_data:
            return pd.DataFrame()
        
        # 创建价格DataFrame
        price_df = pd.DataFrame(price_data)
        
        # 计算相关性矩阵
        correlation_matrix = price_df.corr()
        
        self.logger.debug("✅ 相关性矩阵计算完成")
        return correlation_matrix
