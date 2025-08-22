# -*- coding: utf-8 -*-
"""
股票服务 - 股票相关的业务逻辑
封装股票数据获取、分析和决策的复杂业务规则
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..data.sources import DataSourceManager
from ..data.processors import DataProcessor, ProcessingConfig
from ..features import HistoricalAnalysis, TechnicalIndicators, RealtimeMonitor
from ..core.exceptions import DataError, BusinessLogicError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

class InvestmentStyle(Enum):
    """投资风格"""
    CONSERVATIVE = "conservative"   # 保守型
    MODERATE = "moderate"          # 稳健型
    AGGRESSIVE = "aggressive"      # 激进型
    GROWTH = "growth"              # 成长型
    VALUE = "value"                # 价值型

class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"                    # 低风险
    MEDIUM = "medium"              # 中等风险
    HIGH = "high"                  # 高风险
    VERY_HIGH = "very_high"        # 极高风险

@dataclass
class InvestmentRecommendation:
    """投资建议"""
    symbol: str
    action: str  # buy, sell, hold
    confidence: float  # 0-1
    target_price: Optional[float]
    stop_loss: Optional[float]
    holding_period: str  # short, medium, long
    risk_level: RiskLevel
    reasons: List[str]
    timestamp: str

@dataclass
class StockProfile:
    """股票画像"""
    symbol: str
    name: str
    sector: str
    market_cap: Optional[float]
    pe_ratio: Optional[float]
    pb_ratio: Optional[float]
    dividend_yield: Optional[float]
    beta: Optional[float]
    volatility: float
    liquidity_score: float
    growth_score: float
    value_score: float
    quality_score: float
    momentum_score: float
    overall_score: float
    risk_level: RiskLevel

class StockService:
    """股票服务"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化股票服务
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 初始化组件
        from src.data.processors import StockDataProcessor
        self.data_processor = StockDataProcessor()
        self.historical_analysis = HistoricalAnalysis(data_source_manager, degradation_manager)
        self.technical_indicators = TechnicalIndicators()
        
        # 业务参数
        self.risk_free_rate = self.config.get("risk_free_rate", 0.03)  # 无风险利率
        self.market_return = self.config.get("market_return", 0.08)    # 市场平均收益率
        
        # 评分权重
        self.scoring_weights = self.config.get("scoring_weights", {
            "technical": 0.3,
            "fundamental": 0.3,
            "momentum": 0.2,
            "risk": 0.2
        })
    
    @degradation_guard(degradation_manager=None, feature="stock_analysis")
    def get_investment_recommendation(
        self,
        symbol: str,
        investment_style: InvestmentStyle = InvestmentStyle.MODERATE,
        time_horizon: str = "medium"
    ) -> InvestmentRecommendation:
        """
        获取投资建议
        
        Args:
            symbol: 股票代码
            investment_style: 投资风格
            time_horizon: 投资时间范围
            
        Returns:
            投资建议
        """
        try:
            # 获取股票画像
            stock_profile = self.get_stock_profile(symbol)
            
            # 获取技术分析
            technical_analysis = self._get_technical_analysis(symbol)
            
            # 获取基本面分析
            fundamental_analysis = self._get_fundamental_analysis(symbol)
            
            # 综合分析生成建议
            recommendation = self._generate_recommendation(
                stock_profile, technical_analysis, fundamental_analysis,
                investment_style, time_horizon
            )
            
            return recommendation
            
        except Exception as e:
            logger.error(f"获取投资建议失败 {symbol}: {e}")
            raise BusinessLogicError(f"投资建议生成失败: {e}")
    
    def get_stock_profile(self, symbol: str) -> StockProfile:
        """
        获取股票画像
        
        Args:
            symbol: 股票代码
            
        Returns:
            股票画像
        """
        try:
            # 获取基础数据
            realtime_data = self.data_source_manager.get_stock_realtime(symbol)
            if not realtime_data:
                raise DataError(f"无法获取股票实时数据: {symbol}")
            
            # 获取历史数据进行分析
            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
            
            history_data = self.data_source_manager.get_stock_history(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
            
            if not history_data or not history_data.get("data"):
                raise DataError(f"无法获取股票历史数据: {symbol}")
            
            # 计算各项评分
            volatility = self._calculate_volatility(history_data["data"])
            liquidity_score = self._calculate_liquidity_score(history_data["data"])
            growth_score = self._calculate_growth_score(history_data["data"])
            value_score = self._calculate_value_score(realtime_data)
            quality_score = self._calculate_quality_score(history_data["data"])
            momentum_score = self._calculate_momentum_score(history_data["data"])
            
            # 计算综合评分
            overall_score = (
                growth_score * 0.25 +
                value_score * 0.25 +
                quality_score * 0.25 +
                momentum_score * 0.25
            )
            
            # 评估风险等级
            risk_level = self._assess_risk_level(volatility, overall_score)
            
            return StockProfile(
                symbol=symbol,
                name=realtime_data.get("name", ""),
                sector="未知",  # 需要从其他数据源获取
                market_cap=None,  # 需要计算
                pe_ratio=None,    # 需要从基本面数据获取
                pb_ratio=None,    # 需要从基本面数据获取
                dividend_yield=None,  # 需要从基本面数据获取
                beta=None,        # 需要计算
                volatility=volatility,
                liquidity_score=liquidity_score,
                growth_score=growth_score,
                value_score=value_score,
                quality_score=quality_score,
                momentum_score=momentum_score,
                overall_score=overall_score,
                risk_level=risk_level
            )
            
        except Exception as e:
            logger.error(f"获取股票画像失败 {symbol}: {e}")
            raise BusinessLogicError(f"股票画像生成失败: {e}")
    
    def _get_technical_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取技术分析"""
        try:
            # 获取历史数据
            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - timedelta(days=180)).strftime("%Y%m%d")
            
            history_data = self.data_source_manager.get_stock_history(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )
            
            if not history_data or not history_data.get("data"):
                return {"signal": "neutral", "confidence": 0.5}
            
            # 转换为DataFrame
            import pandas as pd
            df = pd.DataFrame(history_data["data"])
            df["date"] = pd.to_datetime(df["date"])
            
            # 计算技术指标
            technical_analysis = self.technical_indicators.calculate_all_indicators(df, symbol)
            
            return {
                "signal": technical_analysis.overall_signal.value,
                "confidence": abs(technical_analysis.overall_score),
                "indicators": technical_analysis.indicators,
                "summary": technical_analysis.summary
            }
            
        except Exception as e:
            logger.error(f"技术分析失败 {symbol}: {e}")
            return {"signal": "neutral", "confidence": 0.5}
    
    def _get_fundamental_analysis(self, symbol: str) -> Dict[str, Any]:
        """获取基本面分析"""
        # 简化的基本面分析，实际应该从财务数据源获取
        return {
            "pe_ratio": None,
            "pb_ratio": None,
            "roe": None,
            "debt_ratio": None,
            "revenue_growth": None,
            "profit_growth": None,
            "score": 0.6  # 默认评分
        }
    
    def _calculate_volatility(self, data: List[Dict[str, Any]]) -> float:
        """计算波动率"""
        if len(data) < 2:
            return 0.0
        
        import pandas as pd
        df = pd.DataFrame(data)
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        
        # 计算日收益率
        returns = df["close"].pct_change().dropna()
        
        # 年化波动率
        volatility = returns.std() * (252 ** 0.5)
        
        return volatility
    
    def _calculate_liquidity_score(self, data: List[Dict[str, Any]]) -> float:
        """计算流动性评分"""
        if not data:
            return 0.0
        
        import pandas as pd
        df = pd.DataFrame(data)
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce")
        
        # 基于成交量计算流动性评分
        avg_volume = df["volume"].mean()
        
        # 简化的流动性评分
        if avg_volume > 10000000:  # 1000万股
            return 0.9
        elif avg_volume > 5000000:  # 500万股
            return 0.7
        elif avg_volume > 1000000:  # 100万股
            return 0.5
        else:
            return 0.3
    
    def _calculate_growth_score(self, data: List[Dict[str, Any]]) -> float:
        """计算成长性评分"""
        if len(data) < 60:  # 至少需要60个交易日
            return 0.5
        
        import pandas as pd
        df = pd.DataFrame(data)
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df = df.sort_values("date")
        
        # 计算不同时间段的收益率
        recent_price = df["close"].iloc[-1]
        price_1m = df["close"].iloc[-20] if len(df) >= 20 else df["close"].iloc[0]
        price_3m = df["close"].iloc[-60] if len(df) >= 60 else df["close"].iloc[0]
        
        # 计算收益率
        return_1m = (recent_price / price_1m - 1) if price_1m > 0 else 0
        return_3m = (recent_price / price_3m - 1) if price_3m > 0 else 0
        
        # 综合评分
        growth_score = (return_1m * 0.3 + return_3m * 0.7) * 2 + 0.5
        
        return max(0, min(1, growth_score))
    
    def _calculate_value_score(self, realtime_data: Dict[str, Any]) -> float:
        """计算价值评分"""
        # 简化的价值评分，实际应该基于PE、PB等指标
        price = realtime_data.get("price", 0)
        
        # 基于价格区间的简单评分
        if price < 10:
            return 0.8
        elif price < 30:
            return 0.6
        elif price < 100:
            return 0.4
        else:
            return 0.2
    
    def _calculate_quality_score(self, data: List[Dict[str, Any]]) -> float:
        """计算质量评分"""
        if not data:
            return 0.5
        
        import pandas as pd
        df = pd.DataFrame(data)
        
        # 基于数据质量和稳定性评分
        data_quality = 1.0 - df.isnull().sum().sum() / (len(df) * len(df.columns))
        
        # 价格稳定性
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        price_stability = 1.0 - df["close"].std() / df["close"].mean() if df["close"].mean() > 0 else 0
        
        return (data_quality * 0.5 + price_stability * 0.5)
    
    def _calculate_momentum_score(self, data: List[Dict[str, Any]]) -> float:
        """计算动量评分"""
        if len(data) < 20:
            return 0.5
        
        import pandas as pd
        df = pd.DataFrame(data)
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df = df.sort_values("date")
        
        # 计算移动平均
        df["ma20"] = df["close"].rolling(window=20).mean()
        
        # 当前价格相对于移动平均的位置
        current_price = df["close"].iloc[-1]
        current_ma = df["ma20"].iloc[-1]
        
        if current_ma > 0:
            momentum_score = (current_price / current_ma - 1) * 2 + 0.5
        else:
            momentum_score = 0.5
        
        return max(0, min(1, momentum_score))
    
    def _assess_risk_level(self, volatility: float, overall_score: float) -> RiskLevel:
        """评估风险等级"""
        if volatility > 0.4 or overall_score < 0.3:
            return RiskLevel.VERY_HIGH
        elif volatility > 0.3 or overall_score < 0.5:
            return RiskLevel.HIGH
        elif volatility > 0.2 or overall_score < 0.7:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _generate_recommendation(
        self,
        stock_profile: StockProfile,
        technical_analysis: Dict[str, Any],
        fundamental_analysis: Dict[str, Any],
        investment_style: InvestmentStyle,
        time_horizon: str
    ) -> InvestmentRecommendation:
        """生成投资建议"""
        
        # 综合评分
        technical_score = self._convert_signal_to_score(technical_analysis.get("signal", "neutral"))
        fundamental_score = fundamental_analysis.get("score", 0.5)
        
        # 根据投资风格调整权重
        if investment_style == InvestmentStyle.AGGRESSIVE:
            weights = {"technical": 0.5, "fundamental": 0.3, "momentum": 0.2}
        elif investment_style == InvestmentStyle.CONSERVATIVE:
            weights = {"technical": 0.2, "fundamental": 0.5, "momentum": 0.3}
        else:
            weights = {"technical": 0.35, "fundamental": 0.35, "momentum": 0.3}
        
        # 计算综合评分
        total_score = (
            technical_score * weights["technical"] +
            fundamental_score * weights["fundamental"] +
            stock_profile.momentum_score * weights["momentum"]
        )
        
        # 生成建议
        if total_score > 0.7:
            action = "buy"
            confidence = min(total_score, 0.95)
        elif total_score > 0.6:
            action = "hold"
            confidence = 0.7
        elif total_score < 0.3:
            action = "sell"
            confidence = min(1 - total_score, 0.95)
        else:
            action = "hold"
            confidence = 0.5
        
        # 生成原因
        reasons = self._generate_recommendation_reasons(
            stock_profile, technical_analysis, fundamental_analysis, action
        )
        
        return InvestmentRecommendation(
            symbol=stock_profile.symbol,
            action=action,
            confidence=confidence,
            target_price=None,  # 需要更复杂的计算
            stop_loss=None,     # 需要更复杂的计算
            holding_period=time_horizon,
            risk_level=stock_profile.risk_level,
            reasons=reasons,
            timestamp=datetime.now().isoformat()
        )
    
    def _convert_signal_to_score(self, signal: str) -> float:
        """将信号转换为评分"""
        signal_mapping = {
            "strong_buy": 0.9,
            "buy": 0.7,
            "neutral": 0.5,
            "sell": 0.3,
            "strong_sell": 0.1
        }
        return signal_mapping.get(signal, 0.5)
    
    def _generate_recommendation_reasons(
        self,
        stock_profile: StockProfile,
        technical_analysis: Dict[str, Any],
        fundamental_analysis: Dict[str, Any],
        action: str
    ) -> List[str]:
        """生成建议原因"""
        reasons = []
        
        # 技术面原因
        technical_signal = technical_analysis.get("signal", "neutral")
        if technical_signal in ["buy", "strong_buy"] and action == "buy":
            reasons.append("技术指标显示买入信号")
        elif technical_signal in ["sell", "strong_sell"] and action == "sell":
            reasons.append("技术指标显示卖出信号")
        
        # 基本面原因
        fundamental_score = fundamental_analysis.get("score", 0.5)
        if fundamental_score > 0.7 and action == "buy":
            reasons.append("基本面表现良好")
        elif fundamental_score < 0.3 and action == "sell":
            reasons.append("基本面表现较差")
        
        # 风险原因
        if stock_profile.risk_level in [RiskLevel.HIGH, RiskLevel.VERY_HIGH]:
            reasons.append("风险等级较高，需谨慎操作")
        
        # 动量原因
        if stock_profile.momentum_score > 0.7 and action == "buy":
            reasons.append("价格动量良好")
        elif stock_profile.momentum_score < 0.3 and action == "sell":
            reasons.append("价格动量疲弱")
        
        return reasons if reasons else ["综合分析结果"]
