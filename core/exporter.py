"""
导出模块 - 支持多种格式导出
"""

import os
import json
import csv
from typing import List, Dict, Any, Optional, Callable
from loguru import logger
import pandas as pd
from openpyxl.styles import PatternFill
import config
from core.db_manager import DatabaseManager


class DataExporter:
    """数据导出器"""

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        os.makedirs(config.EXPORT_DIR, exist_ok=True)
    
    def export_single_table(self, df: pd.DataFrame, column: str, value: str, 
                          count: int, progress_callback: Callable = None) -> str:
        """
        导出单个汇总表格
        :param df: DataFrame 数据
        :param column: 统计列名
        :param value: 值内容
        :param count: 重复次数
        :param progress_callback: 进度回调函数 (progress: int, message: str)
        :return: 导出文件路径
        """
        if df.empty:
            logger.warning("没有数据可导出")
            return ""
        
        try:
            timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
            
            # 清理文件名中的非法字符
            safe_value = str(value).replace('/', '_').replace('\\', '_').replace(':', '_')\
                          .replace('*', '_').replace('?', '_').replace('"', '_')\
                          .replace('<', '_').replace('>', '_').replace('|', '_')
            
            # 截断值内容至合理长度
            if len(safe_value) > 50:
                safe_value = safe_value[:50]
            
            filename = f"{column}_{safe_value}_{count}条_{timestamp}"
            filepath = os.path.join(config.EXPORT_DIR, f"{filename}.xlsx")
            
            logger.info(f"准备导出文件: {filepath}")
            
            # 确保导出目录存在
            os.makedirs(config.EXPORT_DIR, exist_ok=True)
            
            if progress_callback:
                progress_callback(20, "正在创建 Excel 文件...")
            
            # 使用 openpyxl 创建带样式的 Excel
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='汇总数据')
                
                # 获取工作表对象
                worksheet = writer.sheets['汇总数据']
                
                # 设置无效数据高亮
                if '状态标记' in df.columns:
                    status_col_idx = df.columns.get_loc('状态标记') + 1  # Excel 列索引从 1 开始
                    fill_red = PatternFill(start_color='FFFF0000', end_color='FFFF0000', fill_type='solid')
                    
                    for row_idx, status in enumerate(df['状态标记'], start=2):  # 从第2行开始（跳过表头）
                        if status == '无效':
                            worksheet.cell(row=row_idx, column=status_col_idx).fill = fill_red
            
            # 验证文件是否创建成功
            if os.path.exists(filepath):
                file_size = os.path.getsize(filepath)
                logger.info(f"单汇总表导出成功: {filepath} (大小: {file_size} bytes)")
            else:
                logger.error(f"导出文件不存在: {filepath}")
            
            if progress_callback:
                progress_callback(100, "导出完成")
            
            return filepath
        
        except Exception as e:
            logger.error(f"导出单汇总表失败: {type(e).__name__} - {e}")
            logger.error(f"导出路径: {filepath}")
            logger.error(f"导出目录存在: {os.path.exists(config.EXPORT_DIR)}")
            if progress_callback:
                progress_callback(0, f"导出失败: {type(e).__name__} - {str(e)}")
            return ""
    
    def export_batch(self, tables_list: List[Dict[str, Any]], merge: bool = False,
                    progress_callback: Callable = None) -> List[str]:
        """
        批量导出
        :param tables_list: 表格列表，每个元素包含 {'df': DataFrame, 'column': str, 'value': str, 'count': int}
        :param merge: 是否合并为一个多 Sheet 文件
        :param progress_callback: 进度回调函数
        :return: 导出文件路径列表
        """
        if not tables_list:
            logger.warning("没有数据可导出")
            return []
        
        try:
            timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
            exported_files = []
            
            if merge:
                # 合并导出为多 Sheet 文件
                filename = f"批量导出_{len(tables_list)}项_{timestamp}"
                filepath = os.path.join(config.EXPORT_DIR, f"{filename}.xlsx")
                
                if progress_callback:
                    progress_callback(10, f"正在创建合并文件，共 {len(tables_list)} 个 Sheet...")
                
                with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                    total = len(tables_list)
                    for i, table_info in enumerate(tables_list):
                        df = table_info['df']
                        column = table_info['column']
                        value = table_info['value']
                        count = table_info['count']
                        
                        # 创建 Sheet 名（截断至 31 字符）
                        sheet_name = f"{str(value)[:20]}_{count}条"
                        if len(sheet_name) > 31:
                            sheet_name = sheet_name[:31]
                        
                        df.to_excel(writer, index=False, sheet_name=sheet_name)
                        
                        # 设置无效数据高亮
                        worksheet = writer.sheets[sheet_name]
                        if '状态标记' in df.columns:
                            status_col_idx = df.columns.get_loc('状态标记') + 1
                            fill_red = PatternFill(start_color='FFFF0000', end_color='FFFF0000', fill_type='solid')
                            
                            for row_idx, status in enumerate(df['状态标记'], start=2):
                                if status == '无效':
                                    worksheet.cell(row=row_idx, column=status_col_idx).fill = fill_red
                        
                        if progress_callback:
                            progress = 10 + int((i + 1) / total * 80)
                            progress_callback(progress, f"正在写入 Sheet {i+1}/{total}...")
                
                if progress_callback:
                    progress_callback(100, "合并导出完成")
                
                exported_files.append(filepath)
                logger.info(f"批量合并导出成功: {filepath}")
            
            else:
                # 分开导出为多个文件
                total = len(tables_list)
                for i, table_info in enumerate(tables_list):
                    df = table_info['df']
                    column = table_info['column']
                    value = table_info['value']
                    count = table_info['count']
                    
                    filepath = self.export_single_table(df, column, value, count)
                    if filepath:
                        exported_files.append(filepath)
                    
                    if progress_callback:
                        progress = int((i + 1) / total * 100)
                        progress_callback(progress, f"正在导出 {i+1}/{total}...")
                
                if progress_callback:
                    progress_callback(100, "批量导出完成")
            
            return exported_files
        
        except Exception as e:
            logger.error(f"批量导出失败: {e}")
            if progress_callback:
                progress_callback(0, f"导出失败: {str(e)}")
            return []
    
    def export_summary_stats(self, column_name: str, df_stats: pd.DataFrame, 
                           progress_callback: Callable = None) -> str:
        """
        导出统计结果表
        :param column_name: 列名
        :param df_stats: 统计结果 DataFrame
        :param progress_callback: 进度回调函数
        :return: 导出文件路径
        """
        if df_stats.empty:
            logger.warning("没有统计数据可导出")
            return ""
        
        try:
            timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
            filename = f"统计结果_{column_name}_{timestamp}"
            filepath = os.path.join(config.EXPORT_DIR, f"{filename}.xlsx")
            
            if progress_callback:
                progress_callback(50, "正在导出统计结果...")
            
            df_stats.to_excel(filepath, index=False, engine='openpyxl')
            
            if progress_callback:
                progress_callback(100, "导出完成")
            
            logger.info(f"统计结果导出成功: {filepath}")
            return filepath
        
        except Exception as e:
            logger.error(f"导出统计结果失败: {e}")
            if progress_callback:
                progress_callback(0, f"导出失败: {str(e)}")
            return ""
