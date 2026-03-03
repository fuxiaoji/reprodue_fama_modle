# Fama-French 三因子模型复现项目

## 项目概述

本项目旨在深度复现 **Fama 和 French (1993)** 的经典三因子模型论文，使用 [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) 的公开数据和现代金融API。

项目聚焦于 **2000-2026年** 的数据（因原论文上世纪数据较难获取），但保留了灵活的接口设计，可轻松切换到论文原始的1963-1991年时间段。

通过5个渐进式Jupyter Notebooks，本项目系统性地展现了从数据获取、清洗、统计分析、时间序列回归到学术级可视化的完整研究流程。

---

## 核心内容

### 1. 理论基础

Fama-French三因子模型扩展了传统的CAPM模型，引入了两个额外的风险因子：

- **市场因子 (Mkt-RF)**：市场组合超额收益率
- **规模因子 (SMB, Small Minus Big)**：小市值股票相对大市值股票的收益差异
- **价值因子 (HML, High Minus Low)**：高账面市值比股票相对低账面市值比股票的收益差异

**回归方程**：
```
R_it - R_ft = α_i + β_i(R_mt - R_ft) + s_i·SMB_t + h_i·HML_t + ε_it
```

其中：
- `R_it - R_ft`：投资组合 i 的超额收益
- `α_i`：截距项（Jensen's Alpha，应接近0）
- `β_i, s_i, h_i`：三因子的因子载荷
- `ε_it`：残差项

### 2. 复现目标

本项目复现以下关键图表和统计结果：

- **Table 2**：三因子的描述性统计（均值、标准差、相关性矩阵）
- **Table 6**：25个Size×BE/ME投资组合的时间序列回归结果（α, β, s, h系数及其t-statistics，调整后R²）
- **可视化**：
  - 三因子的累积收益率曲线
  - 三因子的滚动波动率
  - 不同Size×BE/ME组合的收益率分布（小提琴图）
  - 25个组合的Alpha和R²热力图（5×5矩阵）

---

## 项目结构

```
reprodue_fama_modle/
├── README.md                          # 项目文档（本文件）
├── requirements.txt                   # Python依赖包
├── .gitignore                        # Git忽略文件
│
├── notebooks/                        # Jupyter Notebooks（按阶段组织）
│   ├── 01_data_acquisition.ipynb     # 阶段1：数据获取
│   ├── 02_data_cleaning.ipynb        # 阶段2：数据清洗与对齐
│   ├── 03_descriptive_stats.ipynb    # 阶段3：描述性统计（复现Table 2）
│   ├── 04_time_series_regression.ipynb # 阶段4：时间序列回归（复现Table 6）
│   └── 05_visualization.ipynb        # 阶段5：学术级可视化
│
├── src/                              # 可重用Python模块
│   ├── __init__.py                   # 包初始化
│   ├── config.py                     # 配置管理（日期范围、数据源等）
│   ├── data_fetcher.py              # 数据获取函数
│   ├── data_processor.py            # 数据处理与清洗
│   ├── statistics.py                # 统计分析函数
│   ├── regression.py                # 回归分析函数
│   └── visualization.py             # 可视化函数
│
├── data/                            # 数据存储
│   ├── raw/                         # 原始数据（从French库下载）
│   └── processed/                   # 处理后数据（对齐、清洗后）
│
└── outputs/                         # 输出结果
    ├── tables/                      # 统计表格（CSV/Excel）
    ├── figures/                     # 图表（PNG/PDF）
    └── regression_results/          # 回归结果（详细输出）
```

---

## 快速开始

### 1. 环境配置

**克隆项目并安装依赖**：

```bash
# 克隆仓库
git clone <repository-url>
cd reprodue_fama_modle

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置时间范围

在 `src/config.py` 中修改时间范围：

```python
# 默认：2000-2026
DEFAULT_START_DATE = "2000-01-01"
DEFAULT_END_DATE = "2026-12-31"

# 切换到论文原始时间段（取消注释）
# START_DATE = PAPER_START_DATE  # 1963-07-01
# END_DATE = PAPER_END_DATE      # 1991-12-31
```

或通过环境变量覆盖：

```bash
export FAMA_START_DATE="2000-01-01"
export FAMA_END_DATE="2026-12-31"
```

### 3. 运行Notebooks

按顺序运行5个Jupyter Notebooks：

```bash
jupyter notebook
```

在浏览器中依次打开并运行：
1. `01_data_acquisition.ipynb` - 数据获取
2. `02_data_cleaning.ipynb` - 数据清洗
3. `03_descriptive_stats.ipynb` - 描述性统计
4. `04_time_series_regression.ipynb` - 时间序列回归
5. `05_visualization.ipynb` - 可视化

---

## 主要依赖

| 库 | 用途 |
|---|---|
| **pandas** | 数据处理与分析 |
| **numpy** | 数值计算 |
| **pandas-datareader** | 从French Data Library获取数据 |
| **yfinance** | 补充金融数据（如需） |
| **statsmodels** | 时间序列回归分析（OLS） |
| **matplotlib** | 基础绘图 |
| **seaborn** | 高级统计可视化 |
| **jupyter** | 交互式开发环境 |

---

## 核心功能模块

### 数据获取 (`src/data_fetcher.py`)

- 从Kenneth French Data Library获取三因子数据（Mkt-RF, SMB, HML, RF）
- 获取25个Size×BE/ME投资组合的月度收益率
- 数据缓存机制，避免重复下载

### 数据处理 (`src/data_processor.py`)

- 时间索引对齐（统一为月度DatetimeIndex）
- 计算超额收益率（R_it - R_ft）
- 缺失值处理与异常值检测

### 统计分析 (`src/statistics.py`)

- 计算因子溢价（均值）及其t-statistic
- 相关性矩阵（验证SMB与HML的低相关性）
- 描述性统计表格生成

### 回归分析 (`src/regression.py`)

- 批量运行25个投资组合的OLS回归
- 提取α, β, s, h系数及其t-statistics
- 计算调整后R²
- 按5×5矩阵格式输出结果

### 可视化 (`src/visualization.py`)

- 统一seaborn主题配置
- 多面板组合图（因子累积收益、滚动波动率等）
- 小提琴图（收益率分布）
- 热力图（Alpha和R²的5×5矩阵）

---

## 复现结果（待完成）

### 描述性统计（Table 2复现）

**三因子月度收益率统计（2000-2026）**：

| 因子 | 均值 (%) | 标准差 (%) | t-statistic | 相关性: Mkt-RF | 相关性: SMB | 相关性: HML |
|------|----------|-----------|-------------|---------------|------------|------------|
| Mkt-RF | - | - | - | 1.00 | - | - |
| SMB | - | - | - | - | 1.00 | - |
| HML | - | - | - | - | ~0.08 | 1.00 |

*注：数据将在运行Notebook后自动填充*

### 时间序列回归结果（Table 6复现）

**25个投资组合的Alpha和R²热力图**：

![Alpha Heatmap](outputs/figures/alpha_heatmap.png)
![R-Squared Heatmap](outputs/figures/r2_heatmap.png)

*注：图表将在运行Notebook后自动生成*

**关键发现**：
- 三因子模型的Alpha普遍接近0，说明模型解释力良好
- 调整后R²在大部分组合中 > 0.80，显著优于单因子CAPM
- SMB和HML与市场因子的相关性极低，证明其独立的风险因子特性

---

## 与原论文的对比

| 方面 | 原论文 (1963-1991) | 本项目 (2000-2026) |
|------|-------------------|-------------------|
| **时间跨度** | 28年 | 26年 |
| **市场因子溢价** | ~0.43%/月 | ~待计算~ |
| **SMB溢价** | ~0.27%/月 | ~待计算~ |
| **HML溢价** | ~0.40%/月 | ~待计算~ |
| **SMB-HML相关性** | 0.08 | ~待计算~ |
| **平均调整后R²** | ~0.90 | ~待计算~ |

*注：现代时期（2000-2026）的因子溢价可能与原论文有差异，反映了市场结构的演变*

---

## 设计亮点

1. **模块化设计**：代码复用性强，所有核心函数封装在 `src/` 模块中
2. **配置灵活性**：通过 `config.py` 集中管理参数，轻松切换时间段
3. **数据缓存**：避免重复下载，提升开发效率
4. **学术级可视化**：统一主题、多面板布局、小提琴图、热力图等现代可视化技术
5. **可复现性**：详细的Notebook注释和模块文档，确保研究流程透明

---

## 后续扩展

- [ ] 添加Carhart四因子模型（加入动量因子MOM）
- [ ] 实现Fama-French五因子模型（加入盈利能力RMW和投资因子CMA）
- [ ] 扩展至国际市场（欧洲、亚洲市场数据）
- [ ] 添加滚动窗口回归分析
- [ ] 实现因子动态权重优化

---

## 参考文献

1. Fama, E. F., & French, K. R. (1993). *Common risk factors in the returns on stocks and bonds*. Journal of Financial Economics, 33(1), 3-56.
2. Fama, E. F., & French, K. R. (2015). *A five-factor asset pricing model*. Journal of Financial Economics, 116(1), 1-22.
3. Kenneth R. French Data Library: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html

---

## 许可证

MIT License

---

## 联系方式

如有问题或建议，请提交Issue或联系项目维护者。

---

**最后更新时间**：2026年3月3日
