# -*- coding: utf-8 -*-
"""
股票数据验证器 - 股票相关数据的验证
验证股票实时数据、历史数据等的完整性和正确性
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from .base import DataValidator, ValidationResult

logger = logging.getLogger(__name__)

class StockDataValidator(DataValidator):
    """股票数据验证器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化股票数据验证器
        
        Args:
            config: 验证配置
        """
        super().__init__(config)
        
        # 股票实时数据必需字段
        self.realtime_required_fields = [
            "symbol", "name", "price", "change", "change_pct",
            "volume", "turnover", "timestamp", "source"
        ]
        
        # 股票历史数据必需字段
        self.history_required_fields = [
            "symbol", "data", "count", "source"
        ]
        
        # 历史数据项必需字段
        self.history_item_required_fields = [
            "date", "open", "high", "low", "close", "volume"
        ]
        
        # 数据类型映射
        self.realtime_type_mapping = {
            "symbol": str,
            "name": str,
            "price": float,
            "change": float,
            "change_pct": float,
            "volume": int,
            "turnover": float,
            "open": float,
            "high": float,
            "low": float,
            "pre_close": float,
            "timestamp": str,
            "source": str
        }
        
        self.history_type_mapping = {
            "symbol": str,
            "data": list,
            "count": int,
            "source": str
        }
        
        self.history_item_type_mapping = {
            "date": str,
            "open": float,
            "high": float,
            "low": float,
            "close": float,
            "volume": int,
            "amount": float,
            "change_pct": float
        }
    
    def validate(self, data: Any) -> ValidationResult:
        """
        验证股票数据
        
        Args:
            data: 股票数据
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(data, dict):
            result.add_error("股票数据必须是字典类型")
            return result
        
        # 根据数据结构判断数据类型
        if "data" in data and isinstance(data["data"], list):
            # 历史数据
            history_result = self.validate_history_data(data)
            result.merge(history_result)
        else:
            # 实时数据
            realtime_result = self.validate_realtime_data(data)
            result.merge(realtime_result)
        
        return result
    
    def validate_realtime_data(self, data: Dict[str, Any]) -> ValidationResult:
        """
        验证股票实时数据
        
        Args:
            data: 实时数据字典
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 验证必需字段
        required_result = self.validate_required_fields(data, self.realtime_required_fields)
        result.merge(required_result)
        
        if not result.is_valid and self.strict_mode:
            return result
        
        # 验证数据类型
        type_result = self.validate_data_types(data, self.realtime_type_mapping)
        result.merge(type_result)
        
        # 验证股票代码
        if "symbol" in data:
            symbol_result = self.validate_stock_code(data["symbol"])
            result.merge(symbol_result)
        
        # 验证价格数据
        price_fields = ["price", "open", "high", "low", "pre_close"]
        for field in price_fields:
            if field in data and data[field] is not None:
                price_result = self.validate_price_data(data[field], field)
                result.merge(price_result)
        
        # 验证涨跌幅范围
        if "change_pct" in data and data["change_pct"] is not None:
            change_pct = data["change_pct"]
            if isinstance(change_pct, (int, float)):
                # A股涨跌停限制通常是±10%或±20%
                if abs(change_pct) > 25:
                    if self.enable_warnings:
                        result.add_warning(f"涨跌幅异常: {change_pct}%")
        
        # 验证成交量
        if "volume" in data and data["volume"] is not None:
            volume = data["volume"]
            if isinstance(volume, (int, float)):
                if volume < 0:
                    result.add_error(f"成交量不能为负数: {volume}")
                elif volume == 0:
                    if self.enable_warnings:
                        result.add_warning("成交量为0，可能是停牌")
        
        # 验证成交额
        if "turnover" in data and data["turnover"] is not None:
            turnover = data["turnover"]
            if isinstance(turnover, (int, float)):
                if turnover < 0:
                    result.add_error(f"成交额不能为负数: {turnover}")
        
        # 验证时间戳
        if "timestamp" in data and data["timestamp"] is not None:
            timestamp_result = self._validate_timestamp(data["timestamp"])
            result.merge(timestamp_result)
        
        # 验证OHLC逻辑关系
        ohlc_result = self._validate_ohlc_logic(data)
        result.merge(ohlc_result)
        
        return result
    
    def validate_history_data(self, data: Dict[str, Any]) -> ValidationResult:
        """
        验证股票历史数据
        
        Args:
            data: 历史数据字典
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 验证必需字段
        required_result = self.validate_required_fields(data, self.history_required_fields)
        result.merge(required_result)
        
        if not result.is_valid and self.strict_mode:
            return result
        
        # 验证数据类型
        type_result = self.validate_data_types(data, self.history_type_mapping)
        result.merge(type_result)
        
        # 验证股票代码
        if "symbol" in data:
            symbol_result = self.validate_stock_code(data["symbol"])
            result.merge(symbol_result)
        
        # 验证数据计数
        if "data" in data and "count" in data:
            actual_count = len(data["data"]) if isinstance(data["data"], list) else 0
            declared_count = data["count"]
            
            if actual_count != declared_count:
                result.add_error(f"数据计数不匹配，声明: {declared_count}，实际: {actual_count}")
        
        # 验证历史数据项
        if "data" in data and isinstance(data["data"], list):
            for i, item in enumerate(data["data"]):
                item_result = self._validate_history_item(item, i)
                result.merge(item_result)
                
                # 在严格模式下，如果单项验证失败就停止
                if not item_result.is_valid and self.strict_mode:
                    break
        
        # 验证日期连续性
        if "data" in data and isinstance(data["data"], list) and len(data["data"]) > 1:
            date_result = self._validate_date_continuity(data["data"])
            result.merge(date_result)
        
        return result
    
    def _validate_history_item(self, item: Dict[str, Any], index: int) -> ValidationResult:
        """
        验证历史数据单项
        
        Args:
            item: 历史数据项
            index: 项目索引
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not isinstance(item, dict):
            result.add_error(f"第{index+1}项必须是字典类型")
            return result
        
        # 验证必需字段
        required_result = self.validate_required_fields(item, self.history_item_required_fields)
        for error in required_result.errors:
            result.add_error(f"第{index+1}项: {error}")
        
        # 验证数据类型
        type_result = self.validate_data_types(item, self.history_item_type_mapping)
        for error in type_result.errors:
            result.add_error(f"第{index+1}项: {error}")
        
        # 验证日期格式
        if "date" in item and item["date"] is not None:
            date_result = self.validate_date_format(item["date"], "date")
            for error in date_result.errors:
                result.add_error(f"第{index+1}项: {error}")
        
        # 验证OHLC数据
        ohlc_result = self._validate_ohlc_logic(item)
        for error in ohlc_result.errors:
            result.add_error(f"第{index+1}项: {error}")
        for warning in ohlc_result.warnings:
            result.add_warning(f"第{index+1}项: {warning}")
        
        # 验证价格数据
        price_fields = ["open", "high", "low", "close"]
        for field in price_fields:
            if field in item and item[field] is not None:
                price_result = self.validate_price_data(item[field], field)
                for error in price_result.errors:
                    result.add_error(f"第{index+1}项: {error}")
                for warning in price_result.warnings:
                    result.add_warning(f"第{index+1}项: {warning}")
        
        # 验证成交量
        if "volume" in item and item["volume"] is not None:
            volume = item["volume"]
            if isinstance(volume, (int, float)):
                if volume < 0:
                    result.add_error(f"第{index+1}项: 成交量不能为负数: {volume}")
        
        return result
    
    def _validate_ohlc_logic(self, data: Dict[str, Any]) -> ValidationResult:
        """
        验证OHLC逻辑关系
        
        Args:
            data: 包含OHLC数据的字典
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        # 获取OHLC值
        open_price = data.get("open")
        high_price = data.get("high")
        low_price = data.get("low")
        close_price = data.get("close")
        
        # 检查是否都存在且为数值
        prices = {"open": open_price, "high": high_price, "low": low_price, "close": close_price}
        valid_prices = {}
        
        for name, price in prices.items():
            if price is not None and isinstance(price, (int, float)):
                valid_prices[name] = price
        
        if len(valid_prices) < 4:
            return result  # 如果OHLC数据不完整，跳过逻辑验证
        
        open_val = valid_prices["open"]
        high_val = valid_prices["high"]
        low_val = valid_prices["low"]
        close_val = valid_prices["close"]
        
        # 验证最高价 >= 开盘价、收盘价
        if high_val < open_val:
            result.add_error(f"最高价 {high_val} 不能低于开盘价 {open_val}")
        if high_val < close_val:
            result.add_error(f"最高价 {high_val} 不能低于收盘价 {close_val}")
        
        # 验证最低价 <= 开盘价、收盘价
        if low_val > open_val:
            result.add_error(f"最低价 {low_val} 不能高于开盘价 {open_val}")
        if low_val > close_val:
            result.add_error(f"最低价 {low_val} 不能高于收盘价 {close_val}")
        
        # 验证最高价 >= 最低价
        if high_val < low_val:
            result.add_error(f"最高价 {high_val} 不能低于最低价 {low_val}")
        
        # 检查异常情况
        if high_val == low_val == open_val == close_val:
            if self.enable_warnings:
                result.add_warning(f"OHLC价格相同: {high_val}，可能是一字板或停牌")
        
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
            # 尝试解析ISO格式时间戳
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            
            # 检查时间是否合理（不能是未来时间）
            now = datetime.now()
            if dt > now + timedelta(hours=1):  # 允许1小时的时差
                result.add_error(f"时间戳不能是未来时间: {timestamp}")
            
            # 检查时间是否过于久远（超过30年）
            if dt < now - timedelta(days=30*365):
                if self.enable_warnings:
                    result.add_warning(f"时间戳过于久远: {timestamp}")
                    
        except ValueError:
            result.add_error(f"时间戳格式错误: {timestamp}")
        
        return result
    
    def _validate_date_continuity(self, data_list: List[Dict[str, Any]]) -> ValidationResult:
        """
        验证日期连续性
        
        Args:
            data_list: 历史数据列表
            
        Returns:
            验证结果
        """
        result = ValidationResult()
        
        if not self.enable_warnings:
            return result
        
        dates = []
        for item in data_list:
            if "date" in item and item["date"]:
                try:
                    date_obj = datetime.strptime(item["date"], "%Y-%m-%d").date()
                    dates.append(date_obj)
                except ValueError:
                    continue
        
        if len(dates) < 2:
            return result
        
        # 排序日期
        dates.sort()
        
        # 检查是否有重复日期
        if len(dates) != len(set(dates)):
            result.add_warning("存在重复日期")
        
        # 检查日期间隔
        large_gaps = []
        for i in range(1, len(dates)):
            gap = (dates[i] - dates[i-1]).days
            if gap > 7:  # 超过7天的间隔
                large_gaps.append((dates[i-1], dates[i], gap))
        
        if large_gaps:
            result.add_warning(f"存在较大日期间隔: {len(large_gaps)}处")
        
        return result
