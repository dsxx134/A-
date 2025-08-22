# -*- coding: utf-8 -*-
"""
CSV/JSON导出器增强模块 - 专门处理CSV和JSON格式的高级导出功能
支持数据压缩、编码优化、结构化导出等功能
"""

import logging
import json
import gzip
import zipfile
import csv
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
import io

logger = logging.getLogger(__name__)

class CSVJSONExporter:
    """CSV/JSON导出器 - 专门处理CSV和JSON格式的高级导出功能"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化CSV/JSON导出器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 支持的编码格式
        self.supported_encodings = [
            'utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'ascii', 'latin1'
        ]
        
        # 压缩配置
        self.compression_config = {
            'gzip': {'level': 6, 'extension': '.gz'},
            'zip': {'level': 6, 'extension': '.zip'},
            'none': {'level': 0, 'extension': ''}
        }
        
        logger.info("CSV/JSON导出器初始化完成")
    
    def export_csv_advanced(
        self,
        data: pd.DataFrame,
        file_path: Path,
        encoding: str = 'utf-8-sig',
        compression: str = 'none',
        chunk_size: int = 10000,
        include_index: bool = False,
        custom_headers: Optional[List[str]] = None,
        date_format: str = '%Y-%m-%d',
        float_format: str = '%.4f',
        na_rep: str = '',
        quoting: int = csv.QUOTE_MINIMAL,
        line_terminator: str = '\n'
    ) -> Dict[str, Any]:
        """
        高级CSV导出功能
        
        Args:
            data: 要导出的数据
            file_path: 输出文件路径
            encoding: 文件编码
            compression: 压缩方式 ('none', 'gzip', 'zip')
            chunk_size: 分块大小
            include_index: 是否包含索引
            custom_headers: 自定义列标题
            date_format: 日期格式
            float_format: 浮点数格式
            na_rep: 空值表示
            quoting: 引号策略
            line_terminator: 行终止符
            
        Returns:
            导出结果信息
        """
        start_time = datetime.now()
        
        # 验证编码
        if encoding not in self.supported_encodings:
            raise ValueError(f"不支持的编码格式: {encoding}")
        
        # 数据预处理
        processed_data = self._preprocess_csv_data(
            data, custom_headers, date_format, float_format
        )
        
        # 确定最终文件路径
        final_file_path = self._get_compressed_file_path(file_path, compression)
        
        # 导出参数
        csv_params = {
            'index': include_index,
            'encoding': encoding,
            'float_format': float_format,
            'date_format': date_format,
            'na_rep': na_rep,
            'quoting': quoting,
            'line_terminator': line_terminator
        }
        
        # 执行导出
        if compression == 'none':
            self._export_csv_normal(processed_data, final_file_path, csv_params, chunk_size)
        elif compression == 'gzip':
            self._export_csv_gzip(processed_data, final_file_path, csv_params, chunk_size)
        elif compression == 'zip':
            self._export_csv_zip(processed_data, final_file_path, csv_params, chunk_size, file_path.name)
        else:
            raise ValueError(f"不支持的压缩格式: {compression}")
        
        # 计算结果
        export_time = (datetime.now() - start_time).total_seconds()
        file_size = final_file_path.stat().st_size if final_file_path.exists() else 0
        
        return {
            "success": True,
            "file_path": str(final_file_path),
            "original_file_path": str(file_path),
            "file_size": file_size,
            "record_count": len(processed_data),
            "column_count": len(processed_data.columns),
            "export_time": export_time,
            "encoding": encoding,
            "compression": compression,
            "compression_ratio": self._calculate_compression_ratio(data, file_size) if compression != 'none' else 1.0
        }
    
    def export_json_advanced(
        self,
        data: Union[pd.DataFrame, Dict, List],
        file_path: Path,
        encoding: str = 'utf-8',
        compression: str = 'none',
        json_format: str = 'records',
        include_metadata: bool = True,
        indent: Optional[int] = 2,
        ensure_ascii: bool = False,
        sort_keys: bool = False,
        separators: Optional[Tuple[str, str]] = None,
        date_format: str = 'iso'
    ) -> Dict[str, Any]:
        """
        高级JSON导出功能
        
        Args:
            data: 要导出的数据
            file_path: 输出文件路径
            encoding: 文件编码
            compression: 压缩方式
            json_format: JSON格式 ('records', 'index', 'values', 'split', 'table')
            include_metadata: 是否包含元数据
            indent: 缩进空格数
            ensure_ascii: 是否确保ASCII编码
            sort_keys: 是否排序键
            separators: 分隔符
            date_format: 日期格式
            
        Returns:
            导出结果信息
        """
        start_time = datetime.now()
        
        # 数据转换
        json_data = self._convert_to_json_structure(
            data, json_format, include_metadata, date_format
        )
        
        # 确定最终文件路径
        final_file_path = self._get_compressed_file_path(file_path, compression)
        
        # JSON参数
        json_params = {
            'indent': indent,
            'ensure_ascii': ensure_ascii,
            'sort_keys': sort_keys,
            'separators': separators,
            'default': self._json_serializer
        }
        
        # 执行导出
        if compression == 'none':
            self._export_json_normal(json_data, final_file_path, encoding, json_params)
        elif compression == 'gzip':
            self._export_json_gzip(json_data, final_file_path, encoding, json_params)
        elif compression == 'zip':
            self._export_json_zip(json_data, final_file_path, encoding, json_params, file_path.name)
        else:
            raise ValueError(f"不支持的压缩格式: {compression}")
        
        # 计算结果
        export_time = (datetime.now() - start_time).total_seconds()
        file_size = final_file_path.stat().st_size if final_file_path.exists() else 0
        
        return {
            "success": True,
            "file_path": str(final_file_path),
            "original_file_path": str(file_path),
            "file_size": file_size,
            "record_count": self._get_record_count(data),
            "export_time": export_time,
            "encoding": encoding,
            "compression": compression,
            "json_format": json_format,
            "compression_ratio": self._calculate_compression_ratio(data, file_size) if compression != 'none' else 1.0
        }
    
    def _preprocess_csv_data(
        self,
        data: pd.DataFrame,
        custom_headers: Optional[List[str]],
        date_format: str,
        float_format: str
    ) -> pd.DataFrame:
        """预处理CSV数据"""
        df = data.copy()
        
        # 自定义列标题
        if custom_headers and len(custom_headers) == len(df.columns):
            df.columns = custom_headers
        
        # 处理日期列
        date_columns = df.select_dtypes(include=['datetime64']).columns
        for col in date_columns:
            df[col] = df[col].dt.strftime(date_format)
        
        # 处理无穷大值
        df = df.replace([np.inf, -np.inf], np.nan)
        
        # 处理浮点数精度
        float_columns = df.select_dtypes(include=['float64', 'float32']).columns
        for col in float_columns:
            # 提取小数位数
            decimal_places = int(float_format.split('.')[-1].rstrip('f'))
            df[col] = df[col].round(decimal_places)
        
        return df
    
    def _convert_to_json_structure(
        self,
        data: Union[pd.DataFrame, Dict, List],
        json_format: str,
        include_metadata: bool,
        date_format: str
    ) -> Dict[str, Any]:
        """转换为JSON结构"""
        if isinstance(data, pd.DataFrame):
            df = data.copy()
            
            # 处理日期列
            date_columns = df.select_dtypes(include=['datetime64']).columns
            for col in date_columns:
                if date_format == 'iso':
                    df[col] = df[col].dt.isoformat()
                else:
                    df[col] = df[col].dt.strftime(date_format)
            
            # 处理无穷大和NaN值
            df = df.replace([np.inf, -np.inf], None)
            df = df.where(pd.notnull(df), None)
            
            # 转换为指定格式
            if json_format == 'records':
                data_content = df.to_dict('records')
            elif json_format == 'index':
                data_content = df.to_dict('index')
            elif json_format == 'values':
                data_content = df.values.tolist()
            elif json_format == 'split':
                data_content = df.to_dict('split')
            elif json_format == 'table':
                data_content = df.to_dict('table')
            else:
                data_content = df.to_dict('records')
            
        elif isinstance(data, (dict, list)):
            data_content = data
        else:
            data_content = str(data)
        
        # 构建最终JSON结构
        json_structure = {}
        
        if include_metadata:
            json_structure["metadata"] = {
                "export_time": datetime.now().isoformat(),
                "format": json_format,
                "record_count": self._get_record_count(data),
                "data_type": type(data).__name__
            }
            
            if isinstance(data, pd.DataFrame):
                json_structure["metadata"].update({
                    "columns": list(data.columns),
                    "shape": data.shape,
                    "dtypes": {col: str(dtype) for col, dtype in data.dtypes.items()}
                })
        
        json_structure["data"] = data_content
        
        return json_structure
    
    def _get_compressed_file_path(self, file_path: Path, compression: str) -> Path:
        """获取压缩文件路径"""
        if compression in self.compression_config:
            extension = self.compression_config[compression]['extension']
            if extension:
                return file_path.with_suffix(file_path.suffix + extension)
        return file_path
    
    def _export_csv_normal(
        self,
        data: pd.DataFrame,
        file_path: Path,
        csv_params: Dict[str, Any],
        chunk_size: int
    ):
        """普通CSV导出"""
        if len(data) <= chunk_size:
            data.to_csv(str(file_path), **csv_params)
        else:
            # 分块写入
            for i, chunk in enumerate(self._chunk_dataframe(data, chunk_size)):
                mode = 'w' if i == 0 else 'a'
                header = i == 0
                chunk.to_csv(str(file_path), mode=mode, header=header, **csv_params)
    
    def _export_csv_gzip(
        self,
        data: pd.DataFrame,
        file_path: Path,
        csv_params: Dict[str, Any],
        chunk_size: int
    ):
        """GZIP压缩CSV导出"""
        with gzip.open(str(file_path), 'wt', encoding=csv_params['encoding']) as f:
            if len(data) <= chunk_size:
                data.to_csv(f, **{k: v for k, v in csv_params.items() if k != 'encoding'})
            else:
                for i, chunk in enumerate(self._chunk_dataframe(data, chunk_size)):
                    header = i == 0
                    chunk.to_csv(f, header=header, **{k: v for k, v in csv_params.items() if k != 'encoding'})
    
    def _export_csv_zip(
        self,
        data: pd.DataFrame,
        file_path: Path,
        csv_params: Dict[str, Any],
        chunk_size: int,
        original_name: str
    ):
        """ZIP压缩CSV导出"""
        with zipfile.ZipFile(str(file_path), 'w', zipfile.ZIP_DEFLATED) as zf:
            with zf.open(original_name, 'w') as f:
                # 创建文本包装器
                text_file = io.TextIOWrapper(f, encoding=csv_params['encoding'])
                
                if len(data) <= chunk_size:
                    data.to_csv(text_file, **{k: v for k, v in csv_params.items() if k != 'encoding'})
                else:
                    for i, chunk in enumerate(self._chunk_dataframe(data, chunk_size)):
                        header = i == 0
                        chunk.to_csv(text_file, header=header, **{k: v for k, v in csv_params.items() if k != 'encoding'})
                
                text_file.flush()
    
    def _export_json_normal(
        self,
        data: Dict[str, Any],
        file_path: Path,
        encoding: str,
        json_params: Dict[str, Any]
    ):
        """普通JSON导出"""
        with open(file_path, 'w', encoding=encoding) as f:
            json.dump(data, f, **json_params)
    
    def _export_json_gzip(
        self,
        data: Dict[str, Any],
        file_path: Path,
        encoding: str,
        json_params: Dict[str, Any]
    ):
        """GZIP压缩JSON导出"""
        with gzip.open(str(file_path), 'wt', encoding=encoding) as f:
            json.dump(data, f, **json_params)
    
    def _export_json_zip(
        self,
        data: Dict[str, Any],
        file_path: Path,
        encoding: str,
        json_params: Dict[str, Any],
        original_name: str
    ):
        """ZIP压缩JSON导出"""
        with zipfile.ZipFile(str(file_path), 'w', zipfile.ZIP_DEFLATED) as zf:
            with zf.open(original_name, 'w') as f:
                text_file = io.TextIOWrapper(f, encoding=encoding)
                json.dump(data, text_file, **json_params)
                text_file.flush()
    
    def _chunk_dataframe(self, df: pd.DataFrame, chunk_size: int):
        """分块处理DataFrame"""
        for i in range(0, len(df), chunk_size):
            yield df.iloc[i:i + chunk_size]
    
    def _json_serializer(self, obj):
        """JSON序列化器"""
        if isinstance(obj, (np.integer, np.floating)):
            return obj.item()
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, pd.Timestamp):
            return obj.isoformat()
        elif isinstance(obj, datetime):
            return obj.isoformat()
        else:
            return str(obj)
    
    def _get_record_count(self, data: Union[pd.DataFrame, Dict, List]) -> int:
        """获取记录数量"""
        if isinstance(data, pd.DataFrame):
            return len(data)
        elif isinstance(data, list):
            return len(data)
        elif isinstance(data, dict):
            return 1
        else:
            return 0
    
    def _calculate_compression_ratio(self, original_data, compressed_size: int) -> float:
        """计算压缩比"""
        try:
            if isinstance(original_data, pd.DataFrame):
                # 估算原始大小
                original_size = original_data.memory_usage(deep=True).sum()
            else:
                # 简单估算
                original_size = len(str(original_data).encode('utf-8'))
            
            if original_size > 0:
                return compressed_size / original_size
            else:
                return 1.0
        except:
            return 1.0

    def export_multiple_csv(
        self,
        data_dict: Dict[str, pd.DataFrame],
        output_dir: Path,
        **kwargs
    ) -> Dict[str, Any]:
        """
        批量导出多个CSV文件

        Args:
            data_dict: 数据字典 {filename: dataframe}
            output_dir: 输出目录
            **kwargs: CSV导出参数

        Returns:
            批量导出结果
        """
        output_dir.mkdir(exist_ok=True)
        results = {}
        total_files = len(data_dict)
        successful_exports = 0

        for filename, data in data_dict.items():
            try:
                file_path = output_dir / f"{filename}.csv"
                result = self.export_csv_advanced(data, file_path, **kwargs)
                results[filename] = result
                if result["success"]:
                    successful_exports += 1
            except Exception as e:
                logger.error(f"导出文件 {filename} 失败: {e}")
                results[filename] = {
                    "success": False,
                    "error": str(e)
                }

        return {
            "total_files": total_files,
            "successful_exports": successful_exports,
            "failed_exports": total_files - successful_exports,
            "results": results
        }

    def export_multiple_json(
        self,
        data_dict: Dict[str, Union[pd.DataFrame, Dict, List]],
        output_dir: Path,
        **kwargs
    ) -> Dict[str, Any]:
        """
        批量导出多个JSON文件

        Args:
            data_dict: 数据字典 {filename: data}
            output_dir: 输出目录
            **kwargs: JSON导出参数

        Returns:
            批量导出结果
        """
        output_dir.mkdir(exist_ok=True)
        results = {}
        total_files = len(data_dict)
        successful_exports = 0

        for filename, data in data_dict.items():
            try:
                file_path = output_dir / f"{filename}.json"
                result = self.export_json_advanced(data, file_path, **kwargs)
                results[filename] = result
                if result["success"]:
                    successful_exports += 1
            except Exception as e:
                logger.error(f"导出文件 {filename} 失败: {e}")
                results[filename] = {
                    "success": False,
                    "error": str(e)
                }

        return {
            "total_files": total_files,
            "successful_exports": successful_exports,
            "failed_exports": total_files - successful_exports,
            "results": results
        }

    def create_data_package(
        self,
        data_dict: Dict[str, Union[pd.DataFrame, Dict, List]],
        package_path: Path,
        include_csv: bool = True,
        include_json: bool = True,
        compression: str = 'zip',
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建数据包（包含多种格式）

        Args:
            data_dict: 数据字典
            package_path: 数据包路径
            include_csv: 是否包含CSV格式
            include_json: 是否包含JSON格式
            compression: 压缩方式
            **kwargs: 导出参数

        Returns:
            数据包创建结果
        """
        start_time = datetime.now()

        # 创建临时目录
        temp_dir = package_path.parent / f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        temp_dir.mkdir(exist_ok=True)

        try:
            results = {}

            # 导出CSV文件
            if include_csv:
                csv_results = self.export_multiple_csv(
                    {k: v for k, v in data_dict.items() if isinstance(v, pd.DataFrame)},
                    temp_dir / "csv",
                    compression='none',
                    **kwargs
                )
                results["csv"] = csv_results

            # 导出JSON文件
            if include_json:
                json_results = self.export_multiple_json(
                    data_dict,
                    temp_dir / "json",
                    compression='none',
                    **kwargs
                )
                results["json"] = json_results

            # 创建压缩包
            if compression == 'zip':
                self._create_zip_package(temp_dir, package_path)
            elif compression == 'gzip':
                # 对于gzip，创建tar.gz包
                self._create_tar_package(temp_dir, package_path)
            else:
                # 不压缩，直接移动目录
                import shutil
                if package_path.exists():
                    shutil.rmtree(package_path)
                shutil.move(str(temp_dir), str(package_path))

            # 计算结果
            export_time = (datetime.now() - start_time).total_seconds()
            package_size = self._get_directory_size(package_path) if package_path.exists() else 0

            return {
                "success": True,
                "package_path": str(package_path),
                "package_size": package_size,
                "export_time": export_time,
                "compression": compression,
                "results": results
            }

        finally:
            # 清理临时目录
            import shutil
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

    def _create_zip_package(self, source_dir: Path, package_path: Path):
        """创建ZIP压缩包"""
        with zipfile.ZipFile(str(package_path), 'w', zipfile.ZIP_DEFLATED) as zf:
            for file_path in source_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(source_dir)
                    zf.write(str(file_path), str(arcname))

    def _create_tar_package(self, source_dir: Path, package_path: Path):
        """创建TAR.GZ压缩包"""
        import tarfile

        # 确保包路径有正确的扩展名
        if not package_path.suffix == '.gz':
            package_path = package_path.with_suffix('.tar.gz')

        with tarfile.open(str(package_path), 'w:gz') as tf:
            for file_path in source_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(source_dir)
                    tf.add(str(file_path), str(arcname))

    def _get_directory_size(self, directory: Path) -> int:
        """获取目录大小"""
        if directory.is_file():
            return directory.stat().st_size

        total_size = 0
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                total_size += file_path.stat().st_size
        return total_size


# 便捷函数
def export_stock_data_csv(
    stock_data: pd.DataFrame,
    file_path: Path,
    compression: str = 'none',
    **kwargs
) -> Dict[str, Any]:
    """
    便捷的股票数据CSV导出函数

    Args:
        stock_data: 股票数据
        file_path: 输出文件路径
        compression: 压缩方式
        **kwargs: 其他参数

    Returns:
        导出结果
    """
    exporter = CSVJSONExporter()
    return exporter.export_csv_advanced(
        stock_data, file_path, compression=compression, **kwargs
    )


def export_analysis_result_json(
    analysis_result: Dict[str, Any],
    file_path: Path,
    compression: str = 'none',
    **kwargs
) -> Dict[str, Any]:
    """
    便捷的分析结果JSON导出函数

    Args:
        analysis_result: 分析结果
        file_path: 输出文件路径
        compression: 压缩方式
        **kwargs: 其他参数

    Returns:
        导出结果
    """
    exporter = CSVJSONExporter()
    return exporter.export_json_advanced(
        analysis_result, file_path, compression=compression, **kwargs
    )


def create_stock_data_package(
    stock_data_dict: Dict[str, pd.DataFrame],
    package_path: Path,
    **kwargs
) -> Dict[str, Any]:
    """
    便捷的股票数据包创建函数

    Args:
        stock_data_dict: 股票数据字典
        package_path: 数据包路径
        **kwargs: 其他参数

    Returns:
        数据包创建结果
    """
    exporter = CSVJSONExporter()
    return exporter.create_data_package(
        stock_data_dict, package_path, **kwargs
    )
