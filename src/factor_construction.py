"""
Fama-French因子构建模块 - 从原始数据计算SMB、HML、RF

本模块从公开API获取股票数据，按照Fama-French (1993)的方法论
构建三因子，并与Kenneth French Data Library的官方数据进行对比验证。

构建方法：
1. SMB (Small Minus Big): 小市值组合收益 - 大市值组合收益
2. HML (High Minus Low): 高B/M组合收益 - 低B/M组合收益  
3. Mkt-RF: 市场组合超额收益 (使用市值加权指数如SPY)
4. RF: 无风险利率 (使用3个月国债收益率)

数据源：
- Yahoo Finance (yfinance): 股票价格、市值
- FRED (Federal Reserve): 无风险利率 (^IRX 或 DGS3MO)

作者：Fama-French复现项目
日期：2026-03-03
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime
from typing import Dict, Tuple, Optional
import warnings
from pathlib import Path

warnings.filterwarnings('ignore')


class FactorConstructor:
    """
    从原始数据构建Fama-French三因子
    """
    
    def __init__(self, start_date: str = "2020-01-01", end_date: str = "2023-12-31"):
        """
        初始化因子构建器
        
        Parameters:
        -----------
        start_date : str
            开始日期
        end_date : str
            结束日期
        """
        self.start_date = start_date
        self.end_date = end_date
        
        print("因子构建器初始化")
        print(f"时间范围: {start_date} 至 {end_date}")
    
    def get_risk_free_rate(self) -> pd.Series:
        """
        获取无风险利率 (RF)
        
        使用13周国债收益率 (^IRX) 作为无风险利率的代理
        
        Returns:
        --------
        pd.Series : 月度无风险利率 (%)
        """
        print("\n【获取无风险利率】")
        print("-" * 70)
        
        try:
            # 方法1: 使用13周国债收益率 (^IRX)
            print("尝试从Yahoo Finance获取 ^IRX (13-Week Treasury Bill)...")
            irx = yf.download('^IRX', start=self.start_date, end=self.end_date, 
                             progress=False)['Close']
            
            if len(irx) > 0:
                # ^IRX是年化收益率，需要转换为月度
                rf_daily = irx / 100 / 12  # 年化 -> 月度百分比
                
                # 转换为月末数据
                rf_monthly = rf_daily.resample('M').last()
                
                print(f"✓ 成功获取无风险利率: {len(rf_monthly)} 个月度数据点")
                print(f"  平均RF: {rf_monthly.mean():.4f}%")
                print(f"  范围: {rf_monthly.min():.4f}% - {rf_monthly.max():.4f}%")
                
                return rf_monthly
            
        except Exception as e:
            print(f"✗ 获取^IRX失败: {e}")
        
        # 方法2: 使用固定的近似值 (作为后备方案)
        print("使用近似无风险利率 (2020-2023约0.1%/月)...")
        dates = pd.date_range(start=self.start_date, end=self.end_date, freq='M')
        rf_monthly = pd.Series(0.1, index=dates)  # 约0.1%/月
        print(f"✓ 使用固定RF: {rf_monthly.mean():.4f}%")
        
        return rf_monthly
    
    def get_market_return(self) -> pd.Series:
        """
        获取市场收益率 (用于计算Mkt-RF)
        
        使用SPY (S&P 500 ETF) 作为市场组合的代理
        
        Returns:
        --------
        pd.Series : 月度市场收益率 (%)
        """
        print("\n【获取市场收益率】")
        print("-" * 70)
        
        try:
            print("从Yahoo Finance获取SPY (S&P 500 ETF)...")
            spy = yf.download('SPY', start=self.start_date, end=self.end_date,
                             progress=False)['Adj Close']
            
            if len(spy) > 0:
                # 计算月度收益率
                spy_monthly = spy.resample('M').last()
                market_returns = spy_monthly.pct_change() * 100  # 转换为百分比
                market_returns = market_returns.dropna()
                
                print(f"✓ 成功获取市场收益率: {len(market_returns)} 个月度数据点")
                print(f"  平均收益率: {market_returns.mean():.4f}%")
                print(f"  标准差: {market_returns.std():.4f}%")
                
                return market_returns
            
        except Exception as e:
            print(f"✗ 获取SPY失败: {e}")
            return pd.Series()
    
    def construct_smb_hml_simple(self) -> Tuple[pd.Series, pd.Series]:
        """
        简化方法构建SMB和HML因子
        
        由于完整构建需要大量个股数据和财务数据，这里使用ETF组合作为代理：
        - SMB: 小盘股ETF (IWM) vs 大盘股ETF (IVV)
        - HML: 价值股ETF (IWD) vs 成长股ETF (IWF)
        
        Returns:
        --------
        Tuple[pd.Series, pd.Series] : (SMB, HML) 月度收益率
        """
        print("\n【构建SMB和HML因子 (简化方法)】")
        print("-" * 70)
        print("使用ETF代理方法:")
        print("  SMB = IWM (Russell 2000小盘) - IVV (S&P 500大盘)")
        print("  HML = IWD (Russell 1000价值) - IWF (Russell 1000成长)")
        print()
        
        try:
            # 获取ETF数据
            print("下载ETF数据...")
            tickers = ['IWM', 'IVV', 'IWD', 'IWF']
            data = {}
            
            for ticker in tickers:
                try:
                    df = yf.download(ticker, start=self.start_date, end=self.end_date,
                                   progress=False)['Adj Close']
                    if len(df) > 0:
                        data[ticker] = df
                        print(f"  ✓ {ticker}: {len(df)} 个数据点")
                    else:
                        print(f"  ✗ {ticker}: 无数据")
                except Exception as e:
                    print(f"  ✗ {ticker}: {e}")
            
            if len(data) < 4:
                print("\n⚠ ETF数据不完整，无法构建因子")
                return pd.Series(), pd.Series()
            
            # 转换为月度收益率
            print("\n计算月度收益率...")
            returns = {}
            for ticker, prices in data.items():
                monthly_prices = prices.resample('M').last()
                returns[ticker] = monthly_prices.pct_change() * 100
            
            # 构建SMB: 小盘 - 大盘
            smb = returns['IWM'] - returns['IVV']
            smb = smb.dropna()
            
            # 构建HML: 价值 - 成长
            hml = returns['IWD'] - returns['IWF']
            hml = hml.dropna()
            
            print(f"\n✓ SMB构建完成: {len(smb)} 个数据点")
            print(f"  平均SMB: {smb.mean():.4f}%")
            print(f"  标准差: {smb.std():.4f}%")
            
            print(f"\n✓ HML构建完成: {len(hml)} 个数据点")
            print(f"  平均HML: {hml.mean():.4f}%")
            print(f"  标准差: {hml.std():.4f}%")
            
            return smb, hml
            
        except Exception as e:
            print(f"\n✗ 构建因子失败: {e}")
            return pd.Series(), pd.Series()
    
    def construct_all_factors(self) -> pd.DataFrame:
        """
        构建所有因子并整合
        
        Returns:
        --------
        pd.DataFrame : 包含Mkt-RF, SMB, HML, RF的因子数据框
        """
        print("\n" + "=" * 70)
        print("开始构建Fama-French三因子 (基于公开API)")
        print("=" * 70)
        
        # 1. 获取无风险利率
        rf = self.get_risk_free_rate()
        
        # 2. 获取市场收益率
        market_return = self.get_market_return()
        
        # 3. 构建SMB和HML
        smb, hml = self.construct_smb_hml_simple()
        
        # 4. 整合数据
        print("\n【整合因子数据】")
        print("-" * 70)
        
        if len(market_return) == 0 or len(smb) == 0 or len(hml) == 0:
            print("✗ 因子数据不完整，无法整合")
            return pd.DataFrame()
        
        # 对齐时间索引
        common_index = market_return.index.intersection(smb.index).intersection(hml.index)
        
        # 创建因子数据框
        factors = pd.DataFrame({
            'RF': rf.reindex(common_index, method='ffill'),
            'Mkt': market_return.reindex(common_index),
            'SMB': smb.reindex(common_index),
            'HML': hml.reindex(common_index)
        })
        
        # 计算Mkt-RF
        factors['Mkt-RF'] = factors['Mkt'] - factors['RF']
        
        # 删除Mkt列，只保留Mkt-RF
        factors = factors[['Mkt-RF', 'SMB', 'HML', 'RF']]
        
        # 删除缺失值
        factors = factors.dropna()
        
        print(f"✓ 因子整合完成")
        print(f"  时间范围: {factors.index.min().date()} 至 {factors.index.max().date()}")
        print(f"  数据点数: {len(factors)}")
        print(f"\n因子统计:")
        print(factors.describe())
        
        return factors


def compare_with_french_data(constructed_factors: pd.DataFrame,
                             french_factors: pd.DataFrame) -> pd.DataFrame:
    """
    比较自己构建的因子与Kenneth French官方数据
    
    Parameters:
    -----------
    constructed_factors : pd.DataFrame
        自己构建的因子数据
    french_factors : pd.DataFrame
        Kenneth French官方因子数据
    
    Returns:
    --------
    pd.DataFrame : 比较结果
    """
    print("\n" + "=" * 70)
    print("【因子对比分析：自建 vs Kenneth French官方】")
    print("=" * 70)
    
    # 对齐时间索引
    common_index = constructed_factors.index.intersection(french_factors.index)
    
    if len(common_index) == 0:
        print("✗ 无公共时间点，无法对比")
        return pd.DataFrame()
    
    print(f"\n公共时间点: {len(common_index)} 个月")
    print(f"时间范围: {common_index.min().date()} 至 {common_index.max().date()}")
    
    # 创建对比数据框
    comparison = pd.DataFrame()
    
    for factor in ['Mkt-RF', 'SMB', 'HML', 'RF']:
        if factor in constructed_factors.columns and factor in french_factors.columns:
            constructed = constructed_factors.loc[common_index, factor]
            official = french_factors.loc[common_index, factor]
            
            # 计算统计量
            mean_diff = (constructed - official).mean()
            std_diff = (constructed - official).std()
            corr = constructed.corr(official)
            rmse = np.sqrt(((constructed - official) ** 2).mean())
            
            comparison = pd.concat([comparison, pd.DataFrame({
                'Factor': [factor],
                'Constructed_Mean': [constructed.mean()],
                'French_Mean': [official.mean()],
                'Mean_Diff': [mean_diff],
                'Constructed_Std': [constructed.std()],
                'French_Std': [official.std()],
                'Correlation': [corr],
                'RMSE': [rmse]
            })], ignore_index=True)
    
    print("\n【对比统计结果】")
    print("-" * 100)
    print(comparison.to_string(index=False))
    
    # 详细分析
    print("\n【详细分析】")
    print("-" * 100)
    
    for _, row in comparison.iterrows():
        factor = row['Factor']
        corr = row['Correlation']
        mean_diff = row['Mean_Diff']
        rmse = row['RMSE']
        
        print(f"\n{factor}:")
        print(f"  相关系数: {corr:.4f}", end="")
        if corr > 0.9:
            print(" (✓ 极强相关)")
        elif corr > 0.7:
            print(" (✓ 强相关)")
        elif corr > 0.5:
            print(" (⚠ 中等相关)")
        else:
            print(" (✗ 弱相关)")
        
        print(f"  均值差异: {mean_diff:.4f}%", end="")
        if abs(mean_diff) < 0.5:
            print(" (✓ 差异小)")
        elif abs(mean_diff) < 1.0:
            print(" (⚠ 有一定差异)")
        else:
            print(" (✗ 差异较大)")
        
        print(f"  RMSE: {rmse:.4f}%")
        
        if factor == 'Mkt-RF':
            print("  说明: 使用SPY作为市场代理，与官方数据应高度相关")
        elif factor == 'SMB':
            print("  说明: 使用IWM-IVV作为简化代理，存在方法论差异")
        elif factor == 'HML':
            print("  说明: 使用IWD-IWF作为简化代理，存在方法论差异")
        elif factor == 'RF':
            print("  说明: 使用^IRX国债利率，与官方数据应接近")
    
    # 可视化对比
    print("\n【关键发现】")
    print("-" * 100)
    avg_corr = comparison['Correlation'].mean()
    print(f"• 平均相关系数: {avg_corr:.4f}")
    
    if avg_corr > 0.8:
        print("  ✓ 自建因子与官方数据高度一致")
    elif avg_corr > 0.6:
        print("  ⚠ 自建因子与官方数据基本一致，但存在方法论差异")
    else:
        print("  ✗ 自建因子与官方数据差异较大，需要改进构建方法")
    
    print("\n【差异原因分析】")
    print("-" * 100)
    print("1. 数据源差异:")
    print("   - 官方: CRSP/Compustat全市场个股数据")
    print("   - 自建: 使用ETF代理 (IWM, IVV, IWD, IWF)")
    print()
    print("2. 构建方法差异:")
    print("   - 官方: 按市值和B/M比率对所有股票分组")
    print("   - 自建: 简化方法，使用现成的风格ETF")
    print()
    print("3. 成分股差异:")
    print("   - 官方: 动态调整，覆盖所有上市公司")
    print("   - 自建: ETF成分股相对固定")
    print()
    print("4. 再平衡频率:")
    print("   - 官方: 每年6月再平衡")
    print("   - 自建: 跟随ETF的再平衡规则")
    
    return comparison


def save_comparison_results(comparison: pd.DataFrame,
                           constructed_factors: pd.DataFrame,
                           french_factors: pd.DataFrame,
                           output_dir: Path):
    """
    保存对比结果
    
    Parameters:
    -----------
    comparison : pd.DataFrame
        对比统计结果
    constructed_factors : pd.DataFrame
        自建因子
    french_factors : pd.DataFrame
        官方因子
    output_dir : Path
        输出目录
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n【保存对比结果】")
    print("-" * 70)
    
    # 保存对比统计
    comparison_path = output_dir / 'factor_comparison_statistics.csv'
    comparison.to_csv(comparison_path, index=False)
    print(f"✓ 对比统计已保存: {comparison_path}")
    
    # 保存自建因子
    constructed_path = output_dir / 'factors_constructed.csv'
    constructed_factors.to_csv(constructed_path)
    print(f"✓ 自建因子已保存: {constructed_path}")
    
    # 对齐后的对比数据
    common_index = constructed_factors.index.intersection(french_factors.index)
    if len(common_index) > 0:
        comparison_data = pd.DataFrame({
            'Mkt-RF_Constructed': constructed_factors.loc[common_index, 'Mkt-RF'],
            'Mkt-RF_French': french_factors.loc[common_index, 'Mkt-RF'],
            'SMB_Constructed': constructed_factors.loc[common_index, 'SMB'],
            'SMB_French': french_factors.loc[common_index, 'SMB'],
            'HML_Constructed': constructed_factors.loc[common_index, 'HML'],
            'HML_French': french_factors.loc[common_index, 'HML'],
            'RF_Constructed': constructed_factors.loc[common_index, 'RF'],
            'RF_French': french_factors.loc[common_index, 'RF']
        })
        
        comparison_data_path = output_dir / 'factor_comparison_timeseries.csv'
        comparison_data.to_csv(comparison_data_path)
        print(f"✓ 时间序列对比数据已保存: {comparison_data_path}")


if __name__ == "__main__":
    print("=" * 70)
    print("Fama-French因子构建与验证")
    print("=" * 70)
    
    # 构建因子
    constructor = FactorConstructor(start_date="2020-01-01", end_date="2023-12-31")
    constructed_factors = constructor.construct_all_factors()
    
    if len(constructed_factors) > 0:
        print("\n✓ 因子构建成功")
        
        # 加载Kenneth French官方数据进行对比
        try:
            from src.config import PROCESSED_DATA_DIR, TABLES_DIR
            french_factors = pd.read_pickle(PROCESSED_DATA_DIR / 'factors_processed.pkl')
            
            # 进行对比
            comparison = compare_with_french_data(constructed_factors, french_factors)
            
            # 保存结果
            save_comparison_results(comparison, constructed_factors, french_factors, TABLES_DIR)
            
        except Exception as e:
            print(f"\n⚠ 无法加载官方数据进行对比: {e}")
    else:
        print("\n✗ 因子构建失败")
