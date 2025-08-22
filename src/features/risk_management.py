# -*- coding: utf-8 -*-
"""
风险管理模块 - 提供完整的风险控制功能
包括止损止盈、仓位控制、风险指标计算、回撤控制等
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import math

logger = logging.getLogger(__name__)

class RiskLevel(Enum):
    """风险等级"""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

class StopLossType(Enum):
    """止损类型"""
    FIXED_AMOUNT = "fixed_amount"      # 固定金额止损
    FIXED_PERCENT = "fixed_percent"    # 固定百分比止损
    ATR_BASED = "atr_based"           # 基于ATR的止损
    TRAILING = "trailing"             # 移动止损
    VOLATILITY_BASED = "volatility_based"  # 基于波动率的止损

class TakeProfitType(Enum):
    """止盈类型"""
    FIXED_AMOUNT = "fixed_amount"      # 固定金额止盈
    FIXED_PERCENT = "fixed_percent"    # 固定百分比止盈
    ATR_BASED = "atr_based"           # 基于ATR的止盈
    TRAILING = "trailing"             # 移动止盈
    RISK_REWARD_RATIO = "risk_reward_ratio"  # 风险收益比止盈

@dataclass
class RiskMetrics:
    """风险指标"""
    var_95: float = 0.0              # 95%置信度VaR
    var_99: float = 0.0              # 99%置信度VaR
    cvar_95: float = 0.0             # 95%置信度CVaR
    max_drawdown: float = 0.0        # 最大回撤
    current_drawdown: float = 0.0    # 当前回撤
    volatility: float = 0.0          # 波动率
    sharpe_ratio: float = 0.0        # 夏普比率
    sortino_ratio: float = 0.0       # 索提诺比率
    calmar_ratio: float = 0.0        # 卡玛比率
    beta: float = 0.0                # 贝塔系数
    tracking_error: float = 0.0      # 跟踪误差

@dataclass
class PositionRisk:
    """仓位风险"""
    symbol: str
    current_price: float
    position_size: float
    position_value: float
    unrealized_pnl: float
    risk_amount: float               # 风险金额
    risk_percent: float              # 风险百分比
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    var_contribution: float = 0.0    # VaR贡献

@dataclass
class RiskConfig:
    """风险配置"""
    max_position_size: float = 0.2          # 最大单仓位比例
    max_total_risk: float = 0.02            # 最大总风险比例
    max_drawdown_limit: float = 0.15        # 最大回撤限制
    max_correlation: float = 0.7            # 最大相关性
    var_confidence: float = 0.95            # VaR置信度
    lookback_period: int = 252              # 回望期（交易日）
    rebalance_frequency: int = 5            # 再平衡频率（天）
    
    # 止损配置
    default_stop_loss_type: StopLossType = StopLossType.FIXED_PERCENT
    default_stop_loss_value: float = 0.05   # 默认止损5%
    
    # 止盈配置
    default_take_profit_type: TakeProfitType = TakeProfitType.RISK_REWARD_RATIO
    default_take_profit_value: float = 2.0  # 默认风险收益比2:1

class AdvancedRiskManager:
    """高级风险管理器"""
    
    def __init__(self, config: RiskConfig):
        """
        初始化风险管理器
        
        Args:
            config: 风险配置
        """
        self.config = config
        self.portfolio_history: List[Dict[str, Any]] = []
        self.risk_metrics_history: List[RiskMetrics] = []
        self.position_risks: Dict[str, PositionRisk] = {}
        
        logger.info("高级风险管理器初始化完成")
    
    def calculate_position_size(
        self,
        symbol: str,
        entry_price: float,
        stop_loss_price: float,
        portfolio_value: float,
        risk_per_trade: float = 0.02
    ) -> float:
        """
        计算仓位大小
        
        Args:
            symbol: 股票代码
            entry_price: 入场价格
            stop_loss_price: 止损价格
            portfolio_value: 投资组合价值
            risk_per_trade: 每笔交易风险比例
            
        Returns:
            建议仓位大小
        """
        # 计算每股风险
        risk_per_share = abs(entry_price - stop_loss_price)
        
        if risk_per_share <= 0:
            logger.warning("止损价格设置不当，无法计算仓位大小")
            return 0
        
        # 计算风险金额
        risk_amount = portfolio_value * risk_per_trade
        
        # 计算仓位大小
        position_size = risk_amount / risk_per_share
        
        # 检查最大仓位限制
        max_position_value = portfolio_value * self.config.max_position_size
        max_position_size = max_position_value / entry_price
        
        # 取较小值
        final_position_size = min(position_size, max_position_size)
        
        # A股最小交易单位为100股
        final_position_size = int(final_position_size / 100) * 100
        
        logger.debug(f"计算仓位大小: {symbol}, 建议仓位: {final_position_size}")
        return final_position_size
    
    def calculate_stop_loss_price(
        self,
        symbol: str,
        entry_price: float,
        stop_type: StopLossType,
        stop_value: float,
        atr_value: Optional[float] = None,
        volatility: Optional[float] = None
    ) -> float:
        """
        计算止损价格
        
        Args:
            symbol: 股票代码
            entry_price: 入场价格
            stop_type: 止损类型
            stop_value: 止损值
            atr_value: ATR值
            volatility: 波动率
            
        Returns:
            止损价格
        """
        if stop_type == StopLossType.FIXED_AMOUNT:
            return entry_price - stop_value
        
        elif stop_type == StopLossType.FIXED_PERCENT:
            return entry_price * (1 - stop_value)
        
        elif stop_type == StopLossType.ATR_BASED:
            if atr_value is None:
                logger.warning("ATR值未提供，使用默认百分比止损")
                return entry_price * (1 - self.config.default_stop_loss_value)
            return entry_price - (atr_value * stop_value)
        
        elif stop_type == StopLossType.VOLATILITY_BASED:
            if volatility is None:
                logger.warning("波动率未提供，使用默认百分比止损")
                return entry_price * (1 - self.config.default_stop_loss_value)
            return entry_price * (1 - volatility * stop_value)
        
        else:
            # 默认使用固定百分比
            return entry_price * (1 - self.config.default_stop_loss_value)
    
    def calculate_take_profit_price(
        self,
        symbol: str,
        entry_price: float,
        stop_loss_price: float,
        profit_type: TakeProfitType,
        profit_value: float,
        atr_value: Optional[float] = None
    ) -> float:
        """
        计算止盈价格
        
        Args:
            symbol: 股票代码
            entry_price: 入场价格
            stop_loss_price: 止损价格
            profit_type: 止盈类型
            profit_value: 止盈值
            atr_value: ATR值
            
        Returns:
            止盈价格
        """
        if profit_type == TakeProfitType.FIXED_AMOUNT:
            return entry_price + profit_value
        
        elif profit_type == TakeProfitType.FIXED_PERCENT:
            return entry_price * (1 + profit_value)
        
        elif profit_type == TakeProfitType.ATR_BASED:
            if atr_value is None:
                logger.warning("ATR值未提供，使用默认风险收益比")
                risk = abs(entry_price - stop_loss_price)
                return entry_price + risk * self.config.default_take_profit_value
            return entry_price + (atr_value * profit_value)
        
        elif profit_type == TakeProfitType.RISK_REWARD_RATIO:
            risk = abs(entry_price - stop_loss_price)
            return entry_price + risk * profit_value
        
        else:
            # 默认使用风险收益比
            risk = abs(entry_price - stop_loss_price)
            return entry_price + risk * self.config.default_take_profit_value
    
    def update_trailing_stop(
        self,
        symbol: str,
        current_price: float,
        entry_price: float,
        current_stop_price: float,
        trailing_percent: float = 0.05
    ) -> float:
        """
        更新移动止损
        
        Args:
            symbol: 股票代码
            current_price: 当前价格
            entry_price: 入场价格
            current_stop_price: 当前止损价格
            trailing_percent: 移动止损百分比
            
        Returns:
            新的止损价格
        """
        # 判断是多头还是空头
        is_long = current_price > entry_price
        
        if is_long:
            # 多头仓位：价格上涨时提高止损价格
            new_stop_price = current_price * (1 - trailing_percent)
            return max(current_stop_price, new_stop_price)
        else:
            # 空头仓位：价格下跌时降低止损价格
            new_stop_price = current_price * (1 + trailing_percent)
            return min(current_stop_price, new_stop_price)
    
    def calculate_var(
        self,
        returns: pd.Series,
        confidence: float = 0.95,
        method: str = "historical"
    ) -> float:
        """
        计算风险价值（VaR）
        
        Args:
            returns: 收益率序列
            confidence: 置信度
            method: 计算方法
            
        Returns:
            VaR值
        """
        if len(returns) == 0:
            return 0.0
        
        if method == "historical":
            # 历史模拟法
            return np.percentile(returns, (1 - confidence) * 100)
        
        elif method == "parametric":
            # 参数法（假设正态分布）
            mean = returns.mean()
            std = returns.std()
            z_score = -1.645 if confidence == 0.95 else -2.326  # 95%或99%
            return mean + z_score * std
        
        else:
            # 默认使用历史模拟法
            return np.percentile(returns, (1 - confidence) * 100)
    
    def calculate_cvar(
        self,
        returns: pd.Series,
        confidence: float = 0.95
    ) -> float:
        """
        计算条件风险价值（CVaR）
        
        Args:
            returns: 收益率序列
            confidence: 置信度
            
        Returns:
            CVaR值
        """
        if len(returns) == 0:
            return 0.0
        
        var = self.calculate_var(returns, confidence)
        # CVaR是超过VaR的损失的期望值
        tail_losses = returns[returns <= var]
        
        if len(tail_losses) == 0:
            return var
        
        return tail_losses.mean()
    
    def calculate_portfolio_risk_metrics(
        self,
        portfolio_values: pd.Series,
        benchmark_returns: Optional[pd.Series] = None
    ) -> RiskMetrics:
        """
        计算投资组合风险指标
        
        Args:
            portfolio_values: 投资组合价值序列
            benchmark_returns: 基准收益率序列
            
        Returns:
            风险指标
        """
        if len(portfolio_values) < 2:
            return RiskMetrics()
        
        # 计算收益率
        returns = portfolio_values.pct_change().dropna()
        
        if len(returns) == 0:
            return RiskMetrics()
        
        # 基本统计量
        mean_return = returns.mean()
        volatility = returns.std() * np.sqrt(252)  # 年化波动率
        
        # VaR和CVaR
        var_95 = self.calculate_var(returns, 0.95)
        var_99 = self.calculate_var(returns, 0.99)
        cvar_95 = self.calculate_cvar(returns, 0.95)
        
        # 最大回撤
        peak = portfolio_values.expanding().max()
        drawdown = (portfolio_values - peak) / peak
        max_drawdown = drawdown.min()
        current_drawdown = drawdown.iloc[-1]
        
        # 夏普比率
        risk_free_rate = 0.03 / 252  # 假设无风险利率3%
        excess_returns = returns - risk_free_rate
        sharpe_ratio = excess_returns.mean() / excess_returns.std() * np.sqrt(252) if excess_returns.std() > 0 else 0
        
        # 索提诺比率
        downside_returns = returns[returns < 0]
        downside_std = downside_returns.std() if len(downside_returns) > 0 else 0
        sortino_ratio = excess_returns.mean() / downside_std * np.sqrt(252) if downside_std > 0 else 0
        
        # 卡玛比率
        calmar_ratio = mean_return * 252 / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # 贝塔系数和跟踪误差
        beta = 0.0
        tracking_error = 0.0
        if benchmark_returns is not None and len(benchmark_returns) == len(returns):
            covariance = np.cov(returns, benchmark_returns)[0, 1]
            benchmark_variance = np.var(benchmark_returns)
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
            
            tracking_diff = returns - benchmark_returns
            tracking_error = tracking_diff.std() * np.sqrt(252)
        
        return RiskMetrics(
            var_95=var_95,
            var_99=var_99,
            cvar_95=cvar_95,
            max_drawdown=abs(max_drawdown),
            current_drawdown=abs(current_drawdown),
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            beta=beta,
            tracking_error=tracking_error
        )

    def check_position_risk(
        self,
        symbol: str,
        position_size: float,
        current_price: float,
        portfolio_value: float
    ) -> Tuple[bool, str, PositionRisk]:
        """
        检查仓位风险

        Args:
            symbol: 股票代码
            position_size: 仓位大小
            current_price: 当前价格
            portfolio_value: 投资组合价值

        Returns:
            (是否通过风险检查, 风险信息, 仓位风险对象)
        """
        position_value = position_size * current_price
        position_percent = position_value / portfolio_value

        # 创建仓位风险对象
        position_risk = PositionRisk(
            symbol=symbol,
            current_price=current_price,
            position_size=position_size,
            position_value=position_value,
            unrealized_pnl=0.0,  # 需要根据入场价格计算
            risk_amount=position_value * self.config.default_stop_loss_value,
            risk_percent=position_percent * self.config.default_stop_loss_value
        )

        # 检查单仓位大小限制
        if position_percent > self.config.max_position_size:
            return False, f"单仓位比例{position_percent:.2%}超过限制{self.config.max_position_size:.2%}", position_risk

        # 检查总风险限制
        total_risk = sum(pr.risk_percent for pr in self.position_risks.values()) + position_risk.risk_percent
        if total_risk > self.config.max_total_risk:
            return False, f"总风险比例{total_risk:.2%}超过限制{self.config.max_total_risk:.2%}", position_risk

        return True, "风险检查通过", position_risk

    def update_position_risk(
        self,
        symbol: str,
        current_price: float,
        entry_price: float,
        position_size: float,
        stop_loss_price: Optional[float] = None,
        take_profit_price: Optional[float] = None
    ):
        """
        更新仓位风险

        Args:
            symbol: 股票代码
            current_price: 当前价格
            entry_price: 入场价格
            position_size: 仓位大小
            stop_loss_price: 止损价格
            take_profit_price: 止盈价格
        """
        position_value = position_size * current_price
        unrealized_pnl = (current_price - entry_price) * position_size

        # 计算风险金额
        if stop_loss_price:
            risk_amount = abs((current_price - stop_loss_price) * position_size)
        else:
            risk_amount = position_value * self.config.default_stop_loss_value

        position_risk = PositionRisk(
            symbol=symbol,
            current_price=current_price,
            position_size=position_size,
            position_value=position_value,
            unrealized_pnl=unrealized_pnl,
            risk_amount=risk_amount,
            risk_percent=risk_amount / position_value if position_value > 0 else 0,
            stop_loss_price=stop_loss_price,
            take_profit_price=take_profit_price
        )

        self.position_risks[symbol] = position_risk

    def check_drawdown_limit(self, current_drawdown: float) -> Tuple[bool, str]:
        """
        检查回撤限制

        Args:
            current_drawdown: 当前回撤

        Returns:
            (是否超过限制, 警告信息)
        """
        if current_drawdown > self.config.max_drawdown_limit:
            return True, f"当前回撤{current_drawdown:.2%}超过限制{self.config.max_drawdown_limit:.2%}"

        # 警告阈值为限制的80%
        warning_threshold = self.config.max_drawdown_limit * 0.8
        if current_drawdown > warning_threshold:
            return False, f"当前回撤{current_drawdown:.2%}接近限制{self.config.max_drawdown_limit:.2%}"

        return False, ""

    def calculate_correlation_matrix(self, returns_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算相关性矩阵

        Args:
            returns_data: 收益率数据

        Returns:
            相关性矩阵
        """
        return returns_data.corr()

    def check_correlation_risk(
        self,
        symbol: str,
        existing_symbols: List[str],
        returns_data: pd.DataFrame
    ) -> Tuple[bool, str]:
        """
        检查相关性风险

        Args:
            symbol: 新股票代码
            existing_symbols: 现有股票代码列表
            returns_data: 收益率数据

        Returns:
            (是否通过检查, 风险信息)
        """
        if symbol not in returns_data.columns:
            return True, "无历史数据，无法计算相关性"

        high_correlation_symbols = []

        for existing_symbol in existing_symbols:
            if existing_symbol in returns_data.columns:
                correlation = returns_data[symbol].corr(returns_data[existing_symbol])

                if abs(correlation) > self.config.max_correlation:
                    high_correlation_symbols.append(f"{existing_symbol}({correlation:.2f})")

        if high_correlation_symbols:
            return False, f"与现有持仓高度相关: {', '.join(high_correlation_symbols)}"

        return True, "相关性检查通过"

    def get_risk_level(self, risk_metrics: RiskMetrics) -> RiskLevel:
        """
        评估风险等级

        Args:
            risk_metrics: 风险指标

        Returns:
            风险等级
        """
        # 基于多个指标综合评估
        risk_score = 0

        # 波动率评分
        if risk_metrics.volatility > 0.4:
            risk_score += 2
        elif risk_metrics.volatility > 0.3:
            risk_score += 1

        # 最大回撤评分
        if risk_metrics.max_drawdown > 0.3:
            risk_score += 2
        elif risk_metrics.max_drawdown > 0.2:
            risk_score += 1

        # VaR评分
        if risk_metrics.var_95 < -0.05:
            risk_score += 2
        elif risk_metrics.var_95 < -0.03:
            risk_score += 1

        # 夏普比率评分（负向）
        if risk_metrics.sharpe_ratio < 0:
            risk_score += 2
        elif risk_metrics.sharpe_ratio < 0.5:
            risk_score += 1

        # 根据总分确定风险等级
        if risk_score >= 6:
            return RiskLevel.VERY_HIGH
        elif risk_score >= 4:
            return RiskLevel.HIGH
        elif risk_score >= 2:
            return RiskLevel.MEDIUM
        elif risk_score >= 1:
            return RiskLevel.LOW
        else:
            return RiskLevel.VERY_LOW

    def generate_risk_report(
        self,
        portfolio_values: pd.Series,
        benchmark_returns: Optional[pd.Series] = None
    ) -> Dict[str, Any]:
        """
        生成风险报告

        Args:
            portfolio_values: 投资组合价值序列
            benchmark_returns: 基准收益率序列

        Returns:
            风险报告
        """
        # 计算风险指标
        risk_metrics = self.calculate_portfolio_risk_metrics(portfolio_values, benchmark_returns)

        # 评估风险等级
        risk_level = self.get_risk_level(risk_metrics)

        # 生成建议
        recommendations = self._generate_risk_recommendations(risk_metrics, risk_level)

        return {
            "risk_metrics": risk_metrics,
            "risk_level": risk_level.value,
            "position_risks": list(self.position_risks.values()),
            "total_portfolio_value": portfolio_values.iloc[-1] if len(portfolio_values) > 0 else 0,
            "total_risk_amount": sum(pr.risk_amount for pr in self.position_risks.values()),
            "recommendations": recommendations,
            "generated_at": datetime.now()
        }

    def _generate_risk_recommendations(
        self,
        risk_metrics: RiskMetrics,
        risk_level: RiskLevel
    ) -> List[str]:
        """
        生成风险建议

        Args:
            risk_metrics: 风险指标
            risk_level: 风险等级

        Returns:
            建议列表
        """
        recommendations = []

        # 基于风险等级的建议
        if risk_level == RiskLevel.VERY_HIGH:
            recommendations.append("风险等级极高，建议立即减仓或停止交易")
            recommendations.append("考虑重新评估投资策略和风险管理规则")
        elif risk_level == RiskLevel.HIGH:
            recommendations.append("风险等级较高，建议适当减仓")
            recommendations.append("加强止损管理，严格执行风险控制")

        # 基于具体指标的建议
        if risk_metrics.max_drawdown > 0.2:
            recommendations.append(f"最大回撤{risk_metrics.max_drawdown:.2%}过高，建议优化仓位管理")

        if risk_metrics.volatility > 0.3:
            recommendations.append(f"波动率{risk_metrics.volatility:.2%}较高，建议分散投资")

        if risk_metrics.sharpe_ratio < 0.5:
            recommendations.append(f"夏普比率{risk_metrics.sharpe_ratio:.2f}偏低，建议优化策略")

        if risk_metrics.current_drawdown > 0.1:
            recommendations.append(f"当前回撤{risk_metrics.current_drawdown:.2%}较大，建议谨慎操作")

        # 仓位相关建议
        total_positions = len(self.position_risks)
        if total_positions > 10:
            recommendations.append("持仓数量较多，建议适当集中优质标的")
        elif total_positions < 3:
            recommendations.append("持仓数量较少，建议适当分散风险")

        return recommendations


# 便捷函数
def create_risk_manager(config: Optional[RiskConfig] = None) -> AdvancedRiskManager:
    """
    创建风险管理器的便捷函数

    Args:
        config: 风险配置

    Returns:
        风险管理器实例
    """
    if config is None:
        config = RiskConfig()

    return AdvancedRiskManager(config)


def calculate_optimal_position_size(
    entry_price: float,
    stop_loss_price: float,
    portfolio_value: float,
    risk_per_trade: float = 0.02
) -> float:
    """
    计算最优仓位大小的便捷函数

    Args:
        entry_price: 入场价格
        stop_loss_price: 止损价格
        portfolio_value: 投资组合价值
        risk_per_trade: 每笔交易风险比例

    Returns:
        建议仓位大小
    """
    risk_manager = create_risk_manager()
    return risk_manager.calculate_position_size(
        "default", entry_price, stop_loss_price, portfolio_value, risk_per_trade
    )
