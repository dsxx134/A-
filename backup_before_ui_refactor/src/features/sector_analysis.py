# -*- coding: utf-8 -*-
"""
板块分析 - 板块分析功能
显示板块涨跌、热点板块、板块轮动等
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

from ..data.sources import DataSourceManager
from ..core.exceptions import DataError
from ..core.degradation import DegradationManager, degradation_guard

logger = logging.getLogger(__name__)

class SectorTrend(Enum):
    """板块趋势"""
    STRONG_UP = "strong_up"         # 强势上涨
    MODERATE_UP = "moderate_up"     # 温和上涨
    SIDEWAYS = "sideways"           # 横盘整理
    MODERATE_DOWN = "moderate_down" # 温和下跌
    STRONG_DOWN = "strong_down"     # 强势下跌

class RotationPhase(Enum):
    """轮动阶段"""
    LEADING = "leading"             # 领涨阶段
    LAGGING = "lagging"             # 滞涨阶段
    WEAKENING = "weakening"         # 走弱阶段
    RECOVERING = "recovering"       # 恢复阶段

@dataclass
class SectorMetrics:
    """板块指标"""
    name: str
    change_pct: float
    volume_ratio: float
    stocks_count: int
    up_stocks: int
    down_stocks: int
    flat_stocks: int
    avg_amplitude: float
    market_cap_weight: float
    trend: SectorTrend
    strength_score: float
    momentum_score: float

@dataclass
class HotSector:
    """热点板块"""
    name: str
    change_pct: float
    volume_ratio: float
    momentum: float
    duration: int  # 热度持续天数
    reason: str    # 热点原因
    risk_level: str

@dataclass
class SectorRotation:
    """板块轮动"""
    from_sector: str
    to_sector: str
    rotation_strength: float
    phase: RotationPhase
    description: str

class SectorAnalysis:
    """板块分析器"""
    
    def __init__(
        self,
        data_source_manager: DataSourceManager,
        degradation_manager: Optional[DegradationManager] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化板块分析器
        
        Args:
            data_source_manager: 数据源管理器
            degradation_manager: 降级管理器
            config: 配置字典
        """
        self.data_source_manager = data_source_manager
        self.degradation_manager = degradation_manager or DegradationManager()
        self.config = config or {}
        
        # 分析参数
        self.hot_threshold = self.config.get("hot_threshold", 3.0)  # 热点板块涨幅阈值
        self.volume_threshold = self.config.get("volume_threshold", 1.5)  # 成交量放大阈值
        self.momentum_window = self.config.get("momentum_window", 5)  # 动量计算窗口
        
        # 板块分类
        self.sector_categories = self.config.get("sector_categories", {
            "周期性": ["钢铁", "有色金属", "煤炭", "石油石化", "化工", "建筑材料"],
            "消费": ["食品饮料", "纺织服装", "家用电器", "汽车", "商业贸易", "休闲服务"],
            "成长": ["电子", "计算机", "通信", "传媒", "军工", "新能源"],
            "防御": ["银行", "保险", "公用事业", "交通运输", "房地产"],
            "主题": ["环保", "医药生物", "农林牧渔", "综合"]
        })
    
    @degradation_guard(degradation_manager=None, feature="market_overview")
    def analyze_sectors(self) -> Dict[str, Any]:
        """
        分析板块情况
        
        Returns:
            板块分析结果字典
        """
        try:
            # 获取市场概览数据
            market_data = self.data_source_manager.get_market_overview()
            
            if not market_data or not market_data.get("sectors"):
                raise DataError("无法获取板块数据")
            
            sectors_data = market_data["sectors"]
            
            # 计算板块指标
            sector_metrics = self._calculate_sector_metrics(sectors_data)
            
            # 识别热点板块
            hot_sectors = self._identify_hot_sectors(sector_metrics)
            
            # 分析板块轮动
            sector_rotation = self._analyze_sector_rotation(sector_metrics)
            
            # 板块分类分析
            category_analysis = self._analyze_by_category(sector_metrics)
            
            # 生成板块总结
            sector_summary = self._generate_sector_summary(sector_metrics, hot_sectors)
            
            return {
                "timestamp": datetime.now().isoformat(),
                "source": market_data.get("source", "unknown"),
                "sector_metrics": [
                    {
                        "name": metric.name,
                        "change_pct": metric.change_pct,
                        "volume_ratio": metric.volume_ratio,
                        "stocks_count": metric.stocks_count,
                        "up_stocks": metric.up_stocks,
                        "down_stocks": metric.down_stocks,
                        "trend": metric.trend.value,
                        "strength_score": metric.strength_score,
                        "momentum_score": metric.momentum_score
                    }
                    for metric in sector_metrics
                ],
                "hot_sectors": [
                    {
                        "name": hot.name,
                        "change_pct": hot.change_pct,
                        "volume_ratio": hot.volume_ratio,
                        "momentum": hot.momentum,
                        "duration": hot.duration,
                        "reason": hot.reason,
                        "risk_level": hot.risk_level
                    }
                    for hot in hot_sectors
                ],
                "sector_rotation": [
                    {
                        "from_sector": rotation.from_sector,
                        "to_sector": rotation.to_sector,
                        "rotation_strength": rotation.rotation_strength,
                        "phase": rotation.phase.value,
                        "description": rotation.description
                    }
                    for rotation in sector_rotation
                ],
                "category_analysis": category_analysis,
                "sector_summary": sector_summary
            }
            
        except Exception as e:
            logger.error(f"板块分析失败: {e}")
            raise
    
    def _calculate_sector_metrics(self, sectors_data: List[Dict[str, Any]]) -> List[SectorMetrics]:
        """
        计算板块指标
        
        Args:
            sectors_data: 板块数据列表
            
        Returns:
            板块指标列表
        """
        sector_metrics = []
        
        for sector in sectors_data:
            name = sector.get("name", "")
            change_pct = sector.get("change_pct", 0)
            stocks_count = sector.get("stocks_count", 0)
            
            # 模拟计算其他指标（实际应该从数据源获取）
            volume_ratio = 1.0 + (change_pct / 10.0)  # 简化的量比计算
            
            # 模拟涨跌股票数
            if change_pct > 0:
                up_stocks = int(stocks_count * 0.7)
                down_stocks = int(stocks_count * 0.2)
            elif change_pct < 0:
                up_stocks = int(stocks_count * 0.2)
                down_stocks = int(stocks_count * 0.7)
            else:
                up_stocks = int(stocks_count * 0.4)
                down_stocks = int(stocks_count * 0.4)
            
            flat_stocks = stocks_count - up_stocks - down_stocks
            
            # 计算趋势
            trend = self._determine_trend(change_pct, volume_ratio)
            
            # 计算强度评分
            strength_score = self._calculate_strength_score(change_pct, volume_ratio, up_stocks, stocks_count)
            
            # 计算动量评分
            momentum_score = self._calculate_momentum_score(change_pct, volume_ratio)
            
            sector_metrics.append(SectorMetrics(
                name=name,
                change_pct=change_pct,
                volume_ratio=volume_ratio,
                stocks_count=stocks_count,
                up_stocks=up_stocks,
                down_stocks=down_stocks,
                flat_stocks=flat_stocks,
                avg_amplitude=abs(change_pct) * 1.2,  # 简化的振幅计算
                market_cap_weight=1.0,  # 简化的权重
                trend=trend,
                strength_score=strength_score,
                momentum_score=momentum_score
            ))
        
        return sector_metrics
    
    def _determine_trend(self, change_pct: float, volume_ratio: float) -> SectorTrend:
        """
        判断板块趋势
        
        Args:
            change_pct: 涨跌幅
            volume_ratio: 量比
            
        Returns:
            板块趋势
        """
        if change_pct > 3 and volume_ratio > 1.5:
            return SectorTrend.STRONG_UP
        elif change_pct > 1:
            return SectorTrend.MODERATE_UP
        elif change_pct < -3 and volume_ratio > 1.5:
            return SectorTrend.STRONG_DOWN
        elif change_pct < -1:
            return SectorTrend.MODERATE_DOWN
        else:
            return SectorTrend.SIDEWAYS
    
    def _calculate_strength_score(self, change_pct: float, volume_ratio: float, up_stocks: int, total_stocks: int) -> float:
        """
        计算强度评分
        
        Args:
            change_pct: 涨跌幅
            volume_ratio: 量比
            up_stocks: 上涨股票数
            total_stocks: 总股票数
            
        Returns:
            强度评分 (0-100)
        """
        # 涨跌幅权重 40%
        price_score = min(abs(change_pct) / 5.0, 1.0) * 40
        
        # 量比权重 30%
        volume_score = min(volume_ratio / 2.0, 1.0) * 30
        
        # 上涨股票比例权重 30%
        up_ratio = up_stocks / total_stocks if total_stocks > 0 else 0
        ratio_score = up_ratio * 30
        
        return price_score + volume_score + ratio_score
    
    def _calculate_momentum_score(self, change_pct: float, volume_ratio: float) -> float:
        """
        计算动量评分
        
        Args:
            change_pct: 涨跌幅
            volume_ratio: 量比
            
        Returns:
            动量评分 (-100 to 100)
        """
        # 价格动量
        price_momentum = change_pct * 10  # 放大系数
        
        # 成交量动量
        volume_momentum = (volume_ratio - 1) * 20
        
        # 综合动量
        total_momentum = price_momentum + volume_momentum
        
        return max(-100, min(100, total_momentum))
    
    def _identify_hot_sectors(self, sector_metrics: List[SectorMetrics]) -> List[HotSector]:
        """
        识别热点板块
        
        Args:
            sector_metrics: 板块指标列表
            
        Returns:
            热点板块列表
        """
        hot_sectors = []
        
        for metric in sector_metrics:
            # 热点判断条件
            is_hot = (
                metric.change_pct >= self.hot_threshold and
                metric.volume_ratio >= self.volume_threshold and
                metric.strength_score >= 60
            )
            
            if is_hot:
                # 分析热点原因
                reason = self._analyze_hot_reason(metric)
                
                # 评估风险等级
                risk_level = self._assess_risk_level(metric)
                
                # 估算持续时间（简化计算）
                duration = max(1, int(metric.strength_score / 20))
                
                hot_sectors.append(HotSector(
                    name=metric.name,
                    change_pct=metric.change_pct,
                    volume_ratio=metric.volume_ratio,
                    momentum=metric.momentum_score,
                    duration=duration,
                    reason=reason,
                    risk_level=risk_level
                ))
        
        # 按强度排序
        hot_sectors.sort(key=lambda x: x.momentum, reverse=True)
        
        return hot_sectors[:10]  # 返回前10个热点板块
    
    def _analyze_hot_reason(self, metric: SectorMetrics) -> str:
        """
        分析热点原因
        
        Args:
            metric: 板块指标
            
        Returns:
            热点原因描述
        """
        reasons = []
        
        if metric.change_pct > 5:
            reasons.append("大幅上涨")
        
        if metric.volume_ratio > 2:
            reasons.append("成交量暴增")
        
        if metric.up_stocks / metric.stocks_count > 0.8:
            reasons.append("个股普涨")
        
        # 根据板块名称推测可能的原因
        sector_name = metric.name.lower()
        if "科技" in sector_name or "电子" in sector_name:
            reasons.append("科技题材")
        elif "医药" in sector_name or "生物" in sector_name:
            reasons.append("医药题材")
        elif "新能源" in sector_name or "光伏" in sector_name:
            reasons.append("新能源题材")
        elif "军工" in sector_name:
            reasons.append("军工题材")
        
        return "；".join(reasons) if reasons else "资金关注"
    
    def _assess_risk_level(self, metric: SectorMetrics) -> str:
        """
        评估风险等级
        
        Args:
            metric: 板块指标
            
        Returns:
            风险等级
        """
        risk_factors = 0
        
        # 涨幅过大
        if metric.change_pct > 8:
            risk_factors += 2
        elif metric.change_pct > 5:
            risk_factors += 1
        
        # 成交量过度放大
        if metric.volume_ratio > 3:
            risk_factors += 2
        elif metric.volume_ratio > 2:
            risk_factors += 1
        
        # 强度过高
        if metric.strength_score > 90:
            risk_factors += 1
        
        if risk_factors >= 4:
            return "高风险"
        elif risk_factors >= 2:
            return "中等风险"
        else:
            return "低风险"
    
    def _analyze_sector_rotation(self, sector_metrics: List[SectorMetrics]) -> List[SectorRotation]:
        """
        分析板块轮动
        
        Args:
            sector_metrics: 板块指标列表
            
        Returns:
            板块轮动列表
        """
        rotations = []
        
        # 按动量排序
        sorted_sectors = sorted(sector_metrics, key=lambda x: x.momentum_score, reverse=True)
        
        # 识别强势和弱势板块
        strong_sectors = [s for s in sorted_sectors[:5] if s.momentum_score > 20]
        weak_sectors = [s for s in sorted_sectors[-5:] if s.momentum_score < -20]
        
        # 分析轮动模式
        for strong in strong_sectors:
            for weak in weak_sectors:
                # 计算轮动强度
                rotation_strength = strong.momentum_score - weak.momentum_score
                
                if rotation_strength > 40:  # 显著轮动
                    # 判断轮动阶段
                    phase = self._determine_rotation_phase(strong, weak)
                    
                    # 生成描述
                    description = f"资金从{weak.name}流向{strong.name}"
                    
                    rotations.append(SectorRotation(
                        from_sector=weak.name,
                        to_sector=strong.name,
                        rotation_strength=rotation_strength,
                        phase=phase,
                        description=description
                    ))
        
        # 按轮动强度排序
        rotations.sort(key=lambda x: x.rotation_strength, reverse=True)
        
        return rotations[:5]  # 返回前5个轮动
    
    def _determine_rotation_phase(self, strong_sector: SectorMetrics, weak_sector: SectorMetrics) -> RotationPhase:
        """
        判断轮动阶段
        
        Args:
            strong_sector: 强势板块
            weak_sector: 弱势板块
            
        Returns:
            轮动阶段
        """
        if strong_sector.trend == SectorTrend.STRONG_UP and strong_sector.volume_ratio > 2:
            return RotationPhase.LEADING
        elif strong_sector.momentum_score > 50:
            return RotationPhase.LAGGING
        elif weak_sector.trend == SectorTrend.STRONG_DOWN:
            return RotationPhase.WEAKENING
        else:
            return RotationPhase.RECOVERING
    
    def _analyze_by_category(self, sector_metrics: List[SectorMetrics]) -> Dict[str, Any]:
        """
        按分类分析板块
        
        Args:
            sector_metrics: 板块指标列表
            
        Returns:
            分类分析结果
        """
        category_analysis = {}
        
        for category, sector_names in self.sector_categories.items():
            # 找到属于该分类的板块
            category_sectors = []
            for metric in sector_metrics:
                for sector_name in sector_names:
                    if sector_name in metric.name:
                        category_sectors.append(metric)
                        break
            
            if category_sectors:
                # 计算分类统计
                avg_change = np.mean([s.change_pct for s in category_sectors])
                avg_volume_ratio = np.mean([s.volume_ratio for s in category_sectors])
                avg_strength = np.mean([s.strength_score for s in category_sectors])
                
                # 判断分类趋势
                if avg_change > 2:
                    category_trend = "强势"
                elif avg_change > 0:
                    category_trend = "偏强"
                elif avg_change > -2:
                    category_trend = "震荡"
                else:
                    category_trend = "弱势"
                
                category_analysis[category] = {
                    "sector_count": len(category_sectors),
                    "avg_change_pct": avg_change,
                    "avg_volume_ratio": avg_volume_ratio,
                    "avg_strength_score": avg_strength,
                    "trend": category_trend,
                    "sectors": [
                        {
                            "name": s.name,
                            "change_pct": s.change_pct,
                            "trend": s.trend.value
                        }
                        for s in category_sectors
                    ]
                }
        
        return category_analysis
    
    def _generate_sector_summary(self, sector_metrics: List[SectorMetrics], hot_sectors: List[HotSector]) -> Dict[str, Any]:
        """
        生成板块总结
        
        Args:
            sector_metrics: 板块指标列表
            hot_sectors: 热点板块列表
            
        Returns:
            板块总结
        """
        # 统计分析
        total_sectors = len(sector_metrics)
        up_sectors = len([s for s in sector_metrics if s.change_pct > 0])
        down_sectors = len([s for s in sector_metrics if s.change_pct < 0])
        
        up_ratio = up_sectors / total_sectors if total_sectors > 0 else 0
        
        # 平均涨跌幅
        avg_change = np.mean([s.change_pct for s in sector_metrics])
        
        # 最强和最弱板块
        strongest = max(sector_metrics, key=lambda x: x.change_pct)
        weakest = min(sector_metrics, key=lambda x: x.change_pct)
        
        # 生成市场状态
        if up_ratio > 0.7:
            market_status = "板块普涨"
        elif up_ratio < 0.3:
            market_status = "板块普跌"
        else:
            market_status = "板块分化"
        
        # 生成总结文本
        summary_text = f"{market_status}，{up_sectors}个板块上涨，{down_sectors}个板块下跌。"
        
        if hot_sectors:
            hot_names = [h.name for h in hot_sectors[:3]]
            summary_text += f"热点板块：{', '.join(hot_names)}。"
        
        summary_text += f"最强板块：{strongest.name}（{strongest.change_pct:.2f}%）；"
        summary_text += f"最弱板块：{weakest.name}（{weakest.change_pct:.2f}%）。"
        
        return {
            "market_status": market_status,
            "total_sectors": total_sectors,
            "up_sectors": up_sectors,
            "down_sectors": down_sectors,
            "up_ratio": up_ratio,
            "avg_change_pct": avg_change,
            "hot_sectors_count": len(hot_sectors),
            "strongest_sector": {
                "name": strongest.name,
                "change_pct": strongest.change_pct
            },
            "weakest_sector": {
                "name": weakest.name,
                "change_pct": weakest.change_pct
            },
            "summary_text": summary_text,
            "investment_suggestion": self._generate_investment_suggestion(up_ratio, hot_sectors, avg_change)
        }
    
    def _generate_investment_suggestion(self, up_ratio: float, hot_sectors: List[HotSector], avg_change: float) -> str:
        """
        生成投资建议
        
        Args:
            up_ratio: 上涨板块比例
            hot_sectors: 热点板块列表
            avg_change: 平均涨跌幅
            
        Returns:
            投资建议
        """
        if up_ratio > 0.8 and avg_change > 2:
            return "市场热度较高，可关注热点板块，但需注意风险控制"
        elif up_ratio > 0.6:
            return "市场偏强，可适度参与强势板块"
        elif up_ratio < 0.3 and avg_change < -2:
            return "市场偏弱，建议观望或关注防御性板块"
        elif hot_sectors:
            return f"关注热点板块{hot_sectors[0].name}等，但需注意追高风险"
        else:
            return "市场分化明显，建议精选个股，控制仓位"
    
    def get_sector_heatmap(self) -> Dict[str, Any]:
        """
        获取板块热力图数据
        
        Returns:
            热力图数据
        """
        try:
            analysis_result = self.analyze_sectors()
            sector_metrics = analysis_result["sector_metrics"]
            
            # 构建热力图数据
            heatmap_data = []
            
            for metric in sector_metrics:
                change_pct = metric["change_pct"]
                
                # 计算颜色和大小
                if change_pct > 0:
                    color_intensity = min(change_pct / 8.0, 1.0)
                    color = f"rgba(255, 0, 0, {color_intensity})"
                else:
                    color_intensity = min(abs(change_pct) / 8.0, 1.0)
                    color = f"rgba(0, 255, 0, {color_intensity})"
                
                size = max(metric["stocks_count"], 10)
                
                heatmap_data.append({
                    "name": metric["name"],
                    "change_pct": change_pct,
                    "stocks_count": metric["stocks_count"],
                    "strength_score": metric["strength_score"],
                    "color": color,
                    "size": size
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
            logger.error(f"获取板块热力图失败: {e}")
            raise
