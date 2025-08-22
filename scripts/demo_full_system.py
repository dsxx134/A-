# -*- coding: utf-8 -*-
"""
完整系统演示脚本
展示EastMoney全量数据获取、监控指标、Redis缓存、搜索增强等功能
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import time
import pandas as pd
from config.settings import SETTINGS
from src.monitoring import MetricsConfig, init_metrics, get_metrics
from src.cache import RedisConfig, init_redis_index, get_redis_index

def demo_eastmoney_client():
    """演示EastMoney客户端功能"""
    print("=== EastMoney客户端演示 ===")
    
    try:
        from src.data.sources.eastmoney_client import EastMoneyClient
        client = EastMoneyClient()
        
        print("测试EastMoney全量分页获取...")
        start_time = time.time()
        
        # 使用较小的参数进行演示
        df = client.get_all_a_spot(page_size=100, max_pages=2, request_delay=0.1)
        
        duration = time.time() - start_time
        
        if df is not None and not df.empty:
            print(f"✅ 成功获取 {len(df)} 条股票数据")
            print(f"⏱️ 耗时: {duration:.2f}秒")
            print(f"📊 列数: {len(df.columns)}")
            print(f"🔍 示例数据:")
            print(df[['代码', '名称', '最新价', '涨跌幅']].head(3).to_string())
            return df
        else:
            print("❌ 未获取到数据")
            return None
            
    except Exception as e:
        print(f"❌ EastMoney客户端测试失败: {e}")
        return None

def demo_monitoring():
    """演示监控功能"""
    print("\n=== 监控系统演示 ===")
    
    try:
        # 初始化监控（不启动HTTP服务器）
        config = MetricsConfig(enabled=True, port=0)  # port=0表示不启动服务器
        metrics = init_metrics(config)
        
        if metrics and metrics.enabled:
            print("✅ Prometheus监控已启用")
            
            # 记录一些示例指标
            metrics.record_eastmoney_fetch(1.5, 1000, 5, True)
            metrics.record_search("exact", 0.1, True)
            metrics.record_cache_hit("realtime_data")
            
            print("📊 已记录示例指标:")
            print("  - EastMoney获取: 1.5s, 1000条, 5页")
            print("  - 搜索操作: 精确匹配, 0.1s")
            print("  - 缓存命中: realtime_data")
        else:
            print("ℹ️ Prometheus监控已禁用（prometheus_client未安装）")
            
    except Exception as e:
        print(f"❌ 监控系统测试失败: {e}")

def demo_redis_cache():
    """演示Redis缓存功能"""
    print("\n=== Redis缓存演示 ===")
    
    try:
        # 初始化Redis（禁用状态）
        config = RedisConfig(enabled=False)
        redis_index = init_redis_index(config)
        
        # 创建示例数据
        df = pd.DataFrame({
            '代码': ['000001', '000002', '600036'],
            '名称': ['平安银行', '万科A', '招商银行']
        })
        
        print("📝 测试数据:")
        print(df.to_string())
        
        # 测试索引构建
        index_data = redis_index._build_index_data(df)
        print(f"\n🔍 构建的索引:")
        print(f"  - 代码映射: {len(index_data.get('by_code', {}))} 条")
        print(f"  - 名称映射: {len(index_data.get('by_name', {}))} 条")
        print(f"  - 数据版本: {index_data.get('version', 'unknown')}")
        
        # 测试保存（会失败因为Redis禁用）
        result = redis_index.save_index(df)
        print(f"💾 保存结果: {'成功' if result else '失败（Redis禁用）'}")
        
        # 获取统计信息
        stats = redis_index.get_stats()
        print(f"📊 Redis状态: {stats}")
        
    except Exception as e:
        print(f"❌ Redis缓存测试失败: {e}")

def demo_search_enhancement():
    """演示搜索增强功能"""
    print("\n=== 搜索增强演示 ===")
    
    try:
        from dmc_web_app import RealDataService
        
        # 创建服务实例（会自动初始化监控和缓存）
        service = RealDataService()
        
        # 创建测试数据
        test_df = pd.DataFrame({
            '代码': ['000001', '000002', '600036', '300059'],
            '名称': ['平安银行', '万科A', '招商银行', '东方财富'],
            '最新价': [10.0, 20.0, 30.0, 15.0],
            '涨跌额': [0.1, -0.2, 0.3, 0.4],
            '涨跌幅': [1.0, -1.0, 2.0, 3.0],
            '成交量': [1000, 2000, 3000, 4000],
            '成交额': [10000, 20000, 30000, 40000],
            '总市值': [100000, 200000, 300000, 400000]
        })
        
        # 保存到缓存
        service._save_to_cache('realtime_data', test_df)
        
        # 测试不同类型的搜索
        test_queries = ['000001', '银行', '招商', '不存在的股票']
        
        for query in test_queries:
            print(f"\n🔍 搜索: '{query}'")
            start_time = time.time()
            results = service.search_stocks(query, limit=5)
            duration = time.time() - start_time
            
            print(f"  ⏱️ 耗时: {duration*1000:.1f}ms")
            print(f"  📊 结果数: {len(results)}")
            
            for i, result in enumerate(results[:2]):  # 只显示前2个
                print(f"    {i+1}. {result['code']} - {result['name']}")
        
        # 获取指标
        metrics = service.get_metrics()
        print(f"\n📊 服务指标:")
        for key, value in metrics.items():
            if value is not None:
                print(f"  - {key}: {value}")
                
    except Exception as e:
        print(f"❌ 搜索增强测试失败: {e}")

def demo_configuration():
    """演示配置系统"""
    print("\n=== 配置系统演示 ===")
    
    print(f"🔧 当前环境: {SETTINGS.env}")
    print(f"📁 配置文件: {SETTINGS.config_file}")
    
    print(f"\n📡 API配置:")
    print(f"  - EastMoney页大小: {SETTINGS.api.eastmoney_page_size}")
    print(f"  - EastMoney最大页数: {SETTINGS.api.eastmoney_max_pages}")
    print(f"  - EastMoney请求延迟: {SETTINGS.api.eastmoney_request_delay}s")
    
    print(f"\n📊 监控配置:")
    print(f"  - Prometheus启用: {SETTINGS.monitoring.prometheus_enabled}")
    print(f"  - Prometheus端口: {SETTINGS.monitoring.prometheus_port}")
    
    print(f"\n💾 缓存配置:")
    print(f"  - Redis启用: {SETTINGS.cache.redis_enabled}")
    print(f"  - Redis主机: {SETTINGS.cache.redis_host}")
    print(f"  - Redis TTL: {SETTINGS.cache.redis_ttl_seconds}s")

def main():
    """主演示函数"""
    print("🚀 A股数据可视化平台 - 完整系统演示")
    print("=" * 50)
    
    # 配置演示
    demo_configuration()
    
    # EastMoney客户端演示
    df = demo_eastmoney_client()
    
    # 监控系统演示
    demo_monitoring()
    
    # Redis缓存演示
    demo_redis_cache()
    
    # 搜索增强演示
    demo_search_enhancement()
    
    print("\n" + "=" * 50)
    print("✅ 系统演示完成！")
    print("\n🎯 主要功能:")
    print("  ✓ EastMoney全量数据获取（分页、合并、配置化）")
    print("  ✓ Prometheus指标监控（可选）")
    print("  ✓ Redis搜索索引缓存（可选）")
    print("  ✓ 搜索功能增强（精确优先、包含匹配）")
    print("  ✓ GitHub Actions CI/CD（quicktests）")
    print("  ✓ 配置化管理（development/production）")

if __name__ == "__main__":
    main()
