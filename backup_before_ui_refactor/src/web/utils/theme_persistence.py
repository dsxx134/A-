# -*- coding: utf-8 -*-
"""
主题持久化管理器 - 处理主题设置的保存和加载
"""

import logging
import json
from typing import Dict, Any, Optional, List
from pathlib import Path
import os

logger = logging.getLogger(__name__)

class ThemePersistenceManager:
    """主题持久化管理器"""
    
    def __init__(self, config_dir: str = "config"):
        """
        初始化主题持久化管理器
        
        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = Path(config_dir)
        self.config_file = self.config_dir / "theme_settings.json"
        self.user_themes_dir = self.config_dir / "user_themes"
        
        # 确保目录存在
        self.config_dir.mkdir(exist_ok=True)
        self.user_themes_dir.mkdir(exist_ok=True)
        
        # 默认设置
        self.default_settings = {
            "current_theme": "light",
            "auto_theme": False,
            "follow_system": False,
            "custom_settings": {
                "primary_color": "#2196f3",
                "border_radius": 8,
                "shadow_intensity": 2,
                "font_size": 16,
                "compact_mode": False
            },
            "theme_schedule": {
                "enabled": False,
                "light_start": "06:00",
                "dark_start": "18:00"
            }
        }
        
        logger.info("主题持久化管理器初始化完成")
    
    def load_settings(self) -> Dict[str, Any]:
        """
        加载主题设置
        
        Returns:
            主题设置字典
        """
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                
                # 合并默认设置（处理新增的配置项）
                merged_settings = self._merge_settings(self.default_settings, settings)
                
                logger.info("主题设置加载成功")
                return merged_settings
            else:
                logger.info("配置文件不存在，使用默认设置")
                return self.default_settings.copy()
                
        except Exception as e:
            logger.error(f"加载主题设置失败: {e}")
            return self.default_settings.copy()
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """
        保存主题设置
        
        Args:
            settings: 主题设置字典
            
        Returns:
            是否保存成功
        """
        try:
            # 验证设置
            validated_settings = self._validate_settings(settings)
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(validated_settings, f, indent=2, ensure_ascii=False)
            
            logger.info("主题设置保存成功")
            return True
            
        except Exception as e:
            logger.error(f"保存主题设置失败: {e}")
            return False
    
    def update_current_theme(self, theme_name: str) -> bool:
        """
        更新当前主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            是否更新成功
        """
        try:
            settings = self.load_settings()
            settings["current_theme"] = theme_name
            return self.save_settings(settings)
            
        except Exception as e:
            logger.error(f"更新当前主题失败: {e}")
            return False
    
    def update_custom_settings(self, custom_settings: Dict[str, Any]) -> bool:
        """
        更新自定义设置
        
        Args:
            custom_settings: 自定义设置字典
            
        Returns:
            是否更新成功
        """
        try:
            settings = self.load_settings()
            settings["custom_settings"].update(custom_settings)
            return self.save_settings(settings)
            
        except Exception as e:
            logger.error(f"更新自定义设置失败: {e}")
            return False
    
    def save_user_theme(self, theme_name: str, theme_config: Dict[str, Any]) -> bool:
        """
        保存用户自定义主题
        
        Args:
            theme_name: 主题名称
            theme_config: 主题配置
            
        Returns:
            是否保存成功
        """
        try:
            theme_file = self.user_themes_dir / f"{theme_name}.json"
            
            theme_data = {
                "name": theme_name,
                "config": theme_config,
                "created_at": self._get_current_timestamp(),
                "version": "1.0"
            }
            
            with open(theme_file, 'w', encoding='utf-8') as f:
                json.dump(theme_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"用户主题保存成功: {theme_name}")
            return True
            
        except Exception as e:
            logger.error(f"保存用户主题失败: {e}")
            return False
    
    def load_user_theme(self, theme_name: str) -> Optional[Dict[str, Any]]:
        """
        加载用户自定义主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            主题配置或None
        """
        try:
            theme_file = self.user_themes_dir / f"{theme_name}.json"
            
            if theme_file.exists():
                with open(theme_file, 'r', encoding='utf-8') as f:
                    theme_data = json.load(f)
                
                logger.info(f"用户主题加载成功: {theme_name}")
                return theme_data["config"]
            else:
                logger.warning(f"用户主题不存在: {theme_name}")
                return None
                
        except Exception as e:
            logger.error(f"加载用户主题失败: {e}")
            return None
    
    def list_user_themes(self) -> List[Dict[str, Any]]:
        """
        列出所有用户自定义主题
        
        Returns:
            用户主题列表
        """
        try:
            themes = []
            
            for theme_file in self.user_themes_dir.glob("*.json"):
                try:
                    with open(theme_file, 'r', encoding='utf-8') as f:
                        theme_data = json.load(f)
                    
                    themes.append({
                        "name": theme_data["name"],
                        "file": theme_file.name,
                        "created_at": theme_data.get("created_at"),
                        "version": theme_data.get("version", "1.0")
                    })
                    
                except Exception as e:
                    logger.warning(f"读取主题文件失败 {theme_file}: {e}")
                    continue
            
            return themes
            
        except Exception as e:
            logger.error(f"列出用户主题失败: {e}")
            return []
    
    def delete_user_theme(self, theme_name: str) -> bool:
        """
        删除用户自定义主题
        
        Args:
            theme_name: 主题名称
            
        Returns:
            是否删除成功
        """
        try:
            theme_file = self.user_themes_dir / f"{theme_name}.json"
            
            if theme_file.exists():
                theme_file.unlink()
                logger.info(f"用户主题删除成功: {theme_name}")
                return True
            else:
                logger.warning(f"用户主题不存在: {theme_name}")
                return False
                
        except Exception as e:
            logger.error(f"删除用户主题失败: {e}")
            return False
    
    def export_settings(self, export_path: str) -> bool:
        """
        导出主题设置
        
        Args:
            export_path: 导出路径
            
        Returns:
            是否导出成功
        """
        try:
            settings = self.load_settings()
            user_themes = {}
            
            # 包含用户自定义主题
            for theme_info in self.list_user_themes():
                theme_config = self.load_user_theme(theme_info["name"])
                if theme_config:
                    user_themes[theme_info["name"]] = theme_config
            
            export_data = {
                "settings": settings,
                "user_themes": user_themes,
                "export_timestamp": self._get_current_timestamp(),
                "version": "1.0"
            }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"主题设置导出成功: {export_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出主题设置失败: {e}")
            return False
    
    def import_settings(self, import_path: str) -> bool:
        """
        导入主题设置
        
        Args:
            import_path: 导入路径
            
        Returns:
            是否导入成功
        """
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            # 导入基础设置
            if "settings" in import_data:
                self.save_settings(import_data["settings"])
            
            # 导入用户主题
            if "user_themes" in import_data:
                for theme_name, theme_config in import_data["user_themes"].items():
                    self.save_user_theme(theme_name, theme_config)
            
            logger.info(f"主题设置导入成功: {import_path}")
            return True
            
        except Exception as e:
            logger.error(f"导入主题设置失败: {e}")
            return False
    
    def reset_to_defaults(self) -> bool:
        """
        重置为默认设置
        
        Returns:
            是否重置成功
        """
        try:
            return self.save_settings(self.default_settings.copy())
            
        except Exception as e:
            logger.error(f"重置默认设置失败: {e}")
            return False
    
    def _merge_settings(self, default: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """合并设置（递归）"""
        result = default.copy()
        
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_settings(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _validate_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """验证设置有效性"""
        validated = settings.copy()
        
        # 验证主题名称
        valid_themes = ["light", "dark", "blue"]
        if validated.get("current_theme") not in valid_themes:
            validated["current_theme"] = "light"
        
        # 验证自定义设置
        if "custom_settings" in validated:
            custom = validated["custom_settings"]
            
            # 验证主色调
            if not isinstance(custom.get("primary_color"), str):
                custom["primary_color"] = "#2196f3"
            
            # 验证圆角大小
            if not isinstance(custom.get("border_radius"), (int, float)) or not (0 <= custom["border_radius"] <= 20):
                custom["border_radius"] = 8
            
            # 验证阴影强度
            if not isinstance(custom.get("shadow_intensity"), int) or not (0 <= custom["shadow_intensity"] <= 5):
                custom["shadow_intensity"] = 2
            
            # 验证字体大小
            if not isinstance(custom.get("font_size"), int) or not (12 <= custom["font_size"] <= 20):
                custom["font_size"] = 16
        
        return validated
    
    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_system_theme_preference(self) -> str:
        """
        获取系统主题偏好
        
        Returns:
            系统主题偏好 (light/dark)
        """
        try:
            # 在实际应用中，这里可以通过JavaScript获取系统主题偏好
            # 目前返回默认值
            return "light"
            
        except Exception as e:
            logger.error(f"获取系统主题偏好失败: {e}")
            return "light"
    
    def should_auto_switch_theme(self) -> Optional[str]:
        """
        检查是否应该自动切换主题
        
        Returns:
            应该切换到的主题名称，或None
        """
        try:
            settings = self.load_settings()
            
            # 检查是否启用跟随系统
            if settings.get("follow_system"):
                system_theme = self.get_system_theme_preference()
                if system_theme != settings.get("current_theme"):
                    return system_theme
            
            # 检查是否启用定时切换
            schedule = settings.get("theme_schedule", {})
            if schedule.get("enabled"):
                from datetime import datetime
                current_time = datetime.now().strftime("%H:%M")
                
                light_start = schedule.get("light_start", "06:00")
                dark_start = schedule.get("dark_start", "18:00")
                
                if light_start <= current_time < dark_start:
                    if settings.get("current_theme") != "light":
                        return "light"
                else:
                    if settings.get("current_theme") != "dark":
                        return "dark"
            
            return None
            
        except Exception as e:
            logger.error(f"检查自动切换主题失败: {e}")
            return None


# 全局主题持久化管理器实例
theme_persistence = ThemePersistenceManager()
