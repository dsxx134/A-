# -*- coding: utf-8 -*-
"""
数据清洗器 - 专门的数据清洗和质量控制模块
提供数据去重、异常值检测、缺失值处理等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class OutlierMethod(Enum):
    """异常值检测方法"""
    IQR = "iqr"                 # 四分位数方法
    Z_SCORE = "z_score"         # Z分数方法
    ISOLATION_FOREST = "isolation_forest"  # 孤立森林
    PERCENTILE = "percentile"   # 百分位数方法

class MissingValueMethod(Enum):
    """缺失值处理方法"""
    DROP = "drop"               # 删除
    FORWARD_FILL = "ffill"      # 前向填充
    BACKWARD_FILL = "bfill"     # 后向填充
    INTERPOLATE = "interpolate" # 插值
    MEAN = "mean"               # 均值填充
    MEDIAN = "median"           # 中位数填充
    MODE = "mode"               # 众数填充

@dataclass
class CleaningConfig:
    """清洗配置"""
    remove_duplicates: bool = True
    handle_missing_values: bool = True
    missing_value_method: MissingValueMethod = MissingValueMethod.FORWARD_FILL
    detect_outliers: bool = True
    outlier_method: OutlierMethod = OutlierMethod.IQR
    outlier_threshold: float = 3.0
    validate_ohlc: bool = True
    validate_dates: bool = True
    min_data_points: int = 10
    max_missing_ratio: float = 0.3

@dataclass
class CleaningResult:
    """清洗结果"""
    original_count: int
    cleaned_count: int
    duplicates_removed: int
    missing_values_handled: int
    outliers_detected: int
    validation_errors: int
    cleaning_summary: str

class DataCleaner:
    """数据清洗器"""
    
    def __init__(self, config: Optional[CleaningConfig] = None):
        """
        初始化数据清洗器
        
        Args:
            config: 清洗配置
        """
        self.config = config or CleaningConfig()
    
    def clean_stock_data(self, df: pd.DataFrame, symbol: str = "") -> Tuple[pd.DataFrame, CleaningResult]:
        """
        清洗股票数据
        
        Args:
            df: 股票数据DataFrame
            symbol: 股票代码
            
        Returns:
            清洗后的DataFrame和清洗结果
        """
        if df.empty:
            return df, CleaningResult(0, 0, 0, 0, 0, 0, "数据为空")
        
        original_count = len(df)
        cleaned_df = df.copy()
        
        duplicates_removed = 0
        missing_values_handled = 0
        outliers_detected = 0
        validation_errors = 0
        
        # 1. 数据类型转换
        cleaned_df = self._convert_data_types(cleaned_df)
        
        # 2. 移除重复数据
        if self.config.remove_duplicates:
            before_count = len(cleaned_df)
            cleaned_df = self._remove_duplicates(cleaned_df)
            duplicates_removed = before_count - len(cleaned_df)
        
        # 3. 日期验证和排序
        if self.config.validate_dates:
            cleaned_df, date_errors = self._validate_and_sort_dates(cleaned_df)
            validation_errors += date_errors
        
        # 4. OHLC数据验证
        if self.config.validate_ohlc:
            cleaned_df, ohlc_errors = self._validate_ohlc_data(cleaned_df)
            validation_errors += ohlc_errors
        
        # 5. 异常值检测
        if self.config.detect_outliers:
            cleaned_df, outliers_count = self._detect_and_handle_outliers(cleaned_df)
            outliers_detected = outliers_count
        
        # 6. 缺失值处理
        if self.config.handle_missing_values:
            cleaned_df, missing_count = self._handle_missing_values(cleaned_df)
            missing_values_handled = missing_count
        
        # 7. 最终验证
        if len(cleaned_df) < self.config.min_data_points:
            logger.warning(f"清洗后数据点不足: {len(cleaned_df)} < {self.config.min_data_points}")
        
        cleaned_count = len(cleaned_df)
        
        # 生成清洗摘要
        summary = self._generate_cleaning_summary(
            symbol, original_count, cleaned_count, duplicates_removed,
            missing_values_handled, outliers_detected, validation_errors
        )
        
        result = CleaningResult(
            original_count=original_count,
            cleaned_count=cleaned_count,
            duplicates_removed=duplicates_removed,
            missing_values_handled=missing_values_handled,
            outliers_detected=outliers_detected,
            validation_errors=validation_errors,
            cleaning_summary=summary
        )
        
        return cleaned_df, result
    
    def _convert_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """转换数据类型"""
        df = df.copy()
        
        # 数值列
        numeric_columns = ["open", "high", "low", "close", "volume", "amount", "change_pct"]
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        
        # 日期列
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
        
        return df
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """移除重复数据"""
        if "date" in df.columns:
            # 基于日期去重，保留最后一条记录
            return df.drop_duplicates(subset=["date"], keep="last")
        else:
            # 基于所有列去重
            return df.drop_duplicates()
    
    def _validate_and_sort_dates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """验证和排序日期"""
        if "date" not in df.columns:
            return df, 0
        
        # 移除无效日期
        before_count = len(df)
        df = df.dropna(subset=["date"])
        errors = before_count - len(df)
        
        # 按日期排序
        df = df.sort_values("date").reset_index(drop=True)
        
        return df, errors
    
    def _validate_ohlc_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """验证OHLC数据"""
        ohlc_columns = ["open", "high", "low", "close"]
        
        # 检查是否有OHLC列
        if not all(col in df.columns for col in ohlc_columns):
            return df, 0
        
        # 验证OHLC逻辑关系
        invalid_mask = (
            (df["high"] < df["low"]) |
            (df["high"] < df["open"]) |
            (df["high"] < df["close"]) |
            (df["low"] > df["open"]) |
            (df["low"] > df["close"]) |
            (df["open"] <= 0) |
            (df["high"] <= 0) |
            (df["low"] <= 0) |
            (df["close"] <= 0)
        )
        
        errors = invalid_mask.sum()
        
        if errors > 0:
            logger.warning(f"发现{errors}条无效OHLC数据")
            df = df[~invalid_mask]
        
        return df, errors
    
    def _detect_and_handle_outliers(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """检测和处理异常值"""
        outliers_count = 0
        
        # 检测价格异常值
        price_columns = ["open", "high", "low", "close"]
        for col in price_columns:
            if col in df.columns:
                outliers_mask = self._detect_outliers(df[col])
                outliers_count += outliers_mask.sum()
                
                # 处理异常值（这里选择删除，也可以选择修正）
                df = df[~outliers_mask]
        
        # 检测成交量异常值
        if "volume" in df.columns:
            volume_outliers = self._detect_outliers(df["volume"])
            outliers_count += volume_outliers.sum()
            df = df[~volume_outliers]
        
        return df, outliers_count
    
    def _detect_outliers(self, series: pd.Series) -> pd.Series:
        """检测异常值"""
        if self.config.outlier_method == OutlierMethod.IQR:
            return self._detect_outliers_iqr(series)
        elif self.config.outlier_method == OutlierMethod.Z_SCORE:
            return self._detect_outliers_zscore(series)
        elif self.config.outlier_method == OutlierMethod.PERCENTILE:
            return self._detect_outliers_percentile(series)
        else:
            return pd.Series([False] * len(series), index=series.index)
    
    def _detect_outliers_iqr(self, series: pd.Series) -> pd.Series:
        """使用IQR方法检测异常值"""
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        return (series < lower_bound) | (series > upper_bound)
    
    def _detect_outliers_zscore(self, series: pd.Series) -> pd.Series:
        """使用Z分数方法检测异常值"""
        z_scores = np.abs((series - series.mean()) / series.std())
        return z_scores > self.config.outlier_threshold
    
    def _detect_outliers_percentile(self, series: pd.Series) -> pd.Series:
        """使用百分位数方法检测异常值"""
        lower_percentile = series.quantile(0.01)
        upper_percentile = series.quantile(0.99)
        
        return (series < lower_percentile) | (series > upper_percentile)
    
    def _handle_missing_values(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """处理缺失值"""
        missing_count = df.isnull().sum().sum()
        
        if missing_count == 0:
            return df, 0
        
        # 检查缺失值比例
        missing_ratio = missing_count / (len(df) * len(df.columns))
        if missing_ratio > self.config.max_missing_ratio:
            logger.warning(f"缺失值比例过高: {missing_ratio:.2%}")
        
        # 根据配置处理缺失值
        if self.config.missing_value_method == MissingValueMethod.DROP:
            df = df.dropna()
        
        elif self.config.missing_value_method == MissingValueMethod.FORWARD_FILL:
            df = df.ffill()
        
        elif self.config.missing_value_method == MissingValueMethod.BACKWARD_FILL:
            df = df.bfill()
        
        elif self.config.missing_value_method == MissingValueMethod.INTERPOLATE:
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            df[numeric_columns] = df[numeric_columns].interpolate()
        
        elif self.config.missing_value_method == MissingValueMethod.MEAN:
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].mean())
        
        elif self.config.missing_value_method == MissingValueMethod.MEDIAN:
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].median())
        
        elif self.config.missing_value_method == MissingValueMethod.MODE:
            for col in df.columns:
                if df[col].isnull().any():
                    mode_value = df[col].mode()
                    if not mode_value.empty:
                        df[col] = df[col].fillna(mode_value[0])
        
        return df, missing_count
    
    def _generate_cleaning_summary(
        self,
        symbol: str,
        original_count: int,
        cleaned_count: int,
        duplicates_removed: int,
        missing_values_handled: int,
        outliers_detected: int,
        validation_errors: int
    ) -> str:
        """生成清洗摘要"""
        summary_parts = []
        
        if symbol:
            summary_parts.append(f"股票{symbol}")
        
        summary_parts.append(f"原始数据{original_count}条")
        summary_parts.append(f"清洗后{cleaned_count}条")
        
        if duplicates_removed > 0:
            summary_parts.append(f"移除重复{duplicates_removed}条")
        
        if missing_values_handled > 0:
            summary_parts.append(f"处理缺失值{missing_values_handled}个")
        
        if outliers_detected > 0:
            summary_parts.append(f"检测异常值{outliers_detected}个")
        
        if validation_errors > 0:
            summary_parts.append(f"验证错误{validation_errors}个")
        
        data_quality = (cleaned_count / original_count) * 100 if original_count > 0 else 0
        summary_parts.append(f"数据质量{data_quality:.1f}%")
        
        return "；".join(summary_parts)
    
    def analyze_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析数据质量"""
        if df.empty:
            return {"quality_score": 0, "issues": ["数据为空"]}
        
        issues = []
        quality_factors = []
        
        # 1. 完整性检查
        missing_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        completeness_score = 1 - missing_ratio
        quality_factors.append(completeness_score)
        
        if missing_ratio > 0.1:
            issues.append(f"缺失值比例较高: {missing_ratio:.2%}")
        
        # 2. 一致性检查
        consistency_score = 1.0
        if "date" in df.columns:
            # 检查日期连续性
            dates = pd.to_datetime(df["date"]).sort_values()
            date_gaps = (dates.diff().dt.days > 7).sum()  # 超过7天的间隔
            if date_gaps > len(dates) * 0.1:
                consistency_score -= 0.2
                issues.append("日期间隔不连续")
        
        quality_factors.append(consistency_score)
        
        # 3. 准确性检查
        accuracy_score = 1.0
        
        # OHLC逻辑检查
        ohlc_columns = ["open", "high", "low", "close"]
        if all(col in df.columns for col in ohlc_columns):
            invalid_ohlc = (
                (df["high"] < df["low"]) |
                (df["high"] < df["open"]) |
                (df["high"] < df["close"]) |
                (df["low"] > df["open"]) |
                (df["low"] > df["close"])
            ).sum()
            
            if invalid_ohlc > 0:
                accuracy_score -= min(invalid_ohlc / len(df), 0.5)
                issues.append(f"OHLC逻辑错误: {invalid_ohlc}条")
        
        quality_factors.append(accuracy_score)
        
        # 4. 唯一性检查
        uniqueness_score = 1.0
        if "date" in df.columns:
            duplicate_dates = df["date"].duplicated().sum()
            if duplicate_dates > 0:
                uniqueness_score -= min(duplicate_dates / len(df), 0.3)
                issues.append(f"重复日期: {duplicate_dates}条")
        
        quality_factors.append(uniqueness_score)
        
        # 计算综合质量评分
        overall_quality = np.mean(quality_factors)
        
        return {
            "quality_score": overall_quality,
            "completeness_score": completeness_score,
            "consistency_score": consistency_score,
            "accuracy_score": accuracy_score,
            "uniqueness_score": uniqueness_score,
            "issues": issues,
            "record_count": len(df),
            "missing_values": df.isnull().sum().sum(),
            "data_types": df.dtypes.to_dict()
        }
