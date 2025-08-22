# -*- coding: utf-8 -*-
"""
数据处理器 - 优化版数据处理器
提供高效的数据处理、验证和转换功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Union, Callable
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio
from dataclasses import dataclass
from enum import Enum

from ...core.exceptions import DataError, DataValidationError
from ..validators import StockDataValidator, MarketDataValidator

logger = logging.getLogger(__name__)

class ProcessingMode(Enum):
    """处理模式"""
    SYNC = "sync"           # 同步处理
    ASYNC = "async"         # 异步处理
    PARALLEL = "parallel"   # 并行处理

class DataFormat(Enum):
    """数据格式"""
    DICT = "dict"           # 字典格式
    DATAFRAME = "dataframe" # DataFrame格式
    JSON = "json"           # JSON格式
    CSV = "csv"             # CSV格式

@dataclass
class ProcessingResult:
    """处理结果"""
    success: bool
    data: Any
    errors: List[str]
    warnings: List[str]
    processing_time: float
    record_count: int
    metadata: Dict[str, Any]

@dataclass
class ProcessingConfig:
    """处理配置"""
    mode: ProcessingMode = ProcessingMode.SYNC
    output_format: DataFormat = DataFormat.DICT
    validate_data: bool = True
    remove_duplicates: bool = True
    fill_missing: bool = True
    sort_by_date: bool = True
    max_workers: int = 4
    chunk_size: int = 1000
    timeout: int = 30

class DataProcessor:
    """优化版数据处理器"""
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        """
        初始化数据处理器
        
        Args:
            config: 处理配置
        """
        self.config = config or ProcessingConfig()
        
        # 验证器
        self.stock_validator = StockDataValidator()
        self.market_validator = MarketDataValidator()
        
        # 统计信息
        self.processing_stats = {
            "total_processed": 0,
            "total_errors": 0,
            "total_warnings": 0,
            "avg_processing_time": 0.0,
            "last_processing_time": None
        }
    
    def process_stock_data(
        self,
        data: Union[Dict[str, Any], List[Dict[str, Any]]],
        symbol: Optional[str] = None,
        config: Optional[ProcessingConfig] = None
    ) -> ProcessingResult:
        """
        处理股票数据
        
        Args:
            data: 股票数据
            symbol: 股票代码
            config: 处理配置
            
        Returns:
            处理结果
        """
        start_time = datetime.now()
        config = config or self.config
        errors = []
        warnings = []
        
        try:
            # 数据验证
            if config.validate_data:
                validation_result = self._validate_stock_data(data)
                if not validation_result.is_valid:
                    errors.extend(validation_result.errors)
                warnings.extend(validation_result.warnings)
            
            # 数据标准化
            normalized_data = self._normalize_stock_data(data, symbol)
            
            # 数据清洗
            cleaned_data = self._clean_stock_data(normalized_data, config)
            
            # 数据转换
            transformed_data = self._transform_data(cleaned_data, config)
            
            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 更新统计信息
            self._update_stats(processing_time, len(errors), len(warnings))
            
            return ProcessingResult(
                success=len(errors) == 0,
                data=transformed_data,
                errors=errors,
                warnings=warnings,
                processing_time=processing_time,
                record_count=self._count_records(transformed_data),
                metadata={
                    "symbol": symbol,
                    "processing_mode": config.mode.value,
                    "output_format": config.output_format.value,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"处理股票数据失败: {e}")
            
            return ProcessingResult(
                success=False,
                data=None,
                errors=[str(e)],
                warnings=warnings,
                processing_time=processing_time,
                record_count=0,
                metadata={"error": str(e)}
            )
    
    def process_market_data(
        self,
        data: Dict[str, Any],
        config: Optional[ProcessingConfig] = None
    ) -> ProcessingResult:
        """
        处理市场数据
        
        Args:
            data: 市场数据
            config: 处理配置
            
        Returns:
            处理结果
        """
        start_time = datetime.now()
        config = config or self.config
        errors = []
        warnings = []
        
        try:
            # 数据验证
            if config.validate_data:
                validation_result = self._validate_market_data(data)
                if not validation_result.is_valid:
                    errors.extend(validation_result.errors)
                warnings.extend(validation_result.warnings)
            
            # 数据标准化
            normalized_data = self._normalize_market_data(data)
            
            # 数据清洗
            cleaned_data = self._clean_market_data(normalized_data, config)
            
            # 数据转换
            transformed_data = self._transform_data(cleaned_data, config)
            
            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 更新统计信息
            self._update_stats(processing_time, len(errors), len(warnings))
            
            return ProcessingResult(
                success=len(errors) == 0,
                data=transformed_data,
                errors=errors,
                warnings=warnings,
                processing_time=processing_time,
                record_count=self._count_records(transformed_data),
                metadata={
                    "processing_mode": config.mode.value,
                    "output_format": config.output_format.value,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"处理市场数据失败: {e}")
            
            return ProcessingResult(
                success=False,
                data=None,
                errors=[str(e)],
                warnings=warnings,
                processing_time=processing_time,
                record_count=0,
                metadata={"error": str(e)}
            )
    
    def process_batch(
        self,
        data_list: List[Dict[str, Any]],
        processor_func: Callable,
        config: Optional[ProcessingConfig] = None
    ) -> List[ProcessingResult]:
        """
        批量处理数据
        
        Args:
            data_list: 数据列表
            processor_func: 处理函数
            config: 处理配置
            
        Returns:
            处理结果列表
        """
        config = config or self.config
        
        if config.mode == ProcessingMode.PARALLEL:
            return self._process_parallel(data_list, processor_func, config)
        elif config.mode == ProcessingMode.ASYNC:
            return asyncio.run(self._process_async(data_list, processor_func, config))
        else:
            return self._process_sync(data_list, processor_func, config)
    
    def _process_sync(
        self,
        data_list: List[Dict[str, Any]],
        processor_func: Callable,
        config: ProcessingConfig
    ) -> List[ProcessingResult]:
        """同步处理"""
        results = []
        for data in data_list:
            try:
                result = processor_func(data, config=config)
                results.append(result)
            except Exception as e:
                logger.error(f"同步处理失败: {e}")
                results.append(ProcessingResult(
                    success=False,
                    data=None,
                    errors=[str(e)],
                    warnings=[],
                    processing_time=0.0,
                    record_count=0,
                    metadata={"error": str(e)}
                ))
        return results
    
    def _process_parallel(
        self,
        data_list: List[Dict[str, Any]],
        processor_func: Callable,
        config: ProcessingConfig
    ) -> List[ProcessingResult]:
        """并行处理"""
        results = []
        
        with ThreadPoolExecutor(max_workers=config.max_workers) as executor:
            # 提交任务
            future_to_data = {
                executor.submit(processor_func, data, config=config): data
                for data in data_list
            }
            
            # 收集结果
            for future in as_completed(future_to_data, timeout=config.timeout):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"并行处理失败: {e}")
                    results.append(ProcessingResult(
                        success=False,
                        data=None,
                        errors=[str(e)],
                        warnings=[],
                        processing_time=0.0,
                        record_count=0,
                        metadata={"error": str(e)}
                    ))
        
        return results
    
    async def _process_async(
        self,
        data_list: List[Dict[str, Any]],
        processor_func: Callable,
        config: ProcessingConfig
    ) -> List[ProcessingResult]:
        """异步处理"""
        async def process_item(data):
            try:
                # 在异步环境中运行同步函数
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(None, processor_func, data, config)
                return result
            except Exception as e:
                logger.error(f"异步处理失败: {e}")
                return ProcessingResult(
                    success=False,
                    data=None,
                    errors=[str(e)],
                    warnings=[],
                    processing_time=0.0,
                    record_count=0,
                    metadata={"error": str(e)}
                )
        
        # 创建任务
        tasks = [process_item(data) for data in data_list]
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append(ProcessingResult(
                    success=False,
                    data=None,
                    errors=[str(result)],
                    warnings=[],
                    processing_time=0.0,
                    record_count=0,
                    metadata={"error": str(result)}
                ))
            else:
                processed_results.append(result)
        
        return processed_results
    
    def _validate_stock_data(self, data: Any):
        """验证股票数据"""
        return self.stock_validator.validate(data)
    
    def _validate_market_data(self, data: Any):
        """验证市场数据"""
        return self.market_validator.validate(data)
    
    def _normalize_stock_data(self, data: Any, symbol: Optional[str] = None) -> Dict[str, Any]:
        """标准化股票数据"""
        if isinstance(data, list):
            # 历史数据
            return {
                "symbol": symbol or "unknown",
                "data": data,
                "count": len(data),
                "type": "historical"
            }
        elif isinstance(data, dict):
            # 实时数据或已标准化数据
            if "data" in data and isinstance(data["data"], list):
                # 已标准化的历史数据
                return data
            else:
                # 实时数据
                return {
                    "symbol": data.get("symbol", symbol or "unknown"),
                    "data": data,
                    "type": "realtime"
                }
        else:
            raise DataValidationError(f"不支持的数据类型: {type(data)}")
    
    def _normalize_market_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """标准化市场数据"""
        normalized = {
            "timestamp": data.get("timestamp", datetime.now().isoformat()),
            "source": data.get("source", "unknown"),
            "indices": data.get("indices", []),
            "sectors": data.get("sectors", []),
            "type": "market_overview"
        }
        
        # 确保indices和sectors是列表
        if not isinstance(normalized["indices"], list):
            normalized["indices"] = []
        if not isinstance(normalized["sectors"], list):
            normalized["sectors"] = []
        
        return normalized
    
    def _clean_stock_data(self, data: Dict[str, Any], config: ProcessingConfig) -> Dict[str, Any]:
        """清洗股票数据"""
        cleaned_data = data.copy()
        
        if data.get("type") == "historical" and "data" in data:
            df = pd.DataFrame(data["data"])
            
            if not df.empty:
                # 移除重复数据
                if config.remove_duplicates and "date" in df.columns:
                    df = df.drop_duplicates(subset=["date"], keep="last")
                
                # 按日期排序
                if config.sort_by_date and "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"])
                    df = df.sort_values("date")
                
                # 填充缺失值
                if config.fill_missing:
                    numeric_columns = ["open", "high", "low", "close", "volume"]
                    for col in numeric_columns:
                        if col in df.columns:
                            df[col] = df[col].ffill().fillna(0)
                
                # 数据类型转换
                self._convert_data_types(df)
                
                cleaned_data["data"] = df.to_dict("records")
                cleaned_data["count"] = len(df)
        
        return cleaned_data
    
    def _clean_market_data(self, data: Dict[str, Any], config: ProcessingConfig) -> Dict[str, Any]:
        """清洗市场数据"""
        cleaned_data = data.copy()
        
        # 清洗指数数据
        if "indices" in cleaned_data:
            cleaned_indices = []
            for index in cleaned_data["indices"]:
                if isinstance(index, dict) and index.get("code") and index.get("name"):
                    # 确保数值字段为数值类型
                    for field in ["value", "change", "change_pct"]:
                        if field in index:
                            try:
                                index[field] = float(index[field])
                            except (ValueError, TypeError):
                                index[field] = 0.0
                    cleaned_indices.append(index)
            cleaned_data["indices"] = cleaned_indices
        
        # 清洗板块数据
        if "sectors" in cleaned_data:
            cleaned_sectors = []
            for sector in cleaned_data["sectors"]:
                if isinstance(sector, dict) and sector.get("name"):
                    # 确保数值字段为数值类型
                    for field in ["change_pct", "stocks_count"]:
                        if field in sector:
                            try:
                                if field == "stocks_count":
                                    sector[field] = int(sector[field])
                                else:
                                    sector[field] = float(sector[field])
                            except (ValueError, TypeError):
                                sector[field] = 0
                    cleaned_sectors.append(sector)
            cleaned_data["sectors"] = cleaned_sectors
        
        return cleaned_data
    
    def _convert_data_types(self, df: pd.DataFrame):
        """转换数据类型"""
        # 数值列
        numeric_columns = ["open", "high", "low", "close", "volume", "amount", "change_pct"]
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        
        # 日期列
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
    
    def _transform_data(self, data: Any, config: ProcessingConfig) -> Any:
        """转换数据格式"""
        if config.output_format == DataFormat.DATAFRAME:
            if isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
                return pd.DataFrame(data["data"])
            else:
                return pd.DataFrame([data] if not isinstance(data, list) else data)
        
        elif config.output_format == DataFormat.JSON:
            import json
            return json.dumps(data, ensure_ascii=False, default=str)
        
        elif config.output_format == DataFormat.CSV:
            if isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
                df = pd.DataFrame(data["data"])
                return df.to_csv(index=False)
            else:
                df = pd.DataFrame([data] if not isinstance(data, list) else data)
                return df.to_csv(index=False)
        
        else:  # DICT格式
            return data
    
    def _count_records(self, data: Any) -> int:
        """计算记录数"""
        if isinstance(data, dict):
            if "data" in data and isinstance(data["data"], list):
                return len(data["data"])
            elif "count" in data:
                return data["count"]
            else:
                return 1
        elif isinstance(data, list):
            return len(data)
        elif isinstance(data, pd.DataFrame):
            return len(data)
        else:
            return 1 if data is not None else 0
    
    def _update_stats(self, processing_time: float, error_count: int, warning_count: int):
        """更新统计信息"""
        self.processing_stats["total_processed"] += 1
        self.processing_stats["total_errors"] += error_count
        self.processing_stats["total_warnings"] += warning_count
        
        # 更新平均处理时间
        total_processed = self.processing_stats["total_processed"]
        current_avg = self.processing_stats["avg_processing_time"]
        self.processing_stats["avg_processing_time"] = (
            (current_avg * (total_processed - 1) + processing_time) / total_processed
        )
        
        self.processing_stats["last_processing_time"] = datetime.now().isoformat()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取处理统计信息"""
        return self.processing_stats.copy()
    
    def reset_stats(self):
        """重置统计信息"""
        self.processing_stats = {
            "total_processed": 0,
            "total_errors": 0,
            "total_warnings": 0,
            "avg_processing_time": 0.0,
            "last_processing_time": None
        }
    
    def optimize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化DataFrame内存使用"""
        optimized_df = df.copy()
        
        for col in optimized_df.columns:
            col_type = optimized_df[col].dtype
            
            if col_type != object:
                c_min = optimized_df[col].min()
                c_max = optimized_df[col].max()
                
                if str(col_type)[:3] == 'int':
                    if c_min > np.iinfo(np.int8).min and c_max < np.iinfo(np.int8).max:
                        optimized_df[col] = optimized_df[col].astype(np.int8)
                    elif c_min > np.iinfo(np.int16).min and c_max < np.iinfo(np.int16).max:
                        optimized_df[col] = optimized_df[col].astype(np.int16)
                    elif c_min > np.iinfo(np.int32).min and c_max < np.iinfo(np.int32).max:
                        optimized_df[col] = optimized_df[col].astype(np.int32)
                
                elif str(col_type)[:5] == 'float':
                    if c_min > np.finfo(np.float32).min and c_max < np.finfo(np.float32).max:
                        optimized_df[col] = optimized_df[col].astype(np.float32)
        
        return optimized_df
