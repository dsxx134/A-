# -*- coding: utf-8 -*-
"""
东方财富客户端 - 东方财富数据源接口封装
提供统一的东方财富API调用接口和错误处理
"""

import logging
import requests
import time
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime

from ...core.exceptions import DataError, APIError, NetworkError
from ...core.network import NetworkAdapter, retry_with_backoff

logger = logging.getLogger(__name__)

class EastMoneyClient:
    """东方财富数据客户端"""
    
    def __init__(self, network_adapter: Optional[NetworkAdapter] = None, config: Optional[Dict[str, Any]] = None):
        """
        初始化东方财富客户端
        
        Args:
            network_adapter: 网络适配器
            config: 配置字典
        """
        self.network_adapter = network_adapter
        self.config = config or {}
        self.timeout = self.config.get("timeout", 30)
        self.base_url = "https://push2.eastmoney.com"
        
        # 创建会话
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/111.0.0.0 Safari/537.36",
            "Referer": "https://data.eastmoney.com/",
            "Host": "push2.eastmoney.com",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cache-Control": "no-cache",
            "sec-ch-ua": '"Google Chrome";v="111", "Not(A:Brand";v="8", "Chromium";v="111"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"'
        })

        # 配置网络适配器
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        retry_strategy = Retry(
            total=2,  # 减少重试次数
            backoff_factor=0.5,  # 减少退避时间
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=20
        )

        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # 设置更短的超时时间
        self.timeout = min(self.timeout, 10)  # 最大10秒超时

    def test_connection(self) -> bool:
        """
        测试网络连接

        Returns:
            bool: 连接是否成功
        """
        try:
            # 测试简单的连接
            response = self.session.get(
                "https://www.baidu.com",
                timeout=5,
                allow_redirects=True
            )
            if response.status_code == 200:
                logger.info("✅ 基础网络连接正常")
                return True
            else:
                logger.warning(f"⚠️ 基础网络连接异常: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ 网络连接测试失败: {e}")
            return False

    def supports_data_type(self, data_type: str) -> bool:
        """
        检查是否支持指定的数据类型
        
        Args:
            data_type: 数据类型
            
        Returns:
            是否支持
        """
        supported_types = [
            "stock_realtime",
            "market_overview",
            "sector_data"
        ]
        return data_type in supported_types
    
    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_stock_realtime(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """
        获取股票实时数据
        
        Args:
            symbol: 股票代码
            **kwargs: 其他参数
            
        Returns:
            实时数据字典
        """
        try:
            # 构建请求URL
            url = f"{self.base_url}/api/qt/stock/get"
            params = {
                "secid": self._get_secid(symbol),
                "fields": "f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58",
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "fltt": "2",
                "invt": "2"
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get("data"):
                raise DataError(f"股票代码不存在: {symbol}", data_source="eastmoney")
            
            # 转换为标准格式
            result = self._format_realtime_data(data["data"], symbol)
            
            logger.debug(f"获取股票实时数据成功: {symbol}")
            return result
            
        except requests.RequestException as e:
            logger.error(f"网络请求失败 {symbol}: {e}")
            raise NetworkError(f"东方财富API请求失败: {e}")
        except Exception as e:
            logger.error(f"获取股票实时数据失败 {symbol}: {e}")
            if isinstance(e, (DataError, NetworkError)):
                raise
            raise APIError(f"东方财富API调用失败: {e}", api_name="eastmoney")
    
    @retry_with_backoff(max_retries=3, base_delay=1, max_delay=30)
    def get_market_overview(self, **kwargs) -> Dict[str, Any]:
        """
        获取市场概览数据
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            市场概览数据字典
        """
        try:
            # 获取主要指数数据
            indices_url = f"{self.base_url}/api/qt/ulist.np/get"
            indices_params = {
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": "m:1+s:2,m:0+t:5",
                "fields": "f12,f14,f2,f3,f4,f5,f6"
            }
            
            response = self.session.get(indices_url, params=indices_params, timeout=self.timeout)
            response.raise_for_status()
            
            indices_data = response.json()
            
            # 转换为标准格式
            result = {
                "indices": self._format_indices_data(indices_data.get("data", {}).get("diff", [])),
                "sectors": [],  # 东方财富板块数据需要单独接口
                "timestamp": datetime.now().isoformat(),
                "source": "eastmoney"
            }
            
            logger.debug("获取市场概览数据成功")
            return result
            
        except requests.RequestException as e:
            logger.error(f"网络请求失败: {e}")
            raise NetworkError(f"东方财富API请求失败: {e}")
        except Exception as e:
            logger.error(f"获取市场概览数据失败: {e}")
            if isinstance(e, NetworkError):
                raise
            raise APIError(f"东方财富API调用失败: {e}", api_name="eastmoney")
    
    def _get_secid(self, symbol: str) -> str:
        """
        获取东方财富的secid
        
        Args:
            symbol: 股票代码
            
        Returns:
            secid字符串
        """
        if symbol.startswith("6"):
            return f"1.{symbol}"  # 上海交易所
        elif symbol.startswith(("0", "3")):
            return f"0.{symbol}"  # 深圳交易所
        else:
            return f"1.{symbol}"  # 默认上海交易所
    
    def _format_realtime_data(self, data: Dict[str, Any], symbol: str) -> Dict[str, Any]:
        """格式化实时数据"""
        return {
            "symbol": symbol,
            "name": data.get("f58", ""),
            "price": float(data.get("f43", 0)) / 100,  # 东方财富价格需要除以100
            "change": float(data.get("f44", 0)) / 100,
            "change_pct": float(data.get("f45", 0)) / 100,
            "volume": int(data.get("f47", 0)),
            "turnover": float(data.get("f48", 0)),
            "open": float(data.get("f46", 0)) / 100,
            "high": float(data.get("f44", 0)) / 100,
            "low": float(data.get("f45", 0)) / 100,
            "pre_close": float(data.get("f60", 0)) / 100,
            "timestamp": datetime.now().isoformat(),
            "source": "eastmoney"
        }
    
    def _format_indices_data(self, data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化指数数据"""
        indices = []
        
        for item in data_list:
            indices.append({
                "code": item.get("f12", ""),
                "name": item.get("f14", ""),
                "value": float(item.get("f2", 0)),
                "change": float(item.get("f4", 0)),
                "change_pct": float(item.get("f3", 0)),
            })
        
        return indices
    
    def get_all_a_spot(self, page_size: int = 1000, max_pages: int = 10, request_delay: float = 0.5, timeout: Optional[int] = None) -> pd.DataFrame:
        """分页获取所有A股实时行情数据

        Args:
            page_size: 每页大小
            max_pages: 最大页数
            request_delay: 请求间隔秒
            timeout: 请求超时时间（秒）

        Returns:
            pd.DataFrame: 包含完整A股实时行情数据
        """
        url = f"{self.base_url}/api/qt/clist/get"
        timeout_val = timeout or self.timeout
        fixed_params = {
            "po": "1",
            "np": "2",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
            "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152"
        }

        all_dfs: List[pd.DataFrame] = []
        page = 1
        page_durations: List[float] = []

        while page <= max_pages:
            params = {**fixed_params, "pn": page, "pz": str(page_size)}
            _t0 = time.time()
            try:
                resp = self.session.get(url, params=params, timeout=timeout_val)
                resp.raise_for_status()
                data_json = resp.json()
                data_obj = data_json.get("data")
                if not data_obj:
                    break
                diff = data_obj.get("diff", [])
                if not diff:
                    break
                temp_df = pd.DataFrame(diff)
                if temp_df.empty:
                    break
                # 字段映射
                rename_map = {
                    "f12": "代码", "f14": "名称", "f2": "最新价", "f3": "涨跌幅", "f4": "涨跌额",
                    "f5": "成交量", "f6": "成交额", "f7": "振幅", "f8": "换手率", "f9": "市盈率-动态",
                    "f10": "量比", "f11": "5分钟涨跌", "f15": "最高", "f16": "最低", "f17": "今开",
                    "f18": "昨收", "f20": "总市值", "f21": "流通市值", "f22": "涨速", "f23": "市净率",
                    "f24": "60日涨跌幅", "f25": "年初至今涨跌幅"
                }
                temp_df = temp_df.rename(columns=rename_map)
                # 选择所需列
                cols = [
                    "代码", "名称", "最新价", "涨跌幅", "涨跌额", "成交量", "成交额", "振幅",
                    "最高", "最低", "今开", "昨收", "量比", "换手率", "市盈率-动态", "市净率",
                    "总市值", "流通市值", "涨速", "5分钟涨跌", "60日涨跌幅", "年初至今涨跌幅"
                ]
                existing_cols = [c for c in cols if c in temp_df.columns]
                page_df = temp_df[existing_cols].copy()
                all_dfs.append(page_df)

                # 页耗时
                _t1 = time.time()
                page_durations.append(round(_t1 - _t0, 3))
                logger.debug(f"EastMoney 第{page}页获取 {len(page_df)} 条, 耗时 {page_durations[-1]}s")

                # 若本页记录少于page_size，说明到末页
                if len(page_df) < page_size:
                    break

                page += 1
                time.sleep(request_delay)
            except requests.RequestException as e:
                logger.warning(f"第{page}页请求失败: {e}")
                page += 1
                continue
            except Exception as e:
                logger.error(f"第{page}页解析失败: {e}")
                page += 1
                continue

        if not all_dfs:
            return pd.DataFrame()
        final_df = pd.concat(all_dfs, ignore_index=True)
        final_df.insert(0, '序号', range(1, len(final_df) + 1))
        logger.info(f"EastMoney 全量获取完成: {len(final_df)} 条, 页数 {len(page_durations)}, 平均页耗时 {round(sum(page_durations)/len(page_durations),3) if page_durations else 0}s")
        return final_df

        if not all_dfs:
            return pd.DataFrame()
        final_df = pd.concat(all_dfs, ignore_index=True)
        final_df.insert(0, '序号', range(1, len(final_df) + 1))
        return final_df

    def health_check(self) -> bool:
        """
        健康检查

        Returns:
            是否健康
        """
        try:
            # 尝试获取简单数据
            url = f"{self.base_url}/api/qt/ulist.np/get"
            params = {
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": "m:1+s:2",
                "fields": "f12,f14"
            }

            response = self.session.get(url, params=params, timeout=10)
            return response.status_code == 200

        except Exception as e:
            logger.warning(f"东方财富健康检查失败: {e}")
            return False

    def close(self):
        """关闭连接"""
        if self.session:
            self.session.close()
        logger.info("东方财富客户端已关闭")
