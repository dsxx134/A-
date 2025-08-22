#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
部署助手脚本
帮助用户快速部署到GitHub和Vercel
"""

import os
import sys
import subprocess
import json
from pathlib import Path

def run_command(cmd, cwd=None):
    """运行命令并返回结果"""
    try:
        result = subprocess.run(
            cmd, 
            shell=True, 
            cwd=cwd,
            capture_output=True, 
            text=True, 
            encoding='utf-8'
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def check_git():
    """检查Git是否安装"""
    success, stdout, stderr = run_command("git --version")
    if success:
        print(f"✅ Git已安装: {stdout.strip()}")
        return True
    else:
        print("❌ Git未安装或不在PATH中")
        print("请先安装Git: https://git-scm.com/downloads")
        return False

def init_git_repo():
    """初始化Git仓库"""
    print("\n🔧 初始化Git仓库...")
    
    # 检查是否已经是Git仓库
    if os.path.exists(".git"):
        print("✅ 已经是Git仓库")
        return True
    
    # 初始化仓库
    success, stdout, stderr = run_command("git init")
    if not success:
        print(f"❌ Git初始化失败: {stderr}")
        return False
    
    print("✅ Git仓库初始化成功")
    return True

def add_and_commit():
    """添加文件并提交"""
    print("\n📝 添加文件到Git...")
    
    # 添加所有文件
    success, stdout, stderr = run_command("git add .")
    if not success:
        print(f"❌ 添加文件失败: {stderr}")
        return False
    
    # 提交
    commit_msg = "feat: 初始化A股数据可视化平台，支持Vercel部署"
    success, stdout, stderr = run_command(f'git commit -m "{commit_msg}"')
    if not success:
        if "nothing to commit" in stderr:
            print("✅ 没有新的更改需要提交")
            return True
        print(f"❌ 提交失败: {stderr}")
        return False
    
    print("✅ 文件提交成功")
    return True

def create_github_repo():
    """创建GitHub仓库的说明"""
    print("\n🌐 GitHub仓库设置:")
    print("1. 访问 https://github.com/new")
    print("2. 仓库名称: a-stock-visualization-platform")
    print("3. 描述: 现代化的A股数据可视化平台")
    print("4. 设置为Public（公开）")
    print("5. 不要初始化README、.gitignore或LICENSE")
    print("6. 点击 'Create repository'")
    
    repo_url = input("\n请输入创建的GitHub仓库URL (例如: https://github.com/username/a-stock-visualization-platform.git): ")
    return repo_url.strip()

def push_to_github(repo_url):
    """推送到GitHub"""
    print(f"\n🚀 推送到GitHub: {repo_url}")
    
    # 添加远程仓库
    success, stdout, stderr = run_command(f"git remote add origin {repo_url}")
    if not success and "remote origin already exists" not in stderr:
        print(f"❌ 添加远程仓库失败: {stderr}")
        return False
    
    # 设置主分支
    success, stdout, stderr = run_command("git branch -M main")
    if not success:
        print(f"⚠️ 设置主分支警告: {stderr}")
    
    # 推送
    success, stdout, stderr = run_command("git push -u origin main")
    if not success:
        print(f"❌ 推送失败: {stderr}")
        print("可能需要配置GitHub认证，请参考: https://docs.github.com/en/authentication")
        return False
    
    print("✅ 推送到GitHub成功")
    return True

def deploy_to_vercel():
    """Vercel部署说明"""
    print("\n🚀 Vercel部署步骤:")
    print("1. 访问 https://vercel.com")
    print("2. 使用GitHub账号登录")
    print("3. 点击 'New Project'")
    print("4. 选择刚才创建的GitHub仓库")
    print("5. 配置项目:")
    print("   - Framework Preset: Other")
    print("   - Build Command: (留空)")
    print("   - Output Directory: (留空)")
    print("   - Install Command: pip install -r requirements-prod.txt")
    print("6. 环境变量设置:")
    print("   - DASH_ENV = production")
    print("   - SECRET_KEY = (生成一个随机字符串)")
    print("7. 点击 'Deploy'")
    print("8. 等待部署完成（约2-3分钟）")

def generate_secret_key():
    """生成随机密钥"""
    import secrets
    import string
    
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    secret_key = ''.join(secrets.choice(alphabet) for _ in range(32))
    return secret_key

def main():
    """主函数"""
    print("🚀 A股数据可视化平台 - 部署助手")
    print("=" * 50)
    
    # 检查Git
    if not check_git():
        return
    
    # 初始化Git仓库
    if not init_git_repo():
        return
    
    # 添加和提交文件
    if not add_and_commit():
        return
    
    # GitHub设置
    print("\n" + "=" * 50)
    repo_url = create_github_repo()
    
    if repo_url:
        if push_to_github(repo_url):
            print("\n" + "=" * 50)
            deploy_to_vercel()
            
            # 生成密钥
            secret_key = generate_secret_key()
            print(f"\n🔑 为您生成的SECRET_KEY: {secret_key}")
            print("请在Vercel环境变量中使用此密钥")
    
    print("\n" + "=" * 50)
    print("🎉 部署准备完成！")
    print("📚 更多帮助请查看 README-DEPLOY.md")

if __name__ == "__main__":
    main()
