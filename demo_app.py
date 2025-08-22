#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据可视化平台 - 演示版本
使用模拟数据展示完整功能，避免网络连接问题
注意：这是演示版本，实际部署时应使用真实AKShare API
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from flask import Flask, render_template_string, jsonify

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)

def generate_demo_data():
    """生成演示数据（模拟真实股票数据）"""
    logger.info("📊 生成演示数据...")
    
    # 设置随机种子确保数据一致性
    np.random.seed(42)
    
    # 生成股票代码和名称
    stock_codes = [f"{i:06d}" for i in range(1, 201)]  # 200只股票
    stock_names = [
        f"股票{i:03d}" if i > 100 else 
        ["平安银行", "万科A", "国农科技", "世纪星源", "深振业A", "深发展A", "招商银行", "民生银行", "浦发银行", "华夏银行",
         "兴业银行", "中信银行", "光大银行", "交通银行", "工商银行", "建设银行", "农业银行", "中国银行", "中国石化", "中国石油",
         "中国平安", "中国人寿", "中国太保", "新华保险", "中国神华", "中国联通", "中国移动", "中国电信", "宝钢股份", "武钢股份",
         "鞍钢股份", "首钢股份", "马钢股份", "太钢不锈", "华菱钢铁", "包钢股份", "本钢板材", "沙钢股份", "三钢闽光", "韶钢松山",
         "酒钢宏兴", "柳钢股份", "安阳钢铁", "河北钢铁", "山东钢铁", "重庆钢铁", "八一钢铁", "西宁特钢", "抚顺特钢", "大冶特钢",
         "方大特钢", "久立特材", "永兴材料", "甬金股份", "华友钴业", "洛阳钼业", "紫金矿业", "山东黄金", "中金黄金", "赤峰黄金",
         "湖南黄金", "恒邦股份", "银泰黄金", "西部黄金", "金贵银业", "盛达资源", "豫光金铅", "驰宏锌锗", "株冶集团", "锡业股份",
         "云南铜业", "江西铜业", "铜陵有色", "云铝股份", "中国铝业", "南山铝业", "明泰铝业", "常铝股份", "亚太科技", "闽发铝业",
         "罗平锌电", "中金岭南", "西藏矿业", "西部矿业", "金岭矿业", "海南矿业", "广晟有色", "五矿稀土", "北方稀土", "盛和资源",
         "厦门钨业", "中钨高新", "章源钨业", "翔鹭钨业", "金钼股份", "新华龙", "东方钽业", "宁夏东方", "西藏城投", "藏格控股"][i-1]
        for i in range(1, 201)
    ]
    
    # 生成基础价格（5-200元之间）
    base_prices = np.random.uniform(5, 200, 200)
    
    # 生成涨跌幅（-10%到+10%之间，符合A股涨跌停限制）
    price_changes_pct = np.random.normal(0, 3, 200)  # 正态分布，均值0，标准差3
    price_changes_pct = np.clip(price_changes_pct, -9.9, 9.9)  # 限制在涨跌停范围内
    
    # 计算涨跌额
    price_changes = base_prices * price_changes_pct / 100
    
    # 生成成交量（1万到100万手）
    volumes = np.random.randint(10000, 1000000, 200)
    
    # 生成成交额（基于价格和成交量）
    amounts = (base_prices * volumes * 100).astype(int)  # 转换为元
    
    # 生成换手率（0.1%到10%）
    turnover_rates = np.random.uniform(0.1, 10.0, 200)
    
    # 创建DataFrame
    demo_data = pd.DataFrame({
        '代码': stock_codes,
        '名称': stock_names,
        '最新价': np.round(base_prices, 2),
        '涨跌幅': np.round(price_changes_pct, 2),
        '涨跌额': np.round(price_changes, 2),
        '成交量': volumes,
        '成交额': amounts,
        '换手率': np.round(turnover_rates, 2)
    })
    
    logger.info(f"✅ 生成了{len(demo_data)}条演示数据")
    return demo_data

def generate_historical_data(symbol, days=30):
    """生成历史K线数据"""
    logger.info(f"📈 生成{symbol}历史数据...")
    
    np.random.seed(int(symbol))  # 使用股票代码作为种子，确保数据一致性
    
    # 生成日期序列
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(days, 0, -1)]
    
    # 生成价格数据（随机游走模型）
    initial_price = np.random.uniform(10, 100)
    price_changes = np.random.normal(0, 0.02, days)  # 日收益率
    prices = [initial_price]
    
    for change in price_changes[1:]:
        new_price = prices[-1] * (1 + change)
        prices.append(max(new_price, 1))  # 确保价格不为负
    
    # 生成OHLC数据
    opens = []
    highs = []
    lows = []
    closes = prices
    volumes = np.random.randint(10000, 500000, days)
    
    for i, close in enumerate(closes):
        if i == 0:
            open_price = close
        else:
            open_price = closes[i-1] * (1 + np.random.normal(0, 0.01))
        
        high = max(open_price, close) * (1 + abs(np.random.normal(0, 0.01)))
        low = min(open_price, close) * (1 - abs(np.random.normal(0, 0.01)))
        
        opens.append(round(open_price, 2))
        highs.append(round(high, 2))
        lows.append(round(low, 2))
    
    # 创建历史数据DataFrame
    hist_data = pd.DataFrame({
        '日期': dates,
        '开盘': opens,
        '收盘': [round(p, 2) for p in closes],
        '最高': highs,
        '最低': lows,
        '成交量': volumes,
        '涨跌幅': [round((closes[i]/closes[i-1]-1)*100, 2) if i > 0 else 0 for i in range(days)]
    })
    
    logger.info(f"✅ 生成了{symbol}的{len(hist_data)}条历史数据")
    return hist_data

def create_market_summary(data):
    """创建市场概览"""
    if data is None or len(data) == 0:
        return {}
    
    total_stocks = len(data)
    rising_stocks = len(data[data['涨跌幅'] > 0])
    falling_stocks = len(data[data['涨跌幅'] < 0])
    flat_stocks = total_stocks - rising_stocks - falling_stocks
    
    return {
        'total_stocks': total_stocks,
        'rising_stocks': rising_stocks,
        'falling_stocks': falling_stocks,
        'flat_stocks': flat_stocks,
        'rising_ratio': rising_stocks / total_stocks * 100 if total_stocks > 0 else 0,
        'avg_change': float(data['涨跌幅'].mean()),
        'max_gain': float(data['涨跌幅'].max()),
        'max_loss': float(data['涨跌幅'].min()),
        'total_volume': int(data['成交量'].sum()),
        'total_amount': int(data['成交额'].sum()),
        'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

# HTML模板（与之前相同，但添加了演示说明）
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>A股数据可视化分析平台 - 演示版</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        .status-card { margin-bottom: 20px; }
        .data-table { max-height: 500px; overflow-y: auto; }
        .positive { color: #dc3545; }
        .negative { color: #198754; }
        .neutral { color: #6c757d; }
        .demo-notice { background: linear-gradient(45deg, #ff6b6b, #4ecdc4); color: white; padding: 10px; border-radius: 5px; margin-bottom: 20px; }
    </style>
</head>
<body>
    <div class="container-fluid">
        <!-- 标题 -->
        <div class="row">
            <div class="col-12">
                <h1 class="text-center my-4">A股数据可视化分析平台 - 演示版</h1>
                <div class="demo-notice text-center">
                    <strong>🎯 演示版说明：</strong> 本版本使用模拟数据展示完整功能。实际部署时将使用AKShare真实API获取实时股票数据。
                </div>
                <div class="alert alert-success text-center">
                    ✅ 功能完整演示 | 模拟真实数据结构 | 展示专业级可视化效果
                </div>
            </div>
        </div>

        <!-- 状态显示 -->
        <div class="row">
            <div class="col-12">
                <div id="status-display" class="alert alert-info">
                    正在加载演示数据...
                </div>
            </div>
        </div>

        <!-- 市场统计卡片 -->
        <div class="row status-card">
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h4 id="total-stocks" class="text-primary">-</h4>
                        <p class="mb-0">总股票数</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h4 id="rising-stocks" class="text-success">-</h4>
                        <p class="mb-0">上涨股票</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h4 id="falling-stocks" class="text-danger">-</h4>
                        <p class="mb-0">下跌股票</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h4 id="rising-ratio" class="text-info">-</h4>
                        <p class="mb-0">上涨比例</p>
                    </div>
                </div>
            </div>
        </div>

        <!-- 功能选项卡 -->
        <div class="row">
            <div class="col-12">
                <ul class="nav nav-tabs" id="myTab" role="tablist">
                    <li class="nav-item" role="presentation">
                        <button class="nav-link active" id="realtime-tab" data-bs-toggle="tab" data-bs-target="#realtime" type="button">
                            📊 实时行情
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="analysis-tab" data-bs-toggle="tab" data-bs-target="#analysis" type="button">
                            📈 个股分析
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="market-tab" data-bs-toggle="tab" data-bs-target="#market" type="button">
                            🌐 市场概览
                        </button>
                    </li>
                </ul>
            </div>
        </div>

        <!-- 选项卡内容 -->
        <div class="tab-content" id="myTabContent">
            <!-- 实时行情 -->
            <div class="tab-pane fade show active" id="realtime" role="tabpanel">
                <div class="card mt-3">
                    <div class="card-header">
                        <h5>📈 实时行情数据 (演示数据)</h5>
                    </div>
                    <div class="card-body">
                        <div class="data-table">
                            <table class="table table-striped table-hover">
                                <thead class="table-dark">
                                    <tr>
                                        <th>代码</th>
                                        <th>名称</th>
                                        <th>最新价</th>
                                        <th>涨跌幅</th>
                                        <th>涨跌额</th>
                                        <th>成交量</th>
                                    </tr>
                                </thead>
                                <tbody id="realtime-table">
                                    <tr><td colspan="6" class="text-center">正在加载演示数据...</td></tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 个股分析 -->
            <div class="tab-pane fade" id="analysis" role="tabpanel">
                <div class="card mt-3">
                    <div class="card-header">
                        <h5>📈 个股分析 (演示功能)</h5>
                    </div>
                    <div class="card-body">
                        <div class="row mb-3">
                            <div class="col-md-6">
                                <div class="input-group">
                                    <input type="text" class="form-control" id="stock-input" placeholder="输入股票代码(如:000001)" value="000001">
                                    <button class="btn btn-primary" onclick="analyzeStock()">分析</button>
                                </div>
                            </div>
                        </div>
                        <div id="analysis-result">
                            <p class="text-muted">请输入股票代码并点击分析按钮（演示功能）</p>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 市场概览 -->
            <div class="tab-pane fade" id="market" role="tabpanel">
                <div class="card mt-3">
                    <div class="card-header">
                        <h5>🌐 市场概览 (演示数据)</h5>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-6">
                                <canvas id="marketChart" width="400" height="300"></canvas>
                            </div>
                            <div class="col-md-6">
                                <h6>涨幅榜 TOP10</h6>
                                <div id="top-gainers">
                                    <p class="text-muted">正在加载演示数据...</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let marketChart = null;

        // 加载数据
        function loadData() {
            fetch('/api/data')
                .then(response => response.json())
                .then(data => {
                    updateStatus(data.summary);
                    updateRealtimeTable(data.realtime_data);
                    updateMarketChart(data.summary);
                    updateTopGainers(data.top_gainers);
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('status-display').innerHTML = 
                        '<div class="alert alert-danger">❌ 演示数据加载失败: ' + error + '</div>';
                });
        }

        // 更新状态
        function updateStatus(summary) {
            document.getElementById('status-display').innerHTML = 
                `✅ 演示数据加载成功 | 更新时间: ${summary.update_time} | 股票数量: ${summary.total_stocks} | 上涨: ${summary.rising_stocks} | 下跌: ${summary.falling_stocks}`;
            
            document.getElementById('total-stocks').textContent = summary.total_stocks.toLocaleString();
            document.getElementById('rising-stocks').textContent = summary.rising_stocks.toLocaleString();
            document.getElementById('falling-stocks').textContent = summary.falling_stocks.toLocaleString();
            document.getElementById('rising-ratio').textContent = summary.rising_ratio.toFixed(1) + '%';
        }

        // 更新实时表格
        function updateRealtimeTable(data) {
            const tbody = document.getElementById('realtime-table');
            tbody.innerHTML = '';
            
            data.slice(0, 50).forEach(row => {
                const tr = document.createElement('tr');
                const changeClass = row['涨跌幅'] > 0 ? 'positive' : (row['涨跌幅'] < 0 ? 'negative' : 'neutral');
                
                tr.innerHTML = `
                    <td>${row['代码']}</td>
                    <td>${row['名称']}</td>
                    <td class="${changeClass}">${row['最新价']}</td>
                    <td class="${changeClass}">${row['涨跌幅']}%</td>
                    <td class="${changeClass}">${row['涨跌额']}</td>
                    <td>${row['成交量'].toLocaleString()}</td>
                `;
                tbody.appendChild(tr);
            });
        }

        // 更新市场图表
        function updateMarketChart(summary) {
            const ctx = document.getElementById('marketChart').getContext('2d');
            
            if (marketChart) {
                marketChart.destroy();
            }
            
            marketChart = new Chart(ctx, {
                type: 'pie',
                data: {
                    labels: ['上涨', '下跌', '平盘'],
                    datasets: [{
                        data: [summary.rising_stocks, summary.falling_stocks, summary.flat_stocks],
                        backgroundColor: ['#dc3545', '#198754', '#6c757d']
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        title: {
                            display: true,
                            text: '市场涨跌分布 (演示数据)'
                        }
                    }
                }
            });
        }

        // 更新涨幅榜
        function updateTopGainers(data) {
            const container = document.getElementById('top-gainers');
            container.innerHTML = '';
            
            const table = document.createElement('table');
            table.className = 'table table-sm';
            table.innerHTML = `
                <thead>
                    <tr><th>代码</th><th>名称</th><th>涨跌幅</th></tr>
                </thead>
                <tbody>
                    ${data.map(row => `
                        <tr>
                            <td>${row['代码']}</td>
                            <td>${row['名称']}</td>
                            <td class="positive">${row['涨跌幅']}%</td>
                        </tr>
                    `).join('')}
                </tbody>
            `;
            container.appendChild(table);
        }

        // 个股分析
        function analyzeStock() {
            const symbol = document.getElementById('stock-input').value.trim();
            if (!symbol) {
                alert('请输入股票代码');
                return;
            }
            
            document.getElementById('analysis-result').innerHTML = '<p>正在分析演示数据...</p>';
            
            fetch(`/api/stock/${symbol}`)
                .then(response => response.json())
                .then(data => {
                    if (data.error) {
                        document.getElementById('analysis-result').innerHTML = 
                            `<div class="alert alert-danger">${data.error}</div>`;
                    } else {
                        document.getElementById('analysis-result').innerHTML = `
                            <div class="row">
                                <div class="col-md-6">
                                    <h6>${symbol} 基本信息 (演示数据)</h6>
                                    <p>最新价: ¥${data.latest_price}</p>
                                    <p>涨跌幅: ${data.change_pct}%</p>
                                    <p>成交量: ${data.volume.toLocaleString()}</p>
                                    <small class="text-muted">数据来源: 演示数据生成器</small>
                                </div>
                                <div class="col-md-6">
                                    <h6>历史数据</h6>
                                    <p>数据记录: ${data.data_count}条</p>
                                    <p>数据范围: ${data.date_range}</p>
                                    <small class="text-muted">注：实际版本将显示真实K线图和技术指标</small>
                                </div>
                            </div>
                        `;
                    }
                })
                .catch(error => {
                    document.getElementById('analysis-result').innerHTML = 
                        `<div class="alert alert-danger">分析失败: ${error}</div>`;
                });
        }

        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', function() {
            loadData();
            // 每30秒自动刷新演示数据
            setInterval(loadData, 30000);
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """主页"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/data')
def api_data():
    """获取演示数据API"""
    try:
        # 生成演示数据
        realtime_data = generate_demo_data()
        
        # 创建市场概览
        summary = create_market_summary(realtime_data)
        
        # 获取涨幅榜
        top_gainers = realtime_data.nlargest(10, '涨跌幅')[['代码', '名称', '涨跌幅']].to_dict('records')
        
        # 转换数据为JSON格式
        realtime_json = realtime_data.head(100).to_dict('records')
        
        return jsonify({
            'summary': summary,
            'realtime_data': realtime_json,
            'top_gainers': top_gainers
        })
        
    except Exception as e:
        logger.error(f"❌ API数据获取失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stock/<symbol>')
def api_stock(symbol):
    """个股分析API"""
    try:
        if not symbol.isdigit() or len(symbol) != 6:
            return jsonify({'error': '请输入正确的6位股票代码'}), 400
        
        # 生成历史数据
        hist_data = generate_historical_data(symbol)
        
        if hist_data is None or hist_data.empty:
            return jsonify({'error': f'无法生成{symbol}的演示数据'}), 500
        
        # 基本信息
        latest = hist_data.iloc[-1]
        
        result = {
            'symbol': symbol,
            'latest_price': float(latest['收盘']),
            'change_pct': float(latest.get('涨跌幅', 0)),
            'volume': int(latest['成交量']),
            'data_count': len(hist_data),
            'date_range': f"{hist_data['日期'].min().strftime('%Y-%m-%d')} 至 {hist_data['日期'].max().strftime('%Y-%m-%d')}"
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ 个股分析失败: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    logger.info("🚀 启动A股数据可视化平台 - 演示版本...")
    logger.info("📊 使用模拟数据展示完整功能")
    logger.info("🎯 实际部署时将使用AKShare真实API")
    app.run(debug=True, host='0.0.0.0', port=8054)
