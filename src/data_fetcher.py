"""
数据获取模块 - Data Fetcher Module

从Kenneth French Data Library获取Fama-French三因子数据和25个投资组合数据。
支持数据缓存机制，避免重复下载。

主要功能：
1. 获取三因子数据（Mkt-RF, SMB, HML, RF）
2. 获取25个Size×BE/ME投资组合的月度收益率
3. 数据缓存与自动更新
4. 数据验证与质量检查
"""

import pandas as pd
import numpy as np
import pandas_datareader as pdr
from pathlib import Path
from datetime import datetime, timedelta
import pickle
import warnings
warnings.filterwarnings('ignore')

from . import config


class FrenchDataFetcher:
    """
    Kenneth French数据获取器
    
    负责从French Data Library下载和缓存Fama-French因子数据。
    """
    
    def __init__(self, start_date=None, end_date=None, use_cache=True):
        """
        初始化数据获取器
        
        Parameters:
        -----------
        start_date : str, optional
            开始日期，格式：YYYY-MM-DD，默认使用config中的设置
        end_date : str, optional
            结束日期，格式：YYYY-MM-DD，默认使用config中的设置
        use_cache : bool, default True
            是否使用数据缓存
        """
        self.start_date = start_date or config.START_DATE
        self.end_date = end_date or config.END_DATE
        self.use_cache = use_cache and config.ENABLE_CACHE
        
        # 确保数据目录存在
        config.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        config.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        
        print(f"数据获取器初始化完成")
        print(f"时间范围: {self.start_date} 至 {self.end_date}")
        print(f"缓存模式: {'启用' if self.use_cache else '禁用'}")
    
    
    def _get_cache_path(self, dataset_name):
        """
        获取缓存文件路径
        
        Parameters:
        -----------
        dataset_name : str
            数据集名称
            
        Returns:
        --------
        Path : 缓存文件路径
        """
        filename = f"{dataset_name}_{self.start_date}_{self.end_date}.pkl"
        return config.RAW_DATA_DIR / filename
    
    
    def _is_cache_valid(self, cache_path):
        """
        检查缓存是否有效（未过期）
        
        Parameters:
        -----------
        cache_path : Path
            缓存文件路径
            
        Returns:
        --------
        bool : 缓存是否有效
        """
        if not cache_path.exists():
            return False
        
        # 检查缓存文件的修改时间
        cache_time = datetime.fromtimestamp(cache_path.stat().st_mtime)
        expiry_time = datetime.now() - timedelta(days=config.CACHE_EXPIRY_DAYS)
        
        return cache_time > expiry_time
    
    
    def _save_cache(self, data, cache_path):
        """
        保存数据到缓存
        
        Parameters:
        -----------
        data : pd.DataFrame
            要缓存的数据
        cache_path : Path
            缓存文件路径
        """
        with open(cache_path, 'wb') as f:
            pickle.dump(data, f)
        print(f"✓ 数据已缓存至: {cache_path.name}")
    
    
    def _load_cache(self, cache_path):
        """
        从缓存加载数据
        
        Parameters:
        -----------
        cache_path : Path
            缓存文件路径
            
        Returns:
        --------
        pd.DataFrame : 缓存的数据
        """
        with open(cache_path, 'rb') as f:
            data = pickle.load(f)
        print(f"✓ 从缓存加载数据: {cache_path.name}")
        return data
    
    
    def fetch_french_factors(self):
        """
        获取Fama-French三因子数据（月度）
        
        包含以下列：
        - Mkt-RF: 市场超额收益率
        - SMB: 小市值效应因子
        - HML: 价值效应因子
        - RF: 无风险利率
        
        Returns:
        --------
        pd.DataFrame : 三因子数据，索引为日期
        """
        cache_path = self._get_cache_path("french_factors")
        
        # 尝试从缓存加载
        if self.use_cache and self._is_cache_valid(cache_path):
            return self._load_cache(cache_path)
        
        print(f"\n正在从French Data Library获取三因子数据...")
        print(f"数据集: {config.FRENCH_FACTORS_DATASET}")
        
        try:
            # 使用pandas_datareader获取数据
            # 注意：pandas_datareader会返回一个字典，键为不同的频率
            data_dict = pdr.DataReader(
                config.FRENCH_FACTORS_DATASET,
                'famafrench',
                start=self.start_date,
                end=self.end_date
            )
            
            # 获取月度数据（索引为0）
            factors_df = data_dict[0]
            
            # 数据验证
            print(f"✓ 成功获取数据")
            print(f"  - 时间范围: {factors_df.index[0]} 至 {factors_df.index[-1]}")
            print(f"  - 数据点数: {len(factors_df)}")
            print(f"  - 列名: {list(factors_df.columns)}")
            
            # 检查必需的列是否存在
            required_cols = ['Mkt-RF', 'SMB', 'HML', 'RF']
            missing_cols = [col for col in required_cols if col not in factors_df.columns]
            if missing_cols:
                raise ValueError(f"缺少必需的列: {missing_cols}")
            
            # 转换为百分比形式（French数据通常以百分比形式存储，但我们统一转换）
            # 注意：French数据库中的数据已经是百分比形式（例如5.5表示5.5%）
            # 我们保持原样，后续分析时注意单位
            
            # 保存到缓存
            if self.use_cache:
                self._save_cache(factors_df, cache_path)
            
            # 同时保存为CSV以便查看
            csv_path = config.RAW_DATA_DIR / f"french_factors_{self.start_date}_{self.end_date}.csv"
            factors_df.to_csv(csv_path)
            print(f"✓ 数据已保存至: {csv_path.name}")
            
            return factors_df
            
        except Exception as e:
            print(f"✗ 获取数据失败: {str(e)}")
            print(f"请检查网络连接和数据集名称")
            raise
    
    
    def fetch_25_portfolios(self):
        """
        获取25个Size×BE/ME投资组合的月度收益率
        
        这是5×5的投资组合矩阵：
        - 横轴：账面市值比（BE/ME）五分位（Low, 2, 3, 4, High）
        - 纵轴：市值（Size）五分位（Small, 2, 3, 4, Big）
        
        Returns:
        --------
        pd.DataFrame : 25个投资组合的收益率，索引为日期
        """
        cache_path = self._get_cache_path("25_portfolios")
        
        # 尝试从缓存加载
        if self.use_cache and self._is_cache_valid(cache_path):
            return self._load_cache(cache_path)
        
        print(f"\n正在从French Data Library获取25个投资组合数据...")
        print(f"数据集: {config.FRENCH_25_PORTFOLIOS_DATASET}")
        
        try:
            # 使用pandas_datareader获取数据
            data_dict = pdr.DataReader(
                config.FRENCH_25_PORTFOLIOS_DATASET,
                'famafrench',
                start=self.start_date,
                end=self.end_date
            )
            
            # 获取月度数据（通常是第一个键，包含Value-Weighted Returns）
            portfolios_df = data_dict[0]
            
            # 数据验证
            print(f"✓ 成功获取数据")
            print(f"  - 时间范围: {portfolios_df.index[0]} 至 {portfolios_df.index[-1]}")
            print(f"  - 数据点数: {len(portfolios_df)}")
            print(f"  - 投资组合数量: {len(portfolios_df.columns)}")
            
            # 检查是否有25列
            if len(portfolios_df.columns) != 25:
                warnings.warn(f"预期25个投资组合，实际获取{len(portfolios_df.columns)}个")
            
            # 保存到缓存
            if self.use_cache:
                self._save_cache(portfolios_df, cache_path)
            
            # 同时保存为CSV
            csv_path = config.RAW_DATA_DIR / f"25_portfolios_{self.start_date}_{self.end_date}.csv"
            portfolios_df.to_csv(csv_path)
            print(f"✓ 数据已保存至: {csv_path.name}")
            
            return portfolios_df
            
        except Exception as e:
            print(f"✗ 获取数据失败: {str(e)}")
            print(f"请检查网络连接和数据集名称")
            raise
    
    
    def fetch_all_data(self):
        """
        一次性获取所有需要的数据
        
        Returns:
        --------
        dict : 包含'factors'和'portfolios'两个键的字典
        """
        print("=" * 70)
        print("开始获取Fama-French数据")
        print("=" * 70)
        
        # 获取三因子数据
        factors = self.fetch_french_factors()
        
        # 获取25个投资组合数据
        portfolios = self.fetch_25_portfolios()
        
        print("\n" + "=" * 70)
        print("数据获取完成！")
        print("=" * 70)
        
        return {
            'factors': factors,
            'portfolios': portfolios
        }


def validate_data_quality(factors_df, portfolios_df):
    """
    验证数据质量
    
    检查：
    1. 缺失值
    2. 异常值
    3. 时间对齐
    4. 数据范围合理性
    
    Parameters:
    -----------
    factors_df : pd.DataFrame
        三因子数据
    portfolios_df : pd.DataFrame
        25个投资组合数据
    """
    print("\n" + "=" * 70)
    print("数据质量检查")
    print("=" * 70)
    
    # 1. 检查缺失值
    print("\n【缺失值检查】")
    factors_missing = factors_df.isnull().sum()
    portfolios_missing = portfolios_df.isnull().sum()
    
    print(f"三因子数据缺失值:")
    if factors_missing.sum() == 0:
        print("  ✓ 无缺失值")
    else:
        print(factors_missing[factors_missing > 0])
    
    print(f"\n投资组合数据缺失值:")
    if portfolios_missing.sum() == 0:
        print("  ✓ 无缺失值")
    else:
        print(f"  总计: {portfolios_missing.sum()} 个缺失值")
        if portfolios_missing.sum() > 0:
            print(f"  受影响的列数: {(portfolios_missing > 0).sum()}")
    
    # 2. 时间对齐检查
    print("\n【时间对齐检查】")
    factors_dates = set(factors_df.index)
    portfolios_dates = set(portfolios_df.index)
    
    common_dates = factors_dates & portfolios_dates
    print(f"  - 三因子数据时间点: {len(factors_dates)}")
    print(f"  - 投资组合数据时间点: {len(portfolios_dates)}")
    print(f"  - 共同时间点: {len(common_dates)}")
    
    if len(common_dates) < min(len(factors_dates), len(portfolios_dates)):
        print(f"  ⚠ 注意：存在时间不对齐，需要在数据处理阶段对齐")
    else:
        print(f"  ✓ 时间完全对齐")
    
    # 3. 数据范围检查
    print("\n【数据统计摘要】")
    print("\n三因子数据:")
    print(factors_df.describe())
    
    print("\n投资组合数据（前5列）:")
    print(portfolios_df.iloc[:, :5].describe())
    
    # 4. 异常值检查（简单检查是否有极端值）
    print("\n【异常值检查】")
    
    # 检查是否有超过±50%的月度收益率（可能是数据错误）
    extreme_threshold = 50  # 50%
    
    factors_extreme = (factors_df[['Mkt-RF', 'SMB', 'HML']].abs() > extreme_threshold).sum()
    portfolios_extreme = (portfolios_df.abs() > extreme_threshold).sum().sum()
    
    if factors_extreme.sum() > 0:
        print(f"  ⚠ 三因子数据中发现 {factors_extreme.sum()} 个极端值（>±{extreme_threshold}%）")
        print(factors_extreme[factors_extreme > 0])
    else:
        print(f"  ✓ 三因子数据无极端值（>±{extreme_threshold}%）")
    
    if portfolios_extreme > 0:
        print(f"  ⚠ 投资组合数据中发现 {portfolios_extreme} 个极端值（>±{extreme_threshold}%）")
    else:
        print(f"  ✓ 投资组合数据无极端值（>±{extreme_threshold}%）")
    
    print("\n" + "=" * 70)
    print("数据质量检查完成")
    print("=" * 70)


def quick_summary(factors_df, portfolios_df):
    """
    快速数据摘要
    
    Parameters:
    -----------
    factors_df : pd.DataFrame
        三因子数据
    portfolios_df : pd.DataFrame
        25个投资组合数据
    """
    print("\n" + "=" * 70)
    print("数据摘要")
    print("=" * 70)
    
    print(f"\n时间范围: {factors_df.index[0]} 至 {factors_df.index[-1]}")
    print(f"月度数据点数: {len(factors_df)}")
    print(f"年数: {len(factors_df) / 12:.1f} 年")
    
    print(f"\n三因子数据形状: {factors_df.shape}")
    print(f"投资组合数据形状: {portfolios_df.shape}")
    
    print(f"\n三因子列名: {list(factors_df.columns)}")
    print(f"投资组合列名（前5个）: {list(portfolios_df.columns[:5])}")
    
    print("\n" + "=" * 70)


# 便捷函数
def fetch_data(start_date=None, end_date=None, use_cache=True):
    """
    便捷函数：一键获取所有数据
    
    Parameters:
    -----------
    start_date : str, optional
        开始日期
    end_date : str, optional
        结束日期
    use_cache : bool, default True
        是否使用缓存
        
    Returns:
    --------
    dict : 包含'factors'和'portfolios'的字典
    """
    fetcher = FrenchDataFetcher(start_date, end_date, use_cache)
    return fetcher.fetch_all_data()


if __name__ == "__main__":
    # 测试代码
    print("测试数据获取模块...")
    
    # 使用配置中的默认日期
    data = fetch_data()
    
    # 数据质量检查
    validate_data_quality(data['factors'], data['portfolios'])
    
    # 快速摘要
    quick_summary(data['factors'], data['portfolios'])
