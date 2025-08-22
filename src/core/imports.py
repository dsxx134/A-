# -*- coding: utf-8 -*-
"""
统一导入管理器 - 解决相对导入问题
提供统一的模块导入和路径管理
"""

import sys
import os
import importlib
import logging
from pathlib import Path
from typing import Any, Optional, Dict, List

logger = logging.getLogger(__name__)

class ImportManager:
    """统一导入管理器"""
    
    def __init__(self):
        """初始化导入管理器"""
        self.project_root = self._find_project_root()
        self.src_path = self.project_root / "src"
        self._setup_paths()
        self._imported_modules: Dict[str, Any] = {}
    
    def _find_project_root(self) -> Path:
        """查找项目根目录"""
        current_path = Path(__file__).parent
        
        # 向上查找包含setup.py或pyproject.toml的目录
        while current_path.parent != current_path:
            if (current_path / "setup.py").exists() or (current_path / "pyproject.toml").exists():
                return current_path
            current_path = current_path.parent
        
        # 如果没找到，使用当前文件的上两级目录
        return Path(__file__).parent.parent.parent
    
    def _setup_paths(self):
        """设置Python路径"""
        paths_to_add = [
            str(self.project_root),
            str(self.src_path),
        ]
        
        for path in paths_to_add:
            if path not in sys.path:
                sys.path.insert(0, path)
                logger.debug(f"添加路径到sys.path: {path}")
    
    def safe_import(self, module_name: str, package: Optional[str] = None) -> Optional[Any]:
        """
        安全导入模块
        
        Args:
            module_name: 模块名称
            package: 包名称
            
        Returns:
            导入的模块或None
        """
        try:
            # 检查是否已经导入过
            full_name = f"{package}.{module_name}" if package else module_name
            if full_name in self._imported_modules:
                return self._imported_modules[full_name]
            
            # 尝试导入
            if package:
                module = importlib.import_module(module_name, package)
            else:
                module = importlib.import_module(module_name)
            
            # 缓存导入的模块
            self._imported_modules[full_name] = module
            logger.debug(f"成功导入模块: {full_name}")
            
            return module
            
        except ImportError as e:
            logger.warning(f"导入模块失败: {module_name}, 错误: {e}")
            return None
        except Exception as e:
            logger.error(f"导入模块时发生未知错误: {module_name}, 错误: {e}")
            return None
    
    def import_from_path(self, file_path: str, module_name: Optional[str] = None) -> Optional[Any]:
        """
        从文件路径导入模块
        
        Args:
            file_path: 文件路径
            module_name: 模块名称（可选）
            
        Returns:
            导入的模块或None
        """
        try:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"文件不存在: {file_path}")
                return None
            
            # 生成模块名称
            if module_name is None:
                module_name = path.stem
            
            # 使用importlib.util导入
            import importlib.util
            spec = importlib.util.spec_from_file_location(module_name, path)
            if spec is None or spec.loader is None:
                logger.error(f"无法创建模块规范: {file_path}")
                return None
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # 缓存模块
            self._imported_modules[module_name] = module
            logger.debug(f"从路径导入模块成功: {file_path}")
            
            return module
            
        except Exception as e:
            logger.error(f"从路径导入模块失败: {file_path}, 错误: {e}")
            return None
    
    def get_module_path(self, module_name: str) -> Optional[str]:
        """
        获取模块路径
        
        Args:
            module_name: 模块名称
            
        Returns:
            模块路径或None
        """
        try:
            module = self.safe_import(module_name)
            if module and hasattr(module, '__file__'):
                return module.__file__
            return None
        except Exception as e:
            logger.error(f"获取模块路径失败: {module_name}, 错误: {e}")
            return None
    
    def reload_module(self, module_name: str) -> Optional[Any]:
        """
        重新加载模块
        
        Args:
            module_name: 模块名称
            
        Returns:
            重新加载的模块或None
        """
        try:
            if module_name in self._imported_modules:
                module = self._imported_modules[module_name]
                reloaded_module = importlib.reload(module)
                self._imported_modules[module_name] = reloaded_module
                logger.debug(f"重新加载模块成功: {module_name}")
                return reloaded_module
            else:
                logger.warning(f"模块未导入，无法重新加载: {module_name}")
                return self.safe_import(module_name)
        except Exception as e:
            logger.error(f"重新加载模块失败: {module_name}, 错误: {e}")
            return None
    
    def list_available_modules(self, package_path: str) -> List[str]:
        """
        列出可用模块
        
        Args:
            package_path: 包路径
            
        Returns:
            模块名称列表
        """
        modules = []
        try:
            path = Path(package_path)
            if not path.exists():
                logger.warning(f"包路径不存在: {package_path}")
                return modules
            
            for file_path in path.glob("*.py"):
                if file_path.name != "__init__.py":
                    modules.append(file_path.stem)
            
            logger.debug(f"找到 {len(modules)} 个模块在 {package_path}")
            
        except Exception as e:
            logger.error(f"列出模块失败: {package_path}, 错误: {e}")
        
        return modules
    
    def clear_cache(self):
        """清空导入缓存"""
        self._imported_modules.clear()
        logger.info("导入缓存已清空")
    
    def get_import_stats(self) -> Dict[str, Any]:
        """
        获取导入统计信息
        
        Returns:
            导入统计信息
        """
        return {
            "project_root": str(self.project_root),
            "src_path": str(self.src_path),
            "cached_modules": list(self._imported_modules.keys()),
            "cached_count": len(self._imported_modules),
            "sys_path": sys.path[:5],  # 只显示前5个路径
        }

# 全局导入管理器实例
import_manager = ImportManager()

# 便捷函数
def safe_import(module_name: str, package: Optional[str] = None) -> Optional[Any]:
    """
    安全导入模块的便捷函数
    
    Args:
        module_name: 模块名称
        package: 包名称
        
    Returns:
        导入的模块或None
    """
    return import_manager.safe_import(module_name, package)

def import_from_path(file_path: str, module_name: Optional[str] = None) -> Optional[Any]:
    """
    从文件路径导入模块的便捷函数
    
    Args:
        file_path: 文件路径
        module_name: 模块名称
        
    Returns:
        导入的模块或None
    """
    return import_manager.import_from_path(file_path, module_name)

def reload_module(module_name: str) -> Optional[Any]:
    """
    重新加载模块的便捷函数
    
    Args:
        module_name: 模块名称
        
    Returns:
        重新加载的模块或None
    """
    return import_manager.reload_module(module_name)

# 项目特定的导入函数
def import_core_module(module_name: str) -> Optional[Any]:
    """导入核心模块"""
    return safe_import(f"src.core.{module_name}")

def import_data_module(module_name: str) -> Optional[Any]:
    """导入数据模块"""
    return safe_import(f"src.data.{module_name}")

def import_ui_module(module_name: str) -> Optional[Any]:
    """导入UI模块"""
    return safe_import(f"src.ui.{module_name}")

def import_utils_module(module_name: str) -> Optional[Any]:
    """导入工具模块"""
    return safe_import(f"src.utils.{module_name}")

# 自动设置项目路径
def setup_project_paths():
    """设置项目路径"""
    import_manager._setup_paths()
    logger.info("项目路径设置完成")

# 在模块加载时自动设置路径
setup_project_paths()
