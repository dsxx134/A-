"""
网络连接模块
提供多种连接策略和智能网络适配功能
"""

from .adapter import NetworkAdapter
from .strategies import (
    ConnectionStrategy,
    DirectConnection,
    ProxyConnection,
    VPNConnection,
    MirrorConnection
)
from .retry import RetryManager, retry_with_backoff

__all__ = [
    "NetworkAdapter",
    "ConnectionStrategy", 
    "DirectConnection",
    "ProxyConnection",
    "VPNConnection",
    "MirrorConnection",
    "RetryManager",
    "retry_with_backoff",
]
