# -*- coding: utf-8 -*-
"""
自定义指标框架 - 支持用户自定义技术指标的注册、计算和管理
包含指标注册机制、动态计算引擎、参数配置界面、指标模板系统
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import json
import inspect

logger = logging.getLogger(__name__)

class IndicatorCategory(Enum):
    """指标分类"""
    TREND = "trend"                    # 趋势指标
    MOMENTUM = "momentum"              # 动量指标
    VOLATILITY = "volatility"          # 波动率指标
    VOLUME = "volume"                  # 成交量指标
    SUPPORT_RESISTANCE = "support_resistance"  # 支撑阻力指标
    CUSTOM = "custom"                  # 自定义指标

class ParameterType(Enum):
    """参数类型"""
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    STRING = "string"
    CHOICE = "choice"

@dataclass
class ParameterDefinition:
    """参数定义"""
    name: str
    type: ParameterType
    default_value: Any
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    choices: Optional[List[Any]] = None
    description: str = ""
    required: bool = True

@dataclass
class IndicatorMetadata:
    """指标元数据"""
    name: str
    display_name: str
    category: IndicatorCategory
    description: str
    author: str = "Unknown"
    version: str = "1.0.0"
    created_date: datetime = field(default_factory=datetime.now)
    parameters: List[ParameterDefinition] = field(default_factory=list)
    required_columns: List[str] = field(default_factory=list)
    output_columns: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

@dataclass
class IndicatorResult:
    """指标计算结果"""
    name: str
    values: Dict[str, List[float]]  # 输出列名 -> 值列表
    metadata: IndicatorMetadata
    parameters: Dict[str, Any]
    calculation_time: float
    success: bool = True
    error_message: str = ""

class BaseIndicator(ABC):
    """基础指标类"""
    
    def __init__(self, metadata: IndicatorMetadata):
        """
        初始化指标
        
        Args:
            metadata: 指标元数据
        """
        self.metadata = metadata
        self.parameters = {}
        
        # 设置默认参数
        for param in metadata.parameters:
            self.parameters[param.name] = param.default_value
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame, **kwargs) -> IndicatorResult:
        """
        计算指标
        
        Args:
            data: 输入数据
            **kwargs: 额外参数
            
        Returns:
            指标计算结果
        """
        pass
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> Tuple[bool, str]:
        """
        验证参数
        
        Args:
            parameters: 参数字典
            
        Returns:
            (是否有效, 错误信息)
        """
        for param_def in self.metadata.parameters:
            param_name = param_def.name
            
            # 检查必需参数
            if param_def.required and param_name not in parameters:
                return False, f"缺少必需参数: {param_name}"
            
            if param_name in parameters:
                value = parameters[param_name]
                
                # 类型检查
                if param_def.type == ParameterType.INTEGER and not isinstance(value, int):
                    return False, f"参数 {param_name} 必须是整数"
                elif param_def.type == ParameterType.FLOAT and not isinstance(value, (int, float)):
                    return False, f"参数 {param_name} 必须是数字"
                elif param_def.type == ParameterType.BOOLEAN and not isinstance(value, bool):
                    return False, f"参数 {param_name} 必须是布尔值"
                elif param_def.type == ParameterType.STRING and not isinstance(value, str):
                    return False, f"参数 {param_name} 必须是字符串"
                
                # 范围检查
                if param_def.min_value is not None and value < param_def.min_value:
                    return False, f"参数 {param_name} 不能小于 {param_def.min_value}"
                if param_def.max_value is not None and value > param_def.max_value:
                    return False, f"参数 {param_name} 不能大于 {param_def.max_value}"
                
                # 选择检查
                if param_def.choices and value not in param_def.choices:
                    return False, f"参数 {param_name} 必须是以下值之一: {param_def.choices}"
        
        return True, ""
    
    def set_parameters(self, parameters: Dict[str, Any]) -> bool:
        """
        设置参数
        
        Args:
            parameters: 参数字典
            
        Returns:
            是否设置成功
        """
        valid, error = self.validate_parameters(parameters)
        if not valid:
            logger.error(f"参数验证失败: {error}")
            return False
        
        self.parameters.update(parameters)
        return True

class FunctionIndicator(BaseIndicator):
    """基于函数的指标"""
    
    def __init__(self, metadata: IndicatorMetadata, calculation_function: Callable):
        """
        初始化函数指标
        
        Args:
            metadata: 指标元数据
            calculation_function: 计算函数
        """
        super().__init__(metadata)
        self.calculation_function = calculation_function
    
    def calculate(self, data: pd.DataFrame, **kwargs) -> IndicatorResult:
        """计算指标"""
        start_time = datetime.now()
        
        try:
            # 验证输入数据
            for col in self.metadata.required_columns:
                if col not in data.columns:
                    raise ValueError(f"缺少必需列: {col}")
            
            # 调用计算函数
            result_data = self.calculation_function(data, **self.parameters, **kwargs)
            
            # 确保结果是字典格式
            if isinstance(result_data, pd.Series):
                result_data = {self.metadata.output_columns[0]: result_data.tolist()}
            elif isinstance(result_data, pd.DataFrame):
                result_data = {col: result_data[col].tolist() for col in result_data.columns}
            elif not isinstance(result_data, dict):
                result_data = {self.metadata.output_columns[0]: result_data}
            
            calculation_time = (datetime.now() - start_time).total_seconds()
            
            return IndicatorResult(
                name=self.metadata.name,
                values=result_data,
                metadata=self.metadata,
                parameters=self.parameters.copy(),
                calculation_time=calculation_time,
                success=True
            )
            
        except Exception as e:
            calculation_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"指标计算失败 {self.metadata.name}: {e}")
            
            return IndicatorResult(
                name=self.metadata.name,
                values={},
                metadata=self.metadata,
                parameters=self.parameters.copy(),
                calculation_time=calculation_time,
                success=False,
                error_message=str(e)
            )

class IndicatorRegistry:
    """指标注册表"""
    
    def __init__(self):
        """初始化注册表"""
        self.indicators: Dict[str, BaseIndicator] = {}
        self.templates: Dict[str, Dict[str, Any]] = {}
        
        # 注册内置指标
        self._register_builtin_indicators()
    
    def register_indicator(self, indicator: BaseIndicator) -> bool:
        """
        注册指标
        
        Args:
            indicator: 指标实例
            
        Returns:
            是否注册成功
        """
        try:
            name = indicator.metadata.name
            
            if name in self.indicators:
                logger.warning(f"指标 {name} 已存在，将被覆盖")
            
            self.indicators[name] = indicator
            logger.info(f"成功注册指标: {name}")
            return True
            
        except Exception as e:
            logger.error(f"注册指标失败: {e}")
            return False
    
    def register_function_indicator(
        self,
        name: str,
        display_name: str,
        category: IndicatorCategory,
        description: str,
        calculation_function: Callable,
        parameters: List[ParameterDefinition],
        required_columns: List[str],
        output_columns: List[str],
        **metadata_kwargs
    ) -> bool:
        """
        注册基于函数的指标
        
        Args:
            name: 指标名称
            display_name: 显示名称
            category: 指标分类
            description: 描述
            calculation_function: 计算函数
            parameters: 参数定义列表
            required_columns: 必需的输入列
            output_columns: 输出列
            **metadata_kwargs: 其他元数据参数
            
        Returns:
            是否注册成功
        """
        metadata = IndicatorMetadata(
            name=name,
            display_name=display_name,
            category=category,
            description=description,
            parameters=parameters,
            required_columns=required_columns,
            output_columns=output_columns,
            **metadata_kwargs
        )
        
        indicator = FunctionIndicator(metadata, calculation_function)
        return self.register_indicator(indicator)
    
    def get_indicator(self, name: str) -> Optional[BaseIndicator]:
        """
        获取指标
        
        Args:
            name: 指标名称
            
        Returns:
            指标实例或None
        """
        return self.indicators.get(name)
    
    def list_indicators(self, category: Optional[IndicatorCategory] = None) -> List[IndicatorMetadata]:
        """
        列出指标
        
        Args:
            category: 指标分类过滤
            
        Returns:
            指标元数据列表
        """
        indicators = []
        for indicator in self.indicators.values():
            if category is None or indicator.metadata.category == category:
                indicators.append(indicator.metadata)
        
        return indicators
    
    def unregister_indicator(self, name: str) -> bool:
        """
        注销指标
        
        Args:
            name: 指标名称
            
        Returns:
            是否注销成功
        """
        if name in self.indicators:
            del self.indicators[name]
            logger.info(f"成功注销指标: {name}")
            return True
        else:
            logger.warning(f"指标 {name} 不存在")
            return False
    
    def save_template(self, name: str, indicator_name: str, parameters: Dict[str, Any], description: str = "") -> bool:
        """
        保存指标模板
        
        Args:
            name: 模板名称
            indicator_name: 指标名称
            parameters: 参数配置
            description: 模板描述
            
        Returns:
            是否保存成功
        """
        if indicator_name not in self.indicators:
            logger.error(f"指标 {indicator_name} 不存在")
            return False
        
        # 验证参数
        indicator = self.indicators[indicator_name]
        valid, error = indicator.validate_parameters(parameters)
        if not valid:
            logger.error(f"模板参数验证失败: {error}")
            return False
        
        self.templates[name] = {
            "indicator_name": indicator_name,
            "parameters": parameters,
            "description": description,
            "created_date": datetime.now().isoformat()
        }
        
        logger.info(f"成功保存模板: {name}")
        return True
    
    def load_template(self, name: str) -> Optional[Dict[str, Any]]:
        """
        加载指标模板
        
        Args:
            name: 模板名称
            
        Returns:
            模板配置或None
        """
        return self.templates.get(name)
    
    def list_templates(self) -> List[str]:
        """
        列出所有模板
        
        Returns:
            模板名称列表
        """
        return list(self.templates.keys())
    
    def _register_builtin_indicators(self):
        """注册内置指标"""
        # 简单移动平均线
        def sma_calculation(data: pd.DataFrame, period: int = 20, column: str = "close") -> pd.Series:
            return data[column].rolling(window=period).mean()
        
        self.register_function_indicator(
            name="sma",
            display_name="简单移动平均线",
            category=IndicatorCategory.TREND,
            description="计算指定周期的简单移动平均线",
            calculation_function=sma_calculation,
            parameters=[
                ParameterDefinition("period", ParameterType.INTEGER, 20, 1, 200, description="计算周期"),
                ParameterDefinition("column", ParameterType.CHOICE, "close", choices=["open", "high", "low", "close"], description="价格列")
            ],
            required_columns=["close"],
            output_columns=["sma"]
        )
        
        # 指数移动平均线
        def ema_calculation(data: pd.DataFrame, period: int = 20, column: str = "close") -> pd.Series:
            return data[column].ewm(span=period).mean()
        
        self.register_function_indicator(
            name="ema",
            display_name="指数移动平均线",
            category=IndicatorCategory.TREND,
            description="计算指定周期的指数移动平均线",
            calculation_function=ema_calculation,
            parameters=[
                ParameterDefinition("period", ParameterType.INTEGER, 20, 1, 200, description="计算周期"),
                ParameterDefinition("column", ParameterType.CHOICE, "close", choices=["open", "high", "low", "close"], description="价格列")
            ],
            required_columns=["close"],
            output_columns=["ema"]
        )


class DynamicCalculationEngine:
    """动态计算引擎"""

    def __init__(self, registry: IndicatorRegistry):
        """
        初始化计算引擎

        Args:
            registry: 指标注册表
        """
        self.registry = registry
        self.calculation_cache: Dict[str, IndicatorResult] = {}
        self.cache_enabled = True

    def calculate_indicator(
        self,
        indicator_name: str,
        data: pd.DataFrame,
        parameters: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> IndicatorResult:
        """
        计算指标

        Args:
            indicator_name: 指标名称
            data: 输入数据
            parameters: 参数配置
            use_cache: 是否使用缓存

        Returns:
            指标计算结果
        """
        # 获取指标
        indicator = self.registry.get_indicator(indicator_name)
        if indicator is None:
            return IndicatorResult(
                name=indicator_name,
                values={},
                metadata=IndicatorMetadata(
                    name=indicator_name,
                    display_name=indicator_name,
                    category=IndicatorCategory.CUSTOM,
                    description="未知指标"
                ),
                parameters={},
                calculation_time=0,
                success=False,
                error_message=f"指标 {indicator_name} 不存在"
            )

        # 设置参数
        if parameters:
            if not indicator.set_parameters(parameters):
                return IndicatorResult(
                    name=indicator_name,
                    values={},
                    metadata=indicator.metadata,
                    parameters=parameters,
                    calculation_time=0,
                    success=False,
                    error_message="参数设置失败"
                )

        # 生成缓存键
        cache_key = self._generate_cache_key(indicator_name, data, indicator.parameters)

        # 检查缓存
        if use_cache and self.cache_enabled and cache_key in self.calculation_cache:
            logger.debug(f"使用缓存结果: {indicator_name}")
            return self.calculation_cache[cache_key]

        # 计算指标
        result = indicator.calculate(data)

        # 缓存结果
        if use_cache and self.cache_enabled and result.success:
            self.calculation_cache[cache_key] = result

        return result

    def calculate_multiple_indicators(
        self,
        indicator_configs: List[Dict[str, Any]],
        data: pd.DataFrame,
        use_cache: bool = True
    ) -> Dict[str, IndicatorResult]:
        """
        批量计算多个指标

        Args:
            indicator_configs: 指标配置列表，每个配置包含name和parameters
            data: 输入数据
            use_cache: 是否使用缓存

        Returns:
            指标名称 -> 计算结果的字典
        """
        results = {}

        for config in indicator_configs:
            indicator_name = config.get("name")
            parameters = config.get("parameters", {})

            if not indicator_name:
                continue

            result = self.calculate_indicator(indicator_name, data, parameters, use_cache)
            results[indicator_name] = result

        return results

    def _generate_cache_key(self, indicator_name: str, data: pd.DataFrame, parameters: Dict[str, Any]) -> str:
        """生成缓存键"""
        # 使用数据的哈希值和参数生成缓存键
        data_hash = hash(tuple(data.values.flatten()))
        param_str = json.dumps(parameters, sort_keys=True)
        return f"{indicator_name}_{data_hash}_{hash(param_str)}"

    def clear_cache(self):
        """清空缓存"""
        self.calculation_cache.clear()
        logger.info("计算缓存已清空")

    def enable_cache(self):
        """启用缓存"""
        self.cache_enabled = True

    def disable_cache(self):
        """禁用缓存"""
        self.cache_enabled = False
        self.clear_cache()


# 全局指标注册表和计算引擎
global_indicator_registry = IndicatorRegistry()
global_calculation_engine = DynamicCalculationEngine(global_indicator_registry)


# 便捷函数
def register_custom_indicator(
    name: str,
    display_name: str,
    category: IndicatorCategory,
    description: str,
    calculation_function: Callable,
    parameters: List[ParameterDefinition],
    required_columns: List[str],
    output_columns: List[str],
    **kwargs
) -> bool:
    """
    注册自定义指标的便捷函数

    Args:
        name: 指标名称
        display_name: 显示名称
        category: 指标分类
        description: 描述
        calculation_function: 计算函数
        parameters: 参数定义列表
        required_columns: 必需的输入列
        output_columns: 输出列
        **kwargs: 其他元数据参数

    Returns:
        是否注册成功
    """
    return global_indicator_registry.register_function_indicator(
        name=name,
        display_name=display_name,
        category=category,
        description=description,
        calculation_function=calculation_function,
        parameters=parameters,
        required_columns=required_columns,
        output_columns=output_columns,
        **kwargs
    )


def calculate_custom_indicator(
    indicator_name: str,
    data: pd.DataFrame,
    parameters: Optional[Dict[str, Any]] = None
) -> IndicatorResult:
    """
    计算自定义指标的便捷函数

    Args:
        indicator_name: 指标名称
        data: 输入数据
        parameters: 参数配置

    Returns:
        指标计算结果
    """
    return global_calculation_engine.calculate_indicator(indicator_name, data, parameters)


def list_custom_indicators(category: Optional[IndicatorCategory] = None) -> List[IndicatorMetadata]:
    """
    列出自定义指标的便捷函数

    Args:
        category: 指标分类过滤

    Returns:
        指标元数据列表
    """
    return global_indicator_registry.list_indicators(category)


class DynamicCalculationEngine:
    """动态计算引擎"""

    def __init__(self, registry: IndicatorRegistry):
        """
        初始化计算引擎

        Args:
            registry: 指标注册表
        """
        self.registry = registry
        self.calculation_cache: Dict[str, IndicatorResult] = {}
        self.cache_enabled = True

    def calculate_indicator(
        self,
        indicator_name: str,
        data: pd.DataFrame,
        parameters: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> IndicatorResult:
        """
        计算指标

        Args:
            indicator_name: 指标名称
            data: 输入数据
            parameters: 参数配置
            use_cache: 是否使用缓存

        Returns:
            指标计算结果
        """
        # 获取指标
        indicator = self.registry.get_indicator(indicator_name)
        if indicator is None:
            return IndicatorResult(
                name=indicator_name,
                values={},
                metadata=IndicatorMetadata(
                    name=indicator_name,
                    display_name=indicator_name,
                    category=IndicatorCategory.CUSTOM,
                    description="未知指标"
                ),
                parameters={},
                calculation_time=0,
                success=False,
                error_message=f"指标 {indicator_name} 不存在"
            )

        # 设置参数
        if parameters:
            if not indicator.set_parameters(parameters):
                return IndicatorResult(
                    name=indicator_name,
                    values={},
                    metadata=indicator.metadata,
                    parameters=parameters,
                    calculation_time=0,
                    success=False,
                    error_message="参数设置失败"
                )

        # 生成缓存键
        cache_key = self._generate_cache_key(indicator_name, data, indicator.parameters)

        # 检查缓存
        if use_cache and self.cache_enabled and cache_key in self.calculation_cache:
            logger.debug(f"使用缓存结果: {indicator_name}")
            return self.calculation_cache[cache_key]

        # 计算指标
        result = indicator.calculate(data)

        # 缓存结果
        if use_cache and self.cache_enabled and result.success:
            self.calculation_cache[cache_key] = result

        return result

    def calculate_multiple_indicators(
        self,
        indicator_configs: List[Dict[str, Any]],
        data: pd.DataFrame,
        use_cache: bool = True
    ) -> Dict[str, IndicatorResult]:
        """
        批量计算多个指标

        Args:
            indicator_configs: 指标配置列表，每个配置包含name和parameters
            data: 输入数据
            use_cache: 是否使用缓存

        Returns:
            指标名称 -> 计算结果的字典
        """
        results = {}

        for config in indicator_configs:
            indicator_name = config.get("name")
            parameters = config.get("parameters", {})

            if not indicator_name:
                continue

            result = self.calculate_indicator(indicator_name, data, parameters, use_cache)
            results[indicator_name] = result

        return results

    def calculate_from_template(
        self,
        template_name: str,
        data: pd.DataFrame,
        parameter_overrides: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> IndicatorResult:
        """
        从模板计算指标

        Args:
            template_name: 模板名称
            data: 输入数据
            parameter_overrides: 参数覆盖
            use_cache: 是否使用缓存

        Returns:
            指标计算结果
        """
        template = self.registry.load_template(template_name)
        if template is None:
            return IndicatorResult(
                name=template_name,
                values={},
                metadata=IndicatorMetadata(
                    name=template_name,
                    display_name=template_name,
                    category=IndicatorCategory.CUSTOM,
                    description="未知模板"
                ),
                parameters={},
                calculation_time=0,
                success=False,
                error_message=f"模板 {template_name} 不存在"
            )

        # 合并参数
        parameters = template["parameters"].copy()
        if parameter_overrides:
            parameters.update(parameter_overrides)

        return self.calculate_indicator(
            template["indicator_name"],
            data,
            parameters,
            use_cache
        )

    def _generate_cache_key(self, indicator_name: str, data: pd.DataFrame, parameters: Dict[str, Any]) -> str:
        """生成缓存键"""
        # 使用数据的哈希值和参数生成缓存键
        data_hash = hash(tuple(data.values.flatten()))
        param_str = json.dumps(parameters, sort_keys=True)
        return f"{indicator_name}_{data_hash}_{hash(param_str)}"

    def clear_cache(self):
        """清空缓存"""
        self.calculation_cache.clear()
        logger.info("计算缓存已清空")

    def enable_cache(self):
        """启用缓存"""
        self.cache_enabled = True

    def disable_cache(self):
        """禁用缓存"""
        self.cache_enabled = False
        self.clear_cache()


class IndicatorComposer:
    """指标组合器 - 用于创建复合指标"""

    def __init__(self, engine: DynamicCalculationEngine):
        """
        初始化组合器

        Args:
            engine: 计算引擎
        """
        self.engine = engine

    def create_composite_indicator(
        self,
        name: str,
        display_name: str,
        description: str,
        component_indicators: List[Dict[str, Any]],
        combination_function: Callable
    ) -> bool:
        """
        创建复合指标

        Args:
            name: 指标名称
            display_name: 显示名称
            description: 描述
            component_indicators: 组成指标列表
            combination_function: 组合函数

        Returns:
            是否创建成功
        """
        def composite_calculation(data: pd.DataFrame, **kwargs) -> Dict[str, List[float]]:
            # 计算所有组成指标
            component_results = {}
            for comp in component_indicators:
                comp_name = comp["name"]
                comp_params = comp.get("parameters", {})

                result = self.engine.calculate_indicator(comp_name, data, comp_params)
                if result.success:
                    component_results[comp_name] = result.values
                else:
                    raise ValueError(f"组成指标 {comp_name} 计算失败: {result.error_message}")

            # 调用组合函数
            return combination_function(component_results, **kwargs)

        # 收集所有必需列
        required_columns = set()
        for comp in component_indicators:
            comp_indicator = self.engine.registry.get_indicator(comp["name"])
            if comp_indicator:
                required_columns.update(comp_indicator.metadata.required_columns)

        # 注册复合指标
        return self.engine.registry.register_function_indicator(
            name=name,
            display_name=display_name,
            category=IndicatorCategory.CUSTOM,
            description=description,
            calculation_function=composite_calculation,
            parameters=[],  # 复合指标的参数通过组成指标定义
            required_columns=list(required_columns),
            output_columns=[name]
        )


class IndicatorValidator:
    """指标验证器"""

    @staticmethod
    def validate_indicator_function(func: Callable) -> Tuple[bool, str]:
        """
        验证指标函数

        Args:
            func: 指标函数

        Returns:
            (是否有效, 错误信息)
        """
        try:
            # 检查函数签名
            sig = inspect.signature(func)
            params = list(sig.parameters.keys())

            # 第一个参数必须是data
            if not params or params[0] != "data":
                return False, "指标函数的第一个参数必须是'data'"

            # 检查参数注解
            data_param = sig.parameters["data"]
            if data_param.annotation != pd.DataFrame and data_param.annotation != inspect.Parameter.empty:
                return False, "data参数的类型注解必须是pd.DataFrame"

            return True, ""

        except Exception as e:
            return False, f"函数验证失败: {str(e)}"

    @staticmethod
    def validate_indicator_output(output: Any, expected_columns: List[str]) -> Tuple[bool, str]:
        """
        验证指标输出

        Args:
            output: 指标输出
            expected_columns: 期望的输出列

        Returns:
            (是否有效, 错误信息)
        """
        try:
            if isinstance(output, pd.Series):
                if len(expected_columns) != 1:
                    return False, "Series输出只能对应一个输出列"
                return True, ""

            elif isinstance(output, pd.DataFrame):
                missing_cols = set(expected_columns) - set(output.columns)
                if missing_cols:
                    return False, f"缺少输出列: {missing_cols}"
                return True, ""

            elif isinstance(output, dict):
                missing_cols = set(expected_columns) - set(output.keys())
                if missing_cols:
                    return False, f"缺少输出列: {missing_cols}"
                return True, ""

            else:
                return False, f"不支持的输出类型: {type(output)}"

        except Exception as e:
            return False, f"输出验证失败: {str(e)}"


# 全局指标注册表和计算引擎
global_indicator_registry = IndicatorRegistry()
global_calculation_engine = DynamicCalculationEngine(global_indicator_registry)
global_indicator_composer = IndicatorComposer(global_calculation_engine)


# 便捷函数
def register_custom_indicator(
    name: str,
    display_name: str,
    category: IndicatorCategory,
    description: str,
    calculation_function: Callable,
    parameters: List[ParameterDefinition],
    required_columns: List[str],
    output_columns: List[str],
    **kwargs
) -> bool:
    """
    注册自定义指标的便捷函数

    Args:
        name: 指标名称
        display_name: 显示名称
        category: 指标分类
        description: 描述
        calculation_function: 计算函数
        parameters: 参数定义列表
        required_columns: 必需的输入列
        output_columns: 输出列
        **kwargs: 其他元数据参数

    Returns:
        是否注册成功
    """
    return global_indicator_registry.register_function_indicator(
        name=name,
        display_name=display_name,
        category=category,
        description=description,
        calculation_function=calculation_function,
        parameters=parameters,
        required_columns=required_columns,
        output_columns=output_columns,
        **kwargs
    )


def calculate_custom_indicator(
    indicator_name: str,
    data: pd.DataFrame,
    parameters: Optional[Dict[str, Any]] = None
) -> IndicatorResult:
    """
    计算自定义指标的便捷函数

    Args:
        indicator_name: 指标名称
        data: 输入数据
        parameters: 参数配置

    Returns:
        指标计算结果
    """
    return global_calculation_engine.calculate_indicator(indicator_name, data, parameters)


def list_custom_indicators(category: Optional[IndicatorCategory] = None) -> List[IndicatorMetadata]:
    """
    列出自定义指标的便捷函数

    Args:
        category: 指标分类过滤

    Returns:
        指标元数据列表
    """
    return global_indicator_registry.list_indicators(category)
