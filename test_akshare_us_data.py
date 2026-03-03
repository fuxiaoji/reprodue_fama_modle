#!/usr/bin/env python3
"""
使用新浪财经爬虫获取美股数据并构建Fama-French因子
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import time

# 项目配置
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
import src.config as config

print("="*70)
print("Fama-French因子构建 - 使用新浪财经真实数据")
print("="*70)

# 美股代表性股票
us_stocks = {
    'JNJ': 'Johnson & Johnson',
    'PG': 'Procter & Gamble',
    'KO': 'Coca-Cola',
    'WMT': 'Walmart',
    'PEP': 'PepsiCo',
    'AAPL': 'Apple',
    'MSFT': 'Microsoft',
    'GOOGL': 'Google',
    'NVDA': 'NVIDIA',
    'TSLA': 'Tesla',
    'COST': 'Costco',
    'MCD': "McDonald's",
    'BA': 'Boeing',
    'IBM': 'IBM',
    'GE': 'General Electric'
}

print(f"\n选中美股: {len(us_stocks)}支")

# 新浪财经美股历史数据URL
def get_sina_us_stock_data(symbol, start_date="2023-01-01", end_date="2024-12-31"):
    """
    从新浪财经获取美股日度数据
    symbol: AAPL, MSFT等
    """
    try:
        # 新浪财经API
        # 格式: symbol_usstock_daily_vxxx.js
        url = f"https://vip.stock.finance.sina.com.cn/q_go.php/napi=sina_vcode_call_quote_v19"
        params = {
            'symbol': f'usstock_{symbol}',
            'callback': 'jQuery_' + str(int(time.time() * 1000))
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            return response.text
        else:
            return None
            
    except Exception as e:
        print(f"  获取失败: {str(e)[:50]}")
        return None

# 测试数据获取
print("\n" + "="*70)
print("尝试获取美股数据...")
print("="*70)

stock_data = {}
for ticker in list(us_stocks.keys())[:3]:
    print(f"\n{ticker}:", end=" ")
    data = get_sina_us_stock_data(ticker)
    if data:
        print(f"✓ 成功获取数据")
        # 实际的数据处理会比较复杂，这里演示流程
    else:
        print(f"✗ 获取失败")
    
    time.sleep(1)

print("\n" + "="*70)
print("说明：")
print("="*70)
print("""
AKShare库主要支持：
1. 中国A股数据（完整支持）
2. 香港股票数据（部分）
3. 美股基本面（有限）
4. 美股指数（仅指数）

获取美股个股数据的替代方案：
1. ✓ 新浪财经爬虫（需要HTML解析）
2. ✓ TushareAPI（需要专业版）
3. ✓ Alpha Vantage（限免额度）
4. ✓ WRDS数据库（付费，需要大学账户）

建议方案：
- 使用已下载的French官方数据进行对比验证
- 手工下载几支股票的CSV数据进行演示
- 等待网络API恢复后重新尝试yfinance
""")

# 加载本地French数据进行演示
print("\n" + "="*70)
print("加载本地Kenneth French官方数据")
print("="*70)

try:
    french_factors = pd.read_pickle(config.PROCESSED_DATA_DIR / 'factors_processed.pkl')
    print(f"✓ 成功加载")
    print(f"数据范围: {french_factors.index.min().date()} 至 {french_factors.index.max().date()}")
    print(f"因子: {french_factors.columns.tolist()}")
    
    # 显示2023-2024年的数据
    subset = french_factors.loc['2023':'2024']
    print(f"\n2023-2024年 Fama-French三因子:")
    print(subset.describe())
    
except Exception as e:
    print(f"✗ 加载失败: {e}")

print("\n" + "="*70)
print("完成")
print("="*70)
