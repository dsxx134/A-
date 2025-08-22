# 错误处理和重试策略设计

## 执行时间
2025-01-21

## 设计目标
设计网络异常、API频率限制、数据验证失败等场景的错误处理机制和指数退避重试策略，确保系统的稳定性和可靠性。

## 1. 错误分类体系

### 1.1 错误类型分类

```python
from enum import Enum

class ErrorType(Enum):
    """错误类型枚举"""
    NETWORK_ERROR = "network_error"           # 网络连接错误
    TIMEOUT_ERROR = "timeout_error"           # 请求超时
    RATE_LIMIT_ERROR = "rate_limit_error"     # API频率限制
    AUTH_ERROR = "auth_error"                 # 认证错误
    DATA_FORMAT_ERROR = "data_format_error"   # 数据格式错误
    DATA_VALIDATION_ERROR = "data_validation_error"  # 数据验证错误
    API_ERROR = "api_error"                   # API服务错误
    UNKNOWN_ERROR = "unknown_error"           # 未知错误

class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"           # 低：可忽略，记录日志
    MEDIUM = "medium"     # 中：需要重试
    HIGH = "high"         # 高：需要立即处理
    CRITICAL = "critical" # 严重：系统级错误
```

### 1.2 错误识别规则

```python
class ErrorClassifier:
    """错误分类器"""
    
    ERROR_PATTERNS = {
        ErrorType.NETWORK_ERROR: [
            "ConnectionError", "ConnectTimeout", "ReadTimeout",
            "connection", "network", "dns", "resolve"
        ],
        ErrorType.TIMEOUT_ERROR: [
            "timeout", "TimeoutError", "ReadTimeoutError"
        ],
        ErrorType.RATE_LIMIT_ERROR: [
            "rate limit", "too many requests", "429", "频率限制"
        ],
        ErrorType.AUTH_ERROR: [
            "401", "403", "unauthorized", "forbidden", "认证失败"
        ],
        ErrorType.DATA_FORMAT_ERROR: [
            "json", "parse", "format", "decode", "格式错误"
        ],
        ErrorType.API_ERROR: [
            "500", "502", "503", "504", "server error", "服务错误"
        ]
    }
    
    @classmethod
    def classify_error(cls, error: Exception) -> ErrorType:
        """分类错误类型"""
        error_str = str(error).lower()
        error_type_name = type(error).__name__.lower()
        
        for error_type, patterns in cls.ERROR_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in error_str or pattern.lower() in error_type_name:
                    return error_type
                    
        return ErrorType.UNKNOWN_ERROR
    
    @classmethod
    def get_severity(cls, error_type: ErrorType) -> ErrorSeverity:
        """获取错误严重程度"""
        severity_map = {
            ErrorType.NETWORK_ERROR: ErrorSeverity.MEDIUM,
            ErrorType.TIMEOUT_ERROR: ErrorSeverity.MEDIUM,
            ErrorType.RATE_LIMIT_ERROR: ErrorSeverity.HIGH,
            ErrorType.AUTH_ERROR: ErrorSeverity.CRITICAL,
            ErrorType.DATA_FORMAT_ERROR: ErrorSeverity.LOW,
            ErrorType.DATA_VALIDATION_ERROR: ErrorSeverity.LOW,
            ErrorType.API_ERROR: ErrorSeverity.HIGH,
            ErrorType.UNKNOWN_ERROR: ErrorSeverity.MEDIUM
        }
        return severity_map.get(error_type, ErrorSeverity.MEDIUM)
```

## 2. 重试策略设计

### 2.1 重试策略类型

```python
from abc import ABC, abstractmethod
import time
import random

class RetryStrategy(ABC):
    """重试策略基类"""
    
    @abstractmethod
    def get_delay(self, attempt: int) -> float:
        """获取重试延迟时间"""
        pass
    
    @abstractmethod
    def should_retry(self, error_type: ErrorType, attempt: int) -> bool:
        """判断是否应该重试"""
        pass

class ExponentialBackoffStrategy(RetryStrategy):
    """指数退避重试策略"""
    
    def __init__(self, base_delay=1.0, max_delay=60.0, backoff_factor=2.0, 
                 max_retries=3, jitter=True):
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.max_retries = max_retries
        self.jitter = jitter
    
    def get_delay(self, attempt: int) -> float:
        """计算指数退避延迟"""
        delay = self.base_delay * (self.backoff_factor ** attempt)
        delay = min(delay, self.max_delay)
        
        # 添加随机抖动，避免雷群效应
        if self.jitter:
            delay *= (0.5 + random.random() * 0.5)
            
        return delay
    
    def should_retry(self, error_type: ErrorType, attempt: int) -> bool:
        """判断是否应该重试"""
        if attempt >= self.max_retries:
            return False
            
        # 不同错误类型的重试策略
        retry_policies = {
            ErrorType.NETWORK_ERROR: True,
            ErrorType.TIMEOUT_ERROR: True,
            ErrorType.RATE_LIMIT_ERROR: True,
            ErrorType.API_ERROR: True,
            ErrorType.AUTH_ERROR: False,  # 认证错误不重试
            ErrorType.DATA_FORMAT_ERROR: False,  # 格式错误不重试
            ErrorType.DATA_VALIDATION_ERROR: False,  # 验证错误不重试
            ErrorType.UNKNOWN_ERROR: True
        }
        
        return retry_policies.get(error_type, False)

class AdaptiveRetryStrategy(RetryStrategy):
    """自适应重试策略"""
    
    def __init__(self):
        self.success_history = []
        self.error_history = []
        self.base_strategy = ExponentialBackoffStrategy()
    
    def get_delay(self, attempt: int) -> float:
        """基于历史成功率调整延迟"""
        base_delay = self.base_strategy.get_delay(attempt)
        
        # 根据最近的成功率调整延迟
        recent_success_rate = self._calculate_recent_success_rate()
        if recent_success_rate < 0.5:
            # 成功率低，增加延迟
            base_delay *= 2.0
        elif recent_success_rate > 0.8:
            # 成功率高，减少延迟
            base_delay *= 0.5
            
        return base_delay
    
    def _calculate_recent_success_rate(self) -> float:
        """计算最近的成功率"""
        if len(self.success_history) < 5:
            return 0.5  # 默认成功率
            
        recent_attempts = self.success_history[-10:]
        return sum(recent_attempts) / len(recent_attempts)
```

### 2.2 重试执行器

```python
class RetryExecutor:
    """重试执行器"""
    
    def __init__(self, strategy: RetryStrategy, logger=None):
        self.strategy = strategy
        self.logger = logger or logging.getLogger(__name__)
        self.metrics = {
            "total_attempts": 0,
            "total_retries": 0,
            "success_count": 0,
            "error_count": 0
        }
    
    def execute_with_retry(self, func, *args, **kwargs):
        """带重试的执行函数"""
        attempt = 0
        last_error = None
        
        while True:
            try:
                self.metrics["total_attempts"] += 1
                result = func(*args, **kwargs)
                self.metrics["success_count"] += 1
                
                if attempt > 0:
                    self.logger.info(f"✅ 重试成功，尝试次数: {attempt + 1}")
                
                return result
                
            except Exception as e:
                last_error = e
                error_type = ErrorClassifier.classify_error(e)
                severity = ErrorClassifier.get_severity(error_type)
                
                self.logger.warning(
                    f"❌ 执行失败 (尝试 {attempt + 1}): {error_type.value} - {str(e)}"
                )
                
                # 判断是否应该重试
                if not self.strategy.should_retry(error_type, attempt):
                    self.logger.error(f"🚫 不再重试: {error_type.value}")
                    self.metrics["error_count"] += 1
                    raise e
                
                # 计算延迟时间
                delay = self.strategy.get_delay(attempt)
                self.logger.info(f"⏳ 等待 {delay:.2f} 秒后重试...")
                time.sleep(delay)
                
                attempt += 1
                self.metrics["total_retries"] += 1
        
        # 如果所有重试都失败
        self.metrics["error_count"] += 1
        raise last_error
```

## 3. 特定场景错误处理

### 3.1 API频率限制处理

```python
class RateLimitHandler:
    """API频率限制处理器"""
    
    def __init__(self, initial_delay=1.0, max_delay=300.0):
        self.current_delay = initial_delay
        self.max_delay = max_delay
        self.last_request_time = 0
        self.request_count = 0
        self.window_start = time.time()
        
    def handle_rate_limit(self, error: Exception):
        """处理频率限制错误"""
        # 动态调整请求间隔
        self.current_delay = min(self.current_delay * 2, self.max_delay)
        
        self.logger.warning(
            f"🚦 检测到频率限制，调整延迟至 {self.current_delay:.2f} 秒"
        )
        
        time.sleep(self.current_delay)
    
    def adaptive_delay(self):
        """自适应延迟"""
        current_time = time.time()
        
        # 重置计数窗口（每分钟）
        if current_time - self.window_start > 60:
            self.request_count = 0
            self.window_start = current_time
        
        # 根据请求频率调整延迟
        if self.request_count > 50:  # 每分钟超过50次请求
            self.current_delay = min(self.current_delay * 1.5, self.max_delay)
        elif self.request_count < 20:  # 每分钟少于20次请求
            self.current_delay = max(self.current_delay * 0.8, 0.1)
        
        # 确保最小间隔
        elapsed = current_time - self.last_request_time
        if elapsed < self.current_delay:
            time.sleep(self.current_delay - elapsed)
        
        self.last_request_time = time.time()
        self.request_count += 1
```

### 3.2 数据验证错误处理

```python
class DataValidationHandler:
    """数据验证错误处理器"""
    
    def __init__(self, tolerance_threshold=0.1):
        self.tolerance_threshold = tolerance_threshold
        self.validation_errors = []
    
    def handle_validation_error(self, data: pd.DataFrame, error: Exception) -> pd.DataFrame:
        """处理数据验证错误"""
        self.validation_errors.append({
            "timestamp": time.time(),
            "error": str(error),
            "data_shape": data.shape if data is not None else None
        })
        
        if data is None or data.empty:
            self.logger.error("📊 数据为空，无法修复")
            raise error
        
        # 尝试数据修复
        try:
            cleaned_data = self._clean_data(data)
            self.logger.info(f"🔧 数据修复成功，从 {len(data)} 条修复为 {len(cleaned_data)} 条")
            return cleaned_data
        except Exception as clean_error:
            self.logger.error(f"🔧 数据修复失败: {clean_error}")
            raise error
    
    def _clean_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """清理数据"""
        # 移除空行
        data = data.dropna(subset=['代码', '名称'])
        
        # 验证股票代码格式
        data = data[data['代码'].str.match(r'^\d{6}$', na=False)]
        
        # 移除重复项
        data = data.drop_duplicates(subset=['代码'])
        
        # 数据类型转换
        numeric_columns = ['最新价', '涨跌幅', '涨跌额', '成交量', '成交额']
        for col in numeric_columns:
            if col in data.columns:
                data[col] = pd.to_numeric(data[col], errors='coerce')
        
        return data
```

### 3.3 网络错误处理

```python
class NetworkErrorHandler:
    """网络错误处理器"""
    
    def __init__(self):
        self.connection_pool = self._create_connection_pool()
        self.proxy_list = self._load_proxy_list()
        self.current_proxy_index = 0
    
    def handle_network_error(self, error: Exception, request_func, *args, **kwargs):
        """处理网络错误"""
        error_type = ErrorClassifier.classify_error(error)
        
        if "proxy" in str(error).lower():
            return self._handle_proxy_error(request_func, *args, **kwargs)
        elif "dns" in str(error).lower():
            return self._handle_dns_error(request_func, *args, **kwargs)
        elif "timeout" in str(error).lower():
            return self._handle_timeout_error(request_func, *args, **kwargs)
        else:
            raise error
    
    def _handle_proxy_error(self, request_func, *args, **kwargs):
        """处理代理错误"""
        self.logger.warning("🌐 代理错误，尝试直连")
        
        # 移除代理配置
        if 'proxies' in kwargs:
            kwargs.pop('proxies')
        
        return request_func(*args, **kwargs)
    
    def _handle_timeout_error(self, request_func, *args, **kwargs):
        """处理超时错误"""
        self.logger.warning("⏰ 请求超时，增加超时时间")
        
        # 增加超时时间
        if 'timeout' in kwargs:
            kwargs['timeout'] = kwargs['timeout'] * 2
        else:
            kwargs['timeout'] = 30
        
        return request_func(*args, **kwargs)
```

## 4. 错误恢复机制

### 4.1 断点续传

```python
class CheckpointManager:
    """断点续传管理器"""
    
    def __init__(self, checkpoint_file="fetch_checkpoint.json"):
        self.checkpoint_file = checkpoint_file
        self.checkpoint_data = self._load_checkpoint()
    
    def save_checkpoint(self, page: int, total_fetched: int, data: List[pd.DataFrame]):
        """保存检查点"""
        checkpoint = {
            "timestamp": time.time(),
            "last_page": page,
            "total_fetched": total_fetched,
            "data_count": len(data)
        }
        
        with open(self.checkpoint_file, 'w') as f:
            json.dump(checkpoint, f)
    
    def load_checkpoint(self) -> Dict[str, Any]:
        """加载检查点"""
        return self.checkpoint_data
    
    def should_resume(self) -> bool:
        """判断是否应该恢复"""
        if not self.checkpoint_data:
            return False
        
        # 检查检查点是否过期（1小时）
        elapsed = time.time() - self.checkpoint_data.get("timestamp", 0)
        return elapsed < 3600
```

### 4.2 降级策略

```python
class FallbackStrategy:
    """降级策略"""
    
    def __init__(self, fallback_data_source):
        self.fallback_data_source = fallback_data_source
        self.fallback_triggered = False
    
    def execute_with_fallback(self, primary_func, *args, **kwargs):
        """带降级的执行"""
        try:
            return primary_func(*args, **kwargs)
        except Exception as e:
            self.logger.warning(f"🔄 主要方法失败，启用降级策略: {str(e)}")
            self.fallback_triggered = True
            return self.fallback_data_source.get_data()
    
    def is_fallback_active(self) -> bool:
        """检查是否处于降级状态"""
        return self.fallback_triggered
```

## 5. 错误监控和告警

### 5.1 错误统计

```python
class ErrorMonitor:
    """错误监控器"""
    
    def __init__(self):
        self.error_stats = defaultdict(int)
        self.error_history = []
        self.alert_thresholds = {
            "error_rate": 0.1,      # 错误率超过10%
            "consecutive_errors": 5,  # 连续5次错误
            "critical_errors": 1     # 1次严重错误
        }
    
    def record_error(self, error_type: ErrorType, severity: ErrorSeverity):
        """记录错误"""
        self.error_stats[error_type] += 1
        self.error_history.append({
            "timestamp": time.time(),
            "type": error_type,
            "severity": severity
        })
        
        # 检查告警条件
        self._check_alert_conditions()
    
    def _check_alert_conditions(self):
        """检查告警条件"""
        # 检查错误率
        recent_errors = [e for e in self.error_history 
                        if time.time() - e["timestamp"] < 300]  # 5分钟内
        
        if len(recent_errors) > 10:  # 5分钟内超过10个错误
            error_rate = len(recent_errors) / 50  # 假设5分钟内应该有50次请求
            if error_rate > self.alert_thresholds["error_rate"]:
                self._send_alert("high_error_rate", f"错误率: {error_rate:.2%}")
        
        # 检查连续错误
        recent_consecutive = 0
        for error in reversed(self.error_history[-10:]):
            recent_consecutive += 1
        
        if recent_consecutive >= self.alert_thresholds["consecutive_errors"]:
            self._send_alert("consecutive_errors", f"连续错误: {recent_consecutive}")
    
    def _send_alert(self, alert_type: str, message: str):
        """发送告警"""
        self.logger.critical(f"🚨 告警: {alert_type} - {message}")
        # 这里可以集成邮件、Slack等告警渠道
```

## 6. 配置化错误处理

### 6.1 错误处理配置

```python
ERROR_HANDLING_CONFIG = {
    "retry_strategy": {
        "type": "exponential_backoff",
        "base_delay": 1.0,
        "max_delay": 60.0,
        "backoff_factor": 2.0,
        "max_retries": 3,
        "jitter": True
    },
    "rate_limit": {
        "initial_delay": 0.5,
        "max_delay": 300.0,
        "adaptive": True
    },
    "network": {
        "timeout": 15,
        "max_timeout": 60,
        "enable_proxy_fallback": True
    },
    "data_validation": {
        "tolerance_threshold": 0.1,
        "auto_clean": True,
        "strict_mode": False
    },
    "monitoring": {
        "enable_alerts": True,
        "error_rate_threshold": 0.1,
        "consecutive_error_threshold": 5
    }
}
```

## 7. 集成示例

### 7.1 完整错误处理集成

```python
class RobustDataFetcher:
    """健壮的数据获取器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.retry_executor = RetryExecutor(
            ExponentialBackoffStrategy(**config["retry_strategy"])
        )
        self.rate_limit_handler = RateLimitHandler(**config["rate_limit"])
        self.network_handler = NetworkErrorHandler()
        self.validation_handler = DataValidationHandler(**config["data_validation"])
        self.error_monitor = ErrorMonitor()
        
    def fetch_data_with_full_error_handling(self, page: int) -> pd.DataFrame:
        """带完整错误处理的数据获取"""
        try:
            # 应用频率限制
            self.rate_limit_handler.adaptive_delay()
            
            # 执行带重试的数据获取
            raw_data = self.retry_executor.execute_with_retry(
                self._fetch_single_page, page
            )
            
            # 数据验证和清理
            validated_data = self.validation_handler.handle_validation_error(
                raw_data, None
            )
            
            return validated_data
            
        except Exception as e:
            error_type = ErrorClassifier.classify_error(e)
            severity = ErrorClassifier.get_severity(error_type)
            
            # 记录错误
            self.error_monitor.record_error(error_type, severity)
            
            # 根据错误类型进行特殊处理
            if error_type == ErrorType.RATE_LIMIT_ERROR:
                self.rate_limit_handler.handle_rate_limit(e)
                raise e
            elif error_type == ErrorType.NETWORK_ERROR:
                return self.network_handler.handle_network_error(
                    e, self._fetch_single_page, page
                )
            else:
                raise e
```

---

**设计完成时间**: 2025-01-21
**设计人员**: Claude 4.0 Sonnet (Augment Agent)
**文档版本**: v1.0
