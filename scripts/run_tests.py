#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试运行脚本
提供统一的测试执行入口，支持不同类型的测试和报告生成
"""

import os
import sys
import subprocess
import argparse
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class TestRunner:
    """测试运行器"""
    
    def __init__(self, project_root: Path):
        """
        初始化测试运行器
        
        Args:
            project_root: 项目根目录
        """
        self.project_root = project_root
        self.reports_dir = project_root / "reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        self.test_results = {
            "timestamp": "",
            "total_duration": 0,
            "tests": {}
        }
    
    def run_unit_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行单元测试"""
        print("🧪 运行单元测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "tests/unit/",
            "--tb=short",
            "--junitxml=reports/unit_tests.xml"
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "unit",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 单元测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ 单元测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_integration_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行集成测试"""
        print("🔗 运行集成测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "tests/integration/",
            "--tb=short",
            "--junitxml=reports/integration_tests.xml"
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "integration",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 集成测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ 集成测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_functional_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行功能测试"""
        print("⚙️ 运行功能测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "tests/functional/",
            "--tb=short",
            "--junitxml=reports/functional_tests.xml"
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "functional",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 功能测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ 功能测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_performance_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行性能测试"""
        print("🚀 运行性能测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "tests/performance/",
            "--tb=short",
            "--junitxml=reports/performance_tests.xml",
            "-m", "not slow"  # 排除慢速测试
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "performance",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 性能测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ 性能测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_api_tests(self, verbose: bool = False, run_real_api: bool = False) -> Dict[str, Any]:
        """运行API测试"""
        print("🌐 运行API测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "tests/api/",
            "--tb=short",
            "--junitxml=reports/api_tests.xml"
        ]
        
        if run_real_api:
            cmd.append("--run-real-api")
            print("⚠️ 注意: 将运行真实API测试，需要网络连接")
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "api",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0,
            "real_api": run_real_api
        }
        
        if test_result["success"]:
            print(f"✅ API测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ API测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_coverage_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行覆盖率测试"""
        print("📊 运行覆盖率测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "--cov=src",
            "--cov-report=html:htmlcov",
            "--cov-report=xml:coverage.xml",
            "--cov-report=term-missing",
            "--junitxml=reports/coverage_tests.xml"
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "coverage",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 覆盖率测试完成 ({duration:.2f}秒)")
            print("📄 覆盖率报告: htmlcov/index.html")
        else:
            print(f"❌ 覆盖率测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_smoke_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """运行冒烟测试"""
        print("💨 运行冒烟测试...")
        
        cmd = [
            "python", "-m", "pytest",
            "-m", "smoke",
            "--tb=short",
            "--junitxml=reports/smoke_tests.xml"
        ]
        
        if verbose:
            cmd.append("-v")
        
        start_time = time.time()
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        duration = time.time() - start_time
        
        test_result = {
            "type": "smoke",
            "exit_code": result.returncode,
            "duration": duration,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "success": result.returncode == 0
        }
        
        if test_result["success"]:
            print(f"✅ 冒烟测试通过 ({duration:.2f}秒)")
        else:
            print(f"❌ 冒烟测试失败 ({duration:.2f}秒)")
            if verbose:
                print(result.stdout)
                print(result.stderr)
        
        return test_result
    
    def run_all_tests(self, verbose: bool = False, run_real_api: bool = False) -> Dict[str, Any]:
        """运行所有测试"""
        print("🎯 运行完整测试套件...")
        print("=" * 60)
        
        start_time = time.time()
        
        # 运行各类测试
        self.test_results["tests"]["unit"] = self.run_unit_tests(verbose)
        self.test_results["tests"]["integration"] = self.run_integration_tests(verbose)
        self.test_results["tests"]["performance"] = self.run_performance_tests(verbose)
        self.test_results["tests"]["coverage"] = self.run_coverage_tests(verbose)
        
        # 可选的API测试
        if run_real_api:
            self.test_results["tests"]["api"] = self.run_api_tests(verbose, run_real_api)
        
        total_duration = time.time() - start_time
        self.test_results["total_duration"] = total_duration
        self.test_results["timestamp"] = datetime.now().isoformat()
        
        # 生成测试报告
        self.generate_test_report()
        
        return self.test_results
    
    def generate_test_report(self):
        """生成测试报告"""
        import json
        
        # 计算总体统计
        total_tests = len(self.test_results["tests"])
        passed_tests = sum(1 for test in self.test_results["tests"].values() if test["success"])
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        # 保存JSON报告
        report_data = {
            **self.test_results,
            "summary": {
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": failed_tests,
                "success_rate": success_rate
            }
        }
        
        json_file = self.reports_dir / "test_report.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        # 生成HTML报告
        html_report = self.generate_html_report(report_data)
        html_file = self.reports_dir / "test_report.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_report)
        
        # 打印总结
        print("=" * 60)
        print("📋 测试总结:")
        print(f"   总测试数: {total_tests}")
        print(f"   通过: {passed_tests}")
        print(f"   失败: {failed_tests}")
        print(f"   成功率: {success_rate:.1f}%")
        print(f"   总耗时: {self.test_results['total_duration']:.2f}秒")
        print(f"📄 详细报告: {html_file}")
    
    def generate_html_report(self, report_data: Dict[str, Any]) -> str:
        """生成HTML测试报告"""
        summary = report_data["summary"]
        timestamp = report_data["timestamp"]
        total_duration = report_data["total_duration"]
        
        # 确定整体状态颜色
        if summary["failed_tests"] == 0:
            status_color = "green"
            status_text = "✅ 全部通过"
        else:
            status_color = "red"
            status_text = "❌ 存在失败"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>测试报告</title>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .status {{ font-size: 24px; font-weight: bold; color: {status_color}; }}
                .summary {{ display: flex; justify-content: space-around; margin: 20px 0; }}
                .metric {{ text-align: center; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .metric h3 {{ margin: 0; color: #333; }}
                .metric .value {{ font-size: 24px; font-weight: bold; }}
                .tests {{ margin: 20px 0; }}
                .test-item {{ margin: 10px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .test-success {{ border-left: 5px solid green; }}
                .test-failure {{ border-left: 5px solid red; }}
                .test-details {{ margin-top: 10px; font-family: monospace; font-size: 12px; }}
                .collapsible {{ cursor: pointer; }}
                .content {{ display: none; }}
            </style>
            <script>
                function toggleContent(element) {{
                    var content = element.nextElementSibling;
                    if (content.style.display === "none") {{
                        content.style.display = "block";
                    }} else {{
                        content.style.display = "none";
                    }}
                }}
            </script>
        </head>
        <body>
            <div class="header">
                <h1>A股数据可视化平台 - 测试报告</h1>
                <div class="status">{status_text}</div>
                <p>生成时间: {timestamp}</p>
                <p>总耗时: {total_duration:.2f}秒</p>
            </div>
            
            <div class="summary">
                <div class="metric">
                    <h3>总测试数</h3>
                    <div class="value">{summary['total_tests']}</div>
                </div>
                <div class="metric">
                    <h3>通过</h3>
                    <div class="value" style="color: green;">{summary['passed_tests']}</div>
                </div>
                <div class="metric">
                    <h3>失败</h3>
                    <div class="value" style="color: red;">{summary['failed_tests']}</div>
                </div>
                <div class="metric">
                    <h3>成功率</h3>
                    <div class="value">{summary['success_rate']:.1f}%</div>
                </div>
            </div>
            
            <div class="tests">
                <h2>测试详情</h2>
        """
        
        # 添加各个测试的详情
        for test_name, test_data in report_data["tests"].items():
            status_class = "test-success" if test_data["success"] else "test-failure"
            status_icon = "✅" if test_data["success"] else "❌"
            
            html += f"""
                <div class="test-item {status_class}">
                    <div class="collapsible" onclick="toggleContent(this)">
                        <strong>{status_icon} {test_name.upper()} 测试</strong>
                        <span style="float: right;">耗时: {test_data['duration']:.2f}秒</span>
                    </div>
                    <div class="content">
                        <div class="test-details">
                            <strong>退出码:</strong> {test_data['exit_code']}<br>
                            <strong>标准输出:</strong><br>
                            <pre>{test_data['stdout'][:500]}{'...' if len(test_data['stdout']) > 500 else ''}</pre>
                        </div>
                    </div>
                </div>
            """
        
        html += """
            </div>
        </body>
        </html>
        """
        
        return html

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="测试运行工具")
    parser.add_argument("--unit", action="store_true", help="只运行单元测试")
    parser.add_argument("--integration", action="store_true", help="只运行集成测试")
    parser.add_argument("--functional", action="store_true", help="只运行功能测试")
    parser.add_argument("--performance", action="store_true", help="只运行性能测试")
    parser.add_argument("--api", action="store_true", help="只运行API测试")
    parser.add_argument("--coverage", action="store_true", help="只运行覆盖率测试")
    parser.add_argument("--smoke", action="store_true", help="只运行冒烟测试")
    parser.add_argument("--real-api", action="store_true", help="运行真实API测试")
    parser.add_argument("-v", "--verbose", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    runner = TestRunner(project_root)
    
    # 根据参数运行相应测试
    if args.unit:
        runner.run_unit_tests(args.verbose)
    elif args.integration:
        runner.run_integration_tests(args.verbose)
    elif args.functional:
        runner.run_functional_tests(args.verbose)
    elif args.performance:
        runner.run_performance_tests(args.verbose)
    elif args.api:
        runner.run_api_tests(args.verbose, args.real_api)
    elif args.coverage:
        runner.run_coverage_tests(args.verbose)
    elif args.smoke:
        runner.run_smoke_tests(args.verbose)
    else:
        # 运行所有测试
        runner.run_all_tests(args.verbose, args.real_api)

if __name__ == "__main__":
    main()
