# 性能基准与监控指标设计

## 执行时间
2025-01-21

## 设计目标
根据PRD中的非功能需求，制定数据获取、搜索响应、系统稳定性等方面的性能基准与监控指标，并提供采集与告警建议。

## 1. 性能基准 (Baseline)

### 1.1 数据获取性能
- 完整数据获取时间: ≤ 60秒（P95）
- 单页API调用时间: ≤ 2秒（P95）
- 分页总页数: 预计 5-10页（取决于page_size）
- 数据完整性: ≥ 95%（实际条数/目标5000）

### 1.2 搜索性能
- 搜索响应时间: ≤ 2秒（P95）
- 搜索结果准确率: ≥ 99%
- 搜索覆盖率: ≥ 95%
- 搜索命中率（有结果的请求占比）: ≥ 98%

### 1.3 系统稳定性
- 数据获取成功率: ≥ 95%
- 错误率: ≤ 5%
- 可用性: ≥ 99%

## 2. 监控指标 (Metrics)

### 2.1 获取链路指标
- fetch_attempts_total: 获取尝试次数（counter）
- fetch_success_total: 获取成功次数（counter）
- fetch_failure_total: 获取失败次数（counter）
- fetch_duration_seconds: 单次/单页获取耗时（histogram, p50/p90/p95/p99）
- fetch_total_duration_seconds: 完整获取耗时（gauge）
- pages_fetched_total: 已获取页数（counter）
- records_fetched_total: 已获取记录数（counter）
- data_completeness_ratio: 数据完整性（gauge，records/5000）
- retry_count_total: 重试次数（counter）
- rate_limit_events_total: 频率限制事件数（counter）

### 2.2 缓存与索引指标
- cache_hit_rate: 缓存命中率（gauge）
- cache_memory_usage_bytes: 缓存内存使用（gauge）
- redis_latency_ms: Redis延迟（histogram）
- search_index_build_time_seconds: 索引构建耗时（histogram）
- search_index_size_bytes: 索引大小（gauge）

### 2.3 搜索链路指标
- search_requests_total: 搜索请求数（counter）
- search_hits_total: 有结果的搜索数（counter）
- search_latency_seconds: 搜索延迟（histogram）
- search_accuracy_ratio: 搜索准确率（gauge）
- search_coverage_ratio: 搜索覆盖率（gauge）

### 2.4 错误与异常
- error_count_total: 错误总数（counter）
- consecutive_error_count: 连续错误计数（gauge）
- critical_error_total: 严重错误总数（counter）

## 3. 采集与上报

### 3.1 采集方式
- 内部MetricsCollector聚合+日志
- 可选接入Prometheus（prometheus-client）

### 3.2 指标上报建议
- 采样间隔：10秒（实时），60秒（聚合）
- 标签维度：env、version、endpoint、page_size、retry

## 4. 告警规则

### 4.1 关键告警
- fetch_success_rate < 0.95 (critical)
- fetch_total_duration_seconds > 60 (warning)
- data_completeness_ratio < 0.90 (critical)
- search_latency_seconds_p95 > 2 (warning)
- consecutive_error_count >= 5 (critical)

### 4.2 告警渠道
- 邮件、Slack、Webhook（见PRD alerts.yaml）

## 5. 验证方法

### 5.1 性能基准测试用例
- 完整获取流程在网络通畅时P95 < 60秒
- 索引构建耗时 ≤ 5秒
- 搜索P95 ≤ 2秒，10并发时仍满足

### 5.2 压力测试
- 10-50并发访问（ThreadPoolExecutor）
- 观察缓存命中率、内存使用与错误率

## 6. 集成建议

- 在CompleteStockDataFetcher、StockDataManager、EnhancedStockSearch中插桩打点
- 统一MetricsCollector聚合并周期性输出到日志/Prometheus

---

**设计完成时间**: 2025-01-21
**设计人员**: Claude 4.0 Sonnet (Augment Agent)
**文档版本**: v1.0
