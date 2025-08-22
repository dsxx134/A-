# -*- coding: utf-8 -*-
"""
实时行情监控 - 增强版实时股票监控功能
支持多股票同时监控、价格预警、涨跌幅排序等功能
"""

import logging
import asyncio
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading

from ..data.sources import DataSourceManager
from ..core.exceptions import DataError, ServiceDegradationError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

class AlertType(Enum):
    """预警类型"""
    PRICE_UP = "price_up"           # 价格上涨
    PRICE_DOWN = "price_down"       # 价格下跌
    VOLUME_HIGH = "volume_high"     # 成交量放大
    CHANGE_LIMIT = "change_limit"   # 涨跌停
    UNUSUAL_ACTIVITY = "unusual_activity"  # 异常活动

@dataclass
class AlertRule:
    """预警规则"""
    symbol: str
    alert_type: AlertType
    threshold: float
    enabled: bool = True
    description: str = ""
    created_time: datetime = field(default_factory=datetime.now)
    triggered_count: int = 0
    last_triggered: Optional[datetime] = None

@dataclass
class StockAlert:
    """股票预警"""
    symbol: str
    name: str
    alert_type: AlertType
    message: str
    current_value: float
    threshold: float
    timestamp: datetime = field(default_factory=datetime.now)
    severity: str = "normal"  # normal, warning, critical

@dataclass
class MonitoringStock:
    """监控股票"""
    symbol: str
    name: str = ""
    current_price: float = 0.0
    change: float = 0.0
    change_pct: float = 0.0
    volume: int = 0
    turnover: float = 0.0
    last_update: Optional[datetime] = None
    alert_rules: List[AlertRule] = field(default_factory=list)
    is_active: bool = True

class RealtimeMonitor:
    """实时行情监控器"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化实时监控器
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 监控配置
        self.update_interval = self.config.get("update_interval", 5)  # 更新间隔（秒）
        self.max_stocks = self.config.get("max_stocks", 50)  # 最大监控股票数
        self.alert_cooldown = self.config.get("alert_cooldown", 60)  # 预警冷却时间（秒）
        
        # 监控数据
        self.monitoring_stocks: Dict[str, MonitoringStock] = {}
        self.alert_history: List[StockAlert] = []
        self.alert_callbacks: List[Callable[[StockAlert], None]] = []
        
        # 运行状态
        self.is_running = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.last_update_time: Optional[datetime] = None
        
        # 统计信息
        self.update_count = 0
        self.error_count = 0
        self.alert_count = 0
    
    def add_stock(self, symbol: str, alert_rules: Optional[List[AlertRule]] = None) -> bool:
        """
        添加监控股票
        
        Args:
            symbol: 股票代码
            alert_rules: 预警规则列表
            
        Returns:
            是否添加成功
        """
        try:
            if len(self.monitoring_stocks) >= self.max_stocks:
                logger.warning(f"监控股票数量已达上限: {self.max_stocks}")
                return False
            
            if symbol in self.monitoring_stocks:
                logger.info(f"股票已在监控列表中: {symbol}")
                return True
            
            # 获取股票基本信息
            stock_data = self.data_source_manager.get_stock_realtime(symbol)
            if not stock_data:
                logger.error(f"无法获取股票信息: {symbol}")
                return False
            
            # 创建监控股票对象
            monitoring_stock = MonitoringStock(
                symbol=symbol,
                name=stock_data.get("name", ""),
                current_price=stock_data.get("price", 0.0),
                change=stock_data.get("change", 0.0),
                change_pct=stock_data.get("change_pct", 0.0),
                volume=stock_data.get("volume", 0),
                turnover=stock_data.get("turnover", 0.0),
                last_update=datetime.now(),
                alert_rules=alert_rules or []
            )
            
            self.monitoring_stocks[symbol] = monitoring_stock
            logger.info(f"添加监控股票成功: {symbol} - {monitoring_stock.name}")
            
            return True
            
        except Exception as e:
            logger.error(f"添加监控股票失败 {symbol}: {e}")
            return False
    
    def remove_stock(self, symbol: str) -> bool:
        """
        移除监控股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            是否移除成功
        """
        if symbol in self.monitoring_stocks:
            del self.monitoring_stocks[symbol]
            logger.info(f"移除监控股票: {symbol}")
            return True
        else:
            logger.warning(f"股票不在监控列表中: {symbol}")
            return False
    
    def add_alert_rule(self, symbol: str, alert_rule: AlertRule) -> bool:
        """
        添加预警规则
        
        Args:
            symbol: 股票代码
            alert_rule: 预警规则
            
        Returns:
            是否添加成功
        """
        if symbol not in self.monitoring_stocks:
            logger.error(f"股票不在监控列表中: {symbol}")
            return False
        
        self.monitoring_stocks[symbol].alert_rules.append(alert_rule)
        logger.info(f"添加预警规则: {symbol} - {alert_rule.alert_type.value}")
        return True
    
    def add_alert_callback(self, callback: Callable[[StockAlert], None]):
        """
        添加预警回调函数
        
        Args:
            callback: 回调函数
        """
        self.alert_callbacks.append(callback)
    
    @degradation_guard(degradation_manager=None, feature="real_time_data")
    def update_all_stocks(self) -> Dict[str, Any]:
        """
        更新所有监控股票数据
        
        Returns:
            更新结果统计
        """
        if not self.monitoring_stocks:
            return {"updated": 0, "errors": 0, "alerts": 0}
        
        updated_count = 0
        error_count = 0
        alert_count = 0
        
        for symbol, stock in self.monitoring_stocks.items():
            if not stock.is_active:
                continue
            
            try:
                # 获取最新数据
                stock_data = self.data_source_manager.get_stock_realtime(symbol)
                if not stock_data:
                    error_count += 1
                    continue
                
                # 更新股票数据
                old_price = stock.current_price
                stock.current_price = stock_data.get("price", 0.0)
                stock.change = stock_data.get("change", 0.0)
                stock.change_pct = stock_data.get("change_pct", 0.0)
                stock.volume = stock_data.get("volume", 0)
                stock.turnover = stock_data.get("turnover", 0.0)
                stock.last_update = datetime.now()
                
                # 检查预警规则
                alerts = self._check_alert_rules(stock, old_price)
                alert_count += len(alerts)
                
                # 触发预警回调
                for alert in alerts:
                    self._trigger_alert(alert)
                
                updated_count += 1
                
            except Exception as e:
                logger.error(f"更新股票数据失败 {symbol}: {e}")
                error_count += 1
        
        # 更新统计信息
        self.update_count += 1
        self.error_count += error_count
        self.alert_count += alert_count
        self.last_update_time = datetime.now()
        
        return {
            "updated": updated_count,
            "errors": error_count,
            "alerts": alert_count,
            "timestamp": self.last_update_time.isoformat()
        }
    
    def _check_alert_rules(self, stock: MonitoringStock, old_price: float) -> List[StockAlert]:
        """
        检查预警规则
        
        Args:
            stock: 监控股票
            old_price: 旧价格
            
        Returns:
            触发的预警列表
        """
        alerts = []
        current_time = datetime.now()
        
        for rule in stock.alert_rules:
            if not rule.enabled:
                continue
            
            # 检查冷却时间
            if (rule.last_triggered and 
                (current_time - rule.last_triggered).total_seconds() < self.alert_cooldown):
                continue
            
            alert = None
            
            if rule.alert_type == AlertType.PRICE_UP:
                if stock.current_price >= rule.threshold:
                    alert = StockAlert(
                        symbol=stock.symbol,
                        name=stock.name,
                        alert_type=rule.alert_type,
                        message=f"价格突破上限: {stock.current_price:.2f} >= {rule.threshold:.2f}",
                        current_value=stock.current_price,
                        threshold=rule.threshold,
                        severity="warning"
                    )
            
            elif rule.alert_type == AlertType.PRICE_DOWN:
                if stock.current_price <= rule.threshold:
                    alert = StockAlert(
                        symbol=stock.symbol,
                        name=stock.name,
                        alert_type=rule.alert_type,
                        message=f"价格跌破下限: {stock.current_price:.2f} <= {rule.threshold:.2f}",
                        current_value=stock.current_price,
                        threshold=rule.threshold,
                        severity="warning"
                    )
            
            elif rule.alert_type == AlertType.VOLUME_HIGH:
                # 假设rule.threshold是成交量倍数
                if stock.volume >= rule.threshold:
                    alert = StockAlert(
                        symbol=stock.symbol,
                        name=stock.name,
                        alert_type=rule.alert_type,
                        message=f"成交量放大: {stock.volume:,} >= {rule.threshold:,.0f}",
                        current_value=stock.volume,
                        threshold=rule.threshold,
                        severity="normal"
                    )
            
            elif rule.alert_type == AlertType.CHANGE_LIMIT:
                if abs(stock.change_pct) >= rule.threshold:
                    severity = "critical" if abs(stock.change_pct) >= 9.5 else "warning"
                    alert = StockAlert(
                        symbol=stock.symbol,
                        name=stock.name,
                        alert_type=rule.alert_type,
                        message=f"涨跌幅异常: {stock.change_pct:.2f}%",
                        current_value=abs(stock.change_pct),
                        threshold=rule.threshold,
                        severity=severity
                    )
            
            if alert:
                alerts.append(alert)
                rule.triggered_count += 1
                rule.last_triggered = current_time
        
        return alerts
    
    def _trigger_alert(self, alert: StockAlert):
        """
        触发预警
        
        Args:
            alert: 预警对象
        """
        # 添加到历史记录
        self.alert_history.append(alert)
        
        # 保持历史记录数量限制
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-500:]
        
        # 调用回调函数
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"预警回调执行失败: {e}")
        
        logger.info(f"触发预警: {alert.symbol} - {alert.message}")
    
    def start_monitoring(self):
        """开始监控"""
        if self.is_running:
            logger.warning("监控已在运行中")
            return
        
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("实时监控已启动")
    
    def stop_monitoring(self):
        """停止监控"""
        self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("实时监控已停止")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.is_running:
            try:
                self.update_all_stocks()
                time.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"监控循环错误: {e}")
                time.sleep(self.update_interval)
    
    def get_monitoring_stocks(self, sort_by: str = "change_pct") -> List[Dict[str, Any]]:
        """
        获取监控股票列表
        
        Args:
            sort_by: 排序字段 (change_pct, volume, turnover, price)
            
        Returns:
            排序后的股票列表
        """
        stocks_data = []
        
        for stock in self.monitoring_stocks.values():
            if not stock.is_active:
                continue
                
            stocks_data.append({
                "symbol": stock.symbol,
                "name": stock.name,
                "price": stock.current_price,
                "change": stock.change,
                "change_pct": stock.change_pct,
                "volume": stock.volume,
                "turnover": stock.turnover,
                "last_update": stock.last_update.isoformat() if stock.last_update else None,
                "alert_count": len(stock.alert_rules)
            })
        
        # 排序
        reverse = sort_by in ["change_pct", "volume", "turnover", "price"]
        try:
            stocks_data.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)
        except (TypeError, KeyError):
            logger.warning(f"无效的排序字段: {sort_by}")
        
        return stocks_data
    
    def get_recent_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取最近的预警记录
        
        Args:
            limit: 返回数量限制
            
        Returns:
            预警记录列表
        """
        recent_alerts = sorted(
            self.alert_history,
            key=lambda x: x.timestamp,
            reverse=True
        )[:limit]
        
        return [
            {
                "symbol": alert.symbol,
                "name": alert.name,
                "alert_type": alert.alert_type.value,
                "message": alert.message,
                "current_value": alert.current_value,
                "threshold": alert.threshold,
                "severity": alert.severity,
                "timestamp": alert.timestamp.isoformat()
            }
            for alert in recent_alerts
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取监控统计信息
        
        Returns:
            统计信息字典
        """
        active_stocks = sum(1 for stock in self.monitoring_stocks.values() if stock.is_active)
        total_rules = sum(len(stock.alert_rules) for stock in self.monitoring_stocks.values())
        
        return {
            "total_stocks": len(self.monitoring_stocks),
            "active_stocks": active_stocks,
            "total_alert_rules": total_rules,
            "update_count": self.update_count,
            "error_count": self.error_count,
            "alert_count": self.alert_count,
            "last_update": self.last_update_time.isoformat() if self.last_update_time else None,
            "is_running": self.is_running,
            "update_interval": self.update_interval
        }
