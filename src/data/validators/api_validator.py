# -*- coding: utf-8 -*-
"""
API数据验证器 - API响应数据验证
验证从各种API获取的原始数据格式和内容
"""

import logging
from typing import Dict, List, Any, Optional, Union
import json

from .base import DataValidator, ValidationResult

logger = logging.getLogger(__name__)

class APIDataValidator(DataValidator):
    """API数据验证器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化API数据验证器
        
        Args:
            config: 验证配置
        """
        super().__init__(config)
        
        # API响应基本字段
        self.api_response_fields = [
            "data", "status", "message"
        ]
        
        # 支持的数据源
        self.supported_sources = [
            "akshare", "tushare", "eastmoney", "local_cache"
        ]
    
    def validate(self, data: Any) -> ValidationResult:
        """
        验证API数据
        
        Args:
            data: API数据
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 基本数据类型检查
        if data is None:
            result.add_error("API数据不能为空")
            return result
        
        # 根据数据类型进行不同的验证
        if isinstance(data, dict):
            dict_result = self.validate_dict_data(data)
            result.merge(dict_result)
        elif isinstance(data, list):
            list_result = self.validate_list_data(data, self._validate_list_item)
            result.merge(list_result)
        elif isinstance(data, str):
            string_result = self.validate_string_data(data)
            result.merge(string_result)
        else:
            result.add_error(f"不支持的数据类型: {type(data)}")
        
        return result
    
    def validate_dict_data(self, data: Dict[str, Any]) -> ValidationResult:
        """
        验证字典类型的API数据
        
        Args:
            data: 字典数据
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 检查是否为空字典
        if len(data) == 0:
            result.add_error("API数据字典为空")
            return result
        
        # 验证数据源
        if "source" in data:
            source_result = self._validate_data_source(data["source"])
            result.merge(source_result)
        
        # 验证时间戳
        if "timestamp" in data:
            timestamp_result = self._validate_api_timestamp(data["timestamp"])
            result.merge(timestamp_result)
        
        # 检查嵌套结构深度
        depth_result = self._validate_nesting_depth(data)
        result.merge(depth_result)
        
        # 检查数据大小
        size_result = self._validate_data_size(data)
        result.merge(size_result)
        
        return result
    
    def validate_string_data(self, data: str) -> ValidationResult:
        """
        验证字符串类型的API数据
        
        Args:
            data: 字符串数据
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 检查是否为空字符串
        if len(data.strip()) == 0:
            result.add_error("API数据字符串为空")
            return result
        
        # 尝试解析JSON
        try:
            parsed_data = json.loads(data)
            json_result = self.validate_dict_data(parsed_data)
            result.merge(json_result)
        except json.JSONDecodeError as e:
            # 不是JSON格式，检查是否是其他格式
            if self._is_csv_format(data):
                csv_result = self._validate_csv_data(data)
                result.merge(csv_result)
            elif self._is_xml_format(data):
                if self.enable_warnings:
                    result.add_warning("检测到XML格式数据，建议使用JSON格式")
            else:
                result.add_error(f"无法解析的数据格式: {str(e)}")
        
        return result
    
    def _validate_list_item(self, item: Any) -> ValidationResult:
        """
        验证列表项
        
        Args:
            item: 列表项
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if isinstance(item, dict):
            dict_result = self.validate_dict_data(item)
            result.merge(dict_result)
        elif isinstance(item, list):
            if self.enable_warnings:
                result.add_warning("检测到嵌套列表结构")
        elif item is None:
            result.add_error("列表项不能为空")
        
        return result
    
    def _validate_data_source(self, source: str) -> ValidationResult:
        """
        验证数据源
        
        Args:
            source: 数据源名称
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(source, str):
            result.add_error("数据源必须是字符串类型")
            return result
        
        source = source.lower().strip()
        
        if source not in self.supported_sources:
            if self.enable_warnings:
                result.add_warning(f"未知的数据源: {source}")
        
        return result
    
    def _validate_api_timestamp(self, timestamp: Union[str, int, float]) -> ValidationResult:
        """
        验证API时间戳
        
        Args:
            timestamp: 时间戳
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if isinstance(timestamp, str):
            # 字符串格式时间戳
            if len(timestamp.strip()) == 0:
                result.add_error("时间戳字符串为空")
            else:
                try:
                    from datetime import datetime
                    datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except ValueError:
                    result.add_error(f"时间戳格式错误: {timestamp}")
        
        elif isinstance(timestamp, (int, float)):
            # Unix时间戳
            if timestamp < 0:
                result.add_error(f"Unix时间戳不能为负数: {timestamp}")
            elif timestamp > 2147483647:  # 2038年问题
                if self.enable_warnings:
                    result.add_warning(f"Unix时间戳可能过大: {timestamp}")
        
        else:
            result.add_error(f"不支持的时间戳类型: {type(timestamp)}")
        
        return result
    
    def _validate_nesting_depth(self, data: Dict[str, Any], max_depth: int = 10) -> ValidationResult:
        """
        验证嵌套深度
        
        Args:
            data: 数据字典
            max_depth: 最大嵌套深度
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        def get_depth(obj, current_depth=0):
            if current_depth > max_depth:
                return current_depth
            
            if isinstance(obj, dict):
                if not obj:
                    return current_depth
                return max(get_depth(value, current_depth + 1) for value in obj.values())
            elif isinstance(obj, list):
                if not obj:
                    return current_depth
                return max(get_depth(item, current_depth + 1) for item in obj)
            else:
                return current_depth
        
        depth = get_depth(data)
        
        if depth > max_depth:
            result.add_error(f"数据嵌套深度过深: {depth}，最大允许: {max_depth}")
        elif depth > 5:
            if self.enable_warnings:
                result.add_warning(f"数据嵌套深度较深: {depth}")
        
        return result
    
    def _validate_data_size(self, data: Any, max_size_mb: float = 10.0) -> ValidationResult:
        """
        验证数据大小
        
        Args:
            data: 数据
            max_size_mb: 最大大小（MB）
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        try:
            # 估算数据大小
            data_str = json.dumps(data, ensure_ascii=False)
            size_bytes = len(data_str.encode('utf-8'))
            size_mb = size_bytes / (1024 * 1024)
            
            if size_mb > max_size_mb:
                result.add_error(f"数据大小超过限制: {size_mb:.2f}MB，最大允许: {max_size_mb}MB")
            elif size_mb > max_size_mb * 0.8:
                if self.enable_warnings:
                    result.add_warning(f"数据大小较大: {size_mb:.2f}MB")
        
        except Exception as e:
            if self.enable_warnings:
                result.add_warning(f"无法计算数据大小: {e}")
        
        return result
    
    def _is_csv_format(self, data: str) -> bool:
        """
        检查是否是CSV格式
        
        Args:
            data: 数据字符串
            
        Returns:
            是否是CSV格式
        """
        lines = data.strip().split('\n')
        if len(lines) < 2:
            return False
        
        # 检查是否有逗号分隔
        first_line = lines[0]
        if ',' not in first_line:
            return False
        
        # 检查前几行的列数是否一致
        first_cols = len(first_line.split(','))
        for line in lines[1:3]:  # 检查前3行
            if len(line.split(',')) != first_cols:
                return False
        
        return True
    
    def _is_xml_format(self, data: str) -> bool:
        """
        检查是否是XML格式
        
        Args:
            data: 数据字符串
            
        Returns:
            是否是XML格式
        """
        data = data.strip()
        return data.startswith('<') and data.endswith('>')
    
    def _validate_csv_data(self, data: str) -> ValidationResult:
        """
        验证CSV数据
        
        Args:
            data: CSV数据字符串
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        lines = data.strip().split('\n')
        
        if len(lines) < 2:
            result.add_error("CSV数据至少需要标题行和一行数据")
            return result
        
        # 检查列数一致性
        header_cols = len(lines[0].split(','))
        
        for i, line in enumerate(lines[1:], 1):
            cols = len(line.split(','))
            if cols != header_cols:
                result.add_error(f"第{i+1}行列数不匹配，期望: {header_cols}，实际: {cols}")
        
        if self.enable_warnings and len(lines) > 10000:
            result.add_warning(f"CSV数据行数较多: {len(lines)}")
        
        return result
    
    def validate_api_response_format(self, response: Dict[str, Any]) -> ValidationResult:
        """
        验证API响应格式
        
        Args:
            response: API响应字典
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 检查状态码
        if "status" in response:
            status = response["status"]
            if isinstance(status, int):
                if status < 200 or status >= 300:
                    result.add_error(f"API响应状态码错误: {status}")
            elif isinstance(status, str):
                if status.lower() not in ["success", "ok", "200"]:
                    result.add_error(f"API响应状态错误: {status}")
        
        # 检查错误信息
        if "error" in response and response["error"]:
            result.add_error(f"API返回错误: {response['error']}")
        
        # 检查数据字段
        if "data" not in response:
            result.add_error("API响应缺少data字段")
        elif response["data"] is None:
            result.add_error("API响应data字段为空")
        
        return result
