"""
统计分析模块 - SQL 统计查询引擎
支持单列统计、多列组合统计、明细提取
"""

import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
import config
from core.db_manager import DatabaseManager


class DataAnalyzer:
    """数据统计分析器"""

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def single_column_stats(self, column_name: str) -> pd.DataFrame:
        """
        单列统计排序 - 统计每个唯一值出现的行数
        :param column_name: 列名
        :return: DataFrame (值内容, 出现次数)，按出现次数降序排列
        """
        sql = '''
            SELECT 
                dc.column_value as value,
                COUNT(DISTINCT rd.id) as cnt
            FROM data_columns dc
            JOIN raw_data rd ON dc.row_id = rd.id
            WHERE dc.column_name = ? AND rd.is_valid = 1
            GROUP BY dc.column_value
            HAVING COUNT(DISTINCT rd.id) >= 2
            ORDER BY cnt DESC
        '''
        
        self.db_manager.cursor.execute(sql, (column_name,))
        rows = self.db_manager.cursor.fetchall()
        
        df = pd.DataFrame(rows, columns=[column_name, 'cnt'])
        return df
    
    def multi_column_stats(self, column_names: List[str]) -> pd.DataFrame:
        """
        多列组合统计排序 - 统计完全相同的组合出现的次数
        :param column_names: 列名列表
        :return: DataFrame (列值组合, 出现次数)，按出现次数降序排列
        """
        if len(column_names) < 2:
            return self.single_column_stats(column_names[0])
        
        # 构建列选择和分组
        col_select = []
        col_group = []
        
        for i, col in enumerate(column_names):
            col_select.append(f'''
                (SELECT dc{i}.column_value 
                 FROM data_columns dc{i} 
                 WHERE dc{i}.row_id = rd.id 
                   AND dc{i}.column_name = '{col}') as `{col}`
            ''')
            col_group.append(f'`{col}`')
        
        select_str = ', '.join(col_select)
        group_str = ', '.join(col_group)
        
        sql = f'''
            SELECT 
                {select_str},
                COUNT(DISTINCT rd.id) as cnt
            FROM raw_data rd
            WHERE rd.is_valid = 1
            GROUP BY {group_str}
            HAVING COUNT(DISTINCT rd.id) >= 2
            ORDER BY cnt DESC
        '''
        
        self.db_manager.cursor.execute(sql)
        rows = self.db_manager.cursor.fetchall()
        
        columns = column_names + ['cnt']
        df = pd.DataFrame(rows, columns=columns)
        return df
    
    def extract_details(self, column_name: str, value: str) -> pd.DataFrame:
        """
        提取明细行 - 获取该列等于该值的所有原始行（含有效无效）
        :param column_name: 列名
        :param value: 值
        :return: DataFrame，包含原始所有列和状态标记
        """
        logger.info(f"extract_details: column_name={column_name}, value={value}")
        
        sql = '''
            SELECT 
                rd.id,
                rd.row_index,
                rd.is_valid,
                CASE WHEN rd.is_valid = 1 THEN '有效' ELSE '无效' END as 状态标记,
                rd.raw_json
            FROM raw_data rd
            JOIN data_columns dc ON rd.id = dc.row_id
            WHERE dc.column_name = ? AND dc.column_value = ?
            ORDER BY rd.is_valid DESC, rd.id ASC
        '''
        
        self.db_manager.cursor.execute(sql, (column_name, value))
        rows = self.db_manager.cursor.fetchall()
        
        logger.info(f"extract_details: 查询返回 {len(rows)} 条记录")
        
        # 获取所有列名
        all_columns = self.db_manager.get_column_names()
        logger.info(f"extract_details: 所有列名: {all_columns}")
        
        # 构建完整数据
        full_data = []
        for row in rows:
            row_id, row_index, is_valid, status, raw_json = row
            row_data = self.db_manager.get_row_data(row_id)
            row_data['状态标记'] = status
            full_data.append(row_data)
        
        logger.info(f"extract_details: 构建了 {len(full_data)} 条完整数据")
        
        if not full_data:
            logger.warning("extract_details: 返回空 DataFrame")
            return pd.DataFrame()
        
        # 确保状态标记在最后一列
        df = pd.DataFrame(full_data)
        logger.info(f"extract_details: DataFrame 形状: {df.shape}, 列: {df.columns.tolist()}")
        
        if '状态标记' in df.columns:
            cols = [c for c in df.columns if c != '状态标记'] + ['状态标记']
            df = df[cols]
        
        return df
    
    def extract_combo_details(self, columns: List[str], values: List[str]) -> pd.DataFrame:
        """
        提取组合明细行 - 获取多列组合条件下的所有原始行
        :param columns: 列名列表
        :param values: 值列表（与列名对应）
        :return: DataFrame，包含原始所有列和状态标记
        """
        if len(columns) != len(values):
            logger.error("列数与值数不匹配")
            return pd.DataFrame()
        
        # 构建条件
        conditions_sql = []
        params = []
        
        for i, (col, val) in enumerate(zip(columns, values)):
            conditions_sql.append(f'''
                EXISTS (SELECT 1 FROM data_columns dc{i} 
                        WHERE dc{i}.row_id = rd.id 
                          AND dc{i}.column_name = ? 
                          AND dc{i}.column_value = ?)
            ''')
            params.extend([col, val])
        
        conditions_str = ' AND '.join(conditions_sql)
        
        sql = f'''
            SELECT 
                rd.id,
                rd.row_index,
                rd.is_valid,
                CASE WHEN rd.is_valid = 1 THEN '有效' ELSE '无效' END as 状态标记,
                rd.raw_json
            FROM raw_data rd
            WHERE rd.is_valid = 1 AND {conditions_str}
            ORDER BY rd.is_valid DESC, rd.id ASC
        '''
        
        self.db_manager.cursor.execute(sql, params)
        rows = self.db_manager.cursor.fetchall()
        
        # 构建完整数据
        full_data = []
        for row in rows:
            row_id, row_index, is_valid, status, raw_json = row
            row_data = self.db_manager.get_row_data(row_id)
            row_data['状态标记'] = status
            full_data.append(row_data)
        
        if not full_data:
            return pd.DataFrame()
        
        # 确保状态标记在最后一列
        df = pd.DataFrame(full_data)
        if '状态标记' in df.columns:
            cols = [c for c in df.columns if c != '状态标记'] + ['状态标记']
            df = df[cols]
        
        return df
    
    def get_column_names(self) -> List[str]:
        """获取所有列名"""
        return self.db_manager.get_column_names()
    
    def get_total_stats(self) -> Dict[str, int]:
        """获取总体统计"""
        return self.db_manager.get_total_stats()
    
    def get_column_stats(self, column_name: str, value: str) -> Dict[str, int]:
        """
        获取某个值的统计信息
        :param column_name: 列名
        :param value: 值
        :return: {'total': 总数, 'valid': 有效数, 'invalid': 无效数}
        """
        sql = '''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN rd.is_valid = 1 THEN 1 ELSE 0 END) as valid,
                SUM(CASE WHEN rd.is_valid = 0 THEN 1 ELSE 0 END) as invalid
            FROM raw_data rd
            JOIN data_columns dc ON rd.id = dc.row_id
            WHERE dc.column_name = ? AND dc.column_value = ?
        '''
        
        self.db_manager.cursor.execute(sql, (column_name, value))
        row = self.db_manager.cursor.fetchone()
        
        if row:
            return {'total': row[0], 'valid': row[1], 'invalid': row[2]}
        return {'total': 0, 'valid': 0, 'invalid': 0}
    
    def get_combo_stats(self, columns: List[str], values: List[str]) -> Dict[str, int]:
        """
        获取组合条件的统计信息
        :param columns: 列名列表
        :param values: 值列表
        :return: {'total': 总数, 'valid': 有效数, 'invalid': 无效数}
        """
        if len(columns) != len(values):
            return {'total': 0, 'valid': 0, 'invalid': 0}
        
        conditions_sql = []
        params = []
        
        for i, (col, val) in enumerate(zip(columns, values)):
            conditions_sql.append(f'''
                EXISTS (SELECT 1 FROM data_columns dc{i} 
                        WHERE dc{i}.row_id = rd.id 
                          AND dc{i}.column_name = ? 
                          AND dc{i}.column_value = ?)
            ''')
            params.extend([col, val])
        
        conditions_str = ' AND '.join(conditions_sql)
        
        sql = f'''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN rd.is_valid = 1 THEN 1 ELSE 0 END) as valid,
                SUM(CASE WHEN rd.is_valid = 0 THEN 1 ELSE 0 END) as invalid
            FROM raw_data rd
            WHERE {conditions_str}
        '''
        
        self.db_manager.cursor.execute(sql, params)
        row = self.db_manager.cursor.fetchone()
        
        if row:
            return {'total': row[0], 'valid': row[1], 'invalid': row[2]}
        return {'total': 0, 'valid': 0, 'invalid': 0}
