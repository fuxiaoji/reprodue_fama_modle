"""
Fama-French三因子模型 - 可视化模块

本模块实现学术级可视化功能，包括：
1. 因子累积收益路径图
2. 系数热力图（Alpha、Beta、SMB、HML）
3. 因子分布特征图（小提琴图、直方图）
4. 滚动统计图（滚动波动率、滚动相关性）
5. 多面板综合展示图

作者：Fama-French复现项目
日期：2026-03-03
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Optional, Tuple, List, Dict
from pathlib import Path
import warnings

from src.config import (
    FIGURES_DIR,
    VIZ_THEME,
    HEATMAP_CMAP,
    FIGURE_DPI
)

warnings.filterwarnings('ignore')

# 设置可视化主题
sns.set_theme(style='whitegrid')
plt.rcParams['font.family'] = ['DejaVu Sans', 'Arial', 'sans-serif']
plt.rcParams['figure.dpi'] = FIGURE_DPI
plt.rcParams['savefig.dpi'] = FIGURE_DPI
plt.rcParams['font.size'] = 10


class FamaFrenchVisualizer:
    """
    Fama-French三因子模型可视化类
    """
    
    def __init__(self, 
                 factors: pd.DataFrame,
                 portfolios_excess: pd.DataFrame,
                 regression_results: Optional[pd.DataFrame] = None):
        """
        初始化可视化器
        
        Parameters:
        -----------
        factors : pd.DataFrame
            三因子数据
        portfolios_excess : pd.DataFrame
            投资组合超额收益率
        regression_results : pd.DataFrame, optional
            回归结果数据
        """
        self.factors = factors.copy()
        self.portfolios_excess = portfolios_excess.copy()
        self.regression_results = regression_results
        
        # 创建输出目录
        FIGURES_DIR.mkdir(parents=True, exist_ok=True)
        
        print("可视化器初始化完成")
        print(f"因子数据: {self.factors.shape}")
        print(f"投资组合数据: {self.portfolios_excess.shape}")
    
    def plot_cumulative_returns(self, 
                                save_path: Optional[Path] = None,
                                figsize: Tuple[int, int] = (12, 6)) -> None:
        """
        绘制因子累积收益路径图
        
        Parameters:
        -----------
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print("\n【绘制累积收益路径图】")
        
        # 计算累积收益
        cumulative_returns = (1 + self.factors[['Mkt-RF', 'SMB', 'HML']] / 100).cumprod()
        
        fig, ax = plt.subplots(figsize=figsize)
        
        # 绘制每个因子
        colors = ['#2E86AB', '#A23B72', '#F18F01']
        for i, col in enumerate(['Mkt-RF', 'SMB', 'HML']):
            ax.plot(cumulative_returns.index, cumulative_returns[col], 
                   label=col, linewidth=2, color=colors[i])
        
        # 添加基准线
        ax.axhline(y=1, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        
        # 格式化
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Cumulative Return', fontsize=12, fontweight='bold')
        ax.set_title('Fama-French Three-Factor Cumulative Returns', 
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='best', fontsize=10, frameon=True)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = FIGURES_DIR / 'cumulative_returns.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ 累积收益图已保存: {save_path}")
        plt.close()
    
    def plot_factor_distributions(self,
                                  save_path: Optional[Path] = None,
                                  figsize: Tuple[int, int] = (14, 5)) -> None:
        """
        绘制因子分布特征图（直方图+核密度估计）
        
        Parameters:
        -----------
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print("\n【绘制因子分布特征图】")
        
        fig, axes = plt.subplots(1, 3, figsize=figsize)
        
        factors_to_plot = ['Mkt-RF', 'SMB', 'HML']
        colors = ['#2E86AB', '#A23B72', '#F18F01']
        
        for i, (factor, color) in enumerate(zip(factors_to_plot, colors)):
            ax = axes[i]
            data = self.factors[factor]
            
            # 直方图 + KDE
            ax.hist(data, bins=20, density=True, alpha=0.6, 
                   color=color, edgecolor='black')
            
            # 添加核密度估计曲线
            from scipy.stats import gaussian_kde
            kde = gaussian_kde(data)
            x_range = np.linspace(data.min(), data.max(), 100)
            ax.plot(x_range, kde(x_range), color='darkred', 
                   linewidth=2, label='KDE')
            
            # 添加均值线
            mean_val = data.mean()
            ax.axvline(mean_val, color='green', linestyle='--', 
                      linewidth=2, label=f'Mean={mean_val:.2f}%')
            
            # 格式化
            ax.set_xlabel(f'{factor} (%)', fontsize=11, fontweight='bold')
            ax.set_ylabel('Density', fontsize=11, fontweight='bold')
            ax.set_title(f'{factor} Distribution', fontsize=12, fontweight='bold')
            ax.legend(fontsize=9)
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = FIGURES_DIR / 'factor_distributions.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ 因子分布图已保存: {save_path}")
        plt.close()
    
    def plot_coefficient_heatmap(self,
                                 coefficient_matrix: pd.DataFrame,
                                 coefficient_name: str = 'Alpha',
                                 save_path: Optional[Path] = None,
                                 figsize: Tuple[int, int] = (10, 8)) -> None:
        """
        绘制系数热力图（5x5矩阵）
        
        Parameters:
        -----------
        coefficient_matrix : pd.DataFrame
            5x5系数矩阵
        coefficient_name : str
            系数名称
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print(f"\n【绘制{coefficient_name}系数热力图】")
        
        fig, ax = plt.subplots(figsize=figsize)
        
        # 选择色彩映射
        if coefficient_name.lower() == 'alpha':
            cmap = 'RdYlGn'
            center = 0
        elif coefficient_name.lower() == 'r_squared':
            cmap = 'YlGnBu'
            center = None
        else:
            cmap = 'coolwarm'
            center = 0 if coefficient_name.lower() != 'beta' else 1
        
        # 绘制热力图
        sns.heatmap(coefficient_matrix, annot=True, fmt='.4f', 
                   cmap=cmap, center=center, 
                   cbar_kws={'label': coefficient_name},
                   linewidths=1, linecolor='gray',
                   ax=ax, square=True,
                   annot_kws={"size": 10})
        
        # 格式化
        ax.set_xlabel('Book-to-Market Quintile', fontsize=12, fontweight='bold')
        ax.set_ylabel('Size Quintile', fontsize=12, fontweight='bold')
        ax.set_title(f'{coefficient_name} Coefficients Heatmap\n(25 Size-B/M Portfolios)', 
                    fontsize=14, fontweight='bold', pad=20)
        
        # 设置标签
        ax.set_xticklabels(['Low', '2', '3', '4', 'High'], rotation=0)
        ax.set_yticklabels(['Small', '2', '3', '4', 'Big'], rotation=0)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = FIGURES_DIR / f'{coefficient_name.lower()}_heatmap.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ {coefficient_name}热力图已保存: {save_path}")
        plt.close()
    
    def plot_rolling_volatility(self,
                                window: int = 12,
                                save_path: Optional[Path] = None,
                                figsize: Tuple[int, int] = (12, 6)) -> None:
        """
        绘制因子滚动波动率图
        
        Parameters:
        -----------
        window : int
            滚动窗口大小（月数）
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print(f"\n【绘制滚动波动率图（窗口={window}月）】")
        
        # 计算滚动标准差
        rolling_std = self.factors[['Mkt-RF', 'SMB', 'HML']].rolling(window=window).std()
        
        fig, ax = plt.subplots(figsize=figsize)
        
        colors = ['#2E86AB', '#A23B72', '#F18F01']
        for i, col in enumerate(['Mkt-RF', 'SMB', 'HML']):
            ax.plot(rolling_std.index, rolling_std[col], 
                   label=f'{col} ({window}M Rolling)', 
                   linewidth=2, color=colors[i], alpha=0.8)
        
        # 格式化
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Rolling Volatility (%)', fontsize=12, fontweight='bold')
        ax.set_title(f'Fama-French Factors Rolling Volatility ({window}-Month Window)', 
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='best', fontsize=10, frameon=True)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = FIGURES_DIR / f'rolling_volatility_{window}m.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ 滚动波动率图已保存: {save_path}")
        plt.close()
    
    def plot_factor_correlation_evolution(self,
                                         window: int = 24,
                                         save_path: Optional[Path] = None,
                                         figsize: Tuple[int, int] = (12, 6)) -> None:
        """
        绘制因子相关性演变图
        
        Parameters:
        -----------
        window : int
            滚动窗口大小
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print(f"\n【绘制因子相关性演变图（窗口={window}月）】")
        
        # 计算滚动相关性
        factors_data = self.factors[['Mkt-RF', 'SMB', 'HML']]
        
        rolling_corr_mkt_smb = factors_data['Mkt-RF'].rolling(window).corr(factors_data['SMB'])
        rolling_corr_mkt_hml = factors_data['Mkt-RF'].rolling(window).corr(factors_data['HML'])
        rolling_corr_smb_hml = factors_data['SMB'].rolling(window).corr(factors_data['HML'])
        
        fig, ax = plt.subplots(figsize=figsize)
        
        ax.plot(rolling_corr_mkt_smb.index, rolling_corr_mkt_smb, 
               label='Mkt-RF vs SMB', linewidth=2, color='#2E86AB')
        ax.plot(rolling_corr_mkt_hml.index, rolling_corr_mkt_hml, 
               label='Mkt-RF vs HML', linewidth=2, color='#A23B72')
        ax.plot(rolling_corr_smb_hml.index, rolling_corr_smb_hml, 
               label='SMB vs HML', linewidth=2, color='#F18F01')
        
        # 添加参考线
        ax.axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        
        # 格式化
        ax.set_xlabel('Date', fontsize=12, fontweight='bold')
        ax.set_ylabel('Rolling Correlation', fontsize=12, fontweight='bold')
        ax.set_title(f'Factor Correlation Evolution ({window}-Month Rolling Window)', 
                    fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='best', fontsize=10, frameon=True)
        ax.grid(True, alpha=0.3)
        ax.set_ylim(-1, 1)
        
        plt.tight_layout()
        
        if save_path is None:
            save_path = FIGURES_DIR / f'correlation_evolution_{window}m.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ 相关性演变图已保存: {save_path}")
        plt.close()
    
    def plot_comprehensive_panel(self,
                                save_path: Optional[Path] = None,
                                figsize: Tuple[int, int] = (16, 10)) -> None:
        """
        绘制综合多面板图（4个子图）
        
        Parameters:
        -----------
        save_path : Path, optional
            保存路径
        figsize : tuple
            图形尺寸
        """
        print("\n【绘制综合多面板图】")
        
        fig = plt.figure(figsize=figsize)
        gs = fig.add_gridspec(2, 2, hspace=0.3, wspace=0.3)
        
        # 子图1：累积收益
        ax1 = fig.add_subplot(gs[0, 0])
        cumulative_returns = (1 + self.factors[['Mkt-RF', 'SMB', 'HML']] / 100).cumprod()
        colors = ['#2E86AB', '#A23B72', '#F18F01']
        for i, col in enumerate(['Mkt-RF', 'SMB', 'HML']):
            ax1.plot(cumulative_returns.index, cumulative_returns[col], 
                    label=col, linewidth=2, color=colors[i])
        ax1.axhline(y=1, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        ax1.set_title('A. Cumulative Returns', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Date', fontsize=10)
        ax1.set_ylabel('Cumulative Return', fontsize=10)
        ax1.legend(fontsize=9)
        ax1.grid(True, alpha=0.3)
        
        # 子图2：滚动波动率
        ax2 = fig.add_subplot(gs[0, 1])
        rolling_std = self.factors[['Mkt-RF', 'SMB', 'HML']].rolling(window=12).std()
        for i, col in enumerate(['Mkt-RF', 'SMB', 'HML']):
            ax2.plot(rolling_std.index, rolling_std[col], 
                    label=col, linewidth=2, color=colors[i])
        ax2.set_title('B. Rolling Volatility (12M)', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Date', fontsize=10)
        ax2.set_ylabel('Volatility (%)', fontsize=10)
        ax2.legend(fontsize=9)
        ax2.grid(True, alpha=0.3)
        
        # 子图3：因子分布（小提琴图）
        ax3 = fig.add_subplot(gs[1, 0])
        factors_long = pd.melt(self.factors[['Mkt-RF', 'SMB', 'HML']], 
                              var_name='Factor', value_name='Return')
        violin_parts = ax3.violinplot([self.factors['Mkt-RF'], 
                                       self.factors['SMB'], 
                                       self.factors['HML']],
                                      positions=[1, 2, 3],
                                      widths=0.7,
                                      showmeans=True,
                                      showmedians=True)
        for i, pc in enumerate(violin_parts['bodies']):
            pc.set_facecolor(colors[i])
            pc.set_alpha(0.7)
        ax3.set_xticks([1, 2, 3])
        ax3.set_xticklabels(['Mkt-RF', 'SMB', 'HML'])
        ax3.set_title('C. Factor Return Distributions', fontsize=12, fontweight='bold')
        ax3.set_ylabel('Return (%)', fontsize=10)
        ax3.grid(True, alpha=0.3, axis='y')
        ax3.axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        
        # 子图4：相关性矩阵
        ax4 = fig.add_subplot(gs[1, 1])
        corr_matrix = self.factors[['Mkt-RF', 'SMB', 'HML']].corr()
        sns.heatmap(corr_matrix, annot=True, fmt='.3f', cmap='coolwarm',
                   center=0, square=True, linewidths=1,
                   cbar_kws={'label': 'Correlation'}, ax=ax4,
                   annot_kws={"size": 10})
        ax4.set_title('D. Factor Correlation Matrix', fontsize=12, fontweight='bold')
        
        # 总标题
        fig.suptitle('Fama-French Three-Factor Model: Comprehensive Analysis', 
                    fontsize=16, fontweight='bold', y=0.995)
        
        if save_path is None:
            save_path = FIGURES_DIR / 'comprehensive_panel.png'
        plt.savefig(save_path, dpi=FIGURE_DPI, bbox_inches='tight')
        print(f"✓ 综合多面板图已保存: {save_path}")
        plt.close()
    
    def generate_all_visualizations(self) -> None:
        """
        生成所有可视化图表
        """
        print("\n" + "="*70)
        print("开始生成所有可视化图表")
        print("="*70)
        
        # 1. 累积收益图
        self.plot_cumulative_returns()
        
        # 2. 因子分布图
        self.plot_factor_distributions()
        
        # 3. 滚动波动率图
        self.plot_rolling_volatility(window=12)
        
        # 4. 相关性演变图
        self.plot_factor_correlation_evolution(window=24)
        
        # 5. 综合多面板图
        self.plot_comprehensive_panel()
        
        print("\n" + "="*70)
        print("✓ 所有可视化图表生成完成")
        print(f"✓ 保存位置: {FIGURES_DIR}")
        print("="*70)


def create_visualizations_from_data(factors_df: pd.DataFrame,
                                   portfolios_excess_df: pd.DataFrame,
                                   regression_results: Optional[pd.DataFrame] = None) -> FamaFrenchVisualizer:
    """
    从数据创建可视化
    
    Parameters:
    -----------
    factors_df : pd.DataFrame
        因子数据
    portfolios_excess_df : pd.DataFrame
        投资组合超额收益
    regression_results : pd.DataFrame, optional
        回归结果
    
    Returns:
    --------
    FamaFrenchVisualizer : 可视化器实例
    """
    visualizer = FamaFrenchVisualizer(factors_df, portfolios_excess_df, regression_results)
    visualizer.generate_all_visualizations()
    return visualizer


if __name__ == "__main__":
    print("="*70)
    print("Fama-French三因子模型 - 可视化模块测试")
    print("="*70)
    
    from src.config import PROCESSED_DATA_DIR
    
    # 加载数据
    factors_df = pd.read_pickle(PROCESSED_DATA_DIR / 'factors_processed.pkl')
    portfolios_excess_df = pd.read_pickle(PROCESSED_DATA_DIR / 'portfolios_excess_returns.pkl')
    
    # 创建可视化
    visualizer = create_visualizations_from_data(factors_df, portfolios_excess_df)
    
    print("\n可视化测试完成！")
