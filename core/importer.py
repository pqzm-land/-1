"""
Excel 导入模块 - 分块读取、清洗标记、入库流程
每一行作为一条独立记录存储
"""

import os
import json
import sys
import inspect
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger

# 在导入 pandas 之前修复 openpyxl 兼容性问题
try:
    import functools
    
    # 直接修改 openpyxl 的源文件
    import openpyxl.descriptors.serialisable as serialisable_module
    
    # 保存原始的 from_tree 方法
    original_from_tree = serialisable_module.Serialisable.from_tree
    
    @classmethod
    @functools.wraps(original_from_tree)
    def patched_from_tree(cls, node):
        """修补 from_tree 方法，忽略未知参数"""
        # 先尝试原始方法
        try:
            return original_from_tree.__func__(cls, node)
        except TypeError as e:
            if "unexpected keyword argument" in str(e):
                # 获取类的 __init__ 方法的参数
                try:
                    sig = inspect.signature(cls.__init__)
                    valid_params = list(sig.parameters.keys())[1:]  # 排除 self
                    
                    # 获取节点属性
                    attrib = dict(node.attrib)
                    
                    # 处理命名空间
                    if hasattr(cls, '__namespaced__'):
                        for key, ns in cls.__namespaced__:
                            if ns in attrib:
                                attrib[key] = attrib[ns]
                                del attrib[ns]
                    
                    # 过滤掉无效的参数
                    filtered_attrib = {}
                    for k, v in attrib.items():
                        if k.startswith('{'):
                            continue  # 跳过带命名空间的属性
                        if k in ['for', 'if', 'else', 'while', 'def', 'class']:
                            filtered_attrib["_" + k] = v
                        elif "-" in k:
                            n = k.replace("-", "_")
                            filtered_attrib[n] = v
                        elif k in valid_params:
                            filtered_attrib[k] = v
                    
                    if filtered_attrib:
                        return cls(**filtered_attrib)
                    else:
                        logger.warning(f"无法创建 {cls.__name__} 对象，参数全部被过滤")
                except Exception as inner_e:
                    logger.warning(f"修补 {cls.__name__} 失败: {inner_e}")
            
            # 如果修补失败，重新抛出原异常
            raise
    
    # 替换类的方法
    serialisable_module.Serialisable.from_tree = patched_from_tree
    logger.info("已修补 openpyxl 兼容性问题")
except Exception as e:
    logger.warning(f"修补 openpyxl 失败: {e}")

import pandas as pd
import config
from core.db_manager import DatabaseManager


class ExcelImporter:
    """Excel 导入器"""

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.current_batch_id = None
        self.total_rows = 0
        self.valid_rows = 0
        self.invalid_rows = 0
        
    def _is_valid_row(self, row: pd.Series, valid_column: str = None) -> bool:
        """判断行是否有效（通过"是否有效"列的值）"""
        if valid_column and valid_column in row:
            valid_value = str(row[valid_column]).strip()
            # 如果"是否有效"列的值为"0"或"无效"等，则标记为无效
            if valid_value in ['0', '无效', 'false', 'False', 'FALSE']:
                return False
        return True
    
    def _process_chunk(self, chunk: pd.DataFrame, batch_id: str, 
                      start_row: int) -> Tuple[int, int, List[Dict[str, Any]]]:
        """处理单个数据块"""
        records = []
        valid_count = 0
        invalid_count = 0
        
        # 检查是否有"是否有效"相关的列
        valid_column = None
        for col in chunk.columns:
            col_lower = str(col).strip().lower()
            if '是否有效' in col_lower or 'is_valid' in col_lower or 'valid' in col_lower:
                valid_column = col
                logger.info(f"检测到有效性列: {valid_column}")
                break
        
        for row_idx, row in chunk.iterrows():
            # 记录该行的原始JSON
            raw_json = row.to_json(force_ascii=False)
            row_index = start_row + row_idx
            
            # 判断该行是否有效
            is_valid = 1 if self._is_valid_row(row, valid_column) else 0
            
            if is_valid:
                valid_count += 1
            else:
                invalid_count += 1
            
            # 收集所有列数据
            columns_data = []
            for column_name in chunk.columns:
                value = row[column_name]
                columns_data.append((str(column_name), str(value) if value is not None else ''))
            
            records.append({
                'row_index': row_index,
                'import_batch': batch_id,
                'is_valid': is_valid,
                'raw_json': raw_json,
                'columns': columns_data
            })
        
        return valid_count, invalid_count, records
    
    def import_file(self, file_path: str, progress_callback=None) -> bool:
        """
        导入 Excel 文件
        :param file_path: Excel 文件路径
        :param progress_callback: 进度回调函数 (progress: int, message: str)
        :return: 是否成功
        """
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return False
        
        try:
            # 创建批次
            self.current_batch_id = self.db_manager.get_next_batch_id()
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            # 初始化批次记录
            self.db_manager.insert_batch_record(
                batch_id=self.current_batch_id,
                file_name=file_name,
                file_size=file_size
            )
            
            if progress_callback:
                progress_callback(5, f"开始读取文件: {file_name}")
            
            # 根据文件扩展名选择引擎
            file_ext = os.path.splitext(file_path)[1].lower()
            engine = 'openpyxl' if file_ext == '.xlsx' else 'xlrd'
            
            logger.info(f"文件路径: {file_path}")
            logger.info(f"文件大小: {file_size} bytes")
            logger.info(f"文件扩展名: {file_ext}")
            logger.info(f"使用引擎: {engine}")
            
            # 获取所有工作表名称
            try:
                xls = pd.ExcelFile(file_path, engine=engine)
                sheet_names = xls.sheet_names
                logger.info(f"工作表列表: {sheet_names}")
            except Exception as e:
                logger.error(f"无法读取 Excel 文件: {e}")
                if progress_callback:
                    progress_callback(0, f"无法读取 Excel 文件: {str(e)}")
                return False
            
            # 使用第一个工作表
            sheet_name = sheet_names[0] if sheet_names else None
            if not sheet_name:
                logger.error("Excel 文件中没有工作表")
                if progress_callback:
                    progress_callback(0, "Excel 文件中没有工作表")
                return False
            
            logger.info(f"正在读取工作表: {sheet_name}")
            
            # 获取总行数和列名
            try:
                df = pd.read_excel(file_path, sheet_name=sheet_name, engine=engine)
            except Exception as e:
                logger.error(f"读取工作表失败: {e}")
                if progress_callback:
                    progress_callback(0, f"读取工作表失败: {str(e)}")
                return False
            
            columns = df.columns.tolist()
            total_rows_in_file = len(df)
            
            logger.info(f"检测到列: {columns}")
            logger.info(f"文件总行数: {total_rows_in_file}")
            
            self.total_rows = total_rows_in_file
            
            if total_rows_in_file == 0:
                logger.warning("Excel 文件中没有数据")
                if progress_callback:
                    progress_callback(0, "Excel 文件中没有数据")
                return False
            
            if progress_callback:
                progress_callback(10, f"检测到 {len(columns)} 列，{total_rows_in_file} 行数据")
            
            # 分块处理数据
            processed_rows = 0
            chunk_size = config.CHUNK_SIZE
            
            for start in range(0, total_rows_in_file, chunk_size):
                end = min(start + chunk_size, total_rows_in_file)
                chunk = df.iloc[start:end]
                
                if progress_callback:
                    progress = min(10 + int(processed_rows / total_rows_in_file * 85), 95)
                    progress_callback(progress, f"正在导入: {processed_rows}/{total_rows_in_file}")
                
                # 处理数据块
                valid_count, invalid_count, records = self._process_chunk(
                    chunk, self.current_batch_id, start
                )
                
                self.valid_rows += valid_count
                self.invalid_rows += invalid_count
                
                # 批量插入数据库
                if records:
                    self.db_manager.insert_raw_data_batch(records)
                
                processed_rows += len(chunk)
            
            # 更新批次统计
            self.db_manager.update_batch_record(
                self.current_batch_id,
                total_rows=self.total_rows,
                valid_rows=self.valid_rows,
                invalid_rows=self.invalid_rows
            )
            
            # 更新列信息
            for column_name in columns:
                self.db_manager.update_column_info(column_name, self.current_batch_id)
            
            if progress_callback:
                progress_callback(100, "导入完成")
            
            logger.info(f"导入完成 - 总行数: {self.total_rows}, 有效: {self.valid_rows}, 无效: {self.invalid_rows}")
            return True
            
        except Exception as e:
            logger.error(f"导入失败: {e}")
            # 删除部分导入的数据
            if self.current_batch_id:
                self.db_manager.delete_batch(self.current_batch_id)
            return False
    
    def get_import_summary(self) -> Dict[str, int]:
        """获取导入摘要"""
        return {
            'batch_id': self.current_batch_id,
            'total_rows': self.total_rows,
            'valid_rows': self.valid_rows,
            'invalid_rows': self.invalid_rows
        }
