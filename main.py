#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据可视化平台主入口
严格确保所有数据来源于真实的AKShare API，绝不使用Mock数据
"""

import sys
import os
import logging
from datetime import datetime

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def setup_logging():
    """配置日志系统"""
    log_dir = os.path.join(os.path.dirname(__file__), 'logs')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, f'app_{datetime.now().strftime("%Y%m%d")}.log')
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 50)
    logger.info("🚀 A股数据可视化平台启动")
    logger.info("⚠️ 核心原则：绝对禁止Mock API，所有数据必须来自真实AKShare")
    logger.info("=" * 50)
    
    return logger

def main():
    """主函数"""
    try:
        # 设置日志
        logger = setup_logging()
        
        # 导入应用
        from app import app
        
        logger.info("✅ 应用模块导入成功")
        
        # 启动应用
        logger.info("🌐 启动Dash应用服务器...")
        app.run(
            debug=True,
            host='0.0.0.0',
            port=8050
        )
        
    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        print("请确保所有依赖已正确安装")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
