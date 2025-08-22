# -*- coding: utf-8 -*-
"""
多股对比 - 多股票对比分析功能
支持价格对比、走势对比、指标对比等功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..data.sources import DataSourceManager
from ..core.exceptions import DataError, DataValidationError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

class ComparisonType(Enum):
    """对比类型"""
    PRICE = "price"                 # 价格对比
    RETURN = "return"               # 收益率对比
    VOLUME = "volume"               # 成交量对比
    VOLATILITY = "volatility"       # 波动率对比
    CORRELATION = "correlation"     # 相关性对比
    TECHNICAL = "technical"         # 技术指标对比

class NormalizationMethod(Enum):
    """标准化方法"""
    NONE = "none"                   # 不标准化
    PERCENTAGE = "percentage"       # 百分比变化
    Z_SCORE = "z_score"            # Z分数标准化
    MIN_MAX = "min_max"            # 最小-最大标准化
    BASE_100 = "base_100"          # 以100为基准

@dataclass
class ComparisonMetrics:
    """对比指标"""
    symbol: str
    name: str
    current_price: float
    total_return: float
    volatility: float
    max_drawdown: float
    sharpe_ratio: float
    beta: float
    correlation_with_market: float
    avg_volume: float
    market_cap: Optional[float] = None

@dataclass
class CorrelationMatrix:
    """相关性矩阵"""
    symbols: List[str]
    matrix: List[List[float]]
    period: str
    method: str

class StockComparison:
    """多股票对比分析器"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化多股票对比分析器
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 对比参数
        self.max_stocks = self.config.get("max_stocks", 10)  # 最大对比股票数
        self.default_period = self.config.get("default_period", "1Y")  # 默认对比周期
        self.min_data_points = self.config.get("min_data_points", 30)  # 最少数据点
        
        # 市场基准（用于计算Beta）
        self.market_benchmark = self.config.get("market_benchmark", "000001")  # 上证指数
    
    @degradation_guard(degradation_manager=None, feature="historical_data")
    def compare_stocks(
        self,
        symbols: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        comparison_type: ComparisonType = ComparisonType.PRICE,
        normalization: NormalizationMethod = NormalizationMethod.PERCENTAGE
    ) -> Dict[str, Any]:
        """
        对比多只股票
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            comparison_type: 对比类型
            normalization: 标准化方法
            
        Returns:
            对比结果字典
        """
        try:
            if len(symbols) > self.max_stocks:
                raise DataValidationError(f"股票数量超过限制，最大支持{self.max_stocks}只股票")
            
            if len(symbols) < 2:
                raise DataValidationError("至少需要2只股票进行对比")
            
            # 获取所有股票的历史数据
            stocks_data = {}
            for symbol in symbols:
                try:
                    stock_data = self.data_source_manager.get_stock_history(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date
                    )
                    
                    if stock_data and stock_data.get("data"):
                        df = pd.DataFrame(stock_data["data"])
                        df["date"] = pd.to_datetime(df["date"])
                        df = df.sort_values("date").reset_index(drop=True)
                        
                        if len(df) >= self.min_data_points:
                            stocks_data[symbol] = {
                                "data": df,
                                "name": stock_data.get("name", symbol)
                            }
                        else:
                            logger.warning(f"股票{symbol}数据点不足，跳过")
                    else:
                        logger.warning(f"无法获取股票{symbol}的数据")
                        
                except Exception as e:
                    logger.error(f"获取股票{symbol}数据失败: {e}")
            
            if len(stocks_data) < 2:
                raise DataError("有效股票数据不足，无法进行对比")
            
            # 对齐数据时间范围
            aligned_data = self._align_data(stocks_data)
            
            # 根据对比类型进行分析
            if comparison_type == ComparisonType.PRICE:
                result = self._compare_prices(aligned_data, normalization)
            elif comparison_type == ComparisonType.RETURN:
                result = self._compare_returns(aligned_data, normalization)
            elif comparison_type == ComparisonType.VOLUME:
                result = self._compare_volumes(aligned_data, normalization)
            elif comparison_type == ComparisonType.VOLATILITY:
                result = self._compare_volatility(aligned_data)
            elif comparison_type == ComparisonType.CORRELATION:
                result = self._compare_correlation(aligned_data)
            elif comparison_type == ComparisonType.TECHNICAL:
                result = self._compare_technical_indicators(aligned_data)
            else:
                raise DataValidationError(f"不支持的对比类型: {comparison_type}")
            
            # 添加基础信息
            result.update({
                "symbols": list(aligned_data.keys()),
                "comparison_type": comparison_type.value,
                "normalization": normalization.value,
                "data_range": {
                    "start_date": aligned_data[list(aligned_data.keys())[0]]["data"]["date"].min().strftime("%Y-%m-%d"),
                    "end_date": aligned_data[list(aligned_data.keys())[0]]["data"]["date"].max().strftime("%Y-%m-%d"),
                    "data_points": len(aligned_data[list(aligned_data.keys())[0]]["data"])
                },
                "timestamp": datetime.now().isoformat()
            })
            
            return result
            
        except Exception as e:
            logger.error(f"股票对比失败: {e}")
            raise
    
    def _align_data(self, stocks_data: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """
        对齐股票数据的时间范围
        
        Args:
            stocks_data: 股票数据字典
            
        Returns:
            对齐后的数据字典
        """
        if not stocks_data:
            return {}
        
        # 找到所有股票的共同时间范围
        all_dates = []
        for symbol, data in stocks_data.items():
            dates = set(data["data"]["date"].dt.date)
            all_dates.append(dates)
        
        # 计算交集
        common_dates = set.intersection(*all_dates)
        
        if len(common_dates) < self.min_data_points:
            logger.warning(f"共同交易日不足{self.min_data_points}天，使用并集")
            # 如果交集太小，使用并集并填充缺失值
            all_dates_union = set.union(*all_dates)
            common_dates = all_dates_union
        
        # 过滤数据到共同时间范围
        aligned_data = {}
        for symbol, data in stocks_data.items():
            df = data["data"].copy()
            df["date_only"] = df["date"].dt.date
            
            # 筛选共同日期
            filtered_df = df[df["date_only"].isin(common_dates)].copy()
            filtered_df = filtered_df.sort_values("date").reset_index(drop=True)
            
            if len(filtered_df) >= self.min_data_points:
                aligned_data[symbol] = {
                    "data": filtered_df,
                    "name": data["name"]
                }
        
        return aligned_data
    
    def _compare_prices(
        self,
        aligned_data: Dict[str, Dict[str, Any]],
        normalization: NormalizationMethod
    ) -> Dict[str, Any]:
        """
        价格对比
        
        Args:
            aligned_data: 对齐的数据
            normalization: 标准化方法
            
        Returns:
            价格对比结果
        """
        price_data = {}
        comparison_data = []
        
        for symbol, data in aligned_data.items():
            df = data["data"]
            prices = df["close"].values
            dates = df["date"].values
            
            # 标准化处理
            if normalization == NormalizationMethod.PERCENTAGE:
                # 以第一个价格为基准计算百分比变化
                normalized_prices = (prices / prices[0] - 1) * 100
            elif normalization == NormalizationMethod.BASE_100:
                # 以100为基准
                normalized_prices = prices / prices[0] * 100
            elif normalization == NormalizationMethod.Z_SCORE:
                # Z分数标准化
                normalized_prices = (prices - np.mean(prices)) / np.std(prices)
            elif normalization == NormalizationMethod.MIN_MAX:
                # 最小-最大标准化
                normalized_prices = (prices - np.min(prices)) / (np.max(prices) - np.min(prices))
            else:
                # 不标准化
                normalized_prices = prices
            
            price_data[symbol] = {
                "dates": [d.strftime("%Y-%m-%d") for d in dates],
                "original_prices": prices.tolist(),
                "normalized_prices": normalized_prices.tolist(),
                "name": data["name"]
            }
            
            # 计算统计指标
            returns = np.diff(prices) / prices[:-1]
            comparison_data.append({
                "symbol": symbol,
                "name": data["name"],
                "start_price": prices[0],
                "end_price": prices[-1],
                "total_return": (prices[-1] / prices[0] - 1) * 100,
                "volatility": np.std(returns) * np.sqrt(252) * 100,  # 年化波动率
                "max_price": np.max(prices),
                "min_price": np.min(prices),
                "avg_price": np.mean(prices)
            })
        
        return {
            "price_data": price_data,
            "comparison_metrics": comparison_data,
            "summary": self._generate_price_summary(comparison_data)
        }
    
    def _compare_returns(
        self,
        aligned_data: Dict[str, Dict[str, Any]],
        normalization: NormalizationMethod
    ) -> Dict[str, Any]:
        """
        收益率对比
        
        Args:
            aligned_data: 对齐的数据
            normalization: 标准化方法
            
        Returns:
            收益率对比结果
        """
        returns_data = {}
        comparison_data = []
        
        for symbol, data in aligned_data.items():
            df = data["data"]
            prices = df["close"].values
            dates = df["date"].values
            
            # 计算日收益率
            daily_returns = np.diff(prices) / prices[:-1] * 100
            
            # 计算累计收益率
            cumulative_returns = np.cumprod(1 + daily_returns / 100) - 1
            cumulative_returns = np.insert(cumulative_returns, 0, 0) * 100  # 添加起始点0
            
            returns_data[symbol] = {
                "dates": [d.strftime("%Y-%m-%d") for d in dates],
                "daily_returns": np.insert(daily_returns, 0, 0).tolist(),  # 添加起始点0
                "cumulative_returns": cumulative_returns.tolist(),
                "name": data["name"]
            }
            
            # 计算收益率统计指标
            comparison_data.append({
                "symbol": symbol,
                "name": data["name"],
                "total_return": cumulative_returns[-1],
                "annualized_return": (np.power(1 + cumulative_returns[-1] / 100, 252 / len(daily_returns)) - 1) * 100,
                "volatility": np.std(daily_returns) * np.sqrt(252),
                "sharpe_ratio": np.mean(daily_returns) / np.std(daily_returns) * np.sqrt(252) if np.std(daily_returns) > 0 else 0,
                "max_daily_return": np.max(daily_returns),
                "min_daily_return": np.min(daily_returns),
                "positive_days": np.sum(daily_returns > 0),
                "negative_days": np.sum(daily_returns < 0),
                "win_rate": np.sum(daily_returns > 0) / len(daily_returns) * 100
            })
        
        return {
            "returns_data": returns_data,
            "comparison_metrics": comparison_data,
            "summary": self._generate_returns_summary(comparison_data)
        }
    
    def _compare_volumes(
        self,
        aligned_data: Dict[str, Dict[str, Any]],
        normalization: NormalizationMethod
    ) -> Dict[str, Any]:
        """
        成交量对比
        
        Args:
            aligned_data: 对齐的数据
            normalization: 标准化方法
            
        Returns:
            成交量对比结果
        """
        volume_data = {}
        comparison_data = []
        
        for symbol, data in aligned_data.items():
            df = data["data"]
            volumes = df["volume"].values
            dates = df["date"].values
            
            # 标准化处理
            if normalization == NormalizationMethod.PERCENTAGE:
                normalized_volumes = (volumes / np.mean(volumes) - 1) * 100
            elif normalization == NormalizationMethod.Z_SCORE:
                normalized_volumes = (volumes - np.mean(volumes)) / np.std(volumes)
            elif normalization == NormalizationMethod.MIN_MAX:
                normalized_volumes = (volumes - np.min(volumes)) / (np.max(volumes) - np.min(volumes))
            else:
                normalized_volumes = volumes
            
            volume_data[symbol] = {
                "dates": [d.strftime("%Y-%m-%d") for d in dates],
                "original_volumes": volumes.tolist(),
                "normalized_volumes": normalized_volumes.tolist(),
                "name": data["name"]
            }
            
            # 计算成交量统计指标
            comparison_data.append({
                "symbol": symbol,
                "name": data["name"],
                "avg_volume": np.mean(volumes),
                "max_volume": np.max(volumes),
                "min_volume": np.min(volumes),
                "volume_volatility": np.std(volumes) / np.mean(volumes) * 100,
                "total_volume": np.sum(volumes),
                "volume_trend": "上升" if volumes[-10:].mean() > volumes[:10].mean() else "下降"
            })
        
        return {
            "volume_data": volume_data,
            "comparison_metrics": comparison_data,
            "summary": self._generate_volume_summary(comparison_data)
        }
    
    def _compare_volatility(self, aligned_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        波动率对比
        
        Args:
            aligned_data: 对齐的数据
            
        Returns:
            波动率对比结果
        """
        volatility_data = {}
        comparison_data = []
        
        for symbol, data in aligned_data.items():
            df = data["data"]
            prices = df["close"].values
            dates = df["date"].values
            
            # 计算日收益率
            daily_returns = np.diff(prices) / prices[:-1]
            
            # 计算滚动波动率（20日）
            window = 20
            rolling_volatility = []
            
            for i in range(len(daily_returns)):
                if i < window - 1:
                    rolling_volatility.append(np.nan)
                else:
                    window_returns = daily_returns[i - window + 1:i + 1]
                    vol = np.std(window_returns) * np.sqrt(252) * 100  # 年化波动率
                    rolling_volatility.append(vol)
            
            volatility_data[symbol] = {
                "dates": [d.strftime("%Y-%m-%d") for d in dates[1:]],  # 去掉第一个日期
                "rolling_volatility": rolling_volatility,
                "name": data["name"]
            }
            
            # 计算波动率统计指标
            valid_volatility = [v for v in rolling_volatility if not np.isnan(v)]
            
            comparison_data.append({
                "symbol": symbol,
                "name": data["name"],
                "avg_volatility": np.mean(valid_volatility) if valid_volatility else 0,
                "max_volatility": np.max(valid_volatility) if valid_volatility else 0,
                "min_volatility": np.min(valid_volatility) if valid_volatility else 0,
                "current_volatility": valid_volatility[-1] if valid_volatility else 0,
                "volatility_trend": "上升" if len(valid_volatility) > 10 and valid_volatility[-5:] > valid_volatility[-10:-5] else "下降"
            })
        
        return {
            "volatility_data": volatility_data,
            "comparison_metrics": comparison_data,
            "summary": self._generate_volatility_summary(comparison_data)
        }
    
    def _compare_correlation(self, aligned_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        相关性对比
        
        Args:
            aligned_data: 对齐的数据
            
        Returns:
            相关性对比结果
        """
        symbols = list(aligned_data.keys())
        
        # 构建价格矩阵
        price_matrix = []
        for symbol in symbols:
            prices = aligned_data[symbol]["data"]["close"].values
            returns = np.diff(prices) / prices[:-1]  # 使用收益率计算相关性
            price_matrix.append(returns)
        
        price_matrix = np.array(price_matrix)
        
        # 计算相关性矩阵
        correlation_matrix = np.corrcoef(price_matrix)
        
        # 构建相关性数据
        correlation_data = []
        for i, symbol1 in enumerate(symbols):
            row = []
            for j, symbol2 in enumerate(symbols):
                correlation = correlation_matrix[i, j]
                row.append({
                    "symbol1": symbol1,
                    "symbol2": symbol2,
                    "correlation": correlation,
                    "strength": self._interpret_correlation(correlation)
                })
            correlation_data.append(row)
        
        # 找出最高和最低相关性（排除自相关）
        correlations = []
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                correlations.append({
                    "pair": f"{symbols[i]}-{symbols[j]}",
                    "correlation": correlation_matrix[i, j],
                    "symbol1": symbols[i],
                    "symbol2": symbols[j]
                })
        
        correlations.sort(key=lambda x: abs(x["correlation"]), reverse=True)
        
        return {
            "correlation_matrix": {
                "symbols": symbols,
                "matrix": correlation_matrix.tolist(),
                "data": correlation_data
            },
            "highest_correlations": correlations[:5],
            "lowest_correlations": correlations[-5:],
            "summary": self._generate_correlation_summary(correlations)
        }
    
    def _compare_technical_indicators(self, aligned_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        技术指标对比
        
        Args:
            aligned_data: 对齐的数据
            
        Returns:
            技术指标对比结果
        """
        technical_data = {}
        comparison_data = []
        
        for symbol, data in aligned_data.items():
            df = data["data"].copy()
            
            # 计算技术指标
            # 移动平均线
            df["ma5"] = df["close"].rolling(window=5).mean()
            df["ma20"] = df["close"].rolling(window=20).mean()
            df["ma60"] = df["close"].rolling(window=60).mean()
            
            # RSI
            df["rsi"] = self._calculate_rsi(df["close"])
            
            # MACD
            macd_data = self._calculate_macd(df["close"])
            df["macd"] = macd_data["macd"]
            df["signal"] = macd_data["signal"]
            df["histogram"] = macd_data["histogram"]
            
            # 布林带
            bollinger_data = self._calculate_bollinger_bands(df["close"])
            df["bb_upper"] = bollinger_data["upper"]
            df["bb_middle"] = bollinger_data["middle"]
            df["bb_lower"] = bollinger_data["lower"]
            
            technical_data[symbol] = {
                "dates": df["date"].dt.strftime("%Y-%m-%d").tolist(),
                "close": df["close"].tolist(),
                "ma5": df["ma5"].tolist(),
                "ma20": df["ma20"].tolist(),
                "ma60": df["ma60"].tolist(),
                "rsi": df["rsi"].tolist(),
                "macd": df["macd"].tolist(),
                "signal": df["signal"].tolist(),
                "histogram": df["histogram"].tolist(),
                "bb_upper": df["bb_upper"].tolist(),
                "bb_middle": df["bb_middle"].tolist(),
                "bb_lower": df["bb_lower"].tolist(),
                "name": data["name"]
            }
            
            # 计算当前技术指标值
            latest = df.iloc[-1]
            comparison_data.append({
                "symbol": symbol,
                "name": data["name"],
                "current_price": latest["close"],
                "ma5": latest["ma5"],
                "ma20": latest["ma20"],
                "ma60": latest["ma60"],
                "rsi": latest["rsi"],
                "macd": latest["macd"],
                "signal": latest["signal"],
                "bb_position": (latest["close"] - latest["bb_lower"]) / (latest["bb_upper"] - latest["bb_lower"]) * 100,
                "trend_signal": self._analyze_trend_signal(latest)
            })
        
        return {
            "technical_data": technical_data,
            "comparison_metrics": comparison_data,
            "summary": self._generate_technical_summary(comparison_data)
        }
    
    def _calculate_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """计算MACD指标"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line
        
        return {
            "macd": macd,
            "signal": signal_line,
            "histogram": histogram
        }
    
    def _calculate_bollinger_bands(self, prices: pd.Series, window: int = 20, std_dev: int = 2) -> Dict[str, pd.Series]:
        """计算布林带"""
        middle = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        return {
            "upper": upper,
            "middle": middle,
            "lower": lower
        }
    
    def _analyze_trend_signal(self, latest_data: pd.Series) -> str:
        """分析趋势信号"""
        signals = []
        
        # MA信号
        if latest_data["close"] > latest_data["ma20"]:
            signals.append("MA看涨")
        else:
            signals.append("MA看跌")
        
        # RSI信号
        rsi = latest_data["rsi"]
        if rsi > 70:
            signals.append("RSI超买")
        elif rsi < 30:
            signals.append("RSI超卖")
        else:
            signals.append("RSI中性")
        
        # MACD信号
        if latest_data["macd"] > latest_data["signal"]:
            signals.append("MACD看涨")
        else:
            signals.append("MACD看跌")
        
        return "；".join(signals)
    
    def _interpret_correlation(self, correlation: float) -> str:
        """解释相关性强度"""
        abs_corr = abs(correlation)
        if abs_corr > 0.8:
            return "强相关"
        elif abs_corr > 0.6:
            return "中等相关"
        elif abs_corr > 0.3:
            return "弱相关"
        else:
            return "无相关"
    
    def _generate_price_summary(self, comparison_data: List[Dict[str, Any]]) -> str:
        """生成价格对比总结"""
        best_performer = max(comparison_data, key=lambda x: x["total_return"])
        worst_performer = min(comparison_data, key=lambda x: x["total_return"])
        
        return f"最佳表现：{best_performer['name']}（{best_performer['total_return']:.2f}%）；" \
               f"最差表现：{worst_performer['name']}（{worst_performer['total_return']:.2f}%）"
    
    def _generate_returns_summary(self, comparison_data: List[Dict[str, Any]]) -> str:
        """生成收益率对比总结"""
        best_sharpe = max(comparison_data, key=lambda x: x["sharpe_ratio"])
        highest_vol = max(comparison_data, key=lambda x: x["volatility"])
        
        return f"最佳夏普比率：{best_sharpe['name']}（{best_sharpe['sharpe_ratio']:.2f}）；" \
               f"最高波动率：{highest_vol['name']}（{highest_vol['volatility']:.2f}%）"
    
    def _generate_volume_summary(self, comparison_data: List[Dict[str, Any]]) -> str:
        """生成成交量对比总结"""
        highest_volume = max(comparison_data, key=lambda x: x["avg_volume"])
        most_volatile = max(comparison_data, key=lambda x: x["volume_volatility"])
        
        return f"最高成交量：{highest_volume['name']}；" \
               f"成交量最不稳定：{most_volatile['name']}"
    
    def _generate_volatility_summary(self, comparison_data: List[Dict[str, Any]]) -> str:
        """生成波动率对比总结"""
        highest_vol = max(comparison_data, key=lambda x: x["avg_volatility"])
        lowest_vol = min(comparison_data, key=lambda x: x["avg_volatility"])
        
        return f"最高波动率：{highest_vol['name']}（{highest_vol['avg_volatility']:.2f}%）；" \
               f"最低波动率：{lowest_vol['name']}（{lowest_vol['avg_volatility']:.2f}%）"
    
    def _generate_correlation_summary(self, correlations: List[Dict[str, Any]]) -> str:
        """生成相关性对比总结"""
        if not correlations:
            return "无相关性数据"
        
        highest = correlations[0]
        lowest = correlations[-1]
        
        return f"最高相关性：{highest['pair']}（{highest['correlation']:.3f}）；" \
               f"最低相关性：{lowest['pair']}（{lowest['correlation']:.3f}）"
    
    def _generate_technical_summary(self, comparison_data: List[Dict[str, Any]]) -> str:
        """生成技术指标对比总结"""
        oversold = [d for d in comparison_data if d["rsi"] < 30]
        overbought = [d for d in comparison_data if d["rsi"] > 70]
        
        summary_parts = []
        if oversold:
            summary_parts.append(f"{len(oversold)}只股票RSI超卖")
        if overbought:
            summary_parts.append(f"{len(overbought)}只股票RSI超买")
        
        if not summary_parts:
            summary_parts.append("技术指标整体中性")
        
        return "；".join(summary_parts)
