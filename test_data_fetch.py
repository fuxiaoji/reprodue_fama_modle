"""
快速测试数据获取功能
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src import config
from src.data_fetcher import FrenchDataFetcher

print("开始测试数据获取功能...")
print("="*70)

# 创建数据获取器（使用较短的时间范围进行测试）
fetcher = FrenchDataFetcher(
    start_date="2020-01-01",
    end_date="2023-12-31",
    use_cache=True
)

try:
    # 测试获取三因子数据
    print("\n测试1：获取三因子数据")
    print("-"*70)
    factors = fetcher.fetch_french_factors()
    print(f"✓ 三因子数据获取成功！形状: {factors.shape}")
    print(f"  列名: {list(factors.columns)}")
    print(f"  时间范围: {factors.index[0]} 至 {factors.index[-1]}")
    
    # 测试获取投资组合数据
    print("\n测试2：获取25个投资组合数据")
    print("-"*70)
    portfolios = fetcher.fetch_25_portfolios()
    print(f"✓ 投资组合数据获取成功！形状: {portfolios.shape}")
    print(f"  投资组合数量: {len(portfolios.columns)}")
    print(f"  时间范围: {portfolios.index[0]} 至 {portfolios.index[-1]}")
    
    print("\n" + "="*70)
    print("✓ 所有测试通过！数据获取功能正常工作。")
    print("="*70)
    
except Exception as e:
    print(f"\n✗ 测试失败: {str(e)}")
    print("\n可能的原因:")
    print("  1. 网络连接问题")
    print("  2. pandas_datareader未正确安装")
    print("  3. French Data Library暂时不可用")
    print("\n解决方案:")
    print("  - 检查网络连接")
    print("  - 运行: pip install pandas-datareader")
    print("  - 稍后重试")
    import traceback
    traceback.print_exc()
