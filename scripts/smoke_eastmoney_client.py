# -*- coding: utf-8 -*-
"""
轻量级冒烟测试：EastMoneyClient.get_all_a_spot 分页合并逻辑
不依赖pytest，使用简单的requests.Session.get打桩
"""
import types
import json
import sys
from pathlib import Path
import pandas as pd
# 确保项目根目录在sys.path中
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from src.data.sources.eastmoney_client import EastMoneyClient
import requests

class _Resp:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
    def json(self):
        return self._payload
    def raise_for_status(self):
        if self.status_code != 200:
            raise requests.HTTPError(self.status_code)

# 构造三次返回：两页有数据，第三页空
page1 = {
    "data": {
        "diff": [
            {"f12": "000001", "f14": "平安银行", "f2": 10.5, "f3": 2.5, "f4": 0.26},
            {"f12": "000002", "f14": "万科A", "f2": 25.8, "f3": -1.2, "f4": -0.31}
        ]
    }
}
page2 = {"data": {"diff": [{"f12": "000003", "f14": "XYZ", "f2": 5.6, "f3": 0.1, "f4": 0.01}]}}
empty = {"data": {"diff": []}}

# 打桩Session.get
calls = {"count": 0}
orig_session = requests.Session

class FakeSession:
    def __init__(self):
        self.headers = {}
    def get(self, url, params=None, timeout=None):
        calls["count"] += 1
        if calls["count"] == 1:
            return _Resp(page1)
        elif calls["count"] == 2:
            return _Resp(page2)
        else:
            return _Resp(empty)

try:
    # 替换requests.Session
    requests.Session = lambda: FakeSession()
    client = EastMoneyClient()
    df = client.get_all_a_spot(page_size=2, max_pages=5, request_delay=0.0)
    assert df is not None
    assert len(df) == 3, f"期望3条，得到{len(df)}"
    assert set(["代码", "名称"]).issubset(df.columns)
    print("SMOKE_OK: eastmoney_client length=", len(df))
finally:
    requests.Session = orig_session

