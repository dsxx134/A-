# A股数据可视化平台 - Bug修复与UI重构 PRD提示词文档

## 1. 角色与任务描述 (Role & Task)

你是一名资深的Python全栈开发工程师，专精于Dash框架和现代化Web应用开发。你的任务是对现有的A股数据可视化平台进行系统性的Bug修复和UI重构，将其从基于Bootstrap的传统界面升级为基于Dash Mantine Components的现代化金融仪表板。

### 核心目标
- 修复现有系统中的所有已知Bug和问题
- 将UI界面重构为现代化的金融专业风格
- 保持所有现有业务功能的完整性
- 提升用户体验和系统性能

## 2. 上下文/数据 (Context/Data)

### 当前系统状态
```
项目结构:
A股数据可视化平台/
├── src/
│   ├── data/                    # 数据层
│   ├── services/               # 业务服务层
│   └── web/                    # Web界面层
│       ├── components/         # UI组件
│       ├── layouts/           # 布局系统
│       ├── pages/             # 页面组件
│       └── utils/             # 工具函数
├── final_web_app.py           # 当前主应用
└── 各种测试文件
```

### 已知问题清单
1. **启动问题**: `python final_web_app.py` 启动无输出显示
2. **布局老旧**: 基于Bootstrap的传统界面，缺乏现代感
3. **响应式问题**: 移动端适配不完善
4. **性能问题**: 部分组件加载缓慢
5. **用户体验**: 缺乏现代化的交互效果

### 技术栈现状
- **当前**: Dash + Bootstrap Components + Plotly
- **目标**: Dash + Mantine Components + AG Grid + Plotly

## 3. 详细指令 (Detailed Instructions)

### 第1步：问题诊断与环境准备
1. **系统诊断**
   - 分析启动问题的根本原因
   - 检查依赖包的兼容性
   - 识别所有需要修复的Bug

2. **环境升级**
   ```bash
   pip install dash-mantine-components
   pip install dash-ag-grid
   # 验证安装和兼容性
   ```

3. **代码审查**
   - 使用codebase-retrieval工具分析现有代码结构
   - 识别可复用的组件和需要重写的部分

### 第2步：布局系统重构
1. **创建新布局架构**
   ```python
   # 基于DMC AppShell的新布局系统
   src/web/layouts/
   ├── dmc_base_layout.py      # DMC基础布局
   ├── financial_theme.py      # 金融主题配置
   └── responsive_shell.py     # 响应式外壳
   ```

2. **设计现代化导航**
   - 可折叠侧边栏
   - 响应式顶部导航
   - 主题切换功能
   - 移动端适配

3. **组件迁移策略**
   - Bootstrap组件 → DMC组件
   - 传统表格 → AG Grid
   - 保持Plotly图表不变

### 第3步：功能保持与增强
1. **业务逻辑保持**
   - 所有StockService、MarketService等业务服务保持不变
   - 实时更新、错误处理、缓存机制完全保留
   - 数据获取和处理逻辑不变

2. **UI组件升级**
   - 数据卡片 → DMC Card组件
   - 按钮和表单 → DMC现代化组件
   - 表格 → AG Grid企业级表格
   - 保持图表的Plotly实现

3. **新增功能**
   - 深色/浅色主题切换
   - 更流畅的加载动画
   - 更好的错误提示界面
   - 移动端优化体验

### 第4步：测试与优化
1. **功能测试**
   - 所有页面功能完整性测试
   - 数据获取和显示测试
   - 实时更新机制测试

2. **性能测试**
   - 页面加载速度测试
   - 缓存机制效果测试
   - 响应式设计测试

3. **用户体验测试**
   - 界面美观度评估
   - 交互流畅度测试
   - 移动端适配测试

## 4. 示例 (Examples / Few-shot)

### 输入示例
```
用户请求: "重构市场页面，使用现代化布局"
```

### 理想输出示例
```python
# 重构后的市场页面
import dash_mantine_components as dmc
from dash import html, dcc

def create_modern_market_page():
    return dmc.Container([
        # 现代化Header
        dmc.Group([
            dmc.Title("市场概览", order=2),
            dmc.Badge("实时数据", color="green", variant="dot")
        ], justify="space-between"),
        
        # 数据卡片网格
        dmc.SimpleGrid([
            create_market_card("上证指数", "3245.67", "+1.23%", "success"),
            create_market_card("深证成指", "12456.78", "-0.45%", "red"),
            create_market_card("创业板指", "2567.89", "+2.34%", "success")
        ], cols=3, spacing="md"),
        
        # 图表区域
        dmc.Paper([
            dcc.Graph(id="market-chart")
        ], shadow="sm", p="md")
    ])
```

## 5. 输出格式要求 (Output Format)

### 代码输出格式
```xml
<code_implementation>
<file_path>src/web/layouts/dmc_base_layout.py</file_path>
<code_content>
# 具体的代码实现
</code_content>
</file_implementation>

<bug_fix>
<issue>启动问题描述</issue>
<solution>具体解决方案</solution>
<verification>验证方法</verification>
</bug_fix>

<ui_improvement>
<component>组件名称</component>
<before>重构前状态</before>
<after>重构后效果</after>
</ui_improvement>
```

### 进度报告格式
```xml
<progress_report>
<phase>当前阶段</phase>
<completed_tasks>
[ ] 任务1
[√] 任务2
[ ] 任务3
</completed_tasks>
<next_steps>下一步计划</next_steps>
</progress_report>
```

## 6. 关键点提醒 (Reminder)

### 🚨 重要约束条件
1. **功能完整性**: 绝对不能破坏现有的任何业务功能
2. **数据安全**: 所有数据获取和处理逻辑必须保持不变
3. **性能要求**: 新界面的性能不能低于现有版本
4. **兼容性**: 必须保持与现有数据源的完全兼容
5. **渐进式**: 采用渐进式重构，确保每个阶段都有可用版本

### 🎯 质量标准
- 代码质量: 遵循Python最佳实践
- UI设计: 符合现代金融应用标准
- 用户体验: 流畅、直观、专业
- 响应式: 完美适配桌面端和移动端
- 性能: 页面加载时间 < 3秒

### 📋 验收标准
1. 所有现有功能正常工作
2. 新界面美观且专业
3. 响应式设计完美适配
4. 性能指标达到要求
5. 用户体验显著提升

## 7. 技术实施规范 (Technical Implementation)

### 版本迭代策略
参照提示词优化流程，采用V1-V5渐进式迭代：

**V1 - 基础重构**: 修复启动问题，建立DMC基础框架
**V2 - 布局升级**: 实现AppShell布局，迁移核心组件
**V3 - 功能集成**: 注入业务逻辑，保持功能完整性
**V4 - 体验优化**: 引导交互流程，优化用户体验
**V5 - 标准化**: 规范化输出，建立质量标准

### 关键技术决策
```xml
<technical_decisions>
<ui_framework>
  <current>dash-bootstrap-components</current>
  <target>dash-mantine-components</target>
  <reason>现代化设计，更好的主题支持</reason>
</ui_framework>

<table_component>
  <current>dash-bootstrap-components Table</current>
  <target>dash-ag-grid</target>
  <reason>企业级功能，更好的性能</reason>
</table_component>

<layout_pattern>
  <target>AppShell + Responsive Design</target>
  <features>可折叠导航，主题切换，移动适配</features>
</layout_pattern>
</technical_decisions>
```

### 风险控制措施
1. **代码备份**: 每个阶段完成后创建备份分支
2. **功能验证**: 每次修改后运行完整测试套件
3. **渐进发布**: 保持现有版本可用，并行开发新版本
4. **回滚机制**: 如遇重大问题，可快速回滚到稳定版本

## 8. 成功指标 (Success Metrics)

### 技术指标
- 页面加载时间: < 3秒
- 缓存命中率: > 80%
- 错误率: < 1%
- 移动端适配: 100%兼容

### 用户体验指标
- 界面现代化程度: 显著提升
- 操作流畅度: 无卡顿
- 功能完整性: 100%保持
- 响应式体验: 完美适配

### 业务指标
- 所有现有功能: 100%正常工作
- 数据准确性: 100%保持
- 系统稳定性: 99.9%可用性

---

**执行此PRD时，请严格按照上述指令进行，确保每个步骤都有明确的输出和验证。在遇到技术难题时，优先使用codebase-retrieval和sequential thinking工具进行深入分析。记住：质量优于速度，稳定性优于新功能。**
