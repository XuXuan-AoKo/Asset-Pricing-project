# 第一阶段文件审计

2026-12-09，项目根目录为 `/home/aoko0619/pricing/ap_trees_replication`。首次递归检查时，项目内已有七个目录，均为零个文件。上一级有 Python 虚拟环境 `.venv/`。以下是本次从 Markus Pelger 的官方入口取得并校验的资料。代码、配套数据和独立发布的研究数据是三个不同档案。[Stanford Data and Code](https://mpelger.people.stanford.edu/data-and-code)

## 归档及文件级清单

| 本地文件 | 普通文件数 | ZIP 字节数 | SHA-256 |
|---|---:|---:|---|
| original_code/Code.zip | 45 | 2,653,460 | f3fdf5f9b0c0b592de759bef8c944b216b031161ed350d0d58e93954624e6aae |
| original_data/Data.zip | 3,715 | 1,059,883,209 | f230e95ecae93db17f60576529e8055e0992f9e3648f5d554b1eef0177283de1 |
| author_outputs/AP_Tree_Portfolios.zip | 88 | 4,481,657,913 | 5546eb7155ec585341fd5e0d969f61d47f3b70e5e674d6aca4cb86d61534253a |

三个 ZIP 都通过逐成员 CRC 检查。3,848 个文件的原路径、未压缩字节数及 CRC 均列在 [archive_members.csv](archive_members.csv)。`Code.zip` 同时按原路径展开供审阅。两份数据档案以 ZIP 保留，审计脚本直接读成员；另取出本题公开 AP10 小表，与整包对应成员逐字节一致。目录名 `author_outputs/` 沿用工作区约定，其中也有股票层输入。

| 目录 / ZIP 内部目录 | 数量与格式 | 主要用途 |
|---|---|---|
| original_code/ 顶层 | 6 个文件 | main.R、main_simplified.R、简版 Rmd、带示例输出的 nb.html、readme_data.docx、空 .Rhistory |
| 1_Portfolio_Creation/ | 13 个文件 | 宽表拼接、分位数转换、条件树和 TS32/64、双重排序和单特征组合。文件名含 Decile 的脚本实际切 5 组。 |
| 2_AP_Pruning/；3_Metrics_Collection/ | 分别 3 个 R 文件 | 对候选收益做深度缩放、SDF 求解及交叉验证；选择超参数、提取权重、时间序列回归和 SR 汇总 |
| 4_Plots/ | 20 个文件 | R 图表与 5 个 Python Notebook，另有 5 个 Notebook 检查点。整个代码包共 29 个 .R 文件。 |
| Data.zip → data_chunk_files_quantile/LME_OP_Investment/ | 53 个 CSV，293,492,163 字节 | 作者加噪年度演示表，2,551,309 条股票月记录。9 列为 yy、mm、date、permno、ret、LME、OP、Investment、size。前三个特征值是截面分位，size 用于价值加权。 |
| tree_portfolio_quantile/ | 665 个 CSV，472,368,239 字节 | 含 LME_OP 与 LME_OP_Investment 两个横截面。单树月收益、上下界、合并及过滤后收益。目标合并收益有 636 行，过滤前 1,555 列，过滤后 1,507 列，含根。 |
| ts_portfolio/；ts64_portfolio/ | 各 1 个 CSV | 目标截面的 636×32、636×64 超额收益矩阵，按行隐含月份。 |
| factor/ | 2 个 CSV | tradable_factors.csv 有 636 行、13 列（日期、11 因子、rf）；rf_factor.csv 无表头，636×1，以百分数记。 |
| TreeGridSearch/；TSGridSearch/；TS64GridSearch/ | 分别 995、999、999 个 CSV | 每类都有 cv_1、cv_2、cv_3、full 各 247 份路径结果，含有效资产数、SR、权重；另有汇总及回归结果。独立选中权重文件分别为树 K=10、TS32 K=10/32、TS64 K=10/64。树 K=40 可从路径恢复。 |
| AP_Tree_Portfolios.zip → characteristics/ | 50 个 CSV，4,476,072,935 字节 | 包含 RET、LME、OP、Investment、其他特征宽表以及 date、rf_factor。四张目标宽表均覆盖 1963-01 至 2016-12，共 648 行。除日期列外各有 31,024、31,021、23,690、22,089 个股票标识；须按标识匹配。 |
| AP-Tree 3 characteristics/ | 36 个 CSV，4,611,386 字节 | 每个三特征实验各一份已选择的 10 节点收益。本题 LME_OP_Investment_ports_10.csv 含 YYYYMM 和 10 个路径列，共 636 个月。没有这一组的 40 节点文件或 SDF 权重。 |
| AP-Tree 10 characteristics/ | 2 个 CSV，955,894 字节 | Char10_Tree10_ports_60 与 Char10_Tree40_ports_60 均为日期加 60 列，是高维实验发布结果。 |
| replication/、tests/、outputs/、docs/ | 本次复刻文件 | 只读审计与归档结果回算程序、可重复测试、数值与日志。outputs/figures/ 供后期作图。 |

## 数据层级与许可证

作者 README 明示，受 WRDS 共享许可限制，Code 配套的年度股票文件对收益和原始市值加了噪声。Step1 的扰动标准差均为 0.05，收益下限 −0.99，size 下限 0.01。本次没有生成噪声。另一个公开档案确有 RET 和企业特征宽表，已用其中四个月数据恢复正式发布的 AP10 节点。它给出一条可检验的正式输入路径。更上游的 CRSP 原始交易/退市记录、Compustat 财报和公告日期、CCM 链接及原始提取程序仍缺失；从零重建这些字段涉及机构数据库许可。[作者 Code](https://www.dropbox.com/scl/fo/6exb7jb9kctgxnosejwu4/h?dl=0&rlkey=1t89bhr0pj1fwyhlvx6d9yw9c) · [Data for Code](https://www.dropbox.com/scl/fo/z5r2qm0lsi1rnc3sop6mx/h?dl=0&rlkey=zis71edhnmygr3a4ftqzeupco) · [AP-Tree Portfolios and Characteristic Data](https://www.dropbox.com/scl/fo/0c6j15c75a8va9cercl3r/h?dl=0&rlkey=9rn538lur38a4j2c98y3sfa2o) · [WRDS](https://wrds-www.wharton.upenn.edu/)

## 论文及尚缺资料

| 资料 | 实际状态与取得入口 |
|---|---|
| 2025 年正式正文 PDF | 在线核对了期刊 HTML 和出版方提供的 60 页 PDF（Table I 在印刷页 2482），本地 PDF 下载返回 HTTP 403。`paper/` 暂无 PDF。[期刊](https://doi.org/10.1111/jofi.13477) · [出版方提供的 PDF 页面](https://www.researchgate.net/publication/395195617_Forest_through_the_Trees_Building_Cross-Sections_of_Stock_Returns) |
| jofi13477-sup-0001-InternetAppendix.pdf | Wiley 列为 7.3 MB，下载返回 403。在线核对了 Pelger 上传的 2023 年 5 月作者稿 IA.2.5；尚未逐页验证出版附件版本。[Supporting Information](https://onlinelibrary.wiley.com/doi/10.1111/jofi.13477#support-information-section) · [作者附录入口](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3569264) |
| jofi13477-sup-0002-ReplicationCode.zip | Wiley 列为 101.6 MB，下载返回 403。Stanford 三包已检查，二者版本关系仍待期刊包到位后核对。[期刊复刻包](https://onlinelibrary.wiley.com/action/downloadSupplement?doi=10.1111%2Fjofi.13477&file=jofi13477-sup-0002-ReplicationCode.zip) |
| 最终估计的完整权重与数据字典 | 独立投资组合发布包没有 Table I 四个 SDF 的权重；Data.zip 权重可与演示输入交叉验证。正式拟合需从已查明的股票宽表生成，或取得对应版本的归档。股票字段构造、会计发布时间、DLRET 等仍应由上游记录或作者文档核实。 |

## 运行环境判定

主程序是 R，路径解析依赖 RStudio 编辑器上下文。作者注释给出 rstudioapi 0.15.0、lars 1.3、ggplot2 3.4.4、dplyr 1.1.4、doSNOW 1.0.20、foreach 1.5.2。Step3 加载 lattice；绘图脚本还出现 foreign、plm、lmtest 等。未提供 R 版本锁、完整依赖清单或容器。README 的测试机器为 2020 MacBook Pro、M1、16 GB。五个非检查点 Notebook 标记 Python 3.8.10，引用 NumPy、pandas、Matplotlib，未锁包版本。核心计算没有识别出 MATLAB、商业优化器依赖。

本机 Ubuntu 24.04.3 LTS x86_64，PATH 未找到 R、Rscript、RStudio、MATLAB 或 Octave。现有 Python 3.12.3 环境可导入 NumPy 2.5.5、pandas 2.3.3、SciPy 1.18.1、statsmodels 0.15.0。已记录审计环境的包版本。原 R 入口不能直接在此环境运行，其默认网格和输入也不对应正式实验。[本地审计依赖](../replication/requirements-audit.txt)

### 本次恢复的 R 环境

第一阶段结束后，已在项目私有前缀 `.runtime/r/` 安装 R 4.3.3、lars 1.3、dplyr 1.1.4，BLAS 为 OpenBLAS 0.3.34。通过显式工作目录直接调用函数，表格计算无需 RStudio。完整 Linux x86-64 环境的包 URL 和校验码见 [环境锁](../replication/r-linux-64.explicit.txt)，实际加载版本见 [sessionInfo](../outputs/intermediate/clean/sessionInfo.txt)。
