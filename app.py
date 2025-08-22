#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据可视化平台 - 应用启动脚本
主应用入口，负责初始化和启动Dash应用
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.web.app import create_app, set_app_instance
from src.core.config import get_config
from src.core.exceptions import ApplicationError

def setup_environment():
    """设置环境变量和配置"""
    # 设置默认环境变量
    os.environ.setdefault("DASH_ENV", "development")
    os.environ.setdefault("DASH_DEBUG", "True")
    
    # 设置日志配置
    logging.basicConfig(level=logging.INFO)

def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="A股数据可视化平台")
    
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="服务器主机地址 (默认: 127.0.0.1)"
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=8050,
        help="服务器端口 (默认: 8050)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )
    
    parser.add_argument(
        "--config",
        help="配置文件路径"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)"
    )
    
    return parser.parse_args()

def main():
    """主函数"""
    try:
        # 设置环境
        setup_environment()
        
        # 解析参数
        args = parse_arguments()
        
        # 设置日志级别
        logging.getLogger().setLevel(getattr(logging, args.log_level))
        
        logger = logging.getLogger(__name__)
        logger.info("=" * 60)
        logger.info("🚀 启动 A股数据可视化平台")
        logger.info("=" * 60)
        
        # 加载配置
        config = get_config(args.config)
        logger.info(f"📋 配置加载完成: {config.get('app_name', 'A股数据可视化平台')}")
        
        # 创建应用
        logger.info("🔧 初始化应用组件...")
        app = create_app(config)
        set_app_instance(app)
        
        logger.info("✅ 应用初始化完成")
        
        # 显示启动信息
        logger.info(f"🌐 服务器地址: http://{args.host}:{args.port}")
        logger.info(f"🔍 调试模式: {'开启' if args.debug else '关闭'}")
        logger.info(f"📊 数据源: AKShare (真实数据)")
        logger.info("=" * 60)
        
        # 启动应用
        logger.info("🎯 启动Web服务器...")
        app.run(
            debug=args.debug,
            host=args.host,
            port=args.port
        )
        
    except KeyboardInterrupt:
        logger.info("\n👋 用户中断，正在关闭应用...")
        
    except ApplicationError as e:
        logger.error(f"❌ 应用错误: {e}")
        sys.exit(1)
        
    except Exception as e:
        logger.error(f"💥 未知错误: {e}", exc_info=True)
        sys.exit(1)
        
    finally:
        logger.info("🔚 应用已关闭")

if __name__ == "__main__":
    main()
