"""
Fama-French三因子模型 - 时间序列回归分析模块

本模块实现Fama-French三因子模型的时间序列回归分析，
复现论文中的Table 6（回归结果）。

主要功能：
1. 批量OLS回归：对25个投资组合进行三因子回归
2. 系数提取：α、β、s、h及其t统计量
3. 模型拟合：R²、调整R²、F统计量
4. 结果可视化：系数热力图、显著性矩阵

作者：Fama-French复现项目
日期：2026-03-03
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, List
import statsmodels.api as sm
from statsmodels.regression.linear_model import RegressionResultsWrapper
from scipy import stats
import warnings
from pathlib import Path

from src.config import (
    PROCESSED_DATA_DIR,
    TABLES_DIR,
    REGRESSION_CONFIG,
    SIGNIFICANCE_LEVELS
)

warnings.filterwarnings('ignore')


class FamaFrenchRegression:
    """
    Fama-French三因子模型时间序列回归分析类
    
    回归模型:
    R_it - R_ft = α_i + β_i(R_mt - R_ft) + s_i·SMB_t + h_i·HML_t + ε_it
    
    其中：
    - R_it: 投资组合i在t期的收益率
    - R_ft: t期的无风险利率
    - R_mt: 市场组合收益率
    - SMB_t: Small Minus Big (规模因子)
    - HML_t: High Minus Low (价值因子)
    - α_i: 截距项（Jensen's Alpha）
    - β_i, s_i, h_i: 因子载荷
    """
    
    def __init__(self, 
                 factors: pd.DataFrame,
                 portfolios_excess: pd.DataFrame,
                 add_constant: bool = True):
        """
        初始化回归分析器
        
        Parameters:
        -----------
        factors : pd.DataFrame
            三因子数据（Mkt-RF, SMB, HML），已处理
        portfolios_excess : pd.DataFrame
            投资组合超额收益率数据
        add_constant : bool, default=True
            是否添加常数项（用于估计alpha）
        """
        self.factors = factors.copy()
        self.portfolios_excess = portfolios_excess.copy()
        self.add_constant = add_constant
        
        # 确保时间索引对齐
        common_index = self.factors.index.intersection(self.portfolios_excess.index)
        self.factors = self.factors.loc[common_index]
        self.portfolios_excess = self.portfolios_excess.loc[common_index]
        
        # 回归结果存储
        self.regression_results: Dict[str, RegressionResultsWrapper] = {}
        self.summary_table: Optional[pd.DataFrame] = None
        
        print(f"回归分析器初始化完成")
        print(f"样本数: {len(self.factors)}")
        print(f"因子数: {self.factors.shape[1]}")
        print(f"投资组合数: {self.portfolios_excess.shape[1]}")
        print(f"时间范围: {self.factors.index.min().date()} 至 {self.factors.index.max().date()}")
    
    def run_single_regression(self, portfolio_name: str) -> Dict:
        """
        对单个投资组合运行三因子回归
        
        Parameters:
        -----------
        portfolio_name : str
            投资组合名称
        
        Returns:
        --------
        dict : 包含回归结果的字典
            - alpha: 截距项
            - beta: 市场因子载荷
            - s: SMB因子载荷
            - h: HML因子载荷
            - alpha_tstat: alpha的t统计量
            - beta_tstat: beta的t统计量
            - s_tstat: s的t统计量
            - h_tstat: h的t统计量
            - r_squared: R²
            - adj_r_squared: 调整R²
            - f_statistic: F统计量
            - p_value_f: F检验p值
            - residual_std: 残差标准差
        """
        # 准备因变量（投资组合超额收益）
        y = self.portfolios_excess[portfolio_name]
        
        # 准备自变量（三因子）
        X = self.factors[['Mkt-RF', 'SMB', 'HML']].copy()
        
        # 添加常数项
        if self.add_constant:
            X = sm.add_constant(X)
        
        # OLS回归
        model = sm.OLS(y, X, missing='drop')
        results = model.fit()
        
        # 存储完整结果
        self.regression_results[portfolio_name] = results
        
        # 提取关键统计量
        if self.add_constant:
            params = results.params
            tvalues = results.tvalues
            pvalues = results.pvalues
            
            regression_dict = {
                'Portfolio': portfolio_name,
                'Alpha': params['const'],
                'Beta': params['Mkt-RF'],
                'SMB': params['SMB'],
                'HML': params['HML'],
                'Alpha_tstat': tvalues['const'],
                'Beta_tstat': tvalues['Mkt-RF'],
                'SMB_tstat': tvalues['SMB'],
                'HML_tstat': tvalues['HML'],
                'Alpha_pval': pvalues['const'],
                'Beta_pval': pvalues['Mkt-RF'],
                'SMB_pval': pvalues['SMB'],
                'HML_pval': pvalues['HML'],
                'R_squared': results.rsquared,
                'Adj_R_squared': results.rsquared_adj,
                'F_statistic': results.fvalue,
                'F_pvalue': results.f_pvalue,
                'Residual_std': np.sqrt(results.mse_resid),
                'N_obs': results.nobs
            }
        else:
            params = results.params
            tvalues = results.tvalues
            
            regression_dict = {
                'Portfolio': portfolio_name,
                'Beta': params['Mkt-RF'],
                'SMB': params['SMB'],
                'HML': params['HML'],
                'Beta_tstat': tvalues['Mkt-RF'],
                'SMB_tstat': tvalues['SMB'],
                'HML_tstat': tvalues['HML'],
                'R_squared': results.rsquared,
                'Adj_R_squared': results.rsquared_adj,
                'F_statistic': results.fvalue,
                'F_pvalue': results.f_pvalue,
                'N_obs': results.nobs
            }
        
        return regression_dict
    
    def run_all_regressions(self) -> pd.DataFrame:
        """
        对所有投资组合运行回归分析
        
        Returns:
        --------
        pd.DataFrame : 包含所有投资组合回归结果的汇总表
        """
        print("\n" + "="*70)
        print("开始对所有投资组合进行三因子回归分析")
        print("="*70)
        
        results_list = []
        total_portfolios = len(self.portfolios_excess.columns)
        
        for i, portfolio_name in enumerate(self.portfolios_excess.columns, 1):
            result = self.run_single_regression(portfolio_name)
            results_list.append(result)
            
            if i % 5 == 0:
                print(f"✓ 已完成 {i}/{total_portfolios} 个投资组合的回归")
        
        # 创建汇总表
        self.summary_table = pd.DataFrame(results_list)
        
        print(f"\n✓ 所有回归分析完成")
        print(f"总计: {total_portfolios} 个投资组合")
        print(f"平均R²: {self.summary_table['R_squared'].mean():.4f}")
        print(f"平均调整R²: {self.summary_table['Adj_R_squared'].mean():.4f}")
        
        return self.summary_table
    
    def generate_table_6(self) -> pd.DataFrame:
        """
        生成类似论文Table 6的回归结果表格
        
        格式：每个投资组合一行，包含α、β、s、h及其t统计量
        
        Returns:
        --------
        pd.DataFrame : 论文Table 6格式的回归结果
        """
        if self.summary_table is None:
            self.run_all_regressions()
        
        print("\n【生成Table 6：时间序列回归结果】")
        print("-"*70)
        
        # 选择关键列
        table_6 = self.summary_table[[
            'Portfolio',
            'Alpha', 'Alpha_tstat',
            'Beta', 'Beta_tstat',
            'SMB', 'SMB_tstat',
            'HML', 'HML_tstat',
            'R_squared', 'Adj_R_squared'
        ]].copy()
        
        # 添加显著性标记
        def mark_significance(row, coef_col, pval_col):
            """为系数添加显著性标记"""
            pval = self.summary_table.loc[row.name, pval_col]
            if pval < 0.01:
                return '***'
            elif pval < 0.05:
                return '**'
            elif pval < 0.10:
                return '*'
            else:
                return ''
        
        table_6['Alpha_sig'] = table_6.apply(
            lambda row: mark_significance(row, 'Alpha', 'Alpha_pval'), axis=1
        )
        table_6['Beta_sig'] = table_6.apply(
            lambda row: mark_significance(row, 'Beta', 'Beta_pval'), axis=1
        )
        table_6['SMB_sig'] = table_6.apply(
            lambda row: mark_significance(row, 'SMB', 'SMB_pval'), axis=1
        )
        table_6['HML_sig'] = table_6.apply(
            lambda row: mark_significance(row, 'HML', 'HML_pval'), axis=1
        )
        
        print(f"✓ Table 6生成完成")
        print(f"\nTable 6: Time-Series Regression Results")
        print(f"Sample Period: {self.factors.index.min().date()} to {self.factors.index.max().date()}")
        print(f"Number of Portfolios: {len(table_6)}")
        print(f"\n{table_6.head(10).to_string()}")
        
        return table_6
    
    def calculate_alpha_statistics(self) -> Dict:
        """
        计算Alpha的统计特征
        
        Returns:
        --------
        dict : Alpha统计量
            - mean_alpha: 平均alpha
            - median_alpha: 中位数alpha
            - std_alpha: alpha标准差
            - n_significant: 显著alpha的数量
            - pct_significant: 显著alpha的百分比
        """
        if self.summary_table is None:
            self.run_all_regressions()
        
        alphas = self.summary_table['Alpha']
        alpha_pvals = self.summary_table['Alpha_pval']
        
        n_significant = (alpha_pvals < 0.05).sum()
        pct_significant = n_significant / len(alpha_pvals) * 100
        
        alpha_stats = {
            'mean_alpha': alphas.mean(),
            'median_alpha': alphas.median(),
            'std_alpha': alphas.std(),
            'min_alpha': alphas.min(),
            'max_alpha': alphas.max(),
            'n_significant': n_significant,
            'pct_significant': pct_significant,
            'n_positive': (alphas > 0).sum(),
            'n_negative': (alphas < 0).sum()
        }
        
        return alpha_stats
    
    def get_coefficient_matrix(self, coefficient: str = 'Alpha') -> pd.DataFrame:
        """
        将系数重塑为5x5矩阵格式（Size x B/M）
        
        Parameters:
        -----------
        coefficient : str
            系数名称：'Alpha', 'Beta', 'SMB', 'HML'
        
        Returns:
        --------
        pd.DataFrame : 5x5系数矩阵
        """
        if self.summary_table is None:
            self.run_all_regressions()
        
        # 获取系数值
        coef_values = self.summary_table[coefficient].values
        
        # 假设投资组合按5x5顺序排列
        coef_matrix = coef_values.reshape(5, 5)
        
        # 创建DataFrame
        coef_df = pd.DataFrame(
            coef_matrix,
            index=[f'ME{i}' for i in range(1, 6)],
            columns=[f'BM{i}' for i in range(1, 6)]
        )
        
        return coef_df
    
    def save_results(self, output_dir: Optional[Path] = None) -> None:
        """
        保存回归结果到CSV文件
        
        Parameters:
        -----------
        output_dir : Path, optional
            输出目录，默认使用config中的TABLES_DIR
        """
        if output_dir is None:
            output_dir = TABLES_DIR
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print("\n【保存回归结果】")
        print("-"*70)
        
        # 保存完整回归结果
        if self.summary_table is not None:
            summary_path = output_dir / 'regression_summary.csv'
            self.summary_table.to_csv(summary_path, index=False)
            print(f"✓ 完整回归结果已保存: {summary_path}")
        
        # 保存Table 6
        table_6 = self.generate_table_6()
        table_6_path = output_dir / 'table_6_regression_results.csv'
        table_6.to_csv(table_6_path, index=False)
        print(f"✓ Table 6已保存: {table_6_path}")
        
        # 保存系数矩阵
        for coef in ['Alpha', 'Beta', 'SMB', 'HML']:
            coef_matrix = self.get_coefficient_matrix(coef)
            coef_path = output_dir / f'{coef.lower()}_matrix.csv'
            coef_matrix.to_csv(coef_path)
            print(f"✓ {coef}系数矩阵已保存: {coef_path}")
        
        # 保存Alpha统计
        alpha_stats = self.calculate_alpha_statistics()
        alpha_stats_df = pd.DataFrame([alpha_stats])
        alpha_stats_path = output_dir / 'alpha_statistics.csv'
        alpha_stats_df.to_csv(alpha_stats_path, index=False)
        print(f"✓ Alpha统计已保存: {alpha_stats_path}")
        
        print(f"\n✓ 所有结果已保存到: {output_dir}")


def load_data_for_regression() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    加载处理后的数据用于回归分析
    
    Returns:
    --------
    Tuple[pd.DataFrame, pd.DataFrame]
        factors_df, portfolios_excess_df
    """
    factors_path = PROCESSED_DATA_DIR / 'factors_processed.pkl'
    portfolios_path = PROCESSED_DATA_DIR / 'portfolios_excess_returns.pkl'
    
    if not factors_path.exists() or not portfolios_path.exists():
        raise FileNotFoundError(
            "处理后的数据文件未找到，请先运行数据获取和处理模块"
        )
    
    factors_df = pd.read_pickle(factors_path)
    portfolios_excess_df = pd.read_pickle(portfolios_path)
    
    return factors_df, portfolios_excess_df


def run_regression_analysis() -> FamaFrenchRegression:
    """
    运行完整的回归分析流程
    
    Returns:
    --------
    FamaFrenchRegression : 回归分析器实例
    """
    # 加载数据
    print("正在加载处理后的数据...")
    factors_df, portfolios_excess_df = load_data_for_regression()
    print(f"✓ 数据加载完成")
    
    # 创建回归分析器
    regressor = FamaFrenchRegression(factors_df, portfolios_excess_df)
    
    # 运行回归分析
    regressor.run_all_regressions()
    
    # 生成Table 6
    regressor.generate_table_6()
    
    # 计算Alpha统计
    alpha_stats = regressor.calculate_alpha_statistics()
    print("\n【Alpha统计】")
    print("-"*70)
    for key, value in alpha_stats.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")
    
    # 保存结果
    regressor.save_results()
    
    return regressor


if __name__ == "__main__":
    # 测试回归模块
    print("="*70)
    print("Fama-French三因子模型 - 时间序列回归分析")
    print("="*70)
    
    regressor = run_regression_analysis()
    
    print("\n" + "="*70)
    print("回归分析完成！")
    print("="*70)
