# -*- coding: utf-8 -*-
"""
模拟数据服务 - 当网络API不可用时提供模拟数据
"""

import pandas as pd
import random
import time
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class MockDataService:
    """模拟数据服务"""
    
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 300  # 5分钟缓存
        
    def _is_cache_valid(self, key):
        """检查缓存是否有效"""
        if key not in self.cache:
            return False
        cache_time, _ = self.cache[key]
        return (datetime.now() - cache_time).seconds < self.cache_ttl

    def _save_to_cache(self, key, data):
        """保存数据到缓存"""
        self.cache[key] = (datetime.now(), data)

    def generate_mock_stock_data(self, count=5000):
        """生成模拟股票数据"""
        logger.info(f"🎭 生成 {count} 条模拟股票数据...")
        
        # 真实的股票代码和名称样本
        stock_samples = [
            ("000001", "平安银行"), ("000002", "万科A"), ("000858", "五粮液"),
            ("600036", "招商银行"), ("600519", "贵州茅台"), ("600887", "伊利股份"),
            ("000858", "五粮液"), ("002415", "海康威视"), ("000725", "京东方A"),
            ("600276", "恒瑞医药"), ("002594", "比亚迪"), ("300059", "东方财富"),
            ("600030", "中信证券"), ("000063", "中兴通讯"), ("002230", "科大讯飞"),
            ("600009", "上海机场"), ("000002", "万科A"), ("600585", "海螺水泥"),
            ("002304", "洋河股份"), ("600031", "三一重工"), ("000568", "泸州老窖"),
            ("600104", "上汽集团"), ("000001", "平安银行"), ("600048", "保利发展"),
            ("002142", "宁波银行"), ("600000", "浦发银行"), ("000166", "申万宏源"),
            ("600837", "海通证券"), ("000776", "广发证券"), ("002739", "万达电影"),
            ("600196", "复星医药"), ("000895", "双汇发展"), ("002008", "大族激光"),
            ("600703", "三安光电"), ("000100", "TCL科技"), ("002027", "分众传媒"),
            ("600588", "用友网络"), ("000338", "潍柴动力"), ("600309", "万华化学"),
            ("002475", "立讯精密"), ("000858", "五粮液"), ("600660", "福耀玻璃"),
            ("002456", "欧菲光"), ("600406", "国电南瑞"), ("000977", "浪潮信息"),
            ("002410", "广联达"), ("600584", "长电科技"), ("000725", "京东方A"),
            ("002049", "紫光国微"), ("600570", "恒生电子"), ("000002", "万科A")
        ]
        
        # 行业分类
        industries = ["银行", "地产", "科技", "医药", "消费", "制造", "能源", "金融", "通信", "军工"]
        
        data = []
        base_time = datetime.now()
        
        for i in range(count):
            # 选择股票样本或生成新的
            if i < len(stock_samples):
                code, name = stock_samples[i]
            else:
                # 生成新的股票代码
                if i % 3 == 0:
                    code = f"{random.randint(0, 999):06d}"  # 深市
                elif i % 3 == 1:
                    code = f"{random.randint(600000, 699999)}"  # 沪市主板
                else:
                    code = f"{random.randint(300000, 399999)}"  # 创业板
                
                # 生成股票名称
                prefixes = ["华", "中", "大", "新", "金", "银", "科", "智", "创", "盛"]
                suffixes = ["科技", "发展", "集团", "股份", "控股", "实业", "投资", "医药", "能源", "材料"]
                name = random.choice(prefixes) + random.choice(suffixes)
            
            # 生成价格数据
            base_price = random.uniform(5, 200)
            change_pct = random.uniform(-10, 10)
            change_amount = base_price * change_pct / 100
            
            # 生成成交量和成交额
            volume = random.randint(10000, 10000000)
            turnover = volume * base_price
            
            # 生成市值
            total_shares = random.randint(100000000, 10000000000)
            market_cap = total_shares * base_price
            
            stock_data = {
                "代码": code,
                "名称": name,
                "最新价": round(base_price, 2),
                "涨跌额": round(change_amount, 2),
                "涨跌幅": round(change_pct, 2),
                "成交量": volume,
                "成交额": int(turnover),
                "总市值": int(market_cap),
                "流通市值": int(market_cap * random.uniform(0.3, 1.0)),
                "市盈率": round(random.uniform(5, 100), 2),
                "市净率": round(random.uniform(0.5, 10), 2),
                "行业": random.choice(industries),
                "更新时间": base_time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            data.append(stock_data)
        
        df = pd.DataFrame(data)
        logger.info(f"✅ 模拟数据生成完成: {len(df)} 条")
        return df

    def get_realtime_data(self):
        """获取实时股票数据（模拟）"""
        cache_key = "mock_realtime_data"
        
        # 检查缓存
        if self._is_cache_valid(cache_key):
            logger.info("📦 使用缓存的模拟数据")
            return self.cache[cache_key][1]
        
        # 生成新的模拟数据
        data = self.generate_mock_stock_data(5000)
        self._save_to_cache(cache_key, data)
        
        return data

    def search_stocks(self, query, limit=20):
        """搜索股票（模拟）"""
        try:
            logger.info(f"🔍 模拟搜索: {query}")
            
            realtime_df = self.get_realtime_data()
            if realtime_df.empty:
                return []

            query = query.upper().strip()
            if not query:
                return []

            # 精确匹配优先
            exact_code = realtime_df[realtime_df['代码'].str.upper() == query]
            exact_name = realtime_df[realtime_df['名称'].str.upper() == query]

            # 包含匹配
            contains_code = realtime_df[realtime_df['代码'].str.contains(query, na=False, case=False)]
            contains_name = realtime_df[realtime_df['名称'].str.contains(query, na=False, case=False)]

            # 合并：精确代码→精确名称→包含代码→包含名称
            frames = [exact_code, exact_name, contains_code, contains_name]
            final_results = pd.concat(frames).drop_duplicates(subset=['代码'])

            # 限制结果数量
            final_results = final_results.head(limit)

            # 转换为字典列表
            results = []
            for _, row in final_results.iterrows():
                results.append({
                    'code': row.get('代码', ''),
                    'name': row.get('名称', ''),
                    'price': float(row.get('最新价', 0)),
                    'change': float(row.get('涨跌幅', 0)),
                    'volume': int(row.get('成交量', 0)),
                    'market_cap': float(row.get('总市值', 0))
                })

            logger.info(f"✅ 模拟搜索完成: 找到{len(results)}个结果")
            return results

        except Exception as e:
            logger.error(f"❌ 模拟搜索失败: {e}")
            return []

    def get_metrics(self):
        """获取服务指标"""
        return {
            "data_source": "mock",
            "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cache_status": "active",
            "total_stocks": 5000
        }
