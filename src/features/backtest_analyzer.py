# -*- coding: utf-8 -*-
"""
回测结果分析模块 - 提供完整的回测结果分析功能
包括收益率计算、风险指标分析、交易统计、绩效评估等
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import math

from .backtesting_engine import Trade, Portfolio, BacktestingEngine
from .risk_management import RiskMetrics, AdvancedRiskManager

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """绩效指标"""
    # 收益指标
    total_return: float = 0.0           # 总收益率
    annual_return: float = 0.0          # 年化收益率
    cumulative_return: float = 0.0      # 累计收益率
    
    # 风险指标
    volatility: float = 0.0             # 波动率
    max_drawdown: float = 0.0           # 最大回撤
    var_95: float = 0.0                 # 95% VaR
    cvar_95: float = 0.0                # 95% CVaR
    
    # 风险调整收益指标
    sharpe_ratio: float = 0.0           # 夏普比率
    sortino_ratio: float = 0.0          # 索提诺比率
    calmar_ratio: float = 0.0           # 卡玛比率
    information_ratio: float = 0.0      # 信息比率
    
    # 交易统计
    total_trades: int = 0               # 总交易次数
    winning_trades: int = 0             # 盈利交易次数
    losing_trades: int = 0              # 亏损交易次数
    win_rate: float = 0.0               # 胜率
    
    # 盈亏统计
    avg_win: float = 0.0                # 平均盈利
    avg_loss: float = 0.0               # 平均亏损
    largest_win: float = 0.0            # 最大盈利
    largest_loss: float = 0.0           # 最大亏损
    profit_factor: float = 0.0          # 盈利因子
    
    # 时间统计
    avg_holding_period: float = 0.0     # 平均持仓时间（天）
    max_holding_period: float = 0.0     # 最长持仓时间（天）
    
    # 其他指标
    recovery_factor: float = 0.0        # 恢复因子
    ulcer_index: float = 0.0            # 溃疡指数
    sterling_ratio: float = 0.0         # 斯特林比率

@dataclass
class TradeAnalysis:
    """交易分析"""
    trade_id: str
    symbol: str
    entry_date: datetime
    exit_date: datetime
    entry_price: float
    exit_price: float
    quantity: float
    pnl: float
    pnl_percent: float
    holding_period: int                 # 持仓天数
    commission: float
    is_winning: bool
    max_favorable_excursion: float      # 最大有利偏移
    max_adverse_excursion: float        # 最大不利偏移

@dataclass
class DrawdownPeriod:
    """回撤期间"""
    start_date: datetime
    end_date: datetime
    peak_value: float
    trough_value: float
    drawdown_amount: float
    drawdown_percent: float
    recovery_date: Optional[datetime] = None
    recovery_period: Optional[int] = None  # 恢复天数

class BacktestAnalyzer:
    """回测分析器"""
    
    def __init__(self):
        """初始化回测分析器"""
        self.risk_manager = AdvancedRiskManager(None)
        logger.info("回测分析器初始化完成")
    
    def analyze_backtest_results(
        self,
        backtest_results: Dict[str, Any],
        benchmark_returns: Optional[pd.Series] = None,
        risk_free_rate: float = 0.03
    ) -> Dict[str, Any]:
        """
        分析回测结果
        
        Args:
            backtest_results: 回测结果
            benchmark_returns: 基准收益率
            risk_free_rate: 无风险利率
            
        Returns:
            完整的分析结果
        """
        if not backtest_results or "portfolio_history" not in backtest_results:
            logger.error("回测结果数据不完整")
            return {}
        
        portfolio_history = backtest_results["portfolio_history"]
        trades = backtest_results.get("trades", [])
        
        # 提取投资组合价值序列
        portfolio_values = pd.Series([p.total_value for p in portfolio_history])
        dates = pd.Series([p.last_update_time for p in portfolio_history])
        
        # 计算绩效指标
        performance_metrics = self._calculate_performance_metrics(
            portfolio_values, dates, risk_free_rate
        )
        
        # 分析交易
        trade_analysis = self._analyze_trades(trades)
        
        # 计算回撤分析
        drawdown_analysis = self._analyze_drawdowns(portfolio_values, dates)
        
        # 计算风险指标
        risk_metrics = self._calculate_risk_metrics(portfolio_values, benchmark_returns)
        
        # 月度/年度收益分析
        period_analysis = self._analyze_period_returns(portfolio_values, dates)
        
        # 滚动指标分析
        rolling_analysis = self._analyze_rolling_metrics(portfolio_values, dates)
        
        return {
            "performance_metrics": performance_metrics,
            "trade_analysis": trade_analysis,
            "drawdown_analysis": drawdown_analysis,
            "risk_metrics": risk_metrics,
            "period_analysis": period_analysis,
            "rolling_analysis": rolling_analysis,
            "portfolio_values": portfolio_values.tolist(),
            "dates": dates.tolist(),
            "analysis_date": datetime.now()
        }
    
    def _calculate_performance_metrics(
        self,
        portfolio_values: pd.Series,
        dates: pd.Series,
        risk_free_rate: float
    ) -> PerformanceMetrics:
        """
        计算绩效指标
        
        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列
            risk_free_rate: 无风险利率
            
        Returns:
            绩效指标
        """
        if len(portfolio_values) < 2:
            return PerformanceMetrics()
        
        # 计算收益率
        returns = portfolio_values.pct_change().dropna()
        
        # 基本收益指标
        total_return = (portfolio_values.iloc[-1] - portfolio_values.iloc[0]) / portfolio_values.iloc[0]
        cumulative_return = portfolio_values.iloc[-1] / portfolio_values.iloc[0] - 1
        
        # 年化收益率
        days = (dates.iloc[-1] - dates.iloc[0]).days
        years = days / 365.25
        annual_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # 波动率
        volatility = returns.std() * np.sqrt(252)
        
        # 最大回撤
        peak = portfolio_values.expanding().max()
        drawdown = (portfolio_values - peak) / peak
        max_drawdown = abs(drawdown.min())
        
        # VaR和CVaR
        var_95 = np.percentile(returns, 5)
        cvar_95 = returns[returns <= var_95].mean() if len(returns[returns <= var_95]) > 0 else var_95
        
        # 风险调整收益指标
        daily_rf_rate = risk_free_rate / 252
        excess_returns = returns - daily_rf_rate
        
        # 夏普比率
        sharpe_ratio = excess_returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        
        # 索提诺比率
        downside_returns = returns[returns < 0]
        downside_std = downside_returns.std() if len(downside_returns) > 0 else 0
        sortino_ratio = excess_returns.mean() / downside_std * np.sqrt(252) if downside_std > 0 else 0
        
        # 卡玛比率
        calmar_ratio = annual_return / max_drawdown if max_drawdown > 0 else 0
        
        # 恢复因子
        total_profit = max(0, total_return)
        recovery_factor = total_profit / max_drawdown if max_drawdown > 0 else 0
        
        # 溃疡指数
        ulcer_index = np.sqrt(np.mean(drawdown ** 2))
        
        # 斯特林比率
        sterling_ratio = annual_return / ulcer_index if ulcer_index > 0 else 0
        
        return PerformanceMetrics(
            total_return=total_return,
            annual_return=annual_return,
            cumulative_return=cumulative_return,
            volatility=volatility,
            max_drawdown=max_drawdown,
            var_95=var_95,
            cvar_95=cvar_95,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            recovery_factor=recovery_factor,
            ulcer_index=ulcer_index,
            sterling_ratio=sterling_ratio
        )
    
    def _analyze_trades(self, trades: List[Trade]) -> Dict[str, Any]:
        """
        分析交易
        
        Args:
            trades: 交易列表
            
        Returns:
            交易分析结果
        """
        if not trades:
            return {
                "trade_details": [],
                "summary": PerformanceMetrics()
            }
        
        trade_details = []
        pnls = []
        holding_periods = []
        winning_trades = 0
        losing_trades = 0
        total_wins = 0.0
        total_losses = 0.0
        
        # 按交易对分组（买入-卖出配对）
        trade_pairs = self._pair_trades(trades)
        
        for i, (buy_trade, sell_trade) in enumerate(trade_pairs):
            if buy_trade and sell_trade:
                # 计算交易详情
                pnl = (sell_trade.price - buy_trade.price) * buy_trade.quantity - buy_trade.commission - sell_trade.commission
                pnl_percent = pnl / (buy_trade.price * buy_trade.quantity)
                holding_period = (sell_trade.timestamp - buy_trade.timestamp).days
                
                is_winning = pnl > 0
                
                trade_analysis = TradeAnalysis(
                    trade_id=f"trade_{i+1}",
                    symbol=buy_trade.symbol,
                    entry_date=buy_trade.timestamp,
                    exit_date=sell_trade.timestamp,
                    entry_price=buy_trade.price,
                    exit_price=sell_trade.price,
                    quantity=buy_trade.quantity,
                    pnl=pnl,
                    pnl_percent=pnl_percent,
                    holding_period=holding_period,
                    commission=buy_trade.commission + sell_trade.commission,
                    is_winning=is_winning,
                    max_favorable_excursion=0.0,  # 需要价格序列数据计算
                    max_adverse_excursion=0.0     # 需要价格序列数据计算
                )
                
                trade_details.append(trade_analysis)
                pnls.append(pnl)
                holding_periods.append(holding_period)
                
                if is_winning:
                    winning_trades += 1
                    total_wins += pnl
                else:
                    losing_trades += 1
                    total_losses += abs(pnl)
        
        # 计算交易统计
        total_trades = len(trade_details)
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        avg_win = total_wins / winning_trades if winning_trades > 0 else 0
        avg_loss = total_losses / losing_trades if losing_trades > 0 else 0
        
        largest_win = max(pnls) if pnls else 0
        largest_loss = min(pnls) if pnls else 0
        
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
        
        avg_holding_period = np.mean(holding_periods) if holding_periods else 0
        max_holding_period = max(holding_periods) if holding_periods else 0
        
        # 更新绩效指标中的交易统计
        summary = PerformanceMetrics(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            avg_win=avg_win,
            avg_loss=avg_loss,
            largest_win=largest_win,
            largest_loss=largest_loss,
            profit_factor=profit_factor,
            avg_holding_period=avg_holding_period,
            max_holding_period=max_holding_period
        )
        
        return {
            "trade_details": trade_details,
            "summary": summary,
            "pnl_distribution": self._analyze_pnl_distribution(pnls),
            "holding_period_analysis": self._analyze_holding_periods(holding_periods)
        }
    
    def _pair_trades(self, trades: List[Trade]) -> List[Tuple[Optional[Trade], Optional[Trade]]]:
        """
        配对交易（买入-卖出）
        
        Args:
            trades: 交易列表
            
        Returns:
            交易对列表
        """
        trade_pairs = []
        buy_trades = {}  # symbol -> [buy_trades]
        
        for trade in sorted(trades, key=lambda t: t.timestamp):
            symbol = trade.symbol
            
            if trade.side.value == "buy":
                if symbol not in buy_trades:
                    buy_trades[symbol] = []
                buy_trades[symbol].append(trade)
            
            elif trade.side.value == "sell":
                if symbol in buy_trades and buy_trades[symbol]:
                    buy_trade = buy_trades[symbol].pop(0)  # FIFO
                    trade_pairs.append((buy_trade, trade))
                else:
                    # 没有对应的买入交易，可能是做空
                    trade_pairs.append((None, trade))
        
        # 处理未配对的买入交易
        for symbol, remaining_buys in buy_trades.items():
            for buy_trade in remaining_buys:
                trade_pairs.append((buy_trade, None))
        
        return trade_pairs

    def _analyze_pnl_distribution(self, pnls: List[float]) -> Dict[str, Any]:
        """
        分析盈亏分布

        Args:
            pnls: 盈亏列表

        Returns:
            盈亏分布分析
        """
        if not pnls:
            return {}

        pnl_array = np.array(pnls)

        return {
            "mean": np.mean(pnl_array),
            "median": np.median(pnl_array),
            "std": np.std(pnl_array),
            "skewness": self._calculate_skewness(pnl_array),
            "kurtosis": self._calculate_kurtosis(pnl_array),
            "percentiles": {
                "5th": np.percentile(pnl_array, 5),
                "25th": np.percentile(pnl_array, 25),
                "75th": np.percentile(pnl_array, 75),
                "95th": np.percentile(pnl_array, 95)
            }
        }

    def _analyze_holding_periods(self, holding_periods: List[int]) -> Dict[str, Any]:
        """
        分析持仓期间

        Args:
            holding_periods: 持仓期间列表

        Returns:
            持仓期间分析
        """
        if not holding_periods:
            return {}

        periods_array = np.array(holding_periods)

        return {
            "mean": np.mean(periods_array),
            "median": np.median(periods_array),
            "std": np.std(periods_array),
            "min": np.min(periods_array),
            "max": np.max(periods_array),
            "distribution": {
                "1_day": np.sum(periods_array == 1),
                "2_5_days": np.sum((periods_array >= 2) & (periods_array <= 5)),
                "6_10_days": np.sum((periods_array >= 6) & (periods_array <= 10)),
                "11_30_days": np.sum((periods_array >= 11) & (periods_array <= 30)),
                "over_30_days": np.sum(periods_array > 30)
            }
        }

    def _analyze_drawdowns(
        self,
        portfolio_values: pd.Series,
        dates: pd.Series
    ) -> Dict[str, Any]:
        """
        分析回撤

        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列

        Returns:
            回撤分析结果
        """
        if len(portfolio_values) < 2:
            return {}

        # 计算回撤序列
        peak = portfolio_values.expanding().max()
        drawdown = (portfolio_values - peak) / peak

        # 识别回撤期间
        drawdown_periods = []
        in_drawdown = False
        start_idx = 0
        peak_value = 0

        for i, dd in enumerate(drawdown):
            if dd < 0 and not in_drawdown:
                # 开始回撤
                in_drawdown = True
                start_idx = i - 1  # 从峰值开始
                peak_value = peak.iloc[i]

            elif dd >= 0 and in_drawdown:
                # 回撤结束
                in_drawdown = False
                trough_idx = drawdown.iloc[start_idx:i].idxmin()
                trough_value = portfolio_values.iloc[trough_idx]

                drawdown_period = DrawdownPeriod(
                    start_date=dates.iloc[start_idx],
                    end_date=dates.iloc[i],
                    peak_value=peak_value,
                    trough_value=trough_value,
                    drawdown_amount=peak_value - trough_value,
                    drawdown_percent=abs(drawdown.iloc[trough_idx]),
                    recovery_date=dates.iloc[i],
                    recovery_period=(dates.iloc[i] - dates.iloc[start_idx]).days
                )

                drawdown_periods.append(drawdown_period)

        # 如果最后还在回撤中
        if in_drawdown:
            trough_idx = drawdown.iloc[start_idx:].idxmin()
            trough_value = portfolio_values.iloc[trough_idx]

            drawdown_period = DrawdownPeriod(
                start_date=dates.iloc[start_idx],
                end_date=dates.iloc[-1],
                peak_value=peak_value,
                trough_value=trough_value,
                drawdown_amount=peak_value - trough_value,
                drawdown_percent=abs(drawdown.iloc[trough_idx])
            )

            drawdown_periods.append(drawdown_period)

        # 统计回撤信息
        if drawdown_periods:
            max_drawdown_period = max(drawdown_periods, key=lambda x: x.drawdown_percent)
            avg_drawdown = np.mean([dd.drawdown_percent for dd in drawdown_periods])
            avg_recovery_time = np.mean([dd.recovery_period for dd in drawdown_periods if dd.recovery_period])
        else:
            max_drawdown_period = None
            avg_drawdown = 0
            avg_recovery_time = 0

        return {
            "drawdown_periods": drawdown_periods,
            "max_drawdown_period": max_drawdown_period,
            "total_drawdown_periods": len(drawdown_periods),
            "avg_drawdown": avg_drawdown,
            "avg_recovery_time": avg_recovery_time,
            "current_drawdown": abs(drawdown.iloc[-1]),
            "drawdown_series": drawdown.tolist()
        }

    def _calculate_risk_metrics(
        self,
        portfolio_values: pd.Series,
        benchmark_returns: Optional[pd.Series]
    ) -> RiskMetrics:
        """
        计算风险指标

        Args:
            portfolio_values: 投资组合价值序列
            benchmark_returns: 基准收益率序列

        Returns:
            风险指标
        """
        return self.risk_manager.calculate_portfolio_risk_metrics(
            portfolio_values, benchmark_returns
        )

    def _analyze_period_returns(
        self,
        portfolio_values: pd.Series,
        dates: pd.Series
    ) -> Dict[str, Any]:
        """
        分析周期收益

        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列

        Returns:
            周期收益分析
        """
        if len(portfolio_values) < 2:
            return {}

        # 创建带日期索引的序列
        portfolio_ts = pd.Series(portfolio_values.values, index=pd.to_datetime(dates))

        # 月度收益
        monthly_values = portfolio_ts.resample('M').last()
        monthly_returns = monthly_values.pct_change().dropna()

        # 年度收益
        yearly_values = portfolio_ts.resample('Y').last()
        yearly_returns = yearly_values.pct_change().dropna()

        return {
            "monthly_returns": {
                "values": monthly_returns.tolist(),
                "dates": monthly_returns.index.tolist(),
                "mean": monthly_returns.mean(),
                "std": monthly_returns.std(),
                "best_month": monthly_returns.max(),
                "worst_month": monthly_returns.min(),
                "positive_months": (monthly_returns > 0).sum(),
                "negative_months": (monthly_returns < 0).sum()
            },
            "yearly_returns": {
                "values": yearly_returns.tolist(),
                "dates": yearly_returns.index.tolist(),
                "mean": yearly_returns.mean(),
                "std": yearly_returns.std(),
                "best_year": yearly_returns.max() if len(yearly_returns) > 0 else 0,
                "worst_year": yearly_returns.min() if len(yearly_returns) > 0 else 0
            }
        }

    def _analyze_rolling_metrics(
        self,
        portfolio_values: pd.Series,
        dates: pd.Series,
        window: int = 252
    ) -> Dict[str, Any]:
        """
        分析滚动指标

        Args:
            portfolio_values: 投资组合价值序列
            dates: 日期序列
            window: 滚动窗口大小

        Returns:
            滚动指标分析
        """
        if len(portfolio_values) < window:
            return {}

        returns = portfolio_values.pct_change().dropna()

        # 滚动夏普比率
        rolling_sharpe = returns.rolling(window).apply(
            lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0
        )

        # 滚动波动率
        rolling_volatility = returns.rolling(window).std() * np.sqrt(252)

        # 滚动最大回撤
        rolling_max_dd = []
        for i in range(window, len(portfolio_values)):
            window_values = portfolio_values.iloc[i-window:i]
            peak = window_values.expanding().max()
            drawdown = (window_values - peak) / peak
            rolling_max_dd.append(abs(drawdown.min()))

        return {
            "rolling_sharpe": {
                "values": rolling_sharpe.dropna().tolist(),
                "dates": dates.iloc[window:].tolist(),
                "mean": rolling_sharpe.mean(),
                "std": rolling_sharpe.std()
            },
            "rolling_volatility": {
                "values": rolling_volatility.dropna().tolist(),
                "dates": dates.iloc[window:].tolist(),
                "mean": rolling_volatility.mean(),
                "std": rolling_volatility.std()
            },
            "rolling_max_drawdown": {
                "values": rolling_max_dd,
                "dates": dates.iloc[window:].tolist(),
                "mean": np.mean(rolling_max_dd) if rolling_max_dd else 0,
                "std": np.std(rolling_max_dd) if rolling_max_dd else 0
            }
        }

    def _calculate_skewness(self, data: np.ndarray) -> float:
        """计算偏度"""
        if len(data) < 3:
            return 0

        mean = np.mean(data)
        std = np.std(data)

        if std == 0:
            return 0

        return np.mean(((data - mean) / std) ** 3)

    def _calculate_kurtosis(self, data: np.ndarray) -> float:
        """计算峰度"""
        if len(data) < 4:
            return 0

        mean = np.mean(data)
        std = np.std(data)

        if std == 0:
            return 0

        return np.mean(((data - mean) / std) ** 4) - 3  # 超额峰度

    def compare_strategies(
        self,
        strategy_results: Dict[str, Dict[str, Any]],
        benchmark_returns: Optional[pd.Series] = None
    ) -> Dict[str, Any]:
        """
        比较多个策略的表现

        Args:
            strategy_results: 策略结果字典 {策略名: 回测结果}
            benchmark_returns: 基准收益率

        Returns:
            策略比较结果
        """
        comparison_data = {}

        for strategy_name, results in strategy_results.items():
            analysis = self.analyze_backtest_results(results, benchmark_returns)

            if "performance_metrics" in analysis:
                comparison_data[strategy_name] = {
                    "total_return": analysis["performance_metrics"].total_return,
                    "annual_return": analysis["performance_metrics"].annual_return,
                    "volatility": analysis["performance_metrics"].volatility,
                    "sharpe_ratio": analysis["performance_metrics"].sharpe_ratio,
                    "max_drawdown": analysis["performance_metrics"].max_drawdown,
                    "win_rate": analysis["trade_analysis"]["summary"].win_rate,
                    "total_trades": analysis["trade_analysis"]["summary"].total_trades,
                    "profit_factor": analysis["trade_analysis"]["summary"].profit_factor
                }

        # 排名分析
        rankings = self._calculate_strategy_rankings(comparison_data)

        # 相关性分析
        correlation_analysis = self._analyze_strategy_correlations(strategy_results)

        return {
            "comparison_data": comparison_data,
            "rankings": rankings,
            "correlation_analysis": correlation_analysis,
            "best_strategy": self._identify_best_strategy(comparison_data),
            "summary_statistics": self._calculate_comparison_statistics(comparison_data)
        }

    def _calculate_strategy_rankings(self, comparison_data: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, int]]:
        """计算策略排名"""
        if not comparison_data:
            return {}

        metrics = ["total_return", "annual_return", "sharpe_ratio", "win_rate", "profit_factor"]
        rankings = {}

        for metric in metrics:
            # 获取所有策略的该指标值
            metric_values = [(name, data.get(metric, 0)) for name, data in comparison_data.items()]

            # 按指标值排序（降序）
            if metric == "max_drawdown" or metric == "volatility":
                # 这些指标越小越好
                metric_values.sort(key=lambda x: x[1])
            else:
                # 其他指标越大越好
                metric_values.sort(key=lambda x: x[1], reverse=True)

            # 分配排名
            for rank, (strategy_name, _) in enumerate(metric_values, 1):
                if strategy_name not in rankings:
                    rankings[strategy_name] = {}
                rankings[strategy_name][metric] = rank

        return rankings

    def _analyze_strategy_correlations(self, strategy_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """分析策略相关性"""
        if len(strategy_results) < 2:
            return {}

        # 提取各策略的收益率序列
        returns_data = {}

        for strategy_name, results in strategy_results.items():
            if "portfolio_history" in results:
                portfolio_history = results["portfolio_history"]
                values = [p.total_value for p in portfolio_history]

                if len(values) > 1:
                    returns = pd.Series(values).pct_change().dropna()
                    returns_data[strategy_name] = returns

        if len(returns_data) < 2:
            return {}

        # 计算相关性矩阵
        returns_df = pd.DataFrame(returns_data)
        correlation_matrix = returns_df.corr()

        return {
            "correlation_matrix": correlation_matrix.to_dict(),
            "avg_correlation": correlation_matrix.values[np.triu_indices_from(correlation_matrix.values, k=1)].mean(),
            "max_correlation": correlation_matrix.values[np.triu_indices_from(correlation_matrix.values, k=1)].max(),
            "min_correlation": correlation_matrix.values[np.triu_indices_from(correlation_matrix.values, k=1)].min()
        }

    def _identify_best_strategy(self, comparison_data: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """识别最佳策略"""
        if not comparison_data:
            return {}

        # 综合评分（可以根据需要调整权重）
        weights = {
            "total_return": 0.25,
            "sharpe_ratio": 0.25,
            "max_drawdown": -0.2,  # 负权重，因为回撤越小越好
            "win_rate": 0.15,
            "profit_factor": 0.15
        }

        strategy_scores = {}

        for strategy_name, metrics in comparison_data.items():
            score = 0
            for metric, weight in weights.items():
                if metric in metrics:
                    if metric == "max_drawdown":
                        # 回撤越小得分越高
                        score += weight * (1 - metrics[metric])
                    else:
                        score += weight * metrics[metric]

            strategy_scores[strategy_name] = score

        best_strategy = max(strategy_scores.items(), key=lambda x: x[1])

        return {
            "name": best_strategy[0],
            "score": best_strategy[1],
            "all_scores": strategy_scores
        }

    def _calculate_comparison_statistics(self, comparison_data: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """计算比较统计"""
        if not comparison_data:
            return {}

        metrics = ["total_return", "annual_return", "volatility", "sharpe_ratio", "max_drawdown", "win_rate"]
        statistics = {}

        for metric in metrics:
            values = [data.get(metric, 0) for data in comparison_data.values()]

            if values:
                statistics[metric] = {
                    "mean": np.mean(values),
                    "median": np.median(values),
                    "std": np.std(values),
                    "min": np.min(values),
                    "max": np.max(values),
                    "range": np.max(values) - np.min(values)
                }

        return statistics


# 便捷函数
def analyze_backtest(
    backtest_results: Dict[str, Any],
    benchmark_returns: Optional[pd.Series] = None,
    risk_free_rate: float = 0.03
) -> Dict[str, Any]:
    """
    分析回测结果的便捷函数

    Args:
        backtest_results: 回测结果
        benchmark_returns: 基准收益率
        risk_free_rate: 无风险利率

    Returns:
        分析结果
    """
    analyzer = BacktestAnalyzer()
    return analyzer.analyze_backtest_results(backtest_results, benchmark_returns, risk_free_rate)


def compare_backtest_strategies(
    strategy_results: Dict[str, Dict[str, Any]],
    benchmark_returns: Optional[pd.Series] = None
) -> Dict[str, Any]:
    """
    比较多个策略的便捷函数

    Args:
        strategy_results: 策略结果字典
        benchmark_returns: 基准收益率

    Returns:
        比较结果
    """
    analyzer = BacktestAnalyzer()
    return analyzer.compare_strategies(strategy_results, benchmark_returns)


def calculate_performance_metrics(
    portfolio_values: pd.Series,
    dates: Optional[pd.Series] = None,
    risk_free_rate: float = 0.03
) -> PerformanceMetrics:
    """
    计算绩效指标的便捷函数

    Args:
        portfolio_values: 投资组合价值序列
        dates: 日期序列
        risk_free_rate: 无风险利率

    Returns:
        绩效指标
    """
    analyzer = BacktestAnalyzer()

    if dates is None:
        dates = pd.Series(range(len(portfolio_values)))

    return analyzer._calculate_performance_metrics(portfolio_values, dates, risk_free_rate)
