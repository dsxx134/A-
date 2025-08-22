# -*- coding: utf-8 -*-
"""
连接策略 - 各种网络连接实现
提供直连、代理、VPN、镜像等多种连接方式
"""

import logging
import requests
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse

from ..exceptions import NetworkError, ConnectionTimeoutError

logger = logging.getLogger(__name__)

class ConnectionStrategy(ABC):
    """连接策略基类"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化连接策略
        
        Args:
            config: 策略配置
        """
        self.config = config or {}
        self.timeout = self.config.get("timeout", 30)
        self.max_retries = self.config.get("max_retries", 3)
        self.priority = self.config.get("priority", 1)
        
        # 创建会话
        self.session = requests.Session()
        self._configure_session()
    
    def _configure_session(self):
        """配置会话"""
        # 设置通用请求头
        self.session.headers.update({
            "User-Agent": "A股数据可视化平台/1.1.0",
            "Accept": "application/json, text/html, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        })
        
        # 设置超时
        self.session.timeout = self.timeout
    
    @abstractmethod
    def test_connection(self) -> bool:
        """
        测试连接是否可用
        
        Returns:
            连接是否成功
        """
        pass
    
    @abstractmethod
    def make_request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """
        发起网络请求
        
        Args:
            url: 请求URL
            method: 请求方法
            **kwargs: 其他请求参数
            
        Returns:
            响应对象
        """
        pass
    
    def close(self):
        """关闭连接"""
        if self.session:
            self.session.close()

class DirectConnection(ConnectionStrategy):
    """直连策略"""
    
    def test_connection(self) -> bool:
        """测试直连"""
        test_urls = [
            "https://www.baidu.com",
            "https://akshare.akfamily.xyz",
            "http://httpbin.org/get"
        ]
        
        for url in test_urls:
            try:
                response = self.session.get(url, timeout=10)
                if response.status_code == 200:
                    logger.debug(f"直连测试成功: {url}")
                    return True
            except Exception as e:
                logger.debug(f"直连测试失败: {url} - {e}")
                continue
        
        return False
    
    def make_request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """发起直连请求"""
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise ConnectionTimeoutError(f"请求超时: {url}", timeout=self.timeout)
        except requests.exceptions.RequestException as e:
            raise NetworkError(f"网络请求失败: {url}", cause=e)

class ProxyConnection(ConnectionStrategy):
    """代理连接策略"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.proxy_list = self.config.get("proxy_list", [])
        self.current_proxy = None
        
        if self.proxy_list:
            self.current_proxy = self.proxy_list[0]
            self._configure_proxy()
    
    def _configure_proxy(self):
        """配置代理"""
        if self.current_proxy:
            self.session.proxies = {
                "http": self.current_proxy,
                "https": self.current_proxy
            }
            logger.debug(f"配置代理: {self.current_proxy}")
    
    def test_connection(self) -> bool:
        """测试代理连接"""
        if not self.proxy_list:
            return False
        
        for proxy in self.proxy_list:
            try:
                # 临时设置代理
                temp_session = requests.Session()
                temp_session.proxies = {
                    "http": proxy,
                    "https": proxy
                }
                temp_session.timeout = 10
                
                response = temp_session.get("http://httpbin.org/ip")
                if response.status_code == 200:
                    self.current_proxy = proxy
                    self._configure_proxy()
                    logger.debug(f"代理测试成功: {proxy}")
                    return True
                    
            except Exception as e:
                logger.debug(f"代理测试失败: {proxy} - {e}")
                continue
        
        return False
    
    def make_request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """发起代理请求"""
        if not self.current_proxy:
            raise NetworkError("没有可用的代理服务器")
        
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise ConnectionTimeoutError(f"代理请求超时: {url}", timeout=self.timeout)
        except requests.exceptions.RequestException as e:
            # 尝试切换代理
            self._switch_proxy()
            raise NetworkError(f"代理请求失败: {url}", cause=e)
    
    def _switch_proxy(self):
        """切换代理"""
        if len(self.proxy_list) > 1:
            current_index = self.proxy_list.index(self.current_proxy)
            next_index = (current_index + 1) % len(self.proxy_list)
            self.current_proxy = self.proxy_list[next_index]
            self._configure_proxy()
            logger.info(f"切换代理: {self.current_proxy}")

class VPNConnection(ConnectionStrategy):
    """VPN连接策略"""
    
    def test_connection(self) -> bool:
        """测试VPN连接"""
        try:
            # 检查是否有VPN连接
            # 这里可以通过检查IP地址变化或特定的VPN检测接口
            response = self.session.get("http://httpbin.org/ip", timeout=10)
            if response.status_code == 200:
                ip_info = response.json()
                # 简单的VPN检测逻辑
                origin_ip = ip_info.get("origin", "")
                if origin_ip and not origin_ip.startswith("192.168."):
                    logger.debug("VPN连接测试成功")
                    return True
        except Exception as e:
            logger.debug(f"VPN连接测试失败: {e}")
        
        return False
    
    def make_request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """发起VPN请求"""
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise ConnectionTimeoutError(f"VPN请求超时: {url}", timeout=self.timeout)
        except requests.exceptions.RequestException as e:
            raise NetworkError(f"VPN请求失败: {url}", cause=e)

class MirrorConnection(ConnectionStrategy):
    """镜像站点连接策略"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.mirror_sites = self.config.get("mirror_sites", [])
        self.current_mirror = None
        
        if self.mirror_sites:
            self.current_mirror = self.mirror_sites[0]
    
    def test_connection(self) -> bool:
        """测试镜像站点连接"""
        if not self.mirror_sites:
            return False
        
        for mirror in self.mirror_sites:
            try:
                response = self.session.get(mirror, timeout=10)
                if response.status_code == 200:
                    self.current_mirror = mirror
                    logger.debug(f"镜像站点测试成功: {mirror}")
                    return True
            except Exception as e:
                logger.debug(f"镜像站点测试失败: {mirror} - {e}")
                continue
        
        return False
    
    def make_request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """发起镜像站点请求"""
        if not self.current_mirror:
            raise NetworkError("没有可用的镜像站点")
        
        # 将原始URL替换为镜像URL
        mirror_url = self._convert_to_mirror_url(url)
        
        try:
            response = self.session.request(method, mirror_url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise ConnectionTimeoutError(f"镜像请求超时: {mirror_url}", timeout=self.timeout)
        except requests.exceptions.RequestException as e:
            # 尝试切换镜像
            self._switch_mirror()
            raise NetworkError(f"镜像请求失败: {mirror_url}", cause=e)
    
    def _convert_to_mirror_url(self, original_url: str) -> str:
        """将原始URL转换为镜像URL"""
        if not self.current_mirror:
            return original_url
        
        # 简单的URL替换逻辑
        parsed_url = urlparse(original_url)
        mirror_parsed = urlparse(self.current_mirror)
        
        # 替换域名部分
        mirror_url = original_url.replace(
            f"{parsed_url.scheme}://{parsed_url.netloc}",
            f"{mirror_parsed.scheme}://{mirror_parsed.netloc}"
        )
        
        return mirror_url
    
    def _switch_mirror(self):
        """切换镜像站点"""
        if len(self.mirror_sites) > 1:
            current_index = self.mirror_sites.index(self.current_mirror)
            next_index = (current_index + 1) % len(self.mirror_sites)
            self.current_mirror = self.mirror_sites[next_index]
            logger.info(f"切换镜像站点: {self.current_mirror}")
