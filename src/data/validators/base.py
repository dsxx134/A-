# -*- coding: utf-8 -*-
"""
数据验证器基类 - 数据质量检查和验证
提供统一的数据验证接口和基础验证功能
"""

import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union, Tuple
from datetime import datetime
import pandas as pd

from ...core.exceptions import DataValidationError

logger = logging.getLogger(__name__)

class ValidationResult:
    """验证结果类"""
    
    def __init__(self, is_valid: bool = True, errors: Optional[List[str]] = None, warnings: Optional[List[str]] = None):
        """
        初始化验证结果
        
        Args:
            is_valid: 是否验证通过
            errors: 错误列表
            warnings: 警告列表
        """
        self.is_valid = is_valid
        self.errors = errors or []
        self.warnings = warnings or []
    
    def add_error(self, error: str):
        """添加错误"""
        self.errors.append(error)
        self.is_valid = False
    
    def add_warning(self, warning: str):
        """添加警告"""
        self.warnings.append(warning)
    
    def merge(self, other: 'ValidationResult'):
        """合并验证结果"""
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        if not other.is_valid:
            self.is_valid = False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings)
        }

class DataValidator(ABC):
    """数据验证器基类"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化数据验证器
        
        Args:
            config: 验证配置
        """
        self.config = config or {}
        self.strict_mode = self.config.get("strict_mode", False)
        self.enable_warnings = self.config.get("enable_warnings", True)
    
    @abstractmethod
    def validate(self, data: Any) -> ValidationResult:
        """
        验证数据
        
        Args:
            data: 要验证的数据
            
        Returns:
            验证结果
        """
        pass
    
    def validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]) -> ValidationResult:
        """
        验证必需字段
        
        Args:
            data: 数据字典
            required_fields: 必需字段列表
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        for field in required_fields:
            if field not in data:
                result.add_error(f"缺少必需字段: {field}")
            elif data[field] is None:
                result.add_error(f"必需字段不能为空: {field}")
        
        return result
    
    def validate_data_types(self, data: Dict[str, Any], type_mapping: Dict[str, type]) -> ValidationResult:
        """
        验证数据类型
        
        Args:
            data: 数据字典
            type_mapping: 字段类型映射
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        for field, expected_type in type_mapping.items():
            if field in data and data[field] is not None:
                if not isinstance(data[field], expected_type):
                    try:
                        # 尝试类型转换
                        if expected_type == float:
                            data[field] = float(data[field])
                        elif expected_type == int:
                            data[field] = int(data[field])
                        elif expected_type == str:
                            data[field] = str(data[field])
                        else:
                            result.add_error(f"字段 {field} 类型错误，期望 {expected_type.__name__}，实际 {type(data[field]).__name__}")
                    except (ValueError, TypeError):
                        result.add_error(f"字段 {field} 无法转换为 {expected_type.__name__}")
        
        return result
    
    def validate_numeric_range(self, value: Union[int, float], field_name: str, min_val: Optional[float] = None, max_val: Optional[float] = None) -> ValidationResult:
        """
        验证数值范围
        
        Args:
            value: 数值
            field_name: 字段名
            min_val: 最小值
            max_val: 最大值
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(value, (int, float)):
            result.add_error(f"字段 {field_name} 必须是数值类型")
            return result
        
        if min_val is not None and value < min_val:
            result.add_error(f"字段 {field_name} 值 {value} 小于最小值 {min_val}")
        
        if max_val is not None and value > max_val:
            result.add_error(f"字段 {field_name} 值 {value} 大于最大值 {max_val}")
        
        return result
    
    def validate_string_pattern(self, value: str, field_name: str, pattern: str) -> ValidationResult:
        """
        验证字符串模式
        
        Args:
            value: 字符串值
            field_name: 字段名
            pattern: 正则表达式模式
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(value, str):
            result.add_error(f"字段 {field_name} 必须是字符串类型")
            return result
        
        if not re.match(pattern, value):
            result.add_error(f"字段 {field_name} 格式不正确，值: {value}")
        
        return result
    
    def validate_date_format(self, value: str, field_name: str, date_format: str = "%Y-%m-%d") -> ValidationResult:
        """
        验证日期格式
        
        Args:
            value: 日期字符串
            field_name: 字段名
            date_format: 日期格式
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(value, str):
            result.add_error(f"字段 {field_name} 必须是字符串类型")
            return result
        
        try:
            datetime.strptime(value, date_format)
        except ValueError:
            result.add_error(f"字段 {field_name} 日期格式错误，期望格式: {date_format}，实际值: {value}")
        
        return result
    
    def validate_list_data(self, data: List[Any], item_validator: callable) -> ValidationResult:
        """
        验证列表数据
        
        Args:
            data: 列表数据
            item_validator: 单项验证函数
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(data, list):
            result.add_error("数据必须是列表类型")
            return result
        
        if len(data) == 0:
            if self.enable_warnings:
                result.add_warning("数据列表为空")
            return result
        
        for i, item in enumerate(data):
            try:
                item_result = item_validator(item)
                if not item_result.is_valid:
                    for error in item_result.errors:
                        result.add_error(f"第{i+1}项: {error}")
                
                if self.enable_warnings:
                    for warning in item_result.warnings:
                        result.add_warning(f"第{i+1}项: {warning}")
                        
            except Exception as e:
                result.add_error(f"第{i+1}项验证失败: {e}")
        
        return result
    
    def validate_dataframe(self, df: pd.DataFrame, required_columns: List[str]) -> ValidationResult:
        """
        验证DataFrame
        
        Args:
            df: DataFrame对象
            required_columns: 必需列名列表
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(df, pd.DataFrame):
            result.add_error("数据必须是DataFrame类型")
            return result
        
        if df.empty:
            if self.enable_warnings:
                result.add_warning("DataFrame为空")
            return result
        
        # 检查必需列
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            result.add_error(f"缺少必需列: {list(missing_columns)}")
        
        # 检查空值
        null_counts = df.isnull().sum()
        for column, null_count in null_counts.items():
            if null_count > 0:
                if column in required_columns:
                    result.add_error(f"必需列 {column} 包含 {null_count} 个空值")
                elif self.enable_warnings:
                    result.add_warning(f"列 {column} 包含 {null_count} 个空值")
        
        return result
    
    def validate_stock_code(self, code: str) -> ValidationResult:
        """
        验证股票代码
        
        Args:
            code: 股票代码
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(code, str):
            result.add_error("股票代码必须是字符串类型")
            return result
        
        # 去除空格
        code = code.strip()
        
        # 检查长度
        if len(code) != 6:
            result.add_error(f"股票代码长度必须是6位，实际: {len(code)}")
            return result
        
        # 检查是否全为数字
        if not code.isdigit():
            result.add_error(f"股票代码必须全为数字，实际: {code}")
            return result
        
        # 检查交易所规则
        if code.startswith('6'):
            # 上海交易所
            pass
        elif code.startswith(('0', '3')):
            # 深圳交易所
            pass
        elif code.startswith('4'):
            # 三板市场
            if self.enable_warnings:
                result.add_warning(f"三板市场股票: {code}")
        elif code.startswith('8'):
            # 北交所
            if self.enable_warnings:
                result.add_warning(f"北交所股票: {code}")
        else:
            result.add_error(f"未知的股票代码格式: {code}")
        
        return result
    
    def validate_price_data(self, price: Union[int, float], field_name: str = "价格") -> ValidationResult:
        """
        验证价格数据
        
        Args:
            price: 价格值
            field_name: 字段名
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 检查类型
        if not isinstance(price, (int, float)):
            result.add_error(f"{field_name}必须是数值类型")
            return result
        
        # 检查是否为负数
        if price < 0:
            result.add_error(f"{field_name}不能为负数: {price}")
        
        # 检查是否为无穷大或NaN
        if not pd.isfinite(price):
            result.add_error(f"{field_name}值无效: {price}")
        
        # 检查价格范围（A股价格通常不会超过1000元）
        if price > 1000:
            if self.enable_warnings:
                result.add_warning(f"{field_name}异常高: {price}")
        
        return result
