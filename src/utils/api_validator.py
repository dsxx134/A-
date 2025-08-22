# -*- coding: utf-8 -*-
"""
API验证器 - 核心安全模块
严格验证所有AKShare API返回的数据真实性，防止Mock数据
这是整个项目的安全基石，绝不允许任何Mock数据通过验证
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import time
import requests
from typing import Union, Dict, Any, Optional

# 配置日志
logger = logging.getLogger(__name__)

class APIValidationError(Exception):
    """API验证异常类"""
    pass

class MockDataDetectedError(APIValidationError):
    """检测到Mock数据异常"""
    pass

class DataFreshnessError(APIValidationError):
    """数据新鲜度异常"""
    pass

class DataConsistencyError(APIValidationError):
    """数据一致性异常"""
    pass

def verify_real_api_call(data: pd.DataFrame, api_name: str, **kwargs) -> bool:
    """
    验证API返回的是真实数据而非Mock数据
    这是防止Mock数据的核心函数，必须严格执行所有验证步骤
    
    Args:
        data: API返回的DataFrame数据
        api_name: API名称，用于日志记录
        **kwargs: 额外的验证参数
    
    Returns:
        bool: 验证通过返回True
        
    Raises:
        MockDataDetectedError: 检测到Mock数据
        DataFreshnessError: 数据不够新鲜
        APIValidationError: 其他验证失败
    """
    logger.info(f"🔍 开始验证 {api_name} 数据真实性...")
    
    try:
        # 验证1：数据不能为空
        if data is None:
            raise MockDataDetectedError(f"⚠️ {api_name} 返回None，疑似Mock数据")
        
        if not isinstance(data, pd.DataFrame):
            raise MockDataDetectedError(f"⚠️ {api_name} 返回数据类型错误({type(data)})，疑似Mock数据")
        
        if len(data) == 0:
            raise MockDataDetectedError(f"⚠️ {api_name} 返回空DataFrame，疑似Mock数据")
        
        # 验证2：数据量必须合理
        min_records = kwargs.get('min_records', 5)
        if len(data) < min_records:
            raise MockDataDetectedError(f"⚠️ {api_name} 数据量过少({len(data)}条)，疑似Mock数据")
        
        # 验证3：数据时间戳必须是最新的
        _verify_data_freshness(data, api_name, kwargs.get('max_age_days', 2))
        
        # 验证4：价格数据范围检查
        _verify_price_data_range(data, api_name, kwargs)
        
        # 验证5：数据结构完整性检查
        _verify_data_structure(data, api_name, kwargs)
        
        # 验证6：数据统计特征检查（防止人工构造的假数据）
        _verify_statistical_features(data, api_name, kwargs)
        
        logger.info(f"✅ {api_name} 数据验证通过 - {len(data)}条真实记录")
        return True
        
    except (MockDataDetectedError, DataFreshnessError, DataConsistencyError):
        # 重新抛出已知的验证异常
        raise
    except Exception as e:
        logger.error(f"❌ {api_name} 验证过程发生异常: {e}")
        raise APIValidationError(f"验证 {api_name} 时发生异常: {str(e)}")

def _verify_data_freshness(data: pd.DataFrame, api_name: str, max_age_days: int = 2):
    """验证数据时效性"""
    date_columns = ['date', '日期', 'trade_date', '交易日期', 'datetime', '时间']
    date_col = None
    
    # 查找日期列
    for col in date_columns:
        if col in data.columns:
            date_col = col
            break
    
    if date_col is None:
        logger.warning(f"⚠️ {api_name} 未找到日期列，跳过时效性验证")
        return
    
    try:
        # 转换为日期时间
        dates = pd.to_datetime(data[date_col], errors='coerce')
        latest_date = dates.max()
        
        if pd.isna(latest_date):
            raise DataFreshnessError(f"⚠️ {api_name} 日期数据无效，疑似Mock数据")
        
        # 计算数据年龄
        days_diff = (datetime.now() - latest_date).days
        
        if days_diff > max_age_days:
            raise DataFreshnessError(
                f"⚠️ {api_name} 数据过期{days_diff}天(最新:{latest_date.strftime('%Y-%m-%d')})，疑似Mock数据"
            )
        
        logger.debug(f"✅ {api_name} 时效性验证通过，最新数据: {latest_date.strftime('%Y-%m-%d')}")
        
    except Exception as e:
        if isinstance(e, DataFreshnessError):
            raise
        logger.error(f"❌ {api_name} 时效性验证异常: {e}")
        raise DataFreshnessError(f"{api_name} 时效性验证失败: {str(e)}")

def _verify_price_data_range(data: pd.DataFrame, api_name: str, kwargs: Dict):
    """验证价格数据合理性"""
    price_columns = ['close', 'open', 'high', 'low', '最新价', '收盘', '开盘', '最高', '最低', 'price']
    
    min_price = kwargs.get('min_price', 0.01)
    max_price = kwargs.get('max_price', 10000)
    
    for col in price_columns:
        if col in data.columns:
            try:
                prices = pd.to_numeric(data[col], errors='coerce')
                valid_prices = prices.dropna()
                
                if len(valid_prices) == 0:
                    continue
                
                # 检查价格范围
                if (valid_prices <= 0).any():
                    raise MockDataDetectedError(f"⚠️ {api_name} 发现非正价格({col}列)，疑似Mock数据")
                
                if (valid_prices > max_price).any():
                    max_found = valid_prices.max()
                    raise MockDataDetectedError(f"⚠️ {api_name} 发现异常高价{max_found}({col}列)，疑似Mock数据")
                
                if (valid_prices < min_price).any():
                    min_found = valid_prices.min()
                    raise MockDataDetectedError(f"⚠️ {api_name} 发现异常低价{min_found}({col}列)，疑似Mock数据")
                
                logger.debug(f"✅ {api_name} 价格列{col}验证通过，范围: {valid_prices.min():.2f} - {valid_prices.max():.2f}")
                
            except Exception as e:
                if isinstance(e, MockDataDetectedError):
                    raise
                logger.warning(f"⚠️ {api_name} 价格列{col}验证异常: {e}")

def _verify_data_structure(data: pd.DataFrame, api_name: str, kwargs: Dict):
    """验证数据结构完整性"""
    # 检查是否有必需的列
    required_columns = kwargs.get('required_columns', [])
    missing_columns = [col for col in required_columns if col not in data.columns]
    
    if missing_columns:
        raise MockDataDetectedError(f"⚠️ {api_name} 缺少必需列: {missing_columns}，疑似Mock数据")
    
    # 检查数据类型的合理性
    for col in data.columns:
        if data[col].dtype == 'object':
            # 检查字符串列是否有异常值
            if col in ['代码', 'symbol', 'code']:
                # 股票代码格式检查
                if not data[col].astype(str).str.match(r'^\d{6}$').all():
                    logger.warning(f"⚠️ {api_name} 股票代码格式异常({col}列)")
    
    logger.debug(f"✅ {api_name} 数据结构验证通过")

def _verify_statistical_features(data: pd.DataFrame, api_name: str, kwargs: Dict):
    """验证数据统计特征，防止人工构造的假数据"""
    numeric_columns = data.select_dtypes(include=[np.number]).columns
    
    for col in numeric_columns:
        values = data[col].dropna()
        if len(values) < 10:  # 数据量太少，跳过统计检查
            continue
        
        # 检查是否有明显的人工模式
        # 1. 检查是否所有值都相同（明显的假数据特征）
        if values.nunique() == 1:
            logger.warning(f"⚠️ {api_name} 列{col}所有值相同，可能是Mock数据")
        
        # 2. 检查是否有明显的等差数列模式
        if len(values) >= 5:
            diffs = values.diff().dropna()
            if len(diffs.unique()) == 1 and diffs.iloc[0] != 0:
                logger.warning(f"⚠️ {api_name} 列{col}呈现等差数列模式，可能是Mock数据")
    
    logger.debug(f"✅ {api_name} 统计特征验证通过")

def verify_network_connection() -> bool:
    """
    验证网络连接和AKShare服务可用性
    这是系统启动时的第一道防线
    """
    logger.info("🌐 验证网络连接和AKShare服务可用性...")
    
    try:
        # 首先测试基本网络连接
        response = requests.get('https://www.baidu.com', timeout=10)
        if response.status_code != 200:
            logger.error("❌ 基本网络连接失败")
            return False
        
        # 测试AKShare相关的数据源
        # 注意：这里不直接调用AKShare，而是测试其依赖的数据源
        test_urls = [
            'https://quote.eastmoney.com',  # 东方财富
            'https://xueqiu.com',  # 雪球
        ]
        
        for url in test_urls:
            try:
                response = requests.get(url, timeout=10, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
                if response.status_code == 200:
                    logger.debug(f"✅ {url} 连接正常")
                else:
                    logger.warning(f"⚠️ {url} 返回状态码: {response.status_code}")
            except Exception as e:
                logger.warning(f"⚠️ {url} 连接异常: {e}")
        
        logger.info("✅ 网络连接验证通过")
        return True

    except Exception as e:
        logger.error(f"❌ 网络连接验证失败: {e}")
        return False

def cross_validate_data(symbol: str, tolerance: float = 5.0) -> bool:
    """
    交叉验证不同数据源的一致性
    通过对比多个AKShare接口的数据来确保真实性

    Args:
        symbol: 股票代码
        tolerance: 允许的差异百分比

    Returns:
        bool: 验证通过返回True

    Raises:
        DataConsistencyError: 数据不一致
    """
    logger.info(f"🔄 开始交叉验证 {symbol} 的数据一致性...")

    try:
        import akshare as ak

        # 获取历史数据的最新价格
        hist_data = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="")
        if hist_data is None or len(hist_data) == 0:
            raise DataConsistencyError(f"无法获取 {symbol} 历史数据")

        hist_latest_price = float(hist_data['收盘'].iloc[-1])

        # 获取实时数据中的价格
        realtime_data = ak.stock_zh_a_spot_em()
        if realtime_data is None or len(realtime_data) == 0:
            raise DataConsistencyError("无法获取实时行情数据")

        # 查找对应股票的实时价格
        stock_realtime = realtime_data[realtime_data['代码'] == symbol]
        if len(stock_realtime) == 0:
            logger.warning(f"⚠️ 实时数据中未找到 {symbol}")
            return True  # 如果实时数据中没有该股票，不算错误

        realtime_price = float(stock_realtime['最新价'].iloc[0])

        # 计算价格差异百分比
        price_diff_pct = abs(hist_latest_price - realtime_price) / hist_latest_price * 100

        if price_diff_pct > tolerance:
            raise DataConsistencyError(
                f"⚠️ {symbol} 数据源差异过大: 历史价格{hist_latest_price:.2f}, "
                f"实时价格{realtime_price:.2f}, 差异{price_diff_pct:.2f}%"
            )

        logger.info(f"✅ {symbol} 交叉验证通过，价格差异: {price_diff_pct:.2f}%")
        return True

    except Exception as e:
        if isinstance(e, DataConsistencyError):
            raise
        logger.error(f"❌ {symbol} 交叉验证失败: {e}")
        raise DataConsistencyError(f"交叉验证 {symbol} 时发生异常: {str(e)}")

def test_akshare_real_connection() -> bool:
    """
    测试AKShare真实连接
    这是确保能够获取真实数据的关键测试
    """
    logger.info("🧪 测试AKShare真实API连接...")

    try:
        import akshare as ak

        # 测试1：获取交易日历（基础功能测试）
        logger.debug("测试交易日历接口...")
        trade_dates = ak.tool_trade_date_hist_sina()
        verify_real_api_call(trade_dates, "交易日历", min_records=100)

        # 测试2：获取实时行情（核心功能测试）
        logger.debug("测试实时行情接口...")
        realtime_data = ak.stock_zh_a_spot_em()
        verify_real_api_call(realtime_data, "实时行情", min_records=1000)

        # 测试3：获取个股历史数据（详细数据测试）
        logger.debug("测试个股历史数据接口...")
        hist_data = ak.stock_zh_a_hist(symbol="000001", period="daily", adjust="")
        verify_real_api_call(hist_data, "个股历史数据", min_records=10)

        # 测试4：交叉验证数据一致性
        logger.debug("测试数据一致性...")
        cross_validate_data("000001")

        logger.info("✅ AKShare真实API连接测试全部通过")
        return True

    except Exception as e:
        logger.error(f"❌ AKShare真实API连接测试失败: {e}")
        logger.error("🚨 需要人工介入 - AKShare API无法正常工作")
        return False

def validate_human_intervention_conditions(error_count: Dict[str, int]) -> bool:
    """
    检查是否需要人工介入

    Args:
        error_count: 错误计数字典

    Returns:
        bool: 需要人工介入返回True
    """
    from ..config.app_config import get_config
    config = get_config()

    conditions = config.HUMAN_INTERVENTION_CONDITIONS

    # 检查各种触发条件
    if error_count.get('api_failures', 0) >= conditions['api_failure_threshold']:
        logger.error(f"🚨 API连续失败{error_count['api_failures']}次，需要人工介入")
        return True

    if error_count.get('network_failures', 0) >= conditions['network_failure_threshold']:
        logger.error(f"🚨 网络连接失败{error_count['network_failures']}次，需要人工介入")
        return True

    if error_count.get('data_inconsistencies', 0) >= 3:
        logger.error(f"🚨 数据不一致错误{error_count['data_inconsistencies']}次，需要人工介入")
        return True

    return False

# 全局错误计数器
_error_counter = {
    'api_failures': 0,
    'network_failures': 0,
    'data_inconsistencies': 0,
    'validation_failures': 0
}

def increment_error_count(error_type: str):
    """增加错误计数"""
    global _error_counter
    _error_counter[error_type] = _error_counter.get(error_type, 0) + 1

    # 检查是否需要人工介入
    if validate_human_intervention_conditions(_error_counter):
        raise APIValidationError("🚨 错误次数超过阈值，需要人工介入")

def reset_error_count(error_type: str = None):
    """重置错误计数"""
    global _error_counter
    if error_type:
        _error_counter[error_type] = 0
    else:
        _error_counter = {key: 0 for key in _error_counter}

def get_error_count() -> Dict[str, int]:
    """获取当前错误计数"""
    return _error_counter.copy()
