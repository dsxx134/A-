# -*- coding: utf-8 -*-
"""
历史回测引擎 - 提供完整的策略回测功能
包括数据加载、信号处理、仓位管理、风险控制等核心功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import copy

logger = logging.getLogger(__name__)

class OrderType(Enum):
    """订单类型"""
    MARKET = "market"        # 市价单
    LIMIT = "limit"          # 限价单
    STOP = "stop"            # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单

class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"      # 待成交
    FILLED = "filled"        # 已成交
    CANCELLED = "cancelled"  # 已取消
    REJECTED = "rejected"    # 已拒绝

class PositionSide(Enum):
    """仓位方向"""
    LONG = "long"           # 多头
    SHORT = "short"         # 空头
    FLAT = "flat"           # 空仓

@dataclass
class Order:
    """订单"""
    id: str
    symbol: str
    side: OrderSide
    type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    created_time: datetime = field(default_factory=datetime.now)
    filled_time: Optional[datetime] = None
    filled_price: Optional[float] = None
    filled_quantity: float = 0.0
    commission: float = 0.0
    slippage: float = 0.0

@dataclass
class Position:
    """仓位"""
    symbol: str
    side: PositionSide = PositionSide.FLAT
    quantity: float = 0.0
    avg_price: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    total_commission: float = 0.0
    entry_time: Optional[datetime] = None
    last_update_time: datetime = field(default_factory=datetime.now)

@dataclass
class Trade:
    """交易记录"""
    id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    commission: float
    timestamp: datetime
    pnl: float = 0.0
    order_id: str = ""

@dataclass
class Portfolio:
    """投资组合"""
    initial_capital: float
    current_capital: float
    available_capital: float
    total_value: float
    positions: Dict[str, Position] = field(default_factory=dict)
    cash: float = 0.0
    total_commission: float = 0.0
    total_pnl: float = 0.0
    max_drawdown: float = 0.0
    peak_value: float = 0.0

@dataclass
class BacktestConfig:
    """回测配置"""
    initial_capital: float = 100000.0
    commission_rate: float = 0.0003  # 手续费率
    slippage_rate: float = 0.001     # 滑点率
    min_commission: float = 5.0      # 最小手续费
    max_position_size: float = 0.95  # 最大仓位比例
    enable_short_selling: bool = False  # 是否允许做空
    margin_rate: float = 1.0         # 保证金比例
    interest_rate: float = 0.0       # 利息率
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class SignalGenerator:
    """信号生成器基类"""
    
    def __init__(self, name: str):
        """
        初始化信号生成器
        
        Args:
            name: 信号生成器名称
        """
        self.name = name
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        生成交易信号
        
        Args:
            data: 市场数据
            
        Returns:
            信号序列 (1: 买入, -1: 卖出, 0: 持有)
        """
        raise NotImplementedError("子类必须实现generate_signals方法")

class RiskManager:
    """风险管理器"""
    
    def __init__(self, config: BacktestConfig):
        """
        初始化风险管理器
        
        Args:
            config: 回测配置
        """
        self.config = config
        self.max_position_value = config.initial_capital * config.max_position_size
    
    def check_order_risk(self, order: Order, portfolio: Portfolio, current_price: float) -> Tuple[bool, str]:
        """
        检查订单风险
        
        Args:
            order: 订单
            portfolio: 投资组合
            current_price: 当前价格
            
        Returns:
            (是否通过风险检查, 风险信息)
        """
        # 检查可用资金
        order_value = order.quantity * (order.price or current_price)
        
        if order.side == OrderSide.BUY:
            if order_value > portfolio.available_capital:
                return False, "可用资金不足"
            
            # 检查最大仓位限制
            if order_value > self.max_position_value:
                return False, "超过最大仓位限制"
        
        elif order.side == OrderSide.SELL:
            # 检查是否有足够的持仓
            position = portfolio.positions.get(order.symbol)
            if not position or position.quantity < order.quantity:
                if not self.config.enable_short_selling:
                    return False, "持仓不足且不允许做空"
        
        return True, ""
    
    def calculate_position_size(self, signal_strength: float, portfolio: Portfolio, current_price: float) -> float:
        """
        计算仓位大小
        
        Args:
            signal_strength: 信号强度 (0-1)
            portfolio: 投资组合
            current_price: 当前价格
            
        Returns:
            建议仓位大小
        """
        # 基于信号强度和可用资金计算仓位
        max_investment = portfolio.available_capital * self.config.max_position_size
        suggested_investment = max_investment * signal_strength
        
        # 计算股数（向下取整到100的倍数，A股最小交易单位）
        shares = int(suggested_investment / current_price / 100) * 100
        
        return max(0, shares)

class BacktestingEngine:
    """回测引擎"""
    
    def __init__(self, config: BacktestConfig):
        """
        初始化回测引擎
        
        Args:
            config: 回测配置
        """
        self.config = config
        self.risk_manager = RiskManager(config)
        
        # 初始化投资组合
        self.portfolio = Portfolio(
            initial_capital=config.initial_capital,
            current_capital=config.initial_capital,
            available_capital=config.initial_capital,
            total_value=config.initial_capital,
            cash=config.initial_capital,
            peak_value=config.initial_capital
        )
        
        # 交易记录
        self.orders: List[Order] = []
        self.trades: List[Trade] = []
        self.portfolio_history: List[Portfolio] = []
        
        # 信号生成器
        self.signal_generators: List[SignalGenerator] = []
        
        # 当前时间和数据
        self.current_time: Optional[datetime] = None
        self.current_data: Optional[pd.DataFrame] = None
        
        logger.info("回测引擎初始化完成")
    
    def add_signal_generator(self, generator: SignalGenerator):
        """
        添加信号生成器
        
        Args:
            generator: 信号生成器
        """
        self.signal_generators.append(generator)
        logger.info(f"添加信号生成器: {generator.name}")
    
    def load_data(self, data: pd.DataFrame) -> bool:
        """
        加载回测数据
        
        Args:
            data: 市场数据
            
        Returns:
            是否加载成功
        """
        try:
            # 数据验证
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            missing_columns = [col for col in required_columns if col not in data.columns]
            
            if missing_columns:
                logger.error(f"数据缺少必需列: {missing_columns}")
                return False
            
            # 确保数据按时间排序
            if 'date' in data.columns:
                data = data.sort_values('date')
            elif data.index.name == 'date' or isinstance(data.index, pd.DatetimeIndex):
                data = data.sort_index()
            
            # 过滤日期范围
            if self.config.start_date:
                data = data[data.index >= self.config.start_date]
            if self.config.end_date:
                data = data[data.index <= self.config.end_date]
            
            self.current_data = data
            logger.info(f"成功加载 {len(data)} 条数据记录")
            return True
            
        except Exception as e:
            logger.error(f"数据加载失败: {e}")
            return False
    
    def create_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Optional[Order]:
        """
        创建订单
        
        Args:
            symbol: 股票代码
            side: 订单方向
            quantity: 数量
            order_type: 订单类型
            price: 价格（限价单）
            stop_price: 止损价格
            
        Returns:
            创建的订单或None
        """
        if quantity <= 0:
            logger.warning("订单数量必须大于0")
            return None
        
        order = Order(
            id=f"order_{len(self.orders) + 1}_{int(datetime.now().timestamp())}",
            symbol=symbol,
            side=side,
            type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            created_time=self.current_time or datetime.now()
        )
        
        return order
    
    def execute_order(self, order: Order, current_price: float) -> bool:
        """
        执行订单
        
        Args:
            order: 订单
            current_price: 当前价格
            
        Returns:
            是否执行成功
        """
        # 风险检查
        risk_passed, risk_msg = self.risk_manager.check_order_risk(order, self.portfolio, current_price)
        if not risk_passed:
            order.status = OrderStatus.REJECTED
            logger.warning(f"订单被拒绝: {risk_msg}")
            return False
        
        # 计算成交价格
        if order.type == OrderType.MARKET:
            fill_price = current_price
        elif order.type == OrderType.LIMIT:
            if order.side == OrderSide.BUY and current_price <= order.price:
                fill_price = order.price
            elif order.side == OrderSide.SELL and current_price >= order.price:
                fill_price = order.price
            else:
                return False  # 限价单未触发
        else:
            fill_price = current_price
        
        # 计算滑点
        slippage = fill_price * self.config.slippage_rate
        if order.side == OrderSide.BUY:
            fill_price += slippage
        else:
            fill_price -= slippage
        
        # 计算手续费
        commission = max(
            fill_price * order.quantity * self.config.commission_rate,
            self.config.min_commission
        )
        
        # 更新订单状态
        order.status = OrderStatus.FILLED
        order.filled_time = self.current_time
        order.filled_price = fill_price
        order.filled_quantity = order.quantity
        order.commission = commission
        order.slippage = slippage
        
        # 更新仓位
        self._update_position(order)
        
        # 创建交易记录
        trade = Trade(
            id=f"trade_{len(self.trades) + 1}",
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=fill_price,
            commission=commission,
            timestamp=self.current_time or datetime.now(),
            order_id=order.id
        )
        
        self.trades.append(trade)
        logger.debug(f"订单执行成功: {order.symbol} {order.side.value} {order.quantity}@{fill_price:.2f}")

        return True

    def _update_position(self, order: Order):
        """
        更新仓位

        Args:
            order: 已成交订单
        """
        symbol = order.symbol

        # 获取或创建仓位
        if symbol not in self.portfolio.positions:
            self.portfolio.positions[symbol] = Position(symbol=symbol)

        position = self.portfolio.positions[symbol]

        if order.side == OrderSide.BUY:
            # 买入操作
            if position.side == PositionSide.FLAT:
                # 开多仓
                position.side = PositionSide.LONG
                position.quantity = order.filled_quantity
                position.avg_price = order.filled_price
                position.entry_time = order.filled_time
            elif position.side == PositionSide.LONG:
                # 加多仓
                total_cost = position.quantity * position.avg_price + order.filled_quantity * order.filled_price
                position.quantity += order.filled_quantity
                position.avg_price = total_cost / position.quantity
            elif position.side == PositionSide.SHORT:
                # 平空仓
                if order.filled_quantity >= position.quantity:
                    # 完全平仓或反向开仓
                    remaining_qty = order.filled_quantity - position.quantity
                    position.realized_pnl += (position.avg_price - order.filled_price) * position.quantity

                    if remaining_qty > 0:
                        # 反向开多仓
                        position.side = PositionSide.LONG
                        position.quantity = remaining_qty
                        position.avg_price = order.filled_price
                        position.entry_time = order.filled_time
                    else:
                        # 完全平仓
                        position.side = PositionSide.FLAT
                        position.quantity = 0
                        position.avg_price = 0
                else:
                    # 部分平仓
                    position.realized_pnl += (position.avg_price - order.filled_price) * order.filled_quantity
                    position.quantity -= order.filled_quantity

            # 更新资金
            cost = order.filled_quantity * order.filled_price + order.commission
            self.portfolio.available_capital -= cost
            self.portfolio.cash -= cost

        elif order.side == OrderSide.SELL:
            # 卖出操作
            if position.side == PositionSide.FLAT:
                if self.config.enable_short_selling:
                    # 开空仓
                    position.side = PositionSide.SHORT
                    position.quantity = order.filled_quantity
                    position.avg_price = order.filled_price
                    position.entry_time = order.filled_time
            elif position.side == PositionSide.LONG:
                # 平多仓
                if order.filled_quantity >= position.quantity:
                    # 完全平仓或反向开仓
                    remaining_qty = order.filled_quantity - position.quantity
                    position.realized_pnl += (order.filled_price - position.avg_price) * position.quantity

                    if remaining_qty > 0 and self.config.enable_short_selling:
                        # 反向开空仓
                        position.side = PositionSide.SHORT
                        position.quantity = remaining_qty
                        position.avg_price = order.filled_price
                        position.entry_time = order.filled_time
                    else:
                        # 完全平仓
                        position.side = PositionSide.FLAT
                        position.quantity = 0
                        position.avg_price = 0
                else:
                    # 部分平仓
                    position.realized_pnl += (order.filled_price - position.avg_price) * order.filled_quantity
                    position.quantity -= order.filled_quantity
            elif position.side == PositionSide.SHORT:
                # 加空仓
                total_cost = position.quantity * position.avg_price + order.filled_quantity * order.filled_price
                position.quantity += order.filled_quantity
                position.avg_price = total_cost / position.quantity

            # 更新资金
            proceeds = order.filled_quantity * order.filled_price - order.commission
            self.portfolio.available_capital += proceeds
            self.portfolio.cash += proceeds

        # 更新仓位总手续费
        position.total_commission += order.commission
        position.last_update_time = order.filled_time

        # 更新投资组合总手续费
        self.portfolio.total_commission += order.commission

    def update_portfolio_value(self, current_prices: Dict[str, float]):
        """
        更新投资组合价值

        Args:
            current_prices: 当前价格字典
        """
        total_market_value = 0
        total_unrealized_pnl = 0

        for symbol, position in self.portfolio.positions.items():
            if position.side != PositionSide.FLAT and symbol in current_prices:
                current_price = current_prices[symbol]

                # 计算市值
                position.market_value = position.quantity * current_price
                total_market_value += position.market_value

                # 计算未实现盈亏
                if position.side == PositionSide.LONG:
                    position.unrealized_pnl = (current_price - position.avg_price) * position.quantity
                elif position.side == PositionSide.SHORT:
                    position.unrealized_pnl = (position.avg_price - current_price) * position.quantity

                total_unrealized_pnl += position.unrealized_pnl

        # 更新投资组合总值
        self.portfolio.total_value = self.portfolio.cash + total_market_value
        self.portfolio.total_pnl = sum(pos.realized_pnl for pos in self.portfolio.positions.values()) + total_unrealized_pnl

        # 更新最大回撤
        if self.portfolio.total_value > self.portfolio.peak_value:
            self.portfolio.peak_value = self.portfolio.total_value

        current_drawdown = (self.portfolio.peak_value - self.portfolio.total_value) / self.portfolio.peak_value
        self.portfolio.max_drawdown = max(self.portfolio.max_drawdown, current_drawdown)

    def run_backtest(self, symbol: str = "default") -> Dict[str, Any]:
        """
        运行回测

        Args:
            symbol: 股票代码

        Returns:
            回测结果
        """
        if self.current_data is None:
            logger.error("未加载数据，无法运行回测")
            return {}

        if not self.signal_generators:
            logger.error("未添加信号生成器，无法运行回测")
            return {}

        logger.info("开始运行回测...")

        # 重置状态
        self.orders.clear()
        self.trades.clear()
        self.portfolio_history.clear()

        # 重置投资组合
        self.portfolio = Portfolio(
            initial_capital=self.config.initial_capital,
            current_capital=self.config.initial_capital,
            available_capital=self.config.initial_capital,
            total_value=self.config.initial_capital,
            cash=self.config.initial_capital,
            peak_value=self.config.initial_capital
        )

        # 生成所有信号
        all_signals = {}
        for generator in self.signal_generators:
            try:
                signals = generator.generate_signals(self.current_data)
                all_signals[generator.name] = signals
            except Exception as e:
                logger.error(f"信号生成失败 {generator.name}: {e}")
                continue

        if not all_signals:
            logger.error("没有成功生成任何信号")
            return {}

        # 合并信号（简单平均）
        combined_signals = pd.Series(0, index=self.current_data.index)
        for signals in all_signals.values():
            combined_signals += signals
        combined_signals /= len(all_signals)

        # 逐日回测
        for i, (date, row) in enumerate(self.current_data.iterrows()):
            self.current_time = date if isinstance(date, datetime) else pd.to_datetime(date)
            current_price = row['close']

            # 获取当前信号
            if i < len(combined_signals):
                signal = combined_signals.iloc[i]
            else:
                signal = 0

            # 处理信号
            if abs(signal) > 0.1:  # 信号阈值
                self._process_signal(symbol, signal, current_price)

            # 更新投资组合价值
            self.update_portfolio_value({symbol: current_price})

            # 记录投资组合历史
            self.portfolio_history.append(copy.deepcopy(self.portfolio))

        # 计算回测结果
        result = self._calculate_backtest_results()

        logger.info(f"回测完成，总收益率: {result.get('total_return', 0):.2%}")
        return result

    def _process_signal(self, symbol: str, signal: float, current_price: float):
        """
        处理交易信号

        Args:
            symbol: 股票代码
            signal: 信号强度 (-1到1)
            current_price: 当前价格
        """
        current_position = self.portfolio.positions.get(symbol, Position(symbol=symbol))

        if signal > 0.1:  # 买入信号
            if current_position.side != PositionSide.LONG:
                # 计算仓位大小
                position_size = self.risk_manager.calculate_position_size(
                    abs(signal), self.portfolio, current_price
                )

                if position_size > 0:
                    order = self.create_order(symbol, OrderSide.BUY, position_size)
                    if order:
                        self.orders.append(order)
                        self.execute_order(order, current_price)

        elif signal < -0.1:  # 卖出信号
            if current_position.side == PositionSide.LONG and current_position.quantity > 0:
                # 平仓
                order = self.create_order(symbol, OrderSide.SELL, current_position.quantity)
                if order:
                    self.orders.append(order)
                    self.execute_order(order, current_price)

    def _calculate_backtest_results(self) -> Dict[str, Any]:
        """
        计算回测结果

        Returns:
            回测结果字典
        """
        if not self.portfolio_history:
            return {}

        # 提取价值序列
        values = [p.total_value for p in self.portfolio_history]
        dates = [p.last_update_time for p in self.portfolio_history]

        # 计算收益率
        total_return = (values[-1] - values[0]) / values[0]

        # 计算年化收益率
        days = (dates[-1] - dates[0]).days
        annual_return = (1 + total_return) ** (365 / max(days, 1)) - 1 if days > 0 else 0

        # 计算夏普比率
        daily_returns = pd.Series(values).pct_change().dropna()
        sharpe_ratio = daily_returns.mean() / daily_returns.std() * np.sqrt(252) if daily_returns.std() > 0 else 0

        # 计算最大回撤
        peak = pd.Series(values).expanding().max()
        drawdown = (pd.Series(values) - peak) / peak
        max_drawdown = drawdown.min()

        # 计算胜率
        winning_trades = [t for t in self.trades if t.pnl > 0]
        win_rate = len(winning_trades) / len(self.trades) if self.trades else 0

        return {
            "total_return": total_return,
            "annual_return": annual_return,
            "sharpe_ratio": sharpe_ratio,
            "max_drawdown": abs(max_drawdown),
            "win_rate": win_rate,
            "total_trades": len(self.trades),
            "total_commission": self.portfolio.total_commission,
            "final_value": values[-1],
            "portfolio_history": self.portfolio_history,
            "trades": self.trades,
            "orders": self.orders
        }
