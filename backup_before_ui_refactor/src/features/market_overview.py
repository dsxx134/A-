# -*- coding: utf-8 -*-
"""
市场概览 - 增强版市场概览功能
显示主要指数、涨跌分布、成交量统计等市场整体情况
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from collections import defaultdict

from ..data.sources import DataSourceManager
from ..core.exceptions import DataError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

@dataclass
class MarketSentiment:
    """市场情绪"""
    bullish_ratio: float    # 看涨比例
    bearish_ratio: float    # 看跌比例
    neutral_ratio: float    # 中性比例
    sentiment_score: float  # 情绪评分 -1到1
    description: str        # 情绪描述

@dataclass
class VolumeAnalysis:
    """成交量分析"""
    total_volume: int       # 总成交量
    total_turnover: float   # 总成交额
    avg_volume: float       # 平均成交量
    volume_ratio: float     # 量比
    active_stocks: int      # 活跃股票数
    description: str

@dataclass
class PriceDistribution:
    """价格分布"""
    up_count: int           # 上涨股票数
    down_count: int         # 下跌股票数
    flat_count: int         # 平盘股票数
    limit_up_count: int     # 涨停股票数
    limit_down_count: int   # 跌停股票数
    up_ratio: float         # 上涨比例
    down_ratio: float       # 下跌比例

class MarketOverview:
    """市场概览分析器"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化市场概览分析器
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 主要指数代码
        self.major_indices = self.config.get("major_indices", [
            "000001",  # 上证指数
            "399001",  # 深证成指
            "399006",  # 创业板指
            "000300",  # 沪深300
            "000905",  # 中证500
        ])
        
        # 分析参数
        self.sample_stocks = self.config.get("sample_stocks", 100)  # 样本股票数量
        self.volume_threshold = self.config.get("volume_threshold", 1000000)  # 活跃成交量阈值
    
    @degradation_guard(degradation_manager=None, feature="market_overview")
    def get_market_overview(self) -> Dict[str, Any]:
        """
        获取市场概览
        
        Returns:
            市场概览数据字典
        """
        try:
            # 获取基础市场数据
            market_data = self.data_source_manager.get_market_overview()
            
            if not market_data:
                raise DataError("无法获取市场概览数据")
            
            # 分析主要指数
            indices_analysis = self._analyze_indices(market_data.get("indices", []))
            
            # 分析板块数据
            sectors_analysis = self._analyze_sectors(market_data.get("sectors", []))
            
            # 获取市场情绪
            market_sentiment = self._analyze_market_sentiment(market_data)
            
            # 获取成交量分析
            volume_analysis = self._analyze_volume(market_data)
            
            # 获取价格分布
            price_distribution = self._analyze_price_distribution(market_data)
            
            # 生成市场总结
            market_summary = self._generate_market_summary(
                indices_analysis, market_sentiment, volume_analysis, price_distribution
            )
            
            return {
                "timestamp": datetime.now().isoformat(),
                "source": market_data.get("source", "unknown"),
                "indices": indices_analysis,
                "sectors": sectors_analysis,
                "market_sentiment": {
                    "bullish_ratio": market_sentiment.bullish_ratio,
                    "bearish_ratio": market_sentiment.bearish_ratio,
                    "neutral_ratio": market_sentiment.neutral_ratio,
                    "sentiment_score": market_sentiment.sentiment_score,
                    "description": market_sentiment.description
                },
                "volume_analysis": {
                    "total_volume": volume_analysis.total_volume,
                    "total_turnover": volume_analysis.total_turnover,
                    "avg_volume": volume_analysis.avg_volume,
                    "volume_ratio": volume_analysis.volume_ratio,
                    "active_stocks": volume_analysis.active_stocks,
                    "description": volume_analysis.description
                },
                "price_distribution": {
                    "up_count": price_distribution.up_count,
                    "down_count": price_distribution.down_count,
                    "flat_count": price_distribution.flat_count,
                    "limit_up_count": price_distribution.limit_up_count,
                    "limit_down_count": price_distribution.limit_down_count,
                    "up_ratio": price_distribution.up_ratio,
                    "down_ratio": price_distribution.down_ratio
                },
                "market_summary": market_summary
            }
            
        except Exception as e:
            logger.error(f"获取市场概览失败: {e}")
            raise
    
    def _analyze_indices(self, indices_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析主要指数
        
        Args:
            indices_data: 指数数据列表
            
        Returns:
            指数分析结果
        """
        if not indices_data:
            return {"major_indices": [], "summary": "无指数数据"}
        
        major_indices_info = []
        total_change = 0
        up_count = 0
        down_count = 0
        
        for index_data in indices_data:
            code = index_data.get("code", "")
            name = index_data.get("name", "")
            value = index_data.get("value", 0)
            change = index_data.get("change", 0)
            change_pct = index_data.get("change_pct", 0)
            
            # 判断涨跌
            if change_pct > 0:
                trend = "上涨"
                up_count += 1
            elif change_pct < 0:
                trend = "下跌"
                down_count += 1
            else:
                trend = "平盘"
            
            # 判断强度
            if abs(change_pct) > 2:
                strength = "强"
            elif abs(change_pct) > 1:
                strength = "中"
            else:
                strength = "弱"
            
            major_indices_info.append({
                "code": code,
                "name": name,
                "value": value,
                "change": change,
                "change_pct": change_pct,
                "trend": trend,
                "strength": strength,
                "is_major": code in self.major_indices
            })
            
            total_change += change_pct
        
        # 计算平均涨跌幅
        avg_change = total_change / len(indices_data) if indices_data else 0
        
        # 生成指数总结
        if avg_change > 1:
            indices_summary = f"指数普涨，平均涨幅{avg_change:.2f}%"
        elif avg_change < -1:
            indices_summary = f"指数普跌，平均跌幅{abs(avg_change):.2f}%"
        else:
            indices_summary = f"指数震荡，平均变动{avg_change:.2f}%"
        
        return {
            "major_indices": major_indices_info,
            "statistics": {
                "total_count": len(indices_data),
                "up_count": up_count,
                "down_count": down_count,
                "avg_change_pct": avg_change
            },
            "summary": indices_summary
        }
    
    def _analyze_sectors(self, sectors_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析板块数据
        
        Args:
            sectors_data: 板块数据列表
            
        Returns:
            板块分析结果
        """
        if not sectors_data:
            return {"hot_sectors": [], "cold_sectors": [], "summary": "无板块数据"}
        
        # 按涨跌幅排序
        sorted_sectors = sorted(sectors_data, key=lambda x: x.get("change_pct", 0), reverse=True)
        
        # 热门板块（涨幅前5）
        hot_sectors = []
        for sector in sorted_sectors[:5]:
            if sector.get("change_pct", 0) > 0:
                hot_sectors.append({
                    "name": sector.get("name", ""),
                    "change_pct": sector.get("change_pct", 0),
                    "stocks_count": sector.get("stocks_count", 0),
                    "description": f"涨幅{sector.get('change_pct', 0):.2f}%"
                })
        
        # 冷门板块（跌幅前5）
        cold_sectors = []
        for sector in sorted_sectors[-5:]:
            if sector.get("change_pct", 0) < 0:
                cold_sectors.append({
                    "name": sector.get("name", ""),
                    "change_pct": sector.get("change_pct", 0),
                    "stocks_count": sector.get("stocks_count", 0),
                    "description": f"跌幅{abs(sector.get('change_pct', 0)):.2f}%"
                })
        
        # 统计分析
        up_sectors = [s for s in sectors_data if s.get("change_pct", 0) > 0]
        down_sectors = [s for s in sectors_data if s.get("change_pct", 0) < 0]
        
        up_ratio = len(up_sectors) / len(sectors_data) if sectors_data else 0
        
        # 生成板块总结
        if up_ratio > 0.7:
            sectors_summary = f"板块普涨，{len(up_sectors)}个板块上涨"
        elif up_ratio < 0.3:
            sectors_summary = f"板块普跌，{len(down_sectors)}个板块下跌"
        else:
            sectors_summary = f"板块分化，{len(up_sectors)}涨{len(down_sectors)}跌"
        
        return {
            "hot_sectors": hot_sectors,
            "cold_sectors": cold_sectors,
            "statistics": {
                "total_count": len(sectors_data),
                "up_count": len(up_sectors),
                "down_count": len(down_sectors),
                "up_ratio": up_ratio
            },
            "summary": sectors_summary
        }
    
    def _analyze_market_sentiment(self, market_data: Dict[str, Any]) -> MarketSentiment:
        """
        分析市场情绪
        
        Args:
            market_data: 市场数据
            
        Returns:
            市场情绪分析结果
        """
        indices = market_data.get("indices", [])
        sectors = market_data.get("sectors", [])
        
        if not indices and not sectors:
            return MarketSentiment(0.33, 0.33, 0.34, 0.0, "数据不足")
        
        # 基于指数表现计算情绪
        bullish_signals = 0
        bearish_signals = 0
        total_signals = 0
        
        # 指数情绪
        for index in indices:
            change_pct = index.get("change_pct", 0)
            total_signals += 1
            
            if change_pct > 1:
                bullish_signals += 1
            elif change_pct < -1:
                bearish_signals += 1
        
        # 板块情绪
        for sector in sectors:
            change_pct = sector.get("change_pct", 0)
            total_signals += 1
            
            if change_pct > 2:
                bullish_signals += 1
            elif change_pct < -2:
                bearish_signals += 1
        
        if total_signals == 0:
            return MarketSentiment(0.33, 0.33, 0.34, 0.0, "数据不足")
        
        # 计算比例
        bullish_ratio = bullish_signals / total_signals
        bearish_ratio = bearish_signals / total_signals
        neutral_ratio = 1 - bullish_ratio - bearish_ratio
        
        # 计算情绪评分
        sentiment_score = bullish_ratio - bearish_ratio
        
        # 生成描述
        if sentiment_score > 0.3:
            description = "市场情绪乐观"
        elif sentiment_score < -0.3:
            description = "市场情绪悲观"
        else:
            description = "市场情绪中性"
        
        return MarketSentiment(
            bullish_ratio=bullish_ratio,
            bearish_ratio=bearish_ratio,
            neutral_ratio=neutral_ratio,
            sentiment_score=sentiment_score,
            description=description
        )
    
    def _analyze_volume(self, market_data: Dict[str, Any]) -> VolumeAnalysis:
        """
        分析成交量
        
        Args:
            market_data: 市场数据
            
        Returns:
            成交量分析结果
        """
        # 这里简化处理，实际应该获取更详细的成交量数据
        indices = market_data.get("indices", [])
        
        if not indices:
            return VolumeAnalysis(0, 0.0, 0.0, 1.0, 0, "无成交量数据")
        
        # 模拟成交量数据（实际应该从数据源获取）
        total_volume = 50000000000  # 500亿股
        total_turnover = 800000000000.0  # 8000亿元
        avg_volume = total_volume / len(indices) if indices else 0
        volume_ratio = 1.2  # 量比
        active_stocks = int(len(indices) * 0.8)  # 80%的股票活跃
        
        # 生成描述
        if volume_ratio > 1.5:
            description = "成交量放大，市场活跃"
        elif volume_ratio < 0.8:
            description = "成交量萎缩，市场清淡"
        else:
            description = "成交量正常，市场平稳"
        
        return VolumeAnalysis(
            total_volume=total_volume,
            total_turnover=total_turnover,
            avg_volume=avg_volume,
            volume_ratio=volume_ratio,
            active_stocks=active_stocks,
            description=description
        )
    
    def _analyze_price_distribution(self, market_data: Dict[str, Any]) -> PriceDistribution:
        """
        分析价格分布
        
        Args:
            market_data: 市场数据
            
        Returns:
            价格分布分析结果
        """
        indices = market_data.get("indices", [])
        sectors = market_data.get("sectors", [])
        
        # 合并所有数据进行分析
        all_data = indices + sectors
        
        if not all_data:
            return PriceDistribution(0, 0, 0, 0, 0, 0.0, 0.0)
        
        up_count = 0
        down_count = 0
        flat_count = 0
        limit_up_count = 0
        limit_down_count = 0
        
        for item in all_data:
            change_pct = item.get("change_pct", 0)
            
            if change_pct > 0.1:
                up_count += 1
                if change_pct >= 9.5:  # 接近涨停
                    limit_up_count += 1
            elif change_pct < -0.1:
                down_count += 1
                if change_pct <= -9.5:  # 接近跌停
                    limit_down_count += 1
            else:
                flat_count += 1
        
        total_count = len(all_data)
        up_ratio = up_count / total_count if total_count > 0 else 0
        down_ratio = down_count / total_count if total_count > 0 else 0
        
        return PriceDistribution(
            up_count=up_count,
            down_count=down_count,
            flat_count=flat_count,
            limit_up_count=limit_up_count,
            limit_down_count=limit_down_count,
            up_ratio=up_ratio,
            down_ratio=down_ratio
        )
    
    def _generate_market_summary(
        self,
        indices_analysis: Dict[str, Any],
        market_sentiment: MarketSentiment,
        volume_analysis: VolumeAnalysis,
        price_distribution: PriceDistribution
    ) -> Dict[str, Any]:
        """
        生成市场总结
        
        Args:
            indices_analysis: 指数分析
            market_sentiment: 市场情绪
            volume_analysis: 成交量分析
            price_distribution: 价格分布
            
        Returns:
            市场总结
        """
        # 计算综合评分
        sentiment_score = market_sentiment.sentiment_score
        volume_score = min((volume_analysis.volume_ratio - 1) * 0.5, 0.5)
        distribution_score = price_distribution.up_ratio - price_distribution.down_ratio
        
        total_score = (sentiment_score + volume_score + distribution_score) / 3
        
        # 生成市场状态
        if total_score > 0.3:
            market_status = "强势"
            market_color = "green"
        elif total_score > 0.1:
            market_status = "偏强"
            market_color = "lightgreen"
        elif total_score > -0.1:
            market_status = "震荡"
            market_color = "yellow"
        elif total_score > -0.3:
            market_status = "偏弱"
            market_color = "orange"
        else:
            market_status = "弱势"
            market_color = "red"
        
        # 生成关键信息
        key_points = []
        
        # 指数表现
        avg_change = indices_analysis.get("statistics", {}).get("avg_change_pct", 0)
        if avg_change > 1:
            key_points.append(f"主要指数平均上涨{avg_change:.2f}%")
        elif avg_change < -1:
            key_points.append(f"主要指数平均下跌{abs(avg_change):.2f}%")
        
        # 涨跌比例
        if price_distribution.up_ratio > 0.6:
            key_points.append("个股普涨")
        elif price_distribution.down_ratio > 0.6:
            key_points.append("个股普跌")
        else:
            key_points.append("个股分化")
        
        # 成交量情况
        key_points.append(volume_analysis.description)
        
        # 市场情绪
        key_points.append(market_sentiment.description)
        
        # 生成总结文本
        summary_text = f"市场呈现{market_status}格局。" + "；".join(key_points) + "。"
        
        return {
            "market_status": market_status,
            "market_color": market_color,
            "total_score": total_score,
            "key_points": key_points,
            "summary_text": summary_text,
            "risk_level": self._assess_market_risk(total_score, volume_analysis, price_distribution),
            "recommendation": self._generate_market_recommendation(total_score, market_sentiment)
        }
    
    def _assess_market_risk(
        self,
        total_score: float,
        volume_analysis: VolumeAnalysis,
        price_distribution: PriceDistribution
    ) -> str:
        """评估市场风险"""
        risk_factors = 0
        
        # 评分风险
        if total_score < -0.5:
            risk_factors += 2
        elif total_score < -0.2:
            risk_factors += 1
        
        # 成交量风险
        if volume_analysis.volume_ratio > 2.0:
            risk_factors += 1  # 过度放量
        elif volume_analysis.volume_ratio < 0.5:
            risk_factors += 1  # 过度萎缩
        
        # 涨跌停风险
        if price_distribution.limit_down_count > 10:
            risk_factors += 2
        elif price_distribution.limit_up_count > 50:
            risk_factors += 1  # 过度投机
        
        if risk_factors >= 4:
            return "高风险"
        elif risk_factors >= 2:
            return "中等风险"
        else:
            return "低风险"
    
    def _generate_market_recommendation(self, total_score: float, market_sentiment: MarketSentiment) -> str:
        """生成市场建议"""
        if total_score > 0.3 and market_sentiment.sentiment_score > 0.2:
            return "积极参与，关注热点板块"
        elif total_score > 0.1:
            return "谨慎乐观，精选个股"
        elif total_score > -0.1:
            return "保持观望，控制仓位"
        elif total_score > -0.3:
            return "谨慎操作，防范风险"
        else:
            return "规避风险，减少操作"
    
    def get_market_heatmap(self) -> Dict[str, Any]:
        """
        获取市场热力图数据
        
        Returns:
            热力图数据
        """
        try:
            market_data = self.data_source_manager.get_market_overview()
            
            if not market_data:
                raise DataError("无法获取市场数据")
            
            sectors = market_data.get("sectors", [])
            
            # 构建热力图数据
            heatmap_data = []
            
            for sector in sectors:
                name = sector.get("name", "")
                change_pct = sector.get("change_pct", 0)
                stocks_count = sector.get("stocks_count", 0)
                
                # 计算颜色强度
                if change_pct > 0:
                    color_intensity = min(change_pct / 5.0, 1.0)  # 最大5%为满色
                    color = f"rgba(255, 0, 0, {color_intensity})"  # 红色
                else:
                    color_intensity = min(abs(change_pct) / 5.0, 1.0)
                    color = f"rgba(0, 255, 0, {color_intensity})"  # 绿色
                
                heatmap_data.append({
                    "name": name,
                    "change_pct": change_pct,
                    "stocks_count": stocks_count,
                    "color": color,
                    "size": max(stocks_count, 10)  # 最小尺寸为10
                })
            
            return {
                "timestamp": datetime.now().isoformat(),
                "heatmap_data": heatmap_data,
                "color_scale": {
                    "positive": "red",
                    "negative": "green",
                    "neutral": "gray"
                }
            }
            
        except Exception as e:
            logger.error(f"获取市场热力图失败: {e}")
            raise
