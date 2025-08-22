# A股数据可视化平台 V1.1 - API文档

## 概述

A股数据可视化平台提供了丰富的API接口，用于获取和处理A股市场数据。所有API都基于真实的AKShare数据源，严格禁止使用Mock数据。

## 核心模块

### 1. 数据源管理 (DataSourceManager)

#### 1.1 获取股票实时数据

```python
from src.data.sources import DataSourceManager

# 初始化数据源管理器
dsm = DataSourceManager()

# 获取单只股票实时数据
stock_data = dsm.get_stock_realtime("000001")

# 获取多只股票实时数据
stocks_data = dsm.get_stocks_realtime(["000001", "000002", "600000"])
```

#### 1.2 获取历史数据

```python
# 获取股票历史数据
history_data = dsm.get_stock_history(
    symbol="000001",
    period="1d",
    start_date="2023-01-01",
    end_date="2023-12-31"
)

# 获取K线数据
kline_data = dsm.get_stock_kline(
    symbol="000001",
    period="daily",
    adjust="qfq"  # 前复权
)
```

### 2. 网络适配器 (NetworkAdapter)

#### 2.1 连接策略

```python
from src.core.network import NetworkAdapter

# 初始化网络适配器
adapter = NetworkAdapter()

# 获取最佳连接策略
connection = adapter.get_optimal_connection()

# 测试连接
is_connected = adapter.test_connection()
```

#### 2.2 重试机制

```python
from src.core.network import retry_with_backoff

@retry_with_backoff(max_retries=5, base_delay=1, max_delay=60)
def fetch_data_with_retry():
    # 数据获取逻辑
    pass
```

### 3. 缓存管理 (CacheManager)

#### 3.1 多级缓存

```python
from src.core.cache import CacheManager

# 初始化缓存管理器
cache = CacheManager()

# 设置缓存
cache.set("key", "value", ttl=300)

# 获取缓存
value = cache.get("key")

# 删除缓存
cache.delete("key")
```

#### 3.2 缓存策略

```python
# 使用装饰器缓存函数结果
from src.core.cache import cached

@cached(ttl=300)
def expensive_calculation(param):
    # 耗时计算
    return result
```

### 4. 数据验证 (DataValidator)

#### 4.1 股票数据验证

```python
from src.data.validators import StockDataValidator

validator = StockDataValidator()

# 验证股票代码
is_valid = validator.validate_stock_code("000001")

# 验证价格数据
is_valid = validator.validate_price_data(price_data)

# 验证时间序列数据
is_valid = validator.validate_time_series(ts_data)
```

## API端点

### 1. 实时数据端点

#### GET /api/v1/stock/realtime/{symbol}

获取单只股票实时数据

**参数:**
- `symbol`: 股票代码 (必需)

**响应:**
```json
{
  "code": "000001",
  "name": "平安银行",
  "price": 12.34,
  "change": 0.12,
  "change_pct": 0.98,
  "volume": 1234567,
  "turnover": 15234567.89,
  "timestamp": "2023-12-01 15:00:00"
}
```

#### GET /api/v1/stock/batch

获取多只股票实时数据

**参数:**
- `symbols`: 股票代码列表 (必需)

**响应:**
```json
{
  "data": [
    {
      "code": "000001",
      "name": "平安银行",
      "price": 12.34,
      "change": 0.12,
      "change_pct": 0.98
    }
  ],
  "count": 1,
  "timestamp": "2023-12-01 15:00:00"
}
```

### 2. 历史数据端点

#### GET /api/v1/stock/history/{symbol}

获取股票历史数据

**参数:**
- `symbol`: 股票代码 (必需)
- `start_date`: 开始日期 (可选)
- `end_date`: 结束日期 (可选)
- `period`: 周期 (可选, 默认: "1d")
- `adjust`: 复权类型 (可选, 默认: "qfq")

**响应:**
```json
{
  "symbol": "000001",
  "data": [
    {
      "date": "2023-12-01",
      "open": 12.00,
      "high": 12.50,
      "low": 11.80,
      "close": 12.34,
      "volume": 1234567,
      "amount": 15234567.89
    }
  ],
  "count": 1
}
```

### 3. 市场概览端点

#### GET /api/v1/market/overview

获取市场概览数据

**响应:**
```json
{
  "indices": [
    {
      "code": "000001",
      "name": "上证指数",
      "value": 3000.00,
      "change": 10.00,
      "change_pct": 0.33
    }
  ],
  "sectors": [
    {
      "name": "银行",
      "change_pct": 1.23,
      "stocks_count": 42
    }
  ],
  "timestamp": "2023-12-01 15:00:00"
}
```

## 错误处理

### 错误代码

- `1000`: 成功
- `4001`: 参数错误
- `4002`: 股票代码不存在
- `4003`: 数据不可用
- `5001`: 网络连接错误
- `5002`: 数据源错误
- `5003`: 缓存错误

### 错误响应格式

```json
{
  "error": {
    "code": 4002,
    "message": "股票代码不存在",
    "details": "股票代码 999999 在系统中不存在"
  },
  "timestamp": "2023-12-01 15:00:00"
}
```

## 限流和配额

- 每个IP每分钟最多100次请求
- 批量查询最多支持50只股票
- 历史数据查询最长支持5年

## 认证

目前API不需要认证，但建议在生产环境中添加API密钥认证。

## SDK

提供Python SDK用于简化API调用：

```python
from stock_platform_sdk import StockPlatformClient

client = StockPlatformClient(base_url="http://localhost:8050")
data = client.get_stock_realtime("000001")
```
