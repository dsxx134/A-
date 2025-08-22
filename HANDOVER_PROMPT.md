# 🔄 Agent交接提示词

## 项目状态
你正在接手一个**A股数据可视化平台**项目，当前完成度**95%**，核心功能已实现，但**缺少Web界面**导致用户无法使用。

## 🚨 紧急任务
**立即需要**: 创建Web界面布局文件，让用户能够访问系统

## 📚 必读文档索引
请按顺序阅读以下文档来快速了解项目：

1. **`docs/HANDOVER_GUIDE.md`** - 完整交接指南 (⭐ 必读)
2. **`docs/DEVELOPMENT_TASKS.md`** - 具体开发任务 (⭐ 必读)  
3. **`docs/TECHNICAL_DEBT.md`** - 技术债务清单 (⭐ 必读)
4. **`docs/PRD_v1.2.md`** - 产品需求文档 (推荐)
5. **`README.md`** - 项目说明 (推荐)

## 🎯 立即行动
1. **验证环境** (5分钟):
   ```bash
   python main.py  # 应该能启动，但Web界面会报错
   ```

2. **阅读交接文档** (30分钟):
   ```bash
   # 重点阅读
   docs/HANDOVER_GUIDE.md      # 交接指南
   docs/DEVELOPMENT_TASKS.md   # 任务1-2 (Web界面)
   ```

3. **开始开发** (立即):
   ```bash
   # 创建缺失的布局文件
   src/web/layouts/base_layout.py
   src/web/layouts/dashboard_layout.py
   src/web/components/navbar.py
   # 参考 docs/DEVELOPMENT_TASKS.md 任务1.1-1.4
   ```

## ✅ 项目优势
- 核心架构完整且优秀
- 业务逻辑层已完成 (StockService, MarketService等)
- 技术指标计算引擎已优化
- 20+技术指标已实现
- 策略框架已完成
- 文档非常完整

## ❌ 主要问题
- **Web界面布局文件缺失** (阻塞用户使用)
- 只有AKShare单一数据源 (稳定性风险)
- 测试覆盖率需要提升

## 🔧 可用资源
```python
# 这些服务已经完成，可以直接使用
from src.business import StockService      # 股票数据
from src.business import MarketService     # 市场概览
from src.business import AnalysisService   # 技术分析
from src.business import AlertService      # 预警系统
```

## 📋 优先级
- **P0 紧急**: 创建Web界面 (本周)
- **P1 高**: 多数据源支持 (下周)  
- **P2 中**: 预警系统界面 (2-3周)

## 🎯 成功标准
- **3天内**: Web界面基础框架完成
- **1周内**: 用户能够正常访问和使用系统
- **2周内**: 主要技术债务清理完成

---

**开始方式**: 先运行 `python main.py` 验证环境，然后阅读 `docs/HANDOVER_GUIDE.md` 获取完整信息，最后开始创建Web界面布局文件。

**关键提醒**: 这是一个高质量项目，95%已完成，只需要补全Web界面即可投入使用！
