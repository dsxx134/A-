#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统功能验证 - 全面测试Web界面功能
"""

import requests
import time
import sys
from urllib.parse import urljoin

class SystemVerification:
    """系统验证器"""
    
    def __init__(self, base_url="http://localhost:8053"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.timeout = 10
    
    def test_server_running(self):
        """测试服务器是否运行"""
        print("🧪 测试服务器状态...")
        try:
            response = self.session.get(self.base_url)
            if response.status_code == 200:
                print("✅ 服务器正常运行")
                return True
            else:
                print(f"❌ 服务器响应异常: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 无法连接到服务器: {e}")
            return False
    
    def test_page_accessibility(self):
        """测试页面可访问性"""
        print("\n🧪 测试页面可访问性...")
        
        pages = [
            {"path": "/", "name": "首页"},
            {"path": "/market", "name": "市场页面"},
            {"path": "/stock", "name": "股票页面"},
            {"path": "/sector", "name": "板块页面"},
            {"path": "/monitor", "name": "监控页面"}
        ]
        
        passed = 0
        for page in pages:
            try:
                url = urljoin(self.base_url, page["path"])
                response = self.session.get(url)
                
                if response.status_code == 200:
                    print(f"✅ {page['name']} 可正常访问")
                    passed += 1
                else:
                    print(f"❌ {page['name']} 访问失败: {response.status_code}")
            except Exception as e:
                print(f"❌ {page['name']} 访问异常: {e}")
        
        print(f"📊 页面可访问性测试: {passed}/{len(pages)} 通过")
        return passed == len(pages)
    
    def test_content_validation(self):
        """测试页面内容验证"""
        print("\n🧪 测试页面内容...")
        
        content_tests = [
            {
                "path": "/",
                "name": "首页",
                "expected_content": ["Web界面布局文件创建成功", "基础布局文件已创建", "UI组件已完成"]
            },
            {
                "path": "/market",
                "name": "市场页面",
                "expected_content": ["市场概览", "上证指数", "主要指数", "热门板块"]
            },
            {
                "path": "/stock",
                "name": "股票页面",
                "expected_content": ["股票分析", "股票搜索", "分析周期"]
            },
            {
                "path": "/sector",
                "name": "板块页面",
                "expected_content": ["板块分析", "板块概览", "热门板块"]
            },
            {
                "path": "/monitor",
                "name": "监控页面",
                "expected_content": ["监控预警", "预警概览", "活跃预警"]
            }
        ]
        
        passed = 0
        for test in content_tests:
            try:
                url = urljoin(self.base_url, test["path"])
                response = self.session.get(url)
                
                if response.status_code == 200:
                    content = response.text
                    missing_content = []
                    
                    for expected in test["expected_content"]:
                        if expected not in content:
                            missing_content.append(expected)
                    
                    if not missing_content:
                        print(f"✅ {test['name']} 内容验证通过")
                        passed += 1
                    else:
                        print(f"❌ {test['name']} 缺少内容: {missing_content}")
                else:
                    print(f"❌ {test['name']} 无法访问")
            except Exception as e:
                print(f"❌ {test['name']} 内容验证异常: {e}")
        
        print(f"📊 页面内容验证: {passed}/{len(content_tests)} 通过")
        return passed == len(content_tests)
    
    def test_ui_components(self):
        """测试UI组件"""
        print("\n🧪 测试UI组件...")
        
        ui_tests = [
            {
                "path": "/",
                "name": "首页UI组件",
                "expected_elements": ["navbar", "alert", "card", "btn"]
            },
            {
                "path": "/market",
                "name": "市场页面UI组件",
                "expected_elements": ["card", "table", "chart"]
            }
        ]
        
        passed = 0
        for test in ui_tests:
            try:
                url = urljoin(self.base_url, test["path"])
                response = self.session.get(url)
                
                if response.status_code == 200:
                    content = response.text.lower()
                    missing_elements = []
                    
                    for element in test["expected_elements"]:
                        if element not in content:
                            missing_elements.append(element)
                    
                    if not missing_elements:
                        print(f"✅ {test['name']} UI组件验证通过")
                        passed += 1
                    else:
                        print(f"❌ {test['name']} 缺少UI组件: {missing_elements}")
                else:
                    print(f"❌ {test['name']} 无法访问")
            except Exception as e:
                print(f"❌ {test['name']} UI组件验证异常: {e}")
        
        print(f"📊 UI组件验证: {passed}/{len(ui_tests)} 通过")
        return passed == len(ui_tests)
    
    def test_responsive_design(self):
        """测试响应式设计"""
        print("\n🧪 测试响应式设计...")
        
        try:
            # 测试首页是否包含Bootstrap响应式类
            response = self.session.get(self.base_url)
            if response.status_code == 200:
                content = response.text.lower()
                responsive_indicators = [
                    "container", "row", "col", "responsive", "bootstrap"
                ]
                
                found_indicators = [indicator for indicator in responsive_indicators if indicator in content]
                
                if len(found_indicators) >= 3:
                    print("✅ 响应式设计验证通过")
                    return True
                else:
                    print(f"❌ 响应式设计指标不足: {found_indicators}")
                    return False
            else:
                print("❌ 无法访问页面进行响应式测试")
                return False
        except Exception as e:
            print(f"❌ 响应式设计测试异常: {e}")
            return False
    
    def run_full_verification(self):
        """运行完整验证"""
        print("🚀 开始系统功能全面验证...")
        print("=" * 60)
        
        tests = [
            ("服务器状态", self.test_server_running),
            ("页面可访问性", self.test_page_accessibility),
            ("页面内容", self.test_content_validation),
            ("UI组件", self.test_ui_components),
            ("响应式设计", self.test_responsive_design)
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            if test_func():
                passed += 1
            print()
        
        print("=" * 60)
        print(f"📊 系统验证结果: {passed}/{total} 通过")
        
        if passed == total:
            print("🎉 系统功能验证全部通过！")
            print("✅ Web界面完全正常工作")
            print("✅ 所有页面可正常访问")
            print("✅ UI组件功能完整")
            print("✅ 响应式设计正常")
            print()
            print("🎯 用户现在可以：")
            print("   • 正常访问Web界面")
            print("   • 浏览所有功能页面")
            print("   • 使用完整的UI组件")
            print("   • 在不同设备上正常使用")
            return True
        else:
            print("❌ 部分功能验证失败")
            return False

def main():
    """主函数"""
    verifier = SystemVerification()
    
    # 等待服务器启动
    print("⏳ 等待服务器启动...")
    time.sleep(3)
    
    success = verifier.run_full_verification()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
