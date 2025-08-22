# A股数据可视化平台 V1.2 - Vercel部署版

一个基于Python和Dash的A股市场数据可视化分析平台，提供实时股票数据展示、技术指标分析、策略回测等功能。

## 📊 项目状态

| 项目信息 | 详情 |
|---------|------|
| **当前版本** | V1.2 (技术债务清理版本) |
| **完成度** | 95% - 核心功能已实现 |
| **运行状态** | ✅ 基础框架正常启动 |
| **主要问题** | ⚠️ 缺少Web界面布局文件 |
| **下一步** | 🎯 完善前端界面，清理技术债务 |

## 🎯 功能特性

### ✅ 已完成功能
- 📊 **数据获取系统**: 支持AKShare数据源，实时获取股票数据
- 📈 **技术指标计算**: 内置20+技术指标 (MACD、RSI、布林带、KDJ等)
- 🧠 **策略框架**: 完整的策略模板系统和信号生成
- ⚡ **高性能计算**: 优化的技术指标计算引擎
- 🔄 **缓存系统**: 智能数据缓存，提升访问速度
- 📱 **预警系统**: 基础预警框架 (规则引擎已完成)
- 🏗️ **模块化架构**: 清晰的代码结构和模块划分

### 🚧 进行中功能
- 🎨 **Web界面**: 布局文件开发中
- 📊 **数据可视化**: 图表组件完善中
- 🔍 **市场分析**: 板块分析和市场概览

### 📋 待开发功能
- 🔐 **用户权限系统**: 用户注册/登录
- 📱 **移动端适配**: 响应式设计优化
- 🌐 **国际化支持**: 多语言界面
- 📈 **策略回测**: 历史数据回测引擎

## 🛠️ 技术栈

### 后端技术
- **Python 3.11+**: 主要开发语言
- **Pandas & NumPy**: 数据处理和计算
- **AKShare**: 主要数据源
- **Plotly**: 图表生成库

### 前端技术
- **Dash**: Web应用框架
- **Bootstrap**: UI组件库
- **JavaScript**: 前端交互

### 开发工具
- **Git**: 版本控制
- **pytest**: 单元测试
- **Black**: 代码格式化

## 🚀 快速开始

### 环境要求
- Python 3.11 或更高版本
- pip 包管理器
- 8GB+ 内存推荐

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/your-username/stock-visualization-platform.git
cd stock-visualization-platform
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **运行应用**
```bash
python main.py
```

4. **访问应用**
打开浏览器访问 `http://localhost:8050`

### Docker 部署 (推荐)
```bash
# 构建镜像
docker build -t stock-platform .

# 运行容器
docker run -p 8050:8050 stock-platform
```

## 📁 项目结构

```
stock-visualization-platform/
├── src/                    # 源代码目录
│   ├── core/              # 核心模块 (配置、异常、缓存)
│   ├── data/              # 数据处理模块
│   │   ├── sources/       # 数据源适配器
│   │   └── processors/    # 数据处理器
│   ├── features/          # 特征工程模块
│   │   ├── indicators/    # 技术指标
│   │   └── optimized_indicators.py  # 优化指标计算
│   ├── strategies/        # 策略模块
│   │   ├── templates/     # 策略模板
│   │   └── signals/       # 信号生成
│   ├── business/          # 业务逻辑层
│   │   ├── stock_service.py    # 股票服务
│   │   ├── market_service.py   # 市场服务
│   │   ├── analysis_service.py # 分析服务
│   │   └── alert_service.py    # 预警服务
│   ├── web/               # Web界面模块 (待完善)
│   │   ├── layouts/       # 页面布局 (缺失)
│   │   └── components/    # UI组件 (缺失)
│   └── utils/             # 工具模块
├── tests/                 # 测试代码
├── docs/                  # 项目文档
│   ├── PRD_v1.2.md       # 产品需求文档
│   ├── TECHNICAL_DEBT.md  # 技术债务清单
│   └── DEVELOPMENT_TASKS.md # 开发任务清单
├── requirements.txt       # 依赖包列表
├── main.py               # 主程序入口
└── README.md             # 项目说明
```

## ⚙️ 配置说明

### 配置文件 (config.json)
```json
{
  "app_name": "A股数据可视化平台",
  "version": "1.2.0",
  "environment": "development",
  "web": {
    "host": "0.0.0.0",
    "port": 8050,
    "debug": false
  },
  "data_source": {
    "primary_source": "akshare",
    "refresh_interval": 300,
    "cache_enabled": true
  },
  "cache": {
    "backend": "memory",
    "default_timeout": 3600,
    "max_entries": 10000
  }
}
```

### 环境变量
```bash
export WEB_HOST=0.0.0.0
export WEB_PORT=8050
export WEB_DEBUG=false
export CACHE_BACKEND=redis
export REDIS_HOST=localhost
```

## 📖 使用指南

### 1. 股票数据分析
```python
from src.business import StockService

# 创建股票服务
stock_service = StockService()

# 获取股票数据
data = stock_service.get_stock_data("000001")

# 获取技术分析
analysis = stock_service.get_technical_analysis("000001")
```

### 2. 市场概览
```python
from src.business import MarketService

# 创建市场服务
market_service = MarketService()

# 获取市场概览
overview = market_service.get_market_overview()

# 获取板块分析
sectors = market_service.get_sector_analysis()
```

### 3. 预警设置
```python
from src.business import AlertService

# 创建预警服务
alert_service = AlertService()

# 创建价格预警
rule_id = alert_service.create_price_alert("000001", 15.0, above=True)

# 检查预警
alerts = alert_service.check_alerts()
```

## 🔧 开发指南

### 添加新的技术指标

1. 在 `src/features/indicators/` 目录下创建新指标文件
2. 继承 `BaseIndicator` 类

```python
from .base import BaseIndicator
import pandas as pd

class MyIndicator(BaseIndicator):
    def __init__(self, period: int = 14):
        self.period = period

    def calculate(self, data: pd.DataFrame) -> pd.Series:
        # 实现指标计算逻辑
        return result
```

### 添加新的策略

1. 在 `src/strategies/templates/` 目录下创建策略文件
2. 继承 `BaseStrategy` 类

```python
from .base import BaseStrategy

class MyStrategy(BaseStrategy):
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        # 实现策略信号生成逻辑
        return signals
```

### 添加新的数据源

1. 在 `src/data/sources/` 目录下创建适配器
2. 继承 `BaseDataSource` 类

```python
from .base import BaseDataSource

class MyDataSource(BaseDataSource):
    def get_stock_data(self, symbol: str) -> pd.DataFrame:
        # 实现数据获取逻辑
        return data
```

## 📋 开发计划

### 🎯 V1.2.0 目标 (2周内)
- [ ] 完成Web界面布局文件
- [ ] 实现基础UI组件
- [ ] 修复所有已知Bug
- [ ] 提供完整用户文档

### 🚀 V1.2.1 计划 (1个月内)
- [ ] 多数据源支持
- [ ] 缓存策略优化
- [ ] 预警系统完善
- [ ] 性能优化

### 🌟 V1.3.0 愿景 (2个月内)
- [ ] 策略回测系统
- [ ] 用户权限管理
- [ ] 移动端适配
- [ ] 高级分析功能

## 🧪 测试

### 运行测试
```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_indicators.py

# 生成覆盖率报告
pytest --cov=src tests/
```

### 测试覆盖率目标
- **当前覆盖率**: ~60%
- **目标覆盖率**: >80%
- **重点测试**: 核心业务逻辑和数据处理

## 📊 性能指标

### 当前性能
- **启动时间**: ~5秒
- **数据获取**: 1-3秒
- **指标计算**: <1秒
- **内存使用**: 200-300MB

### 性能目标
- **页面加载**: <2秒
- **数据刷新**: <1秒
- **内存使用**: <150MB
- **并发用户**: 100+

## 🤝 贡献指南

我们欢迎所有形式的贡献！

### 贡献方式
1. **Bug报告**: 在Issues中报告问题
2. **功能建议**: 提出新功能想法
3. **代码贡献**: 提交Pull Request
4. **文档改进**: 完善项目文档

### 开发流程
1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范
- 使用 Black 进行代码格式化
- 遵循 PEP 8 编码规范
- 编写单元测试
- 添加类型注解

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 📞 联系方式

- **项目主页**: https://github.com/your-username/stock-visualization-platform
- **问题反馈**: https://github.com/your-username/stock-visualization-platform/issues
- **讨论区**: https://github.com/your-username/stock-visualization-platform/discussions

## 📈 更新日志

### v1.2.0 (开发中) - 技术债务清理版本
- 🎯 专注于Web界面完善和技术债务清理
- 🔧 优化项目架构和代码质量
- 📚 完善项目文档和开发指南

### v1.1.0 (2025-08-21) - 核心功能版本
- ✅ 完成核心业务逻辑框架
- ✅ 实现技术指标计算引擎
- ✅ 添加策略模板系统
- ✅ 实现预警基础框架
- ✅ 优化数据处理性能

### v1.0.0 (2025-08-20) - 初始版本
- 🎉 项目初始化
- 📊 基础数据获取功能
- 📈 简单技术指标计算
- 🏗️ 模块化架构设计

---

**维护团队**: 开发团队
**最后更新**: 2025-08-21
**项目状态**: 🚧 积极开发中
