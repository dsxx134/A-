#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
A股数据可视化平台 V1.1 - 安装配置文件
基于AKShare免费数据源的高可用A股市场数据可视化平台
"""

from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# 读取requirements文件
def read_requirements(filename):
    requirements_path = os.path.join("requirements", filename)
    if os.path.exists(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return []

setup(
    name="a-stock-visualization-platform",
    version="1.1.0",
    author="A股数据可视化平台开发团队",
    author_email="dev@stockplatform.com",
    description="基于AKShare的高可用A股市场数据可视化平台",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/stockplatform/a-stock-visualization",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial",
        "Topic :: Scientific/Engineering :: Visualization",
    ],
    python_requires=">=3.9",
    install_requires=read_requirements("base.txt"),
    extras_require={
        "dev": read_requirements("dev.txt"),
        "prod": read_requirements("prod.txt"),
    },
    entry_points={
        "console_scripts": [
            "stock-platform=src.app:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.yml", "*.json", "*.txt"],
    },
    zip_safe=False,
)
