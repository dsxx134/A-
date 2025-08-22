#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示测试运行脚本
展示测试框架的功能和使用方法
"""

import sys
import subprocess
from pathlib import Path

def main():
    """运行演示测试"""
    print("🎯 A股数据可视化平台 - 测试演示")
    print("=" * 60)
    
    project_root = Path(__file__).parent
    
    # 检查依赖
    print("📦 检查测试依赖...")
    try:
        import pytest
        import coverage
        print("✅ 测试依赖已安装")
    except ImportError as e:
        print(f"❌ 缺少测试依赖: {e}")
        print("请运行: pip install -r requirements/dev.txt")
        return 1
    
    # 运行单元测试演示
    print("\n🧪 运行单元测试演示...")
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/unit/test_cache_manager.py::TestCacheManager::test_cache_set_and_get",
        "-v", "--tb=short"
    ]
    
    try:
        result = subprocess.run(cmd, cwd=project_root, timeout=30)
        if result.returncode == 0:
            print("✅ 单元测试演示成功")
        else:
            print("⚠️ 单元测试演示完成（可能有失败）")
    except subprocess.TimeoutExpired:
        print("⏰ 单元测试演示超时")
    except Exception as e:
        print(f"❌ 单元测试演示失败: {e}")
    
    # 运行集成测试演示
    print("\n🔗 运行集成测试演示...")
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/integration/test_data_flow.py::TestDataFlow::test_cache_integration",
        "-v", "--tb=short"
    ]
    
    try:
        result = subprocess.run(cmd, cwd=project_root, timeout=30)
        if result.returncode == 0:
            print("✅ 集成测试演示成功")
        else:
            print("⚠️ 集成测试演示完成（可能有失败）")
    except subprocess.TimeoutExpired:
        print("⏰ 集成测试演示超时")
    except Exception as e:
        print(f"❌ 集成测试演示失败: {e}")
    
    # 运行代码质量检查演示
    print("\n📊 运行代码质量检查演示...")
    try:
        # 运行简单的flake8检查
        cmd = [sys.executable, "-m", "flake8", "src/core/config.py", "--max-line-length=127"]
        result = subprocess.run(cmd, cwd=project_root, capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            print("✅ 代码质量检查通过")
        else:
            print(f"⚠️ 代码质量检查发现问题:\n{result.stdout}")
    except subprocess.TimeoutExpired:
        print("⏰ 代码质量检查超时")
    except Exception as e:
        print(f"❌ 代码质量检查失败: {e}")
    
    # 显示测试工具使用说明
    print("\n" + "=" * 60)
    print("🛠️ 测试工具使用说明:")
    print()
    print("1. 运行所有测试:")
    print("   python scripts/run_tests.py")
    print()
    print("2. 运行特定类型测试:")
    print("   python scripts/run_tests.py --unit")
    print("   python scripts/run_tests.py --integration")
    print("   python scripts/run_tests.py --performance")
    print()
    print("3. 运行覆盖率测试:")
    print("   python scripts/run_tests.py --coverage")
    print()
    print("4. 运行代码质量检查:")
    print("   python scripts/quality_check.py")
    print()
    print("5. 运行真实API测试:")
    print("   python scripts/run_tests.py --api --real-api")
    print()
    print("📄 测试报告将生成在 reports/ 目录中")
    print("🌐 HTML报告可在浏览器中查看")
    print()
    print("✨ 测试演示完成！")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
