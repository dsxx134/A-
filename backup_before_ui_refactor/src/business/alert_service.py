# -*- coding: utf-8 -*-
"""
预警服务模块
提供股票价格预警、技术指标预警等功能
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..data.sources import DataSourceManager
from ..core.exceptions import BusinessLogicError, DataError

logger = logging.getLogger(__name__)

class AlertType(Enum):
    """预警类型"""
    PRICE_ABOVE = "price_above"
    PRICE_BELOW = "price_below"
    CHANGE_PCT_ABOVE = "change_pct_above"
    CHANGE_PCT_BELOW = "change_pct_below"
    VOLUME_ABOVE = "volume_above"
    RSI_OVERBOUGHT = "rsi_overbought"
    RSI_OVERSOLD = "rsi_oversold"
    MACD_GOLDEN_CROSS = "macd_golden_cross"
    MACD_DEATH_CROSS = "macd_death_cross"

@dataclass
class AlertRule:
    """预警规则"""
    id: str
    symbol: str
    alert_type: AlertType
    threshold: float
    condition: str  # 'above', 'below', 'equal'
    enabled: bool = True
    created_time: datetime = None
    last_triggered: datetime = None
    
    def __post_init__(self):
        if self.created_time is None:
            self.created_time = datetime.now()

@dataclass
class AlertEvent:
    """预警事件"""
    rule_id: str
    symbol: str
    alert_type: AlertType
    current_value: float
    threshold: float
    message: str
    triggered_time: datetime = None
    
    def __post_init__(self):
        if self.triggered_time is None:
            self.triggered_time = datetime.now()

class AlertService:
    """预警服务类"""
    
    def __init__(self):
        """初始化预警服务"""
        self.data_manager = DataSourceManager()
        self.rules: Dict[str, AlertRule] = {}
        self.alert_history: List[AlertEvent] = []
        self.callbacks: List[Callable] = []
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def add_alert_rule(self, rule: AlertRule) -> str:
        """
        添加预警规则
        
        Args:
            rule: 预警规则
            
        Returns:
            规则ID
        """
        try:
            self.rules[rule.id] = rule
            self.logger.info(f"添加预警规则: {rule.id} - {rule.symbol} {rule.alert_type.value}")
            return rule.id
            
        except Exception as e:
            self.logger.error(f"添加预警规则失败: {e}")
            raise BusinessLogicError(f"添加预警规则失败: {e}", operation="add_alert_rule")
    
    def remove_alert_rule(self, rule_id: str) -> bool:
        """
        移除预警规则
        
        Args:
            rule_id: 规则ID
            
        Returns:
            是否成功移除
        """
        try:
            if rule_id in self.rules:
                del self.rules[rule_id]
                self.logger.info(f"移除预警规则: {rule_id}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"移除预警规则失败: {e}")
            return False
    
    def enable_rule(self, rule_id: str) -> bool:
        """启用预警规则"""
        if rule_id in self.rules:
            self.rules[rule_id].enabled = True
            return True
        return False
    
    def disable_rule(self, rule_id: str) -> bool:
        """禁用预警规则"""
        if rule_id in self.rules:
            self.rules[rule_id].enabled = False
            return True
        return False
    
    def get_rules(self, symbol: Optional[str] = None) -> List[AlertRule]:
        """
        获取预警规则
        
        Args:
            symbol: 股票代码，为空时返回所有规则
            
        Returns:
            预警规则列表
        """
        if symbol:
            return [rule for rule in self.rules.values() if rule.symbol == symbol]
        return list(self.rules.values())
    
    def check_alerts(self) -> List[AlertEvent]:
        """
        检查预警
        
        Returns:
            触发的预警事件列表
        """
        triggered_events = []
        
        try:
            # 按股票分组检查
            symbols = set(rule.symbol for rule in self.rules.values() if rule.enabled)
            
            for symbol in symbols:
                try:
                    # 获取股票数据
                    stock_data = self.data_manager.get_stock_data(symbol)
                    
                    if stock_data is None or stock_data.empty:
                        continue
                    
                    # 检查该股票的所有规则
                    symbol_rules = [rule for rule in self.rules.values() 
                                  if rule.symbol == symbol and rule.enabled]
                    
                    for rule in symbol_rules:
                        event = self._check_single_rule(rule, stock_data)
                        if event:
                            triggered_events.append(event)
                            self._trigger_alert(event)
                            
                except Exception as e:
                    self.logger.warning(f"检查股票{symbol}预警失败: {e}")
                    continue
            
            return triggered_events
            
        except Exception as e:
            self.logger.error(f"检查预警失败: {e}")
            return []
    
    def _check_single_rule(self, rule: AlertRule, data: pd.DataFrame) -> Optional[AlertEvent]:
        """检查单个规则"""
        if data.empty:
            return None
        
        latest = data.iloc[-1]
        current_value = None
        message = ""
        
        try:
            # 根据预警类型获取当前值
            if rule.alert_type == AlertType.PRICE_ABOVE:
                current_value = latest['close']
                if current_value > rule.threshold:
                    message = f"{rule.symbol} 价格 {current_value:.2f} 超过阈值 {rule.threshold:.2f}"
                    
            elif rule.alert_type == AlertType.PRICE_BELOW:
                current_value = latest['close']
                if current_value < rule.threshold:
                    message = f"{rule.symbol} 价格 {current_value:.2f} 低于阈值 {rule.threshold:.2f}"
                    
            elif rule.alert_type == AlertType.CHANGE_PCT_ABOVE:
                current_value = latest.get('change_pct', 0)
                if current_value > rule.threshold:
                    message = f"{rule.symbol} 涨幅 {current_value:.2f}% 超过阈值 {rule.threshold:.2f}%"
                    
            elif rule.alert_type == AlertType.CHANGE_PCT_BELOW:
                current_value = latest.get('change_pct', 0)
                if current_value < rule.threshold:
                    message = f"{rule.symbol} 跌幅 {abs(current_value):.2f}% 超过阈值 {abs(rule.threshold):.2f}%"
                    
            elif rule.alert_type == AlertType.VOLUME_ABOVE:
                current_value = latest.get('volume', 0)
                if current_value > rule.threshold:
                    message = f"{rule.symbol} 成交量 {current_value} 超过阈值 {rule.threshold}"
                    
            elif rule.alert_type == AlertType.RSI_OVERBOUGHT:
                current_value = latest.get('rsi', 50)
                if current_value > rule.threshold:
                    message = f"{rule.symbol} RSI {current_value:.2f} 超买，阈值 {rule.threshold}"
                    
            elif rule.alert_type == AlertType.RSI_OVERSOLD:
                current_value = latest.get('rsi', 50)
                if current_value < rule.threshold:
                    message = f"{rule.symbol} RSI {current_value:.2f} 超卖，阈值 {rule.threshold}"
            
            # 如果触发了预警
            if message and current_value is not None:
                # 检查是否在冷却期内
                if self._is_in_cooldown(rule):
                    return None
                
                # 更新规则的最后触发时间
                rule.last_triggered = datetime.now()
                
                # 创建预警事件
                event = AlertEvent(
                    rule_id=rule.id,
                    symbol=rule.symbol,
                    alert_type=rule.alert_type,
                    current_value=current_value,
                    threshold=rule.threshold,
                    message=message
                )
                
                return event
                
        except Exception as e:
            self.logger.warning(f"检查规则{rule.id}失败: {e}")
        
        return None
    
    def _is_in_cooldown(self, rule: AlertRule, cooldown_minutes: int = 30) -> bool:
        """检查是否在冷却期内"""
        if rule.last_triggered is None:
            return False
        
        cooldown_time = timedelta(minutes=cooldown_minutes)
        return datetime.now() - rule.last_triggered < cooldown_time
    
    def _trigger_alert(self, event: AlertEvent):
        """触发预警"""
        # 添加到历史记录
        self.alert_history.append(event)
        
        # 保持历史记录不超过1000条
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-1000:]
        
        # 调用回调函数
        for callback in self.callbacks:
            try:
                callback(event)
            except Exception as e:
                self.logger.warning(f"预警回调执行失败: {e}")
        
        self.logger.info(f"触发预警: {event.message}")
    
    def add_callback(self, callback: Callable[[AlertEvent], None]):
        """添加预警回调函数"""
        self.callbacks.append(callback)
    
    def get_alert_history(self, limit: int = 100) -> List[AlertEvent]:
        """
        获取预警历史
        
        Args:
            limit: 返回记录数限制
            
        Returns:
            预警历史列表
        """
        return self.alert_history[-limit:]
    
    def create_price_alert(self, symbol: str, price: float, above: bool = True) -> str:
        """
        创建价格预警
        
        Args:
            symbol: 股票代码
            price: 价格阈值
            above: True为价格超过时预警，False为价格低于时预警
            
        Returns:
            规则ID
        """
        rule_id = f"{symbol}_price_{'above' if above else 'below'}_{price}_{datetime.now().timestamp()}"
        
        rule = AlertRule(
            id=rule_id,
            symbol=symbol,
            alert_type=AlertType.PRICE_ABOVE if above else AlertType.PRICE_BELOW,
            threshold=price,
            condition='above' if above else 'below'
        )
        
        return self.add_alert_rule(rule)
    
    def create_change_alert(self, symbol: str, change_pct: float, above: bool = True) -> str:
        """
        创建涨跌幅预警
        
        Args:
            symbol: 股票代码
            change_pct: 涨跌幅阈值（百分比）
            above: True为涨幅超过时预警，False为跌幅超过时预警
            
        Returns:
            规则ID
        """
        rule_id = f"{symbol}_change_{'above' if above else 'below'}_{change_pct}_{datetime.now().timestamp()}"
        
        rule = AlertRule(
            id=rule_id,
            symbol=symbol,
            alert_type=AlertType.CHANGE_PCT_ABOVE if above else AlertType.CHANGE_PCT_BELOW,
            threshold=change_pct,
            condition='above' if above else 'below'
        )
        
        return self.add_alert_rule(rule)
