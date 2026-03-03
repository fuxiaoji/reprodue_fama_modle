"""
数据处理模块 - Data Processor Module

负责数据清洗、预处理和对齐，包括：
1. 时间索引标准化和对齐
2. 超额收益率计算（R_it - R_ft）
3. 缺失值处理
4. 异常值检测和修正
5. 数据格式标准化
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, Optional
import warnings

from . import config


class FamaFrenchDataProcessor:
    """
    Fama-French数据处理器
    
    负责数据清洗、预处理和准备分析所需的数据格式。
    """
    
    def __init__(self, factors_df: pd.DataFrame, portfolios_df: pd.DataFrame):
        """
        初始化处理器
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            原始三因子数据
        portfolios_df : pd.DataFrame
            原始投资组合数据
        """
        self.factors_df = factors_df.copy()
        self.portfolios_df = portfolios_df.copy()
        
        # 处理后的数据
        self.factors_processed = None
        self.portfolios_excess_returns = None
        
        print(f"数据处理器初始化完成")
        print(f"原始三因子数据形状: {self.factors_df.shape}")
        print(f"原始投资组合数据形状: {self.portfolios_df.shape}")
    
    
    def standardize_index(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        标准化和对齐时间索引
        
        将索引转换为月末的DatetimeIndex，确保两个数据集时间一致。
        
        Returns:
        --------
        tuple : (factors_df_aligned, portfolios_df_aligned)
        """
        print("\n【步骤1】时间索引标准化")
        print("-" * 70)
        
        # 备份原始数据
        factors = self.factors_df.copy()
        portfolios = self.portfolios_df.copy()
        
        # 处理三因子数据索引
        if not isinstance(factors.index, pd.DatetimeIndex):
            # 如果是PeriodIndex，转换为Timestamp（月末）
            if isinstance(factors.index, pd.PeriodIndex):
                # 转换为月末的日期
                factors.index = factors.index.to_timestamp(how='end')
                print(f"✓ 三因子数据PeriodIndex已转换为DatetimeIndex（月末）")
            else:
                # 尝试转换为DatetimeIndex
                try:
                    factors.index = pd.to_datetime(factors.index)
                    print(f"✓ 三因子数据索引已转换为DatetimeIndex")
                except Exception as e:
                    print(f"✗ 转换失败: {str(e)}")
                    raise
        else:
            print(f"✓ 三因子数据已使用DatetimeIndex")
        
        # 处理投资组合数据索引
        if not isinstance(portfolios.index, pd.DatetimeIndex):
            if isinstance(portfolios.index, pd.PeriodIndex):
                portfolios.index = portfolios.index.to_timestamp(how='end')
                print(f"✓ 投资组合数据PeriodIndex已转换为DatetimeIndex（月末）")
            else:
                try:
                    portfolios.index = pd.to_datetime(portfolios.index)
                    print(f"✓ 投资组合数据索引已转换为DatetimeIndex")
                except Exception as e:
                    print(f"✗ 转换失败: {str(e)}")
                    raise
        else:
            print(f"✓ 投资组合数据已使用DatetimeIndex")
        
        # 确保索引排序
        factors = factors.sort_index()
        portfolios = portfolios.sort_index()
        
        # 获取公共时间范围
        start_date = max(factors.index.min(), portfolios.index.min())
        end_date = min(factors.index.max(), portfolios.index.max())
        
        print(f"\n时间范围对齐:")
        print(f"  原始三因子范围: {factors.index[0].date()} 至 {factors.index[-1].date()}")
        print(f"  原始投资组合范围: {portfolios.index[0].date()} 至 {portfolios.index[-1].date()}")
        print(f"  对齐后范围: {start_date.date()} 至 {end_date.date()}")
        
        # 按公共时间范围重新索引
        common_dates = factors.index.intersection(portfolios.index)
        factors = factors.loc[common_dates]
        portfolios = portfolios.loc[common_dates]
        
        print(f"\n对齐结果:")
        print(f"  三因子数据: {factors.shape[0]} 个时间点")
        print(f"  投资组合数据: {portfolios.shape[0]} 个时间点")
        
        # 验证对齐
        if factors.index.equals(portfolios.index):
            print(f"  ✓ 时间索引完全对齐")
        else:
            print(f"  ⚠ 存在时间差异，自动对齐完成")
        
        return factors, portfolios
    
    
    def calculate_excess_returns(self, factors_df: pd.DataFrame, 
                                 portfolios_df: pd.DataFrame) -> pd.DataFrame:
        """
        计算投资组合的超额收益率
        
        超额收益 = 投资组合收益率 - 无风险利率
        公式: R_it - R_ft
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            三因子数据（包含RF列）
        portfolios_df : pd.DataFrame
            投资组合总收益率
            
        Returns:
        --------
        pd.DataFrame : 超额收益率矩阵（25×T）
        """
        print("\n【步骤2】计算超额收益率")
        print("-" * 70)
        
        # 提取无风险利率列
        rf = factors_df['RF'].values
        
        print(f"✓ 提取无风险利率 (RF)")
        print(f"  RF平均值: {rf.mean():.4f}%")
        print(f"  RF范围: {rf.min():.4f}% 至 {rf.max():.4f}%")
        
        # 计算超额收益率：投资组合收益率 - 无风险利率
        # 保持索引和列名不变
        excess_returns = portfolios_df.subtract(rf, axis=0)
        
        print(f"\n✓ 超额收益率计算完成")
        print(f"  公式: R_it - R_ft")
        print(f"  形状: {excess_returns.shape}")
        print(f"  列数（投资组合）: {excess_returns.shape[1]}")
        print(f"  行数（时间点）: {excess_returns.shape[0]}")
        
        # 验证计算
        print(f"\n【验证计算】")
        print(f"  第一个时间点 (索引0):")
        print(f"    原始收益率: {portfolios_df.iloc[0, 0]:.4f}%")
        print(f"    无风险利率: {rf[0]:.4f}%")
        print(f"    超额收益率: {excess_returns.iloc[0, 0]:.4f}%")
        print(f"    验证: {portfolios_df.iloc[0, 0] - rf[0]:.4f}%")
        
        return excess_returns
    
    
    def handle_missing_values(self, df: pd.DataFrame, method: str = 'forward_fill',
                             threshold: float = 0.1) -> pd.DataFrame:
        """
        处理缺失值
        
        Parameters:
        -----------
        df : pd.DataFrame
            输入数据
        method : str, default 'forward_fill'
            处理方法：'drop', 'forward_fill', 'interpolate'
        threshold : float, default 0.1
            缺失值比例阈值（超过则删除整列）
            
        Returns:
        --------
        pd.DataFrame : 处理后的数据
        """
        print("\n【步骤3】处理缺失值")
        print("-" * 70)
        
        df = df.copy()
        
        # 检查缺失值
        missing_count = df.isnull().sum()
        missing_pct = df.isnull().sum() / len(df)
        
        if missing_count.sum() == 0:
            print(f"✓ 无缺失值")
            return df
        
        print(f"发现缺失值：")
        print(f"  总缺失数: {missing_count.sum()}")
        
        # 识别有过多缺失值的列
        cols_to_drop = missing_pct[missing_pct > threshold].index.tolist()
        if cols_to_drop:
            print(f"\n  删除缺失比例 > {threshold*100:.1f}% 的列:")
            for col in cols_to_drop:
                print(f"    - {col} ({missing_pct[col]*100:.1f}%)")
            df = df.drop(columns=cols_to_drop)
        
        # 对剩余列处理缺失值
        remaining_missing = df.isnull().sum().sum()
        if remaining_missing > 0:
            if method == 'forward_fill':
                df = df.fillna(method='ffill')
                print(f"\n  使用前向填充处理 {remaining_missing} 个缺失值")
            elif method == 'interpolate':
                df = df.interpolate(method='linear', axis=0)
                print(f"\n  使用线性插值处理 {remaining_missing} 个缺失值")
            elif method == 'drop':
                df = df.dropna()
                print(f"\n  删除包含缺失值的行，删除 {df.shape[0]} 行")
        
        print(f"\n✓ 缺失值处理完成")
        return df
    
    
    def detect_outliers(self, df: pd.DataFrame, method: str = 'iqr',
                       threshold: float = 50.0) -> Dict:
        """
        检测异常值
        
        Parameters:
        -----------
        df : pd.DataFrame
            输入数据
        method : str, default 'iqr'
            检测方法：'iqr'（四分位数）或'zscore'（标准差）
        threshold : float, default 50.0
            绝对值阈值（对于月度收益率，>50%为极端异常）
            
        Returns:
        --------
        dict : 包含异常值信息的字典
        """
        print("\n【步骤4】异常值检测")
        print("-" * 70)
        
        outliers_info = {
            'threshold_method': [],
            'iqr_method': [],
            'count': 0
        }
        
        # 方法1：绝对值阈值
        extreme_mask = (df.abs() > threshold)
        extreme_count = extreme_mask.sum().sum()
        
        if extreme_count > 0:
            print(f"发现 {extreme_count} 个极端异常值（>±{threshold}%）:")
            extreme_values = df[extreme_mask].stack()
            for idx, val in extreme_values.items():
                print(f"  日期: {idx[0].date()}, 组合: {idx[1]}, 值: {val:.2f}%")
            outliers_info['threshold_method'] = extreme_values
        else:
            print(f"✓ 无极端异常值（>±{threshold}%）")
        
        # 方法2：四分位数法
        if method == 'iqr':
            Q1 = df.quantile(0.25)
            Q3 = df.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            iqr_mask = (df < lower_bound) | (df > upper_bound)
            iqr_count = iqr_mask.sum().sum()
            
            if iqr_count > 0:
                print(f"\n发现 {iqr_count} 个IQR异常值（Q1-1.5*IQR 至 Q3+1.5*IQR）")
                outliers_info['iqr_method'] = iqr_count
            else:
                print(f"\n✓ 无IQR异常值")
        
        outliers_info['count'] = extreme_count
        
        print(f"\n✓ 异常值检测完成")
        return outliers_info
    
    
    def process_all(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        执行完整的数据处理流程
        
        Returns:
        --------
        tuple : (factors_processed, portfolios_excess_returns)
        """
        print("\n" + "="*70)
        print("开始完整数据处理流程")
        print("="*70)
        
        # 步骤1：标准化索引
        factors, portfolios = self.standardize_index()
        
        # 步骤2：计算超额收益率
        portfolios_excess = self.calculate_excess_returns(factors, portfolios)
        
        # 步骤3：处理缺失值
        factors_clean = self.handle_missing_values(factors)
        portfolios_clean = self.handle_missing_values(portfolios_excess)
        
        # 步骤4：异常值检测
        self.detect_outliers(portfolios_clean)
        
        # 保存处理结果
        self.factors_processed = factors_clean
        self.portfolios_excess_returns = portfolios_clean
        
        print("\n" + "="*70)
        print("数据处理流程完成")
        print("="*70)
        print(f"\n处理结果:")
        print(f"  三因子数据: {self.factors_processed.shape}")
        print(f"  投资组合超额收益率: {self.portfolios_excess_returns.shape}")
        
        return self.factors_processed, self.portfolios_excess_returns
    
    
    def save_processed_data(self, output_dir: Optional[Path] = None) -> None:
        """
        保存处理后的数据
        
        Parameters:
        -----------
        output_dir : Path, optional
            输出目录，默认为config.PROCESSED_DATA_DIR
        """
        if self.factors_processed is None or self.portfolios_excess_returns is None:
            print("✗ 错误：请先执行process_all()处理数据")
            return
        
        output_dir = output_dir or config.PROCESSED_DATA_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n保存处理后的数据到: {output_dir}")
        print("-" * 70)
        
        # 保存为CSV
        factors_csv = output_dir / 'factors_processed.csv'
        portfolios_csv = output_dir / 'portfolios_excess_returns.csv'
        
        self.factors_processed.to_csv(factors_csv)
        self.portfolios_excess_returns.to_csv(portfolios_csv)
        
        print(f"✓ 三因子数据已保存: {factors_csv.name}")
        print(f"✓ 投资组合超额收益率已保存: {portfolios_csv.name}")
        
        # 保存为pickle（用于快速加载）
        import pickle
        
        factors_pkl = output_dir / 'factors_processed.pkl'
        portfolios_pkl = output_dir / 'portfolios_excess_returns.pkl'
        
        with open(factors_pkl, 'wb') as f:
            pickle.dump(self.factors_processed, f)
        with open(portfolios_pkl, 'wb') as f:
            pickle.dump(self.portfolios_excess_returns, f)
        
        print(f"✓ 数据已保存为pickle格式")
        
        # 保存处理摘要
        summary = {
            'original_factors_shape': self.factors_df.shape,
            'original_portfolios_shape': self.portfolios_df.shape,
            'processed_factors_shape': self.factors_processed.shape,
            'processed_portfolios_shape': self.portfolios_excess_returns.shape,
            'time_range': f"{self.factors_processed.index[0].date()} 至 {self.factors_processed.index[-1].date()}",
            'data_points': len(self.factors_processed)
        }
        
        summary_df = pd.DataFrame({
            '项目': list(summary.keys()),
            '说明': list(summary.values())
        })
        
        summary_csv = output_dir / 'processing_summary.csv'
        summary_df.to_csv(summary_csv, index=False)
        
        print(f"✓ 处理摘要已保存: {summary_csv.name}")
        print(f"\n处理摘要:")
        print(f"  原始数据:")
        print(f"    - 三因子: {self.factors_df.shape}")
        print(f"    - 投资组合: {self.portfolios_df.shape}")
        print(f"  处理后数据:")
        print(f"    - 三因子: {self.factors_processed.shape}")
        print(f"    - 投资组合超额收益率: {self.portfolios_excess_returns.shape}")
        print(f"  时间范围: {summary['time_range']}")
        print(f"  数据点数: {summary['data_points']}")


def process_raw_data(factors_df: pd.DataFrame, portfolios_df: pd.DataFrame,
                    save: bool = True) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    便捷函数：一键处理数据
    
    Parameters:
    -----------
    factors_df : pd.DataFrame
        原始三因子数据
    portfolios_df : pd.DataFrame
        原始投资组合数据
    save : bool, default True
        是否保存处理后的数据
        
    Returns:
    --------
    tuple : (factors_processed, portfolios_excess_returns)
    """
    processor = FamaFrenchDataProcessor(factors_df, portfolios_df)
    factors_proc, portfolios_proc = processor.process_all()
    
    if save:
        processor.save_processed_data()
    
    return factors_proc, portfolios_proc


if __name__ == "__main__":
    # 测试代码
    import pickle
    
    # 加载原始数据
    raw_data_dir = config.RAW_DATA_DIR
    factors_files = list(raw_data_dir.glob('french_factors_*.pkl'))
    
    if factors_files:
        factors_file = factors_files[0]
        portfolios_file = factors_file.parent / factors_file.name.replace('french_factors', '25_portfolios')
        
        with open(factors_file, 'rb') as f:
            factors = pickle.load(f)
        with open(portfolios_file, 'rb') as f:
            portfolios = pickle.load(f)
        
        # 处理数据
        print("测试数据处理模块...")
        processor = FamaFrenchDataProcessor(factors, portfolios)
        factors_proc, portfolios_proc = processor.process_all()
        processor.save_processed_data()
    else:
        print("未找到原始数据文件，请先运行数据获取模块")
