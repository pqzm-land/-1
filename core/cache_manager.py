"""
本地缓存辅助管理
使用 diskcache 管理分析结果的缓存
"""

import diskcache
import pickle
import hashlib
import json
from typing import Any, Optional
import os
from datetime import datetime, timedelta
import config
from loguru import logger


class CacheManager:
    """缓存管理器"""

    def __init__(self, cache_dir: Optional[str] = None):
        """
        初始化缓存管理器

        Args:
            cache_dir: 缓存目录
        """
        self.cache_dir = cache_dir or config.CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)

        self.cache = diskcache.Cache(
            self.cache_dir,
            size_limit=config.CACHE_MAX_SIZE
        )

        logger.info(f"缓存管理器初始化完成，缓存目录: {self.cache_dir}")

    def _generate_key(self, *args, **kwargs) -> str:
        """
        生成缓存键

        Args:
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            缓存键
        """
        # 将参数转换为字符串
        key_data = {
            'args': args,
            'kwargs': kwargs
        }

        # 生成哈希
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        key_hash = hashlib.md5(key_str.encode()).hexdigest()

        return key_hash

    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存值，如果不存在返回 None
        """
        try:
            value = self.cache.get(key)

            if value is not None:
                logger.debug(f"缓存命中: {key}")
            else:
                logger.debug(f"缓存未命中: {key}")

            return value

        except Exception as e:
            logger.warning(f"获取缓存失败: {e}")
            return None

    def set(self, key: str, value: Any, expire: Optional[int] = None):
        """
        设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            expire: 过期时间（秒），None 表示永不过期
        """
        try:
            if expire:
                # diskcache 使用 expires 参数
                self.cache.set(key, value, expire=expire)
            else:
                self.cache.set(key, value)

            logger.debug(f"缓存已设置: {key}")

        except Exception as e:
            logger.warning(f"设置缓存失败: {e}")

    def delete(self, key: str):
        """
        删除缓存

        Args:
            key: 缓存键
        """
        try:
            self.cache.delete(key)
            logger.debug(f"缓存已删除: {key}")

        except Exception as e:
            logger.warning(f"删除缓存失败: {e}")

    def clear(self):
        """清空所有缓存"""
        try:
            self.cache.clear()
            logger.info("缓存已清空")

        except Exception as e:
            logger.warning(f"清空缓存失败: {e}")

    def exists(self, key: str) -> bool:
        """
        检查缓存是否存在

        Args:
            key: 缓存键

        Returns:
            是否存在
        """
        try:
            return self.cache.exists(key)

        except Exception as e:
            logger.warning(f"检查缓存存在性失败: {e}")
            return False

    def get_or_compute(self, key: str, compute_func, expire: Optional[int] = None) -> Any:
        """
        获取缓存，如果不存在则计算并缓存

        Args:
            key: 缓存键
            compute_func: 计算函数
            expire: 过期时间（秒）

        Returns:
            缓存值
        """
        # 尝试获取缓存
        value = self.get(key)

        if value is not None:
            return value

        # 计算值
        logger.debug(f"计算缓存: {key}")
        value = compute_func()

        # 缓存值
        self.set(key, value, expire)

        return value

    def cache_analysis_result(self, column_name: str, result: Any):
        """
        缓存分析结果

        Args:
            column_name: 列名
            result: 分析结果
        """
        key = f"analysis_{column_name}"
        # 默认缓存 7 天
        expire = config.CACHE_EXPIRE_DAYS * 24 * 60 * 60
        self.set(key, result, expire)

    def get_cached_analysis(self, column_name: str) -> Optional[Any]:
        """
        获取缓存的分析结果

        Args:
            column_name: 列名

        Returns:
            分析结果，如果不存在返回 None
        """
        key = f"analysis_{column_name}"
        return self.get(key)

    def cache_statistics(self, stat_type: str, results: Any):
        """
        缓存统计结果

        Args:
            stat_type: 统计类型
            results: 统计结果
        """
        key = f"statistics_{stat_type}"
        expire = config.CACHE_EXPIRE_DAYS * 24 * 60 * 60
        self.set(key, results, expire)

    def get_cached_statistics(self, stat_type: str) -> Optional[Any]:
        """
        获取缓存的统计结果

        Args:
            stat_type: 统计类型

        Returns:
            统计结果，如果不存在返回 None
        """
        key = f"statistics_{stat_type}"
        return self.get(key)

    def get_cache_stats(self) -> dict:
        """
        获取缓存统计信息

        Returns:
            缓存统计字典
        """
        try:
            return {
                'size': self.cache.volume(),
                'count': len(self.cache),
                'directory': self.cache_dir
            }

        except Exception as e:
            logger.warning(f"获取缓存统计失败: {e}")
            return {}

    def cleanup_expired(self):
        """清理过期缓存"""
        try:
            before_count = len(self.cache)
            self.cache.expire()
            after_count = len(self.cache)

            cleaned = before_count - after_count

            if cleaned > 0:
                logger.info(f"清理了 {cleaned} 个过期缓存项")

            return cleaned

        except Exception as e:
            logger.warning(f"清理过期缓存失败: {e}")
            return 0

    def close(self):
        """关闭缓存"""
        try:
            # diskcache 不需要显式关闭，但可以清理
            self.cache.close()
            logger.info("缓存管理器已关闭")

        except Exception as e:
            logger.warning(f"关闭缓存管理器失败: {e}")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
