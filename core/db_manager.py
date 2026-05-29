"""
数据库管理模块 - SQLite 单表设计
支持动态列存储、批次管理、索引优化
每一行作为一条独立记录存储
"""

import sqlite3
import os
import json
from typing import List, Dict, Any, Optional, Tuple
import config
from loguru import logger


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or config.DATABASE_PATH
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        self.conn = None
        self.cursor = None
        self._connect()
        self._init_tables()

    def _connect(self):
        """建立数据库连接"""
        try:
            self.conn = sqlite3.connect(
                self.db_path,
                timeout=config.DATABASE_TIMEOUT,
                check_same_thread=False
            )
            self.conn.execute('PRAGMA journal_mode=WAL')
            self.conn.execute('PRAGMA cache_size=-200000')  # ~200MB cache
            self.conn.execute('PRAGMA synchronous=NORMAL')
            self.cursor = self.conn.cursor()
            logger.info(f"数据库连接成功: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"数据库连接失败: {e}")
            raise

    def _init_tables(self):
        """初始化数据库表结构"""
        # 主数据表 - 单表存储所有导入数据，每行作为一条记录
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS raw_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_index INTEGER NOT NULL,
                import_batch TEXT NOT NULL,
                is_valid INTEGER DEFAULT 1,
                raw_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 动态列数据表 - 存储各列的值
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_columns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_id INTEGER NOT NULL,
                column_name TEXT NOT NULL,
                column_value TEXT,
                FOREIGN KEY (row_id) REFERENCES raw_data(id) ON DELETE CASCADE
            )
        ''')

        # 批次信息表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS import_batches (
                batch_id TEXT PRIMARY KEY,
                file_name TEXT NOT NULL,
                file_size INTEGER,
                total_rows INTEGER DEFAULT 0,
                valid_rows INTEGER DEFAULT 0,
                invalid_rows INTEGER DEFAULT 0,
                import_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                description TEXT
            )
        ''')

        # 列信息表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS column_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                column_name TEXT UNIQUE NOT NULL,
                data_type TEXT DEFAULT 'text',
                total_count INTEGER DEFAULT 0,
                valid_count INTEGER DEFAULT 0,
                invalid_count INTEGER DEFAULT 0,
                first_batch TEXT,
                last_batch TEXT
            )
        ''')

        # 创建索引
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_data_row_id ON data_columns(row_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_data_column_name ON data_columns(column_name)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_data_column_value ON data_columns(column_name, column_value)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_is_valid ON raw_data(is_valid)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_batch ON raw_data(import_batch)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_row_index ON raw_data(row_index)')

        self.conn.commit()
        logger.info("数据库表结构初始化完成")

    def get_next_batch_id(self) -> str:
        """生成下一个批次号"""
        import uuid
        return str(uuid.uuid4())[:8] + '_' + str(int(os.times()[4]))

    def insert_batch_record(self, batch_id: str, file_name: str, file_size: int, 
                          total_rows: int = 0, valid_rows: int = 0, 
                          invalid_rows: int = 0, description: str = ""):
        """插入批次记录"""
        self.cursor.execute('''
            INSERT OR REPLACE INTO import_batches 
            (batch_id, file_name, file_size, total_rows, valid_rows, invalid_rows, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (batch_id, file_name, file_size, total_rows, valid_rows, invalid_rows, description))
        self.conn.commit()

    def update_batch_record(self, batch_id: str, **kwargs):
        """更新批次记录"""
        if not kwargs:
            return
        
        set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
        sql = f"UPDATE import_batches SET {set_clause} WHERE batch_id = ?"
        params = list(kwargs.values()) + [batch_id]
        self.cursor.execute(sql, params)
        self.conn.commit()

    def get_batch_info(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """获取批次信息"""
        self.cursor.execute('SELECT * FROM import_batches WHERE batch_id = ?', (batch_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None

    def get_all_batches(self) -> List[Dict[str, Any]]:
        """获取所有批次列表"""
        self.cursor.execute('SELECT * FROM import_batches ORDER BY import_time DESC')
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]

    def delete_batch(self, batch_id: str):
        """删除批次及其数据"""
        # 删除批次数据（通过外键级联删除 data_columns）
        self.cursor.execute('DELETE FROM raw_data WHERE import_batch = ?', (batch_id,))
        
        # 更新列信息
        self.cursor.execute('''
            UPDATE column_info 
            SET total_count = (
                SELECT COUNT(*) FROM data_columns WHERE column_name = column_info.column_name
            ),
            valid_count = (
                SELECT COUNT(dc.id) FROM data_columns dc 
                JOIN raw_data rd ON dc.row_id = rd.id 
                WHERE dc.column_name = column_info.column_name AND rd.is_valid = 1
            ),
            invalid_count = (
                SELECT COUNT(dc.id) FROM data_columns dc 
                JOIN raw_data rd ON dc.row_id = rd.id 
                WHERE dc.column_name = column_info.column_name AND rd.is_valid = 0
            )
            WHERE EXISTS (
                SELECT 1 FROM data_columns WHERE column_name = column_info.column_name
            )
        ''')
        
        # 删除无数据的列信息
        self.cursor.execute('''
            DELETE FROM column_info 
            WHERE NOT EXISTS (SELECT 1 FROM data_columns WHERE column_name = column_info.column_name)
        ''')
        
        # 删除批次记录
        self.cursor.execute('DELETE FROM import_batches WHERE batch_id = ?', (batch_id,))
        
        self.conn.commit()
        logger.info(f"批次 {batch_id} 已删除")

    def insert_raw_data_row(self, row_index: int, batch_id: str, is_valid: int, 
                           raw_json: str, columns_data: List[Tuple[str, str]]) -> int:
        """插入一行数据及其所有列"""
        # 插入主表记录
        self.cursor.execute('''
            INSERT INTO raw_data (row_index, import_batch, is_valid, raw_json)
            VALUES (?, ?, ?, ?)
        ''', (row_index, batch_id, is_valid, raw_json))
        
        row_id = self.cursor.lastrowid
        
        # 插入列数据
        for column_name, column_value in columns_data:
            self.cursor.execute('''
                INSERT INTO data_columns (row_id, column_name, column_value)
                VALUES (?, ?, ?)
            ''', (row_id, column_name, column_value))
        
        return row_id

    def insert_raw_data_batch(self, rows_data: List[Dict[str, Any]]):
        """批量插入多行数据（优化版）"""
        if not rows_data:
            return
        
        try:
            # 关闭自动提交，提升性能
            self.conn.execute('BEGIN TRANSACTION')
            
            # 批量插入 raw_data
            raw_data_values = []
            columns_data_values = []
            
            for row_data in rows_data:
                raw_data_values.append((
                    row_data['row_index'],
                    row_data['import_batch'],
                    row_data['is_valid'],
                    row_data['raw_json']
                ))
            
            # 使用 executemany 批量插入 raw_data
            self.cursor.executemany('''
                INSERT INTO raw_data (row_index, import_batch, is_valid, raw_json)
                VALUES (?, ?, ?, ?)
            ''', raw_data_values)
            
            # 获取插入的行ID并批量插入 data_columns
            # 获取第一个插入的ID
            first_id = self.cursor.lastrowid
            row_idx = 0
            for row_data in rows_data:
                current_row_id = first_id + row_idx
                for column_name, column_value in row_data['columns']:
                    columns_data_values.append((current_row_id, column_name, column_value))
                row_idx += 1
            
            # 批量插入 data_columns
            self.cursor.executemany('''
                INSERT INTO data_columns (row_id, column_name, column_value)
                VALUES (?, ?, ?)
            ''', columns_data_values)
            
            self.conn.commit()
            logger.debug(f"批量插入成功: {len(rows_data)} 行")
            
        except sqlite3.Error as e:
            self.conn.rollback()
            logger.error(f"批量插入失败: {e}")
            raise

    def get_column_names(self, batch_id: str = None) -> List[str]:
        """获取列名列表"""
        if batch_id:
            sql = '''
                SELECT DISTINCT dc.column_name 
                FROM data_columns dc
                JOIN raw_data rd ON dc.row_id = rd.id
                WHERE rd.import_batch = ?
                ORDER BY dc.column_name
            '''
            params = (batch_id,)
        else:
            sql = 'SELECT DISTINCT column_name FROM data_columns ORDER BY column_name'
            params = ()
        
        self.cursor.execute(sql, params)
        return [row[0] for row in self.cursor.fetchall()]

    def get_column_info(self, column_name: str) -> Optional[Dict[str, Any]]:
        """获取列详细信息"""
        self.cursor.execute('SELECT * FROM column_info WHERE column_name = ?', (column_name,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None

    def update_column_info(self, column_name: str, batch_id: str):
        """更新列信息"""
        # 统计该列数据
        self.cursor.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN rd.is_valid = 1 THEN 1 ELSE 0 END) as valid,
                SUM(CASE WHEN rd.is_valid = 0 THEN 1 ELSE 0 END) as invalid
            FROM data_columns dc
            JOIN raw_data rd ON dc.row_id = rd.id
            WHERE dc.column_name = ?
        ''', (column_name,))
        
        row = self.cursor.fetchone()
        total, valid, invalid = row
        
        # 获取现有列信息
        existing = self.get_column_info(column_name)
        
        if existing:
            first_batch = existing['first_batch']
            last_batch = batch_id
        else:
            first_batch = batch_id
            last_batch = batch_id
        
        self.cursor.execute('''
            INSERT OR REPLACE INTO column_info
            (column_name, total_count, valid_count, invalid_count, first_batch, last_batch)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (column_name, total, valid, invalid, first_batch, last_batch))
        
        self.conn.commit()

    def analyze_duplicates_single(self, column_name: str, top_n: int = 100) -> List[Dict[str, Any]]:
        """单维度重复统计"""
        sql = '''
            SELECT 
                dc.column_value as value,
                COUNT(DISTINCT rd.id) as count,
                ROUND(COUNT(DISTINCT rd.id) * 100.0 / (
                    SELECT COUNT(DISTINCT rd2.id) FROM raw_data rd2 
                    JOIN data_columns dc2 ON rd2.id = dc2.row_id 
                    WHERE dc2.column_name = ? AND rd2.is_valid = 1
                ), 2) as percentage
            FROM data_columns dc
            JOIN raw_data rd ON dc.row_id = rd.id
            WHERE dc.column_name = ? AND rd.is_valid = 1
            GROUP BY dc.column_value
            HAVING COUNT(DISTINCT rd.id) > 1
            ORDER BY count DESC
            LIMIT ?
        '''
        
        self.cursor.execute(sql, (column_name, column_name, top_n))
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        
        results = []
        for idx, row in enumerate(rows, 1):
            result = dict(zip(columns, row))
            result['rank'] = idx
            results.append(result)
        
        return results

    def analyze_duplicates_multi(self, column_names: List[str], top_n: int = 100) -> List[Dict[str, Any]]:
        """多维度组合重复统计"""
        if len(column_names) < 2:
            return self.analyze_duplicates_single(column_names[0], top_n)
        
        # 构建子查询获取多列值
        subqueries = []
        for col in column_names:
            subqueries.append(f'''
                (SELECT dc{column_names.index(col)}.column_value 
                 FROM data_columns dc{column_names.index(col)} 
                 WHERE dc{column_names.index(col)}.row_id = rd.id 
                   AND dc{column_names.index(col)}.column_name = '{col}') as `{col}`
            ''')
        
        subquery_str = ', '.join(subqueries)
        
        sql = f'''
            SELECT 
                {subquery_str},
                COUNT(DISTINCT rd.id) as count,
                ROUND(COUNT(DISTINCT rd.id) * 100.0 / (
                    SELECT COUNT(DISTINCT rd2.id) FROM raw_data rd2 WHERE rd2.is_valid = 1
                ), 2) as percentage
            FROM raw_data rd
            WHERE rd.is_valid = 1
            GROUP BY {subquery_str}
            HAVING COUNT(DISTINCT rd.id) > 1
            ORDER BY count DESC
            LIMIT ?
        '''
        
        self.cursor.execute(sql, (top_n,))
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        
        results = []
        for idx, row in enumerate(rows, 1):
            result = dict(zip(columns, row))
            result['rank'] = idx
            results.append(result)
        
        return results

    def get_details(self, column_name: str, value: str, page: int = 1, page_size: int = 100) -> Tuple[List[Dict[str, Any]], int]:
        """获取重复项详细信息（分页）"""
        offset = (page - 1) * page_size
        
        # 获取总行数
        self.cursor.execute('''
            SELECT COUNT(DISTINCT rd.id) 
            FROM raw_data rd
            JOIN data_columns dc ON rd.id = dc.row_id
            WHERE dc.column_name = ? AND dc.column_value = ? AND rd.is_valid = 1
        ''', (column_name, value))
        total = self.cursor.fetchone()[0]
        
        # 获取数据（只获取 raw_data 的记录）
        self.cursor.execute('''
            SELECT rd.id, rd.row_index, rd.import_batch, rd.raw_json, rd.created_at
            FROM raw_data rd
            JOIN data_columns dc ON rd.id = dc.row_id
            WHERE dc.column_name = ? AND dc.column_value = ? AND rd.is_valid = 1
            ORDER BY rd.row_index
            LIMIT ? OFFSET ?
        ''', (column_name, value, page_size, offset))
        
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows], total

    def get_details_multi(self, conditions: List[Tuple[str, str]], 
                         page: int = 1, page_size: int = 100) -> Tuple[List[Dict[str, Any]], int]:
        """多维度条件查询详情"""
        offset = (page - 1) * page_size
        
        # 构建条件
        conditions_sql = []
        values = []
        for i, (col, val) in enumerate(conditions):
            conditions_sql.append(f'''
                EXISTS (SELECT 1 FROM data_columns dc{i} 
                        WHERE dc{i}.row_id = rd.id 
                          AND dc{i}.column_name = ? 
                          AND dc{i}.column_value = ?)
            ''')
            values.extend([col, val])
        
        conditions_str = ' AND '.join(conditions_sql)
        
        # 获取总行数
        sql_count = f'''
            SELECT COUNT(DISTINCT rd.id) 
            FROM raw_data rd
            WHERE rd.is_valid = 1 AND {conditions_str}
        '''
        self.cursor.execute(sql_count, values)
        total = self.cursor.fetchone()[0]
        
        # 获取数据
        sql_data = f'''
            SELECT rd.id, rd.row_index, rd.import_batch, rd.raw_json, rd.created_at
            FROM raw_data rd
            WHERE rd.is_valid = 1 AND {conditions_str}
            ORDER BY rd.row_index
            LIMIT ? OFFSET ?
        '''
        self.cursor.execute(sql_data, values + [page_size, offset])
        
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows], total

    def get_invalid_data(self, page: int = 1, page_size: int = 100) -> Tuple[List[Dict[str, Any]], int]:
        """获取无效数据（分页）"""
        offset = (page - 1) * page_size
        
        self.cursor.execute('SELECT COUNT(*) FROM raw_data WHERE is_valid = 0')
        total = self.cursor.fetchone()[0]
        
        self.cursor.execute('''
            SELECT rd.id, rd.row_index, rd.import_batch, rd.raw_json, rd.created_at
            FROM raw_data rd
            WHERE rd.is_valid = 0
            ORDER BY rd.created_at DESC
            LIMIT ? OFFSET ?
        ''', (page_size, offset))
        
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows], total

    def update_valid_status(self, record_ids: List[int], is_valid: int):
        """批量更新有效状态"""
        if not record_ids:
            return
        
        placeholders = ','.join(['?' for _ in record_ids])
        sql = f'UPDATE raw_data SET is_valid = ? WHERE id IN ({placeholders})'
        self.cursor.execute(sql, [is_valid] + record_ids)
        self.conn.commit()
        
        # 更新列统计信息
        self.cursor.execute('''
            UPDATE column_info 
            SET total_count = (
                SELECT COUNT(*) FROM data_columns WHERE column_name = column_info.column_name
            ),
            valid_count = (
                SELECT COUNT(dc.id) FROM data_columns dc 
                JOIN raw_data rd ON dc.row_id = rd.id 
                WHERE dc.column_name = column_info.column_name AND rd.is_valid = 1
            ),
            invalid_count = (
                SELECT COUNT(dc.id) FROM data_columns dc 
                JOIN raw_data rd ON dc.row_id = rd.id 
                WHERE dc.column_name = column_info.column_name AND rd.is_valid = 0
            )
        ''')
        self.conn.commit()

    def get_total_stats(self) -> Dict[str, int]:
        """获取总体统计信息"""
        self.cursor.execute('SELECT COUNT(*) FROM raw_data')
        total = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(*) FROM raw_data WHERE is_valid = 1')
        valid = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(*) FROM raw_data WHERE is_valid = 0')
        invalid = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(*) FROM import_batches')
        batches = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(DISTINCT column_name) FROM data_columns')
        columns = self.cursor.fetchone()[0]
        
        return {
            'total_records': total,
            'valid_records': valid,
            'invalid_records': invalid,
            'total_batches': batches,
            'total_columns': columns
        }

    def get_row_data(self, row_id: int) -> Dict[str, Any]:
        """获取单行完整数据"""
        # 获取主记录
        self.cursor.execute('SELECT * FROM raw_data WHERE id = ?', (row_id,))
        row = self.cursor.fetchone()
        if not row:
            return {}
        
        columns = [desc[0] for desc in self.cursor.description]
        result = dict(zip(columns, row))
        
        # 获取所有列数据
        self.cursor.execute('SELECT column_name, column_value FROM data_columns WHERE row_id = ?', (row_id,))
        col_rows = self.cursor.fetchall()
        for col_name, col_value in col_rows:
            result[col_name] = col_value
        
        return result

    def close(self):
        """关闭数据库连接"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("数据库连接已关闭")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
