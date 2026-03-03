"""
统计分析模块 - Statistics Module

负责Fama-French因子的描述性统计分析，包括：
1. 因子溢价计算（平均收益率）
2. 显著性检验（t-statistics）
3. 因子相关性分析
4. 生成统计摘要表格
5. 复现论文中的Table 2
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
from typing import Dict, Tuple, Optional
import warnings

from . import config


class FamaFrenchStatistics:
    """
    Fama-French因子统计分析
    
    计算因子的描述性统计量、显著性检验和相关性分析。
    """
    
    def __init__(self, factors_df: pd.DataFrame, portfolios_excess_df: pd.DataFrame):
        """
        初始化统计分析器
        
        Parameters:
        -----------
        factors_df : pd.DataFrame
            处理后的三因子数据（包含Mkt-RF, SMB, HML）
        portfolios_excess_df : pd.DataFrame
            投资组合超额收益率
        """
        self.factors_df = factors_df.copy()
        self.portfolios_excess_df = portfolios_excess_df.copy()
        
        # 仅保留三个因子列
        self.factors = self.factors_df[['Mkt-RF', 'SMB', 'HML']].copy()
        
        # 统计结果存储
        self.summary_stats = None
        self.correlation_matrix = None
        self.factor_premiums = None
        
        print(f"统计分析器初始化完成")
        print(f"样本数: {len(self.factors)}")
        print(f"因子数: {len(self.factors.columns)}")
        print(f"投资组合数: {len(self.portfolios_excess_df.columns)}")
    
    
    def calculate_descriptive_stats(self) -> pd.DataFrame:
        """
        计算因子的描述性统计量
        
        包括：均值、标准差、最小值、四分位数、最大值等
        
        Returns:
        --------
        pd.DataFrame : 统计摘要表格
        """
        print("\n【计算描述性统计量】")
        print("-" * 70)
        
        # 使用pandas内置的describe()方法
        stats_table = self.factors.describe().T
        
        # 添加额外的统计量
        stats_table['skewness'] = self.factors.skew()
        stats_table['kurtosis'] = self.factors.kurtosis()
        
        print(f"✓ 描述性统计量计算完成\n")
        print(stats_table)
        
        self.summary_stats = stats_table
        return stats_table
    
    
    def calculate_factor_premiums(self) -> Dict:
        """
        计算因子溢价（平均超额收益率）及其显著性
        
        因子溢价 = 因子的平均月收益率
        t-statistic = 均值 / (标准差 / sqrt(n))
        
        Returns:
        --------
        dict : 包含均值、标准差、t-statistic、p-value的字典
        """
        print("\n【计算因子溢价】")
        print("-" * 70)
        
        n = len(self.factors)
        premiums = {}
        
        for col in self.factors.columns:
            data = self.factors[col]
            mean_return = data.mean()
            std_return = data.std()
            
            # t-statistic = 均值 / (标准差 / sqrt(n))
            t_stat = mean_return / (std_return / np.sqrt(n))
            
            # p-value：双尾检验
            p_value = 2 * (1 - stats.t.cdf(abs(t_stat), n - 1))
            
            # 确定显著性标记
            sig_mark = ""
            if p_value < 0.01:
                sig_mark = "***"
            elif p_value < 0.05:
                sig_mark = "**"
            elif p_value < 0.10:
                sig_mark = "*"
            
            premiums[col] = {
                'Mean (%)': mean_return,
                'Std Dev (%)': std_return,
                't-statistic': t_stat,
                'p-value': p_value,
                'Significance': sig_mark,
                'Annualized Mean (%)': mean_return * 12
            }
            
            print(f"\n{col}:")
            print(f"  平均收益率: {mean_return:.4f}%")
            print(f"  年化平均收益率: {mean_return * 12:.2f}%")
            print(f"  标准差: {std_return:.4f}%")
            print(f"  t-statistic: {t_stat:.4f}")
            print(f"  p-value: {p_value:.6f}")
            print(f"  显著性: {sig_mark if sig_mark else '不显著'}")
        
        self.factor_premiums = premiums
        return premiums
    
    
    def calculate_correlation_matrix(self) -> pd.DataFrame:
        """
        计算因子之间的相关性矩阵
        
        Returns:
        --------
        pd.DataFrame : 相关性矩阵
        """
        print("\n【计算因子相关性矩阵】")
        print("-" * 70)
        
        corr_matrix = self.factors.corr()
        
        print(f"✓ 相关性矩阵计算完成\n")
        print(corr_matrix)
        
        # 关键观察
        print(f"\n关键观察:")
        print(f"  Mkt-RF 与 SMB 相关系数: {corr_matrix.loc['Mkt-RF', 'SMB']:.4f}")
        print(f"  Mkt-RF 与 HML 相关系数: {corr_matrix.loc['Mkt-RF', 'HML']:.4f}")
        print(f"  SMB 与 HML 相关系数: {corr_matrix.loc['SMB', 'HML']:.4f}")
        
        if abs(corr_matrix.loc['SMB', 'HML']) < 0.20:
            print(f"  ✓ SMB和HML相关性极低（<0.20），说明它们捕捉的是独立的风险因子")
        
        self.correlation_matrix = corr_matrix
        return corr_matrix
    
    
    def generate_table_2(self) -> pd.DataFrame:
        """
        生成Table 2：三因子描述性统计（复现论文结果）
        
        类似于Fama & French (1993) Table 2的格式
        
        Returns:
        --------
        pd.DataFrame : Table 2
        """
        print("\n【生成Table 2：因子描述性统计】")
        print("-" * 70)
        
        if self.factor_premiums is None:
            self.calculate_factor_premiums()
        
        # 构建Table 2
        table_2_data = []
        for factor_name in ['Mkt-RF', 'SMB', 'HML']:
            row = {
                'Factor': factor_name,
                'Mean (%)': self.factor_premiums[factor_name]['Mean (%)'],
                'Std Dev (%)': self.factor_premiums[factor_name]['Std Dev (%)'],
                't-statistic': self.factor_premiums[factor_name]['t-statistic'],
                'p-value': self.factor_premiums[factor_name]['p-value'],
                'Annualized Mean (%)': self.factor_premiums[factor_name]['Annualized Mean (%)']
            }
            table_2_data.append(row)
        
        table_2 = pd.DataFrame(table_2_data)
        
        print(f"\nTable 2: Descriptive Statistics of Factors")
        print(f"Sample Period: {self.factors.index[0].date()} to {self.factors.index[-1].date()}")
        print(f"Number of Observations: {len(self.factors)}")
        print()
        print(table_2.to_string(index=False))
        
        return table_2
    
    
    def generate_correlation_table(self) -> pd.DataFrame:
        """
        生成相关性表格（用于报告）
        
        Returns:
        --------
        pd.DataFrame : 相关性表格
        """
        if self.correlation_matrix is None:
            self.calculate_correlation_matrix()
        
        return self.correlation_matrix
    
    
    def save_results(self, output_dir: Optional[Path] = None) -> None:
        """
        保存统计结果到文件
        
        Parameters:
        -----------
        output_dir : Path, optional
            输出目录，默认为config.TABLES_DIR
        """
        output_dir = output_dir or config.TABLES_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n【保存统计结果】")
        print("-" * 70)
        
        # 保存Table 2
        table_2 = self.generate_table_2()
        table_2_path = output_dir / 'table_2_factor_statistics.csv'
        table_2.to_csv(table_2_path, index=False)
        print(f"✓ Table 2 已保存: {table_2_path.name}")
        
        # 保存相关性矩阵
        corr_matrix = self.generate_correlation_table()
        corr_path = output_dir / 'correlation_matrix.csv'
        corr_matrix.to_csv(corr_path)
        print(f"✓ 相关性矩阵已保存: {corr_path.name}")
        
        # 保存描述性统计
        if self.summary_stats is not None:
            stats_path = output_dir / 'summary_statistics.csv'
            self.summary_stats.to_csv(stats_path)
            print(f"✓ 描述性统计已保存: {stats_path.name}")
        
        print(f"\n✓ 所有结果已保存到: {output_dir}")
    
    
    def run_all_analysis(self) -> Dict:
        """
        执行完整的统计分析流程
        
        Returns:
        --------
        dict : 包含所有分析结果的字典
        """
        print("\n" + "="*70)
        print("开始Fama-French因子的描述性统计分析")
        print("="*70)
        
        # 执行各个分析步骤
        self.calculate_descriptive_stats()
        self.calculate_factor_premiums()
        self.calculate_correlation_matrix()
        table_2 = self.generate_table_2()
        
        print("\n" + "="*70)
        print("统计分析完成")
        print("="*70)
        
        return {
            'summary_stats': self.summary_stats,
            'factor_premiums': self.factor_premiums,
            'correlation_matrix': self.correlation_matrix,
            'table_2': table_2
        }


def calculate_portfolio_statistics(portfolios_excess_df: pd.DataFrame) -> pd.DataFrame:
    """
    计算投资组合的统计特性
    
    Parameters:
    -----------
    portfolios_excess_df : pd.DataFrame
        投资组合超额收益率（25×T）
        
    Returns:
    --------
    pd.DataFrame : 投资组合统计摘要（25×统计量）
    """
    print("\n【计算投资组合统计特性】")
    print("-" * 70)
    
    stats_list = []
    for col in portfolios_excess_df.columns:
        returns = portfolios_excess_df[col]
        stats_dict = {
            'Portfolio': col,
            'Mean (%)': returns.mean(),
            'Std Dev (%)': returns.std(),
            'Min (%)': returns.min(),
            'Max (%)': returns.max(),
            'Skewness': returns.skew(),
            'Kurtosis': returns.kurtosis()
        }
        stats_list.append(stats_dict)
    
    portfolio_stats = pd.DataFrame(stats_list)
    
    print(f"✓ 已计算 {len(portfolio_stats)} 个投资组合的统计特性")
    print(f"\n前5个投资组合统计摘要:")
    print(portfolio_stats.head())
    
    return portfolio_stats


if __name__ == "__main__":
    # 测试代码
    import pickle
    
    # 加载处理后的数据
    processed_dir = config.PROCESSED_DATA_DIR
    
    try:
        with open(processed_dir / 'factors_processed.pkl', 'rb') as f:
            factors = pickle.load(f)
        with open(processed_dir / 'portfolios_excess_returns.pkl', 'rb') as f:
            portfolios = pickle.load(f)
        
        # 执行统计分析
        print("测试统计分析模块...")
        analyzer = FamaFrenchStatistics(factors, portfolios)
        results = analyzer.run_all_analysis()
        analyzer.save_results()
        
        # 计算投资组合统计
        portfolio_stats = calculate_portfolio_statistics(portfolios)
        
    except FileNotFoundError:
        print("未找到处理后的数据文件，请先运行数据处理模块")
