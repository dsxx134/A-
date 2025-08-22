# -*- coding: utf-8 -*-
"""
A股数据可视化平台 V1.1 - 异常处理体系
定义项目中的各种异常类和异常处理机制
"""

from typing import Optional, Dict, Any
import traceback
import logging

logger = logging.getLogger(__name__)

class PlatformError(Exception):
    """平台基础异常类"""
    
    def __init__(
        self, 
        message: str, 
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        self.message = message
        self.error_code = error_code or "PLATFORM_ERROR"
        self.details = details or {}
        self.cause = cause
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
            "cause": str(self.cause) if self.cause else None
        }
    
    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"

class NetworkError(PlatformError):
    """网络连接异常"""
    
    def __init__(
        self, 
        message: str = "网络连接错误",
        url: Optional[str] = None,
        status_code: Optional[int] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if url:
            details["url"] = url
        if status_code:
            details["status_code"] = status_code
        
        super().__init__(
            message=message,
            error_code="NETWORK_ERROR",
            details=details,
            **kwargs
        )

class RetryableError(NetworkError):
    """可重试的网络错误"""
    
    def __init__(self, message: str = "可重试的网络错误", **kwargs):
        super().__init__(
            message=message,
            error_code="RETRYABLE_ERROR",
            **kwargs
        )

class PermanentError(NetworkError):
    """永久性网络错误"""
    
    def __init__(self, message: str = "永久性网络错误", **kwargs):
        super().__init__(
            message=message,
            error_code="PERMANENT_ERROR",
            **kwargs
        )

class ConnectionTimeoutError(NetworkError):
    """连接超时错误"""
    
    def __init__(self, message: str = "连接超时", timeout: Optional[float] = None, **kwargs):
        details = kwargs.get("details", {})
        if timeout:
            details["timeout"] = timeout
        
        super().__init__(
            message=message,
            error_code="CONNECTION_TIMEOUT",
            details=details,
            **kwargs
        )

class DataError(PlatformError):
    """数据相关异常"""
    
    def __init__(
        self, 
        message: str = "数据错误",
        data_source: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if data_source:
            details["data_source"] = data_source
        
        super().__init__(
            message=message,
            error_code="DATA_ERROR",
            details=details,
            **kwargs
        )

class DataValidationError(DataError):
    """数据验证错误"""
    
    def __init__(
        self, 
        message: str = "数据验证失败",
        field: Optional[str] = None,
        expected: Optional[str] = None,
        actual: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if field:
            details["field"] = field
        if expected:
            details["expected"] = expected
        if actual:
            details["actual"] = actual
        
        super().__init__(
            message=message,
            error_code="DATA_VALIDATION_ERROR",
            details=details,
            **kwargs
        )

class DataUnavailableError(DataError):
    """数据不可用错误"""
    
    def __init__(self, message: str = "数据不可用", **kwargs):
        super().__init__(
            message=message,
            error_code="DATA_UNAVAILABLE",
            **kwargs
        )

class APIError(DataError):
    """API调用错误"""
    
    def __init__(
        self, 
        message: str = "API调用错误",
        api_name: Optional[str] = None,
        response_code: Optional[int] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if api_name:
            details["api_name"] = api_name
        if response_code:
            details["response_code"] = response_code
        
        super().__init__(
            message=message,
            error_code="API_ERROR",
            details=details,
            **kwargs
        )

class CacheError(PlatformError):
    """缓存相关异常"""
    
    def __init__(
        self, 
        message: str = "缓存错误",
        cache_type: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if cache_type:
            details["cache_type"] = cache_type
        
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            details=details,
            **kwargs
        )

class ConfigError(PlatformError):
    """配置错误"""
    
    def __init__(
        self, 
        message: str = "配置错误",
        config_key: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if config_key:
            details["config_key"] = config_key
        
        super().__init__(
            message=message,
            error_code="CONFIG_ERROR",
            details=details,
            **kwargs
        )

class ServiceDegradationError(PlatformError):
    """服务降级错误"""

    def __init__(
        self,
        message: str = "服务已降级",
        degradation_level: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if degradation_level:
            details["degradation_level"] = degradation_level

        super().__init__(
            message=message,
            error_code="SERVICE_DEGRADATION",
            details=details,
            **kwargs
        )


class BusinessLogicError(PlatformError):
    """业务逻辑错误"""

    def __init__(
        self,
        message: str = "业务逻辑错误",
        operation: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if operation:
            details["operation"] = operation

        super().__init__(
            message=message,
            error_code="BUSINESS_LOGIC_ERROR",
            details=details,
            **kwargs
        )


class ApplicationError(PlatformError):
    """应用程序错误"""

    def __init__(
        self,
        message: str = "应用程序错误",
        component: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.get("details", {})
        if component:
            details["component"] = component

        super().__init__(
            message=message,
            error_code="APPLICATION_ERROR",
            details=details,
            **kwargs
        )

def handle_exception(func):
    """异常处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except PlatformError:
            # 平台异常直接抛出
            raise
        except Exception as e:
            # 其他异常包装为平台异常
            logger.error(f"未处理的异常: {e}", exc_info=True)
            raise PlatformError(
                message=f"未处理的异常: {str(e)}",
                error_code="UNHANDLED_ERROR",
                details={"traceback": traceback.format_exc()},
                cause=e
            )
    return wrapper

def log_exception(exception: Exception, context: Optional[Dict[str, Any]] = None):
    """记录异常日志"""
    context = context or {}
    
    if isinstance(exception, PlatformError):
        logger.error(
            f"平台异常: {exception}",
            extra={
                "error_code": exception.error_code,
                "details": exception.details,
                "context": context
            }
        )
    else:
        logger.error(
            f"系统异常: {exception}",
            exc_info=True,
            extra={"context": context}
        )

def is_retryable_error(exception: Exception) -> bool:
    """判断异常是否可重试"""
    if isinstance(exception, RetryableError):
        return True
    
    if isinstance(exception, ConnectionTimeoutError):
        return True
    
    if isinstance(exception, NetworkError):
        # 某些HTTP状态码可重试
        status_code = exception.details.get("status_code")
        if status_code in [429, 502, 503, 504]:
            return True
    
    return False
