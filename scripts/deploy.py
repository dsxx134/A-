#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
A股数据可视化平台 V1.1 - 部署脚本
自动化部署和环境配置
"""

import os
import sys
import subprocess
import argparse
import shutil
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import Settings

class DeploymentManager:
    """部署管理器"""
    
    def __init__(self, environment: str = "production"):
        self.environment = environment
        self.project_root = PROJECT_ROOT
        self.settings = Settings(env=environment)
        
    def check_prerequisites(self) -> bool:
        """检查部署前置条件"""
        print("🔍 检查部署前置条件...")
        
        # 检查Python版本
        if sys.version_info < (3, 9):
            print("❌ Python版本必须 >= 3.9")
            return False
        
        # 检查必要的目录
        required_dirs = [
            "src", "config", "requirements", "logs", "cache"
        ]
        
        for dir_name in required_dirs:
            dir_path = self.project_root / dir_name
            if not dir_path.exists():
                print(f"📁 创建目录: {dir_path}")
                dir_path.mkdir(parents=True, exist_ok=True)
        
        # 检查配置文件
        config_file = self.project_root / "config" / f"{self.environment}.yaml"
        if not config_file.exists():
            print(f"❌ 配置文件不存在: {config_file}")
            return False
        
        print("✅ 前置条件检查通过")
        return True
    
    def install_dependencies(self) -> bool:
        """安装依赖"""
        print("📦 安装依赖包...")
        
        try:
            # 安装基础依赖
            base_requirements = self.project_root / "requirements" / "base.txt"
            if base_requirements.exists():
                subprocess.run([
                    sys.executable, "-m", "pip", "install", "-r", str(base_requirements)
                ], check=True)
            
            # 安装环境特定依赖
            env_requirements = self.project_root / "requirements" / f"{self.environment}.txt"
            if env_requirements.exists():
                subprocess.run([
                    sys.executable, "-m", "pip", "install", "-r", str(env_requirements)
                ], check=True)
            
            print("✅ 依赖安装完成")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ 依赖安装失败: {e}")
            return False
    
    def setup_database(self) -> bool:
        """设置数据库"""
        print("🗄️ 设置数据库...")
        
        try:
            # 创建SQLite数据库目录
            db_path = Path(self.settings.database.sqlite_path)
            db_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 测试Redis连接
            import redis
            r = redis.Redis(
                host=self.settings.database.redis_host,
                port=self.settings.database.redis_port,
                db=self.settings.database.redis_db,
                password=self.settings.database.redis_password
            )
            r.ping()
            
            print("✅ 数据库设置完成")
            return True
            
        except Exception as e:
            print(f"❌ 数据库设置失败: {e}")
            return False
    
    def setup_logging(self) -> bool:
        """设置日志"""
        print("📝 设置日志系统...")
        
        try:
            # 创建日志目录
            log_path = Path(self.settings.logging.file_path)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 创建错误日志目录
            error_log_path = log_path.parent / "error.log"
            error_log_path.touch(exist_ok=True)
            
            print("✅ 日志系统设置完成")
            return True
            
        except Exception as e:
            print(f"❌ 日志系统设置失败: {e}")
            return False
    
    def setup_cache(self) -> bool:
        """设置缓存"""
        print("💾 设置缓存系统...")
        
        try:
            # 创建文件缓存目录
            cache_dir = Path(self.settings.cache.file_cache_dir)
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            print("✅ 缓存系统设置完成")
            return True
            
        except Exception as e:
            print(f"❌ 缓存系统设置失败: {e}")
            return False
    
    def run_tests(self) -> bool:
        """运行测试"""
        print("🧪 运行测试...")
        
        try:
            # 运行单元测试
            subprocess.run([
                sys.executable, "-m", "pytest", 
                str(self.project_root / "tests" / "unit"),
                "-v", "--tb=short"
            ], check=True)
            
            print("✅ 测试通过")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ 测试失败: {e}")
            return False
    
    def start_application(self) -> bool:
        """启动应用"""
        print("🚀 启动应用...")
        
        try:
            if self.environment == "production":
                # 生产环境使用gunicorn
                cmd = [
                    "gunicorn",
                    "--bind", f"{self.settings.dash.host}:{self.settings.dash.port}",
                    "--workers", "4",
                    "--worker-class", "gevent",
                    "--timeout", "120",
                    "--keep-alive", "5",
                    "--max-requests", "1000",
                    "--max-requests-jitter", "100",
                    "--preload",
                    "src.app:server"
                ]
            else:
                # 开发环境直接运行
                cmd = [sys.executable, str(self.project_root / "src" / "app.py")]
            
            print(f"执行命令: {' '.join(cmd)}")
            subprocess.run(cmd, cwd=self.project_root)
            
            return True
            
        except Exception as e:
            print(f"❌ 应用启动失败: {e}")
            return False
    
    def deploy(self, skip_tests: bool = False) -> bool:
        """执行完整部署"""
        print(f"🚀 开始部署 A股数据可视化平台 V1.1 ({self.environment})")
        
        steps = [
            ("检查前置条件", self.check_prerequisites),
            ("安装依赖", self.install_dependencies),
            ("设置数据库", self.setup_database),
            ("设置日志", self.setup_logging),
            ("设置缓存", self.setup_cache),
        ]
        
        if not skip_tests:
            steps.append(("运行测试", self.run_tests))
        
        steps.append(("启动应用", self.start_application))
        
        for step_name, step_func in steps:
            print(f"\n📋 执行步骤: {step_name}")
            if not step_func():
                print(f"❌ 部署失败于步骤: {step_name}")
                return False
        
        print("\n🎉 部署完成!")
        print(f"应用地址: http://{self.settings.dash.host}:{self.settings.dash.port}")
        return True

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="A股数据可视化平台部署脚本")
    parser.add_argument(
        "--env", 
        choices=["development", "production", "testing"],
        default="production",
        help="部署环境"
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="跳过测试"
    )
    
    args = parser.parse_args()
    
    deployer = DeploymentManager(environment=args.env)
    success = deployer.deploy(skip_tests=args.skip_tests)
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
