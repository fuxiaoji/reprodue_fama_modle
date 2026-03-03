"""
配置模块 - Configuration Module

集中管理项目的所有配置参数，包括日期范围、数据源URL、因子名称等。
可通过修改此文件轻松切换不同的时间段（如论文原始的1963-1991或现代的2000-2026）。
"""

import os
from pathlib import Path

# ==================== 项目路径配置 ====================
# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
TABLES_DIR = OUTPUTS_DIR / "tables"
FIGURES_DIR = OUTPUTS_DIR / "figures"
REGRESSION_DIR = OUTPUTS_DIR / "regression_results"

# 确保目录存在
for dir_path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, TABLES_DIR, FIGURES_DIR, REGRESSION_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


# ==================== 时间范围配置 ====================
# 默认时间段：2000-2026（现代数据，易于获取）
DEFAULT_START_DATE = "2000-01-01"
DEFAULT_END_DATE = "2026-12-31"

# 论文原始时间段（可选，用于复现原始论文结果）
PAPER_START_DATE = "1963-07-01"
PAPER_END_DATE = "1991-12-31"

# 当前使用的时间段（可通过环境变量覆盖）
START_DATE = os.getenv("FAMA_START_DATE", DEFAULT_START_DATE)
END_DATE = os.getenv("FAMA_END_DATE", DEFAULT_END_DATE)


# ==================== 数据源配置 ====================
# Kenneth French Data Library URLs
FRENCH_DATA_LIBRARY_BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html"

# 数据集名称（用于pandas_datareader）
FRENCH_FACTORS_DATASET = "F-F_Research_Data_Factors"  # 三因子数据：RM-RF, SMB, HML, RF
FRENCH_25_PORTFOLIOS_DATASET = "25_Portfolios_5x5"   # 25个Size×BE/ME投资组合

# 数据频率
DATA_FREQUENCY = "monthly"  # "monthly" 或 "daily"


# ==================== 因子和投资组合配置 ====================
# 三因子名称
FACTOR_NAMES = {
    "MKT": "Mkt-RF",  # 市场超额收益
    "SMB": "SMB",     # 小市值效应（Small Minus Big）
    "HML": "HML",     # 价值效应（High Minus Low）
    "RF": "RF"        # 无风险利率
}

# 25个投资组合的维度
SIZE_QUINTILES = ["Small", "2", "3", "4", "Big"]  # 市值五分位
BM_QUINTILES = ["Low", "2", "3", "4", "High"]     # 账面市值比五分位

# 投资组合命名规则
PORTFOLIO_NAMES = [f"{size}_{bm}" for size in SIZE_QUINTILES for bm in BM_QUINTILES]


# ==================== 统计分析配置 ====================
# 显著性水平
SIGNIFICANCE_LEVELS = {
    0.10: "*",    # 10% 水平
    0.05: "**",   # 5% 水平
    0.01: "***"   # 1% 水平
}

# 回归分析配置
REGRESSION_CONFIG = {
    "add_constant": True,      # 是否添加常数项（截距）
    "robust": True,            # 是否使用稳健标准误
    "newey_west_lags": None    # Newey-West调整的滞后阶数（None表示不使用）
}


# ==================== 可视化配置 ====================
# 可视化主题
VIZ_THEME = "seaborn-v0_8-muted"  # seaborn主题
COLOR_PALETTE = "muted"            # 色板：muted, colorblind, deep等

# 图表DPI（分辨率）
FIGURE_DPI = 300  # 高分辨率，适合期刊发表

# 图表样式
FIGURE_CONFIG = {
    "dpi": 300,                    # 图表分辨率
    "figsize": (12, 8),            # 默认图表尺寸
    "font_family": "sans-serif",   # 字体
    "font_size": 10,               # 字体大小
    "save_format": ["png", "pdf"]  # 保存格式
}

# 热力图配色
HEATMAP_CMAP = "RdYlGn_r"  # 红黄绿（反转），红色表示差，绿色表示好

# Alpha热力图的中心值（理想的alpha应该为0）
ALPHA_HEATMAP_CENTER = 0.0


# ==================== 缓存配置 ====================
# 是否启用数据缓存（避免重复下载）
ENABLE_CACHE = True
CACHE_EXPIRY_DAYS = 7  # 缓存过期天数


# ==================== 日志配置 ====================
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL


# ==================== 辅助函数 ====================
def get_date_range(start_date=None, end_date=None):
    """
    获取日期范围，如果未指定则使用配置的默认值
    
    Parameters:
    -----------
    start_date : str, optional
        开始日期，格式：YYYY-MM-DD
    end_date : str, optional
        结束日期，格式：YYYY-MM-DD
    
    Returns:
    --------
    tuple : (start_date, end_date)
    """
    start = start_date or START_DATE
    end = end_date or END_DATE
    return start, end


def get_paper_date_range():
    """
    获取论文原始时间段
    
    Returns:
    --------
    tuple : (start_date, end_date)
    """
    return PAPER_START_DATE, PAPER_END_DATE


def print_config_summary():
    """
    打印当前配置摘要
    """
    print("=" * 60)
    print("Fama-French三因子模型 - 配置摘要")
    print("=" * 60)
    print(f"时间范围: {START_DATE} 至 {END_DATE}")
    print(f"数据频率: {DATA_FREQUENCY}")
    print(f"三因子: {', '.join(FACTOR_NAMES.values())}")
    print(f"投资组合数量: {len(PORTFOLIO_NAMES)}")
    print(f"数据缓存: {'启用' if ENABLE_CACHE else '禁用'}")
    print(f"可视化主题: {VIZ_THEME}")
    print("=" * 60)


if __name__ == "__main__":
    # 测试配置
    print_config_summary()
    print(f"\n项目根目录: {PROJECT_ROOT}")
    print(f"数据目录: {DATA_DIR}")
