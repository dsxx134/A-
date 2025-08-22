# 🚀 A股数据可视化平台 - 部署版

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/your-username/a-stock-visualization-platform)

现代化的股票数据分析和可视化平台，支持一键部署到Vercel。

## ✨ 在线演示

🌐 **Vercel部署地址**: [https://your-app.vercel.app](https://your-app.vercel.app)

## 🚀 一键部署到Vercel

1. **点击部署按钮**
   [![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/your-username/a-stock-visualization-platform)

2. **配置环境变量**
   ```
   DASH_ENV=production
   SECRET_KEY=your-secret-key-here
   ```

3. **等待部署完成**
   - 通常需要2-3分钟
   - 部署成功后会获得访问URL

## 🛠️ 本地开发

```bash
# 克隆项目
git clone https://github.com/your-username/a-stock-visualization-platform.git
cd a-stock-visualization-platform

# 安装依赖
pip install -r requirements.txt

# 启动应用
python dmc_web_app.py

# 访问应用
# http://localhost:8057
```

## 📊 功能特性

- 🎨 **现代化界面**: Mantine Components + 响应式设计
- 📈 **实时数据**: 多数据源自动回退机制
- 🔍 **智能搜索**: 股票代码/名称快速搜索
- 📊 **技术分析**: K线图 + 技术指标
- 💰 **财务数据**: 完整的财务指标分析
- 🌙 **主题切换**: 明暗主题支持
- 📱 **移动适配**: 完美的移动端体验

## 🔧 技术栈

- **前端**: Dash + Mantine Components + Plotly
- **后端**: Python + Flask
- **数据**: AKShare + 模拟数据回退
- **部署**: Vercel + GitHub Actions

## 📁 核心文件

```
├── vercel_app.py          # Vercel部署入口
├── dmc_web_app.py         # 本地开发入口
├── vercel.json            # Vercel配置
├── requirements-prod.txt  # 生产环境依赖
└── src/                   # 源代码目录
```

## 🔍 数据源说明

应用采用多层数据源回退机制：

1. **AKShare** (优先) - 稳定的金融数据接口
2. **模拟数据** (保底) - 确保应用始终可用

这种设计确保即使在网络限制环境下，应用也能正常运行和演示。

## 🌐 部署选项

### Vercel (推荐)
- ✅ 零配置部署
- ✅ 自动HTTPS
- ✅ 全球CDN
- ✅ 免费额度充足

### 其他平台
- **Heroku**: 支持，需要Procfile
- **Railway**: 支持，零配置
- **Render**: 支持，需要render.yaml

## 📝 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DASH_ENV` | 运行环境 | `development` |
| `SECRET_KEY` | Flask密钥 | 自动生成 |
| `CACHE_TTL` | 缓存时间(秒) | `300` |

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

⭐ **如果这个项目对您有帮助，请给个Star支持！**
