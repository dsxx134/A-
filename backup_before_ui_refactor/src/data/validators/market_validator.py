# -*- coding: utf-8 -*-
"""
市场数据验证器 - 市场概览和指数数据验证
验证市场概览、指数、板块等数据的完整性和正确性
"""

import logging
from typing import Dict, List, Any, Optional

from .base import DataValidator, ValidationResult

logger = logging.getLogger(__name__)

class MarketDataValidator(DataValidator):
    """市场数据验证器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化市场数据验证器
        
        Args:
            config: 验证配置
        """
        super().__init__(config)
        
        # 市场概览必需字段
        self.overview_required_fields = [
            "indices", "sectors", "timestamp", "source"
        ]
        
        # 指数数据必需字段
        self.index_required_fields = [
            "code", "name", "value", "change", "change_pct"
        ]
        
        # 板块数据必需字段
        self.sector_required_fields = [
            "name", "change_pct"
        ]
        
        # 数据类型映射
        self.overview_type_mapping = {
            "indices": list,
            "sectors": list,
            "timestamp": str,
            "source": str
        }
        
        self.index_type_mapping = {
            "code": str,
            "name": str,
            "value": float,
            "change": float,
            "change_pct": float
        }
        
        self.sector_type_mapping = {
            "name": str,
            "change_pct": float,
            "stocks_count": int
        }
    
    def validate(self, data: Any) -> ValidationResult:
        """
        验证市场数据
        
        Args:
            data: 市场数据
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(data, dict):
            result.add_error("市场数据必须是字典类型")
            return result
        
        # 验证市场概览数据
        overview_result = self.validate_market_overview(data)
        result.merge(overview_result)
        
        return result
    
    def validate_market_overview(self, data: Dict[str, Any]) -> ValidationResult:
        """
        验证市场概览数据
        
        Args:
            data: 市场概览数据字典
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 验证必需字段
        required_result = self.validate_required_fields(data, self.overview_required_fields)
        result.merge(required_result)
        
        if not result.is_valid and self.strict_mode:
            return result
        
        # 验证数据类型
        type_result = self.validate_data_types(data, self.overview_type_mapping)
        result.merge(type_result)
        
        # 验证时间戳
        if "timestamp" in data and data["timestamp"] is not None:
            timestamp_result = self._validate_timestamp(data["timestamp"])
            result.merge(timestamp_result)
        
        # 验证指数数据
        if "indices" in data and isinstance(data["indices"], list):
            indices_result = self._validate_indices_data(data["indices"])
            result.merge(indices_result)
        
        # 验证板块数据
        if "sectors" in data and isinstance(data["sectors"], list):
            sectors_result = self._validate_sectors_data(data["sectors"])
            result.merge(sectors_result)
        
        return result
    
    def _validate_indices_data(self, indices: List[Dict[str, Any]]) -> ValidationResult:
        """
        验证指数数据
        
        Args:
            indices: 指数数据列表
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if len(indices) == 0:
            if self.enable_warnings:
                result.add_warning("指数数据为空")
            return result
        
        for i, index_data in enumerate(indices):
            index_result = self._validate_single_index(index_data, i)
            result.merge(index_result)
            
            # 在严格模式下，如果单项验证失败就停止
            if not index_result.is_valid and self.strict_mode:
                break
        
        return result
    
    def _validate_single_index(self, index_data: Dict[str, Any], index: int) -> ValidationResult:
        """
        验证单个指数数据
        
        Args:
            index_data: 指数数据字典
            index: 指数索引
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(index_data, dict):
            result.add_error(f"第{index+1}个指数数据必须是字典类型")
            return result
        
        # 验证必需字段
        required_result = self.validate_required_fields(index_data, self.index_required_fields)
        for error in required_result.errors:
            result.add_error(f"第{index+1}个指数: {error}")
        
        # 验证数据类型
        type_result = self.validate_data_types(index_data, self.index_type_mapping)
        for error in type_result.errors:
            result.add_error(f"第{index+1}个指数: {error}")
        
        # 验证指数代码
        if "code" in index_data and index_data["code"] is not None:
            code_result = self._validate_index_code(index_data["code"])
            for error in code_result.errors:
                result.add_error(f"第{index+1}个指数: {error}")
            for warning in code_result.warnings:
                result.add_warning(f"第{index+1}个指数: {warning}")
        
        # 验证指数值
        if "value" in index_data and index_data["value"] is not None:
            value = index_data["value"]
            if isinstance(value, (int, float)):
                if value <= 0:
                    result.add_error(f"第{index+1}个指数: 指数值必须大于0: {value}")
                elif value > 100000:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个指数: 指数值异常高: {value}")
        
        # 验证涨跌幅
        if "change_pct" in index_data and index_data["change_pct"] is not None:
            change_pct = index_data["change_pct"]
            if isinstance(change_pct, (int, float)):
                if abs(change_pct) > 20:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个指数: 涨跌幅异常: {change_pct}%")
        
        return result
    
    def _validate_sectors_data(self, sectors: List[Dict[str, Any]]) -> ValidationResult:
        """
        验证板块数据
        
        Args:
            sectors: 板块数据列表
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if len(sectors) == 0:
            if self.enable_warnings:
                result.add_warning("板块数据为空")
            return result
        
        for i, sector_data in enumerate(sectors):
            sector_result = self._validate_single_sector(sector_data, i)
            result.merge(sector_result)
            
            # 在严格模式下，如果单项验证失败就停止
            if not sector_result.is_valid and self.strict_mode:
                break
        
        return result
    
    def _validate_single_sector(self, sector_data: Dict[str, Any], index: int) -> ValidationResult:
        """
        验证单个板块数据
        
        Args:
            sector_data: 板块数据字典
            index: 板块索引
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(sector_data, dict):
            result.add_error(f"第{index+1}个板块数据必须是字典类型")
            return result
        
        # 验证必需字段
        required_result = self.validate_required_fields(sector_data, self.sector_required_fields)
        for error in required_result.errors:
            result.add_error(f"第{index+1}个板块: {error}")
        
        # 验证数据类型
        type_result = self.validate_data_types(sector_data, self.sector_type_mapping)
        for error in type_result.errors:
            result.add_error(f"第{index+1}个板块: {error}")
        
        # 验证板块名称
        if "name" in sector_data and sector_data["name"] is not None:
            name = sector_data["name"]
            if isinstance(name, str):
                if len(name.strip()) == 0:
                    result.add_error(f"第{index+1}个板块: 板块名称不能为空")
                elif len(name) > 50:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个板块: 板块名称过长: {name}")
        
        # 验证涨跌幅
        if "change_pct" in sector_data and sector_data["change_pct"] is not None:
            change_pct = sector_data["change_pct"]
            if isinstance(change_pct, (int, float)):
                if abs(change_pct) > 30:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个板块: 涨跌幅异常: {change_pct}%")
        
        # 验证成份股数量
        if "stocks_count" in sector_data and sector_data["stocks_count"] is not None:
            stocks_count = sector_data["stocks_count"]
            if isinstance(stocks_count, (int, float)):
                if stocks_count < 0:
                    result.add_error(f"第{index+1}个板块: 成份股数量不能为负数: {stocks_count}")
                elif stocks_count == 0:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个板块: 成份股数量为0")
                elif stocks_count > 1000:
                    if self.enable_warnings:
                        result.add_warning(f"第{index+1}个板块: 成份股数量异常多: {stocks_count}")
        
        return result
    
    def _validate_index_code(self, code: str) -> ValidationResult:
        """
        验证指数代码
        
        Args:
            code: 指数代码
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(code, str):
            result.add_error("指数代码必须是字符串类型")
            return result
        
        code = code.strip()
        
        # 检查长度
        if len(code) != 6:
            result.add_error(f"指数代码长度必须是6位，实际: {len(code)}")
            return result
        
        # 检查是否全为数字
        if not code.isdigit():
            result.add_error(f"指数代码必须全为数字，实际: {code}")
            return result
        
        # 检查常见指数代码
        major_indices = {
            "000001": "上证指数",
            "399001": "深证成指", 
            "399006": "创业板指",
            "000300": "沪深300",
            "000905": "中证500",
            "000016": "上证50"
        }
        
        if code in major_indices:
            # 主要指数
            pass
        elif code.startswith("000"):
            # 上证指数系列
            pass
        elif code.startswith("399"):
            # 深证指数系列
            pass
        else:
            if self.enable_warnings:
                result.add_warning(f"未知的指数代码: {code}")
        
        return result
    
    def _validate_timestamp(self, timestamp: str) -> ValidationResult:
        """
        验证时间戳
        
        Args:
            timestamp: 时间戳字符串
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        try:
            from datetime import datetime, timedelta
            
            # 尝试解析ISO格式时间戳
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            
            # 检查时间是否合理（不能是未来时间）
            now = datetime.now()
            if dt > now + timedelta(hours=1):  # 允许1小时的时差
                result.add_error(f"时间戳不能是未来时间: {timestamp}")
            
            # 检查时间是否过于久远（超过1天）
            if dt < now - timedelta(days=1):
                if self.enable_warnings:
                    result.add_warning(f"时间戳过于久远: {timestamp}")
                    
        except ValueError:
            result.add_error(f"时间戳格式错误: {timestamp}")
        
        return result
