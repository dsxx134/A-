# 完整数据获取架构设计

## 执行时间
2025-01-21

## 设计目标
基于PRD中的技术方案，设计CompleteStockDataFetcher、StockDataManager、EnhancedStockSearch等组件的详细架构，实现A股数据获取完整性优化。

## 1. 整体架构设计

### 1.1 架构层次

```
┌─────────────────────────────────────────────────────────────┐
│                    应用层 (Application Layer)                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Web Interface │  │   API Gateway   │  │   Dashboard     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                    服务层 (Service Layer)                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ StockDataManager│  │EnhancedStockSrch│  │ MetricsCollector│ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                   数据获取层 (Data Layer)                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │CompleteStockData│  │  DataValidator  │  │  CacheManager   │ │
│  │    Fetcher      │  │                 │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                   外部接口层 (External Layer)                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Eastmoney API  │  │   AKShare API   │  │   Backup APIs   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 核心组件关系

```
StockDataManager
    ├── CompleteStockDataFetcher (数据获取)
    ├── CacheManager (缓存管理)
    ├── DataValidator (数据验证)
    └── MetricsCollector (指标收集)

EnhancedStockSearch
    ├── SearchIndexBuilder (索引构建)
    ├── QueryProcessor (查询处理)
    └── ResultFormatter (结果格式化)
```

## 2. CompleteStockDataFetcher 设计

### 2.1 类结构设计

```python
@dataclass
class FetchResult:
    """数据获取结果"""
    success: bool
    data: Optional[pd.DataFrame]
    total_count: int
    pages_fetched: int
    fetch_duration: float
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class CompleteStockDataFetcher:
    """完整股票数据获取器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_client = PaginatedAPIClient(config)
        self.data_validator = DataValidator()
        self.metrics_collector = MetricsCollector()
        
    def fetch_all_stocks(self) -> FetchResult:
        """获取所有A股数据 - 主要接口"""
        
    def fetch_page(self, page: int) -> Optional[pd.DataFrame]:
        """获取指定页数据 - 内部方法"""
        
    def validate_and_transform(self, raw_data: Dict) -> pd.DataFrame:
        """数据验证和转换 - 内部方法"""
```

### 2.2 分页获取算法

```python
def fetch_all_stocks(self) -> FetchResult:
    """
    分页获取算法实现
    """
    start_time = time.time()
    all_data = []
    page = 1
    total_fetched = 0
    
    while page <= self.config["max_pages"]:
        try:
            # 获取单页数据
            page_data = self.fetch_page(page)
            
            if page_data is None or page_data.empty:
                break  # 无数据，结束
                
            # 数据验证
            if not self.data_validator.validate(page_data):
                self.logger.warning(f"第{page}页数据验证失败")
                page += 1
                continue
                
            all_data.append(page_data)
            total_fetched += len(page_data)
            
            # 检查是否为最后一页
            if len(page_data) < self.config["page_size"]:
                break
                
            page += 1
            time.sleep(self.config["request_delay"])
            
        except Exception as e:
            self.metrics_collector.record_error(page, str(e))
            page += 1
            continue
    
    # 合并数据
    final_data = self._merge_data(all_data) if all_data else None
    duration = time.time() - start_time
    
    return FetchResult(
        success=final_data is not None,
        data=final_data,
        total_count=total_fetched,
        pages_fetched=page - 1,
        fetch_duration=duration
    )
```

### 2.3 错误处理策略

```python
class RetryStrategy:
    """重试策略"""
    
    def __init__(self, max_retries=3, backoff_factor=2):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        
    def execute_with_retry(self, func, *args, **kwargs):
        """带重试的执行"""
        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except requests.exceptions.RequestException as e:
                if attempt == self.max_retries - 1:
                    raise
                delay = self.backoff_factor ** attempt
                time.sleep(delay)
```

## 3. StockDataManager 设计

### 3.1 类结构设计

```python
class StockDataManager:
    """股票数据管理器 - 核心服务类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.fetcher = CompleteStockDataFetcher(config)
        self.cache_manager = CacheManager(config)
        self.metrics_collector = MetricsCollector()
        self.fallback_handler = FallbackDataHandler()
        
    def get_complete_stock_data(self, force_refresh=False) -> pd.DataFrame:
        """获取完整股票数据 - 主要接口"""
        
    def refresh_data_async(self):
        """异步数据刷新"""
        
    def get_data_statistics(self) -> Dict[str, Any]:
        """获取数据统计信息"""
```

### 3.2 缓存策略设计

```python
class CacheManager:
    """缓存管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.memory_cache = {}  # 内存缓存
        self.redis_client = None  # 分布式缓存（可选）
        self.config = config
        
    def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        # 1. 检查内存缓存
        if self._is_memory_cache_valid(key):
            return self.memory_cache[key]["data"]
            
        # 2. 检查分布式缓存
        if self.redis_client:
            return self._get_from_redis(key)
            
        return None
        
    def set(self, key: str, data: Any, ttl: int = None):
        """设置缓存数据"""
        # 1. 设置内存缓存
        self.memory_cache[key] = {
            "data": data,
            "timestamp": time.time(),
            "ttl": ttl or self.config["cache_ttl"]
        }
        
        # 2. 设置分布式缓存
        if self.redis_client:
            self._set_to_redis(key, data, ttl)
```

### 3.3 数据刷新调度

```python
class DataRefreshScheduler:
    """数据刷新调度器"""
    
    def __init__(self, data_manager: StockDataManager):
        self.data_manager = data_manager
        self.scheduler = BackgroundScheduler()
        
    def start_scheduled_refresh(self):
        """启动定时刷新"""
        self.scheduler.add_job(
            func=self.data_manager.refresh_data_async,
            trigger="interval",
            minutes=10,  # 每10分钟刷新
            id="stock_data_refresh"
        )
        self.scheduler.start()
```

## 4. EnhancedStockSearch 设计

### 4.1 类结构设计

```python
class EnhancedStockSearch:
    """增强股票搜索引擎"""
    
    def __init__(self, data_manager: StockDataManager):
        self.data_manager = data_manager
        self.index_builder = SearchIndexBuilder()
        self.query_processor = QueryProcessor()
        self.result_formatter = ResultFormatter()
        self.search_cache = {}
        
    def search_stocks(self, query: str, limit: int = 10) -> List[Dict]:
        """股票搜索 - 主要接口"""
        
    def build_search_index(self, data: pd.DataFrame):
        """构建搜索索引"""
        
    def _fuzzy_search(self, query: str, data: pd.DataFrame) -> pd.DataFrame:
        """模糊搜索实现"""
```

### 4.2 搜索索引设计

```python
class SearchIndexBuilder:
    """搜索索引构建器"""
    
    def build_index(self, data: pd.DataFrame) -> Dict[str, Any]:
        """构建多维度搜索索引"""
        return {
            "code_index": self._build_code_index(data),
            "name_index": self._build_name_index(data),
            "pinyin_index": self._build_pinyin_index(data),
            "full_data": data
        }
        
    def _build_code_index(self, data: pd.DataFrame) -> Dict[str, str]:
        """构建代码索引"""
        return data.set_index('代码')['名称'].to_dict()
        
    def _build_name_index(self, data: pd.DataFrame) -> Dict[str, str]:
        """构建名称索引"""
        return data.set_index('名称')['代码'].to_dict()
        
    def _build_pinyin_index(self, data: pd.DataFrame) -> Dict[str, List[str]]:
        """构建拼音索引"""
        # 实现拼音转换和索引构建
        pass
```

### 4.3 查询处理器

```python
class QueryProcessor:
    """查询处理器"""
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """处理查询，返回查询策略"""
        query_info = {
            "original": query,
            "cleaned": self._clean_query(query),
            "type": self._detect_query_type(query),
            "strategies": self._get_search_strategies(query)
        }
        return query_info
        
    def _detect_query_type(self, query: str) -> str:
        """检测查询类型"""
        if query.isdigit() and len(query) == 6:
            return "stock_code"
        elif self._is_chinese(query):
            return "chinese_name"
        elif self._is_pinyin(query):
            return "pinyin"
        else:
            return "mixed"
```

## 5. 配置管理设计

### 5.1 环境配置

```python
class ConfigManager:
    """配置管理器"""
    
    ENVIRONMENTS = {
        "development": {
            "api_endpoint": "https://82.push2.eastmoney.com/api/qt/clist/get",
            "page_size": 100,
            "max_pages": 3,
            "request_delay": 1.0,
            "cache_ttl": 60,
            "enable_redis": False
        },
        "production": {
            "api_endpoint": "https://82.push2.eastmoney.com/api/qt/clist/get",
            "page_size": 1000,
            "max_pages": 10,
            "request_delay": 0.5,
            "cache_ttl": 300,
            "enable_redis": True
        }
    }
    
    @classmethod
    def get_config(cls, env: str = "production") -> Dict[str, Any]:
        """获取环境配置"""
        return cls.ENVIRONMENTS.get(env, cls.ENVIRONMENTS["production"])
```

## 6. 监控和指标设计

### 6.1 指标收集器

```python
class MetricsCollector:
    """指标收集器"""
    
    def __init__(self):
        self.metrics = {
            "fetch_attempts": 0,
            "fetch_successes": 0,
            "total_fetch_time": 0.0,
            "data_completeness": 0.0,
            "search_requests": 0,
            "search_hits": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }
        
    def record_fetch_attempt(self, success: bool, duration: float, count: int):
        """记录数据获取尝试"""
        self.metrics["fetch_attempts"] += 1
        if success:
            self.metrics["fetch_successes"] += 1
        self.metrics["total_fetch_time"] += duration
        self.metrics["data_completeness"] = min(count / 5000, 1.0)
        
    def get_performance_report(self) -> Dict[str, Any]:
        """获取性能报告"""
        return {
            "fetch_success_rate": self._calculate_success_rate(),
            "average_fetch_time": self._calculate_average_time(),
            "data_completeness": self.metrics["data_completeness"],
            "search_hit_rate": self._calculate_search_hit_rate(),
            "cache_hit_rate": self._calculate_cache_hit_rate()
        }
```

## 7. 集成接口设计

### 7.1 统一服务接口

```python
class StockDataService:
    """统一股票数据服务接口"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or ConfigManager.get_config()
        self.data_manager = StockDataManager(self.config)
        self.search_engine = EnhancedStockSearch(self.data_manager)
        
    def get_realtime_data(self) -> pd.DataFrame:
        """获取实时数据 - 替换原有接口"""
        return self.data_manager.get_complete_stock_data()
        
    def search_stocks(self, query: str, limit: int = 10) -> List[Dict]:
        """搜索股票 - 替换原有接口"""
        return self.search_engine.search_stocks(query, limit)
        
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return {
            "data_status": self.data_manager.get_data_statistics(),
            "performance": self.data_manager.metrics_collector.get_performance_report(),
            "cache_status": self.data_manager.cache_manager.get_cache_status()
        }
```

## 8. 下一步实施

1. **实现核心类**: 按照设计实现各个核心组件
2. **单元测试**: 为每个组件编写单元测试
3. **集成测试**: 测试组件间的协作
4. **性能调优**: 基于测试结果优化参数

---

**设计完成时间**: 2025-01-21
**设计人员**: Claude 4.0 Sonnet (Augment Agent)
**文档版本**: v1.0
