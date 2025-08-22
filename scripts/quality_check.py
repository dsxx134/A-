#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代码质量检查脚本
执行代码覆盖率分析、静态代码检查和代码规范验证
"""

import os
import sys
import subprocess
import argparse
import json
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class QualityChecker:
    """代码质量检查器"""
    
    def __init__(self, project_root: Path):
        """
        初始化质量检查器
        
        Args:
            project_root: 项目根目录
        """
        self.project_root = project_root
        self.src_dir = project_root / "src"
        self.tests_dir = project_root / "tests"
        self.reports_dir = project_root / "reports"
        
        # 确保报告目录存在
        self.reports_dir.mkdir(exist_ok=True)
        
        self.quality_report = {
            "timestamp": "",
            "coverage": {},
            "linting": {},
            "complexity": {},
            "security": {},
            "overall_score": 0
        }
    
    def run_coverage_analysis(self) -> Dict[str, Any]:
        """运行代码覆盖率分析"""
        print("🔍 运行代码覆盖率分析...")
        
        try:
            # 运行pytest with coverage
            cmd = [
                "python", "-m", "pytest",
                "--cov=src",
                "--cov-report=html:htmlcov",
                "--cov-report=xml:coverage.xml",
                "--cov-report=json:coverage.json",
                "--cov-report=term-missing",
                "tests/"
            ]
            
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            # 读取覆盖率报告
            coverage_file = self.project_root / "coverage.json"
            if coverage_file.exists():
                with open(coverage_file, 'r', encoding='utf-8') as f:
                    coverage_data = json.load(f)
                
                total_coverage = coverage_data.get("totals", {}).get("percent_covered", 0)
                
                coverage_report = {
                    "total_coverage": total_coverage,
                    "lines_covered": coverage_data.get("totals", {}).get("covered_lines", 0),
                    "lines_total": coverage_data.get("totals", {}).get("num_statements", 0),
                    "files": {}
                }
                
                # 分析各文件覆盖率
                for file_path, file_data in coverage_data.get("files", {}).items():
                    if file_path.startswith("src/"):
                        coverage_report["files"][file_path] = {
                            "coverage": file_data.get("summary", {}).get("percent_covered", 0),
                            "lines_covered": file_data.get("summary", {}).get("covered_lines", 0),
                            "lines_total": file_data.get("summary", {}).get("num_statements", 0)
                        }
                
                print(f"✅ 代码覆盖率: {total_coverage:.1f}%")
                return coverage_report
            else:
                print("❌ 无法找到覆盖率报告文件")
                return {"error": "Coverage report not found"}
                
        except subprocess.TimeoutExpired:
            print("❌ 覆盖率分析超时")
            return {"error": "Coverage analysis timeout"}
        except Exception as e:
            print(f"❌ 覆盖率分析失败: {e}")
            return {"error": str(e)}
    
    def run_linting_analysis(self) -> Dict[str, Any]:
        """运行代码规范检查"""
        print("🔍 运行代码规范检查...")
        
        linting_report = {
            "flake8": {},
            "pylint": {},
            "black": {},
            "isort": {}
        }
        
        # Flake8 检查
        try:
            cmd = ["python", "-m", "flake8", "src/", "--output-file=reports/flake8.txt", "--tee"]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
            
            linting_report["flake8"] = {
                "exit_code": result.returncode,
                "issues_count": len(result.stdout.splitlines()) if result.stdout else 0,
                "output": result.stdout
            }
            
            if result.returncode == 0:
                print("✅ Flake8: 无问题")
            else:
                print(f"⚠️ Flake8: 发现 {linting_report['flake8']['issues_count']} 个问题")
                
        except Exception as e:
            print(f"❌ Flake8 检查失败: {e}")
            linting_report["flake8"]["error"] = str(e)
        
        # Black 格式检查
        try:
            cmd = ["python", "-m", "black", "--check", "--diff", "src/"]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
            
            linting_report["black"] = {
                "exit_code": result.returncode,
                "needs_formatting": result.returncode != 0,
                "output": result.stdout
            }
            
            if result.returncode == 0:
                print("✅ Black: 代码格式正确")
            else:
                print("⚠️ Black: 代码需要格式化")
                
        except Exception as e:
            print(f"❌ Black 检查失败: {e}")
            linting_report["black"]["error"] = str(e)
        
        # isort 导入排序检查
        try:
            cmd = ["python", "-m", "isort", "--check-only", "--diff", "src/"]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
            
            linting_report["isort"] = {
                "exit_code": result.returncode,
                "needs_sorting": result.returncode != 0,
                "output": result.stdout
            }
            
            if result.returncode == 0:
                print("✅ isort: 导入排序正确")
            else:
                print("⚠️ isort: 导入需要重新排序")
                
        except Exception as e:
            print(f"❌ isort 检查失败: {e}")
            linting_report["isort"]["error"] = str(e)
        
        return linting_report
    
    def run_complexity_analysis(self) -> Dict[str, Any]:
        """运行代码复杂度分析"""
        print("🔍 运行代码复杂度分析...")
        
        try:
            # 使用radon进行复杂度分析
            cmd = ["python", "-m", "radon", "cc", "src/", "--json"]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout:
                complexity_data = json.loads(result.stdout)
                
                complexity_report = {
                    "files": {},
                    "summary": {
                        "total_functions": 0,
                        "avg_complexity": 0,
                        "high_complexity_functions": []
                    }
                }
                
                total_complexity = 0
                function_count = 0
                
                for file_path, functions in complexity_data.items():
                    if file_path.startswith("src/"):
                        file_complexities = []
                        
                        for func in functions:
                            complexity = func.get("complexity", 0)
                            file_complexities.append(complexity)
                            total_complexity += complexity
                            function_count += 1
                            
                            # 记录高复杂度函数
                            if complexity > 10:
                                complexity_report["summary"]["high_complexity_functions"].append({
                                    "file": file_path,
                                    "function": func.get("name", "unknown"),
                                    "complexity": complexity
                                })
                        
                        if file_complexities:
                            complexity_report["files"][file_path] = {
                                "avg_complexity": sum(file_complexities) / len(file_complexities),
                                "max_complexity": max(file_complexities),
                                "function_count": len(file_complexities)
                            }
                
                if function_count > 0:
                    complexity_report["summary"]["avg_complexity"] = total_complexity / function_count
                    complexity_report["summary"]["total_functions"] = function_count
                
                avg_complexity = complexity_report["summary"]["avg_complexity"]
                high_complexity_count = len(complexity_report["summary"]["high_complexity_functions"])
                
                print(f"✅ 平均复杂度: {avg_complexity:.2f}")
                if high_complexity_count > 0:
                    print(f"⚠️ 高复杂度函数: {high_complexity_count} 个")
                
                return complexity_report
            else:
                print("❌ 复杂度分析失败")
                return {"error": "Complexity analysis failed"}
                
        except Exception as e:
            print(f"❌ 复杂度分析失败: {e}")
            return {"error": str(e)}
    
    def run_security_analysis(self) -> Dict[str, Any]:
        """运行安全性分析"""
        print("🔍 运行安全性分析...")
        
        try:
            # 使用bandit进行安全性分析
            cmd = ["python", "-m", "bandit", "-r", "src/", "-f", "json", "-o", "reports/bandit.json"]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
            
            security_report = {
                "issues": [],
                "summary": {
                    "high_severity": 0,
                    "medium_severity": 0,
                    "low_severity": 0,
                    "total_issues": 0
                }
            }
            
            bandit_file = self.reports_dir / "bandit.json"
            if bandit_file.exists():
                with open(bandit_file, 'r', encoding='utf-8') as f:
                    bandit_data = json.load(f)
                
                for issue in bandit_data.get("results", []):
                    severity = issue.get("issue_severity", "").lower()
                    
                    security_report["issues"].append({
                        "file": issue.get("filename", ""),
                        "line": issue.get("line_number", 0),
                        "severity": severity,
                        "confidence": issue.get("issue_confidence", ""),
                        "test": issue.get("test_name", ""),
                        "message": issue.get("issue_text", "")
                    })
                    
                    if severity == "high":
                        security_report["summary"]["high_severity"] += 1
                    elif severity == "medium":
                        security_report["summary"]["medium_severity"] += 1
                    elif severity == "low":
                        security_report["summary"]["low_severity"] += 1
                
                security_report["summary"]["total_issues"] = len(security_report["issues"])
                
                total_issues = security_report["summary"]["total_issues"]
                high_issues = security_report["summary"]["high_severity"]
                
                if total_issues == 0:
                    print("✅ 安全性检查: 无问题")
                else:
                    print(f"⚠️ 安全性问题: {total_issues} 个 (高危: {high_issues})")
                
                return security_report
            else:
                print("❌ 无法找到安全性报告文件")
                return {"error": "Security report not found"}
                
        except Exception as e:
            print(f"❌ 安全性分析失败: {e}")
            return {"error": str(e)}
    
    def calculate_overall_score(self) -> float:
        """计算总体质量分数"""
        score = 0
        max_score = 100
        
        # 覆盖率权重 40%
        coverage = self.quality_report.get("coverage", {})
        if "total_coverage" in coverage:
            coverage_score = coverage["total_coverage"] * 0.4
            score += coverage_score
        
        # 代码规范权重 30%
        linting = self.quality_report.get("linting", {})
        linting_score = 30
        
        if linting.get("flake8", {}).get("exit_code", 0) != 0:
            linting_score -= 10
        if linting.get("black", {}).get("needs_formatting", False):
            linting_score -= 10
        if linting.get("isort", {}).get("needs_sorting", False):
            linting_score -= 10
        
        score += linting_score
        
        # 复杂度权重 20%
        complexity = self.quality_report.get("complexity", {})
        complexity_score = 20
        
        if "summary" in complexity:
            avg_complexity = complexity["summary"].get("avg_complexity", 0)
            high_complexity_count = len(complexity["summary"].get("high_complexity_functions", []))
            
            if avg_complexity > 10:
                complexity_score -= 10
            if high_complexity_count > 5:
                complexity_score -= 10
        
        score += complexity_score
        
        # 安全性权重 10%
        security = self.quality_report.get("security", {})
        security_score = 10
        
        if "summary" in security:
            high_issues = security["summary"].get("high_severity", 0)
            total_issues = security["summary"].get("total_issues", 0)
            
            if high_issues > 0:
                security_score -= 5
            if total_issues > 10:
                security_score -= 5
        
        score += security_score
        
        return min(max(score, 0), max_score)
    
    def generate_report(self) -> str:
        """生成质量报告"""
        from datetime import datetime
        
        self.quality_report["timestamp"] = datetime.now().isoformat()
        
        # 运行各项检查
        self.quality_report["coverage"] = self.run_coverage_analysis()
        self.quality_report["linting"] = self.run_linting_analysis()
        self.quality_report["complexity"] = self.run_complexity_analysis()
        self.quality_report["security"] = self.run_security_analysis()
        
        # 计算总体分数
        self.quality_report["overall_score"] = self.calculate_overall_score()
        
        # 保存报告
        report_file = self.reports_dir / "quality_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.quality_report, f, indent=2, ensure_ascii=False)
        
        # 生成HTML报告
        html_report = self.generate_html_report()
        html_file = self.reports_dir / "quality_report.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_report)
        
        return str(report_file)
    
    def generate_html_report(self) -> str:
        """生成HTML格式的质量报告"""
        overall_score = self.quality_report["overall_score"]
        timestamp = self.quality_report["timestamp"]
        
        # 确定分数颜色
        if overall_score >= 90:
            score_color = "green"
        elif overall_score >= 70:
            score_color = "orange"
        else:
            score_color = "red"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>代码质量报告</title>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .score {{ font-size: 48px; font-weight: bold; color: {score_color}; }}
                .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .section h3 {{ margin-top: 0; color: #333; }}
                .metric {{ margin: 10px 0; }}
                .good {{ color: green; }}
                .warning {{ color: orange; }}
                .error {{ color: red; }}
                table {{ width: 100%; border-collapse: collapse; }}
                th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>A股数据可视化平台 - 代码质量报告</h1>
                <div class="score">{overall_score:.1f}/100</div>
                <p>生成时间: {timestamp}</p>
            </div>
        """
        
        # 覆盖率部分
        coverage = self.quality_report.get("coverage", {})
        if "total_coverage" in coverage:
            coverage_pct = coverage["total_coverage"]
            coverage_class = "good" if coverage_pct >= 80 else "warning" if coverage_pct >= 60 else "error"
            
            html += f"""
            <div class="section">
                <h3>📊 代码覆盖率</h3>
                <div class="metric">
                    <strong>总覆盖率:</strong> 
                    <span class="{coverage_class}">{coverage_pct:.1f}%</span>
                </div>
                <div class="metric">
                    <strong>覆盖行数:</strong> {coverage.get("lines_covered", 0)} / {coverage.get("lines_total", 0)}
                </div>
            </div>
            """
        
        # 代码规范部分
        linting = self.quality_report.get("linting", {})
        html += """
        <div class="section">
            <h3>📝 代码规范</h3>
        """
        
        for tool, data in linting.items():
            if isinstance(data, dict) and "exit_code" in data:
                status = "✅ 通过" if data["exit_code"] == 0 else "❌ 失败"
                html += f'<div class="metric"><strong>{tool.upper()}:</strong> {status}</div>'
        
        html += "</div>"
        
        # 复杂度部分
        complexity = self.quality_report.get("complexity", {})
        if "summary" in complexity:
            summary = complexity["summary"]
            avg_complexity = summary.get("avg_complexity", 0)
            high_complexity_count = len(summary.get("high_complexity_functions", []))
            
            html += f"""
            <div class="section">
                <h3>🔄 代码复杂度</h3>
                <div class="metric">
                    <strong>平均复杂度:</strong> {avg_complexity:.2f}
                </div>
                <div class="metric">
                    <strong>高复杂度函数:</strong> {high_complexity_count} 个
                </div>
            </div>
            """
        
        # 安全性部分
        security = self.quality_report.get("security", {})
        if "summary" in security:
            summary = security["summary"]
            total_issues = summary.get("total_issues", 0)
            high_issues = summary.get("high_severity", 0)
            
            html += f"""
            <div class="section">
                <h3>🔒 安全性检查</h3>
                <div class="metric">
                    <strong>总问题数:</strong> {total_issues}
                </div>
                <div class="metric">
                    <strong>高危问题:</strong> {high_issues}
                </div>
            </div>
            """
        
        html += """
        </body>
        </html>
        """
        
        return html

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="代码质量检查工具")
    parser.add_argument("--coverage-only", action="store_true", help="只运行覆盖率分析")
    parser.add_argument("--linting-only", action="store_true", help="只运行代码规范检查")
    parser.add_argument("--complexity-only", action="store_true", help="只运行复杂度分析")
    parser.add_argument("--security-only", action="store_true", help="只运行安全性分析")
    
    args = parser.parse_args()
    
    print("🚀 开始代码质量检查...")
    print("=" * 60)
    
    checker = QualityChecker(project_root)
    
    if args.coverage_only:
        checker.run_coverage_analysis()
    elif args.linting_only:
        checker.run_linting_analysis()
    elif args.complexity_only:
        checker.run_complexity_analysis()
    elif args.security_only:
        checker.run_security_analysis()
    else:
        # 运行完整检查
        report_file = checker.generate_report()
        
        print("=" * 60)
        print(f"✅ 质量检查完成!")
        print(f"📊 总体分数: {checker.quality_report['overall_score']:.1f}/100")
        print(f"📄 报告文件: {report_file}")
        print(f"🌐 HTML报告: {checker.reports_dir}/quality_report.html")

if __name__ == "__main__":
    main()
