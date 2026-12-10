# 复刻日志

## 2026-12-09 第一阶段

1. 从工作区根目录以 `rg --files --hidden`、`find ap_trees_replication`、`du` 检查文件与目录，确认初始项目为空。按 00 的三个官方链接用 curl 下载 ZIP，保留原件，使用 Python zipfile.testzip() 校验全部成员，重新哈希本地档案。目录索引保存在 archive_members.csv。首次受限网络不能连接代理，获准联网后下载；长传输超时且端点不支持续传，改用标准下载链接并单取三特征子目录交叉校验，最终取得了三个完整档案。Wiley 的 PDF / ZIP、SSRN 和 ResearchGate 的本地 PDF 下载返回 403。网页端能读 2025 出版正文和 2023 作者附录。未将 HTML 错误页保存为论文。
2. 解读 readme_data.docx 的文档 XML，核对 main.R、main_simplified.R/Rmd、示例 notebook 输出、Step1–4、树/TS helper、lars 路径、选择器及统计脚本。主程序是 R；本地最初未发现 R / Rscript。作者固定示例会输出测试 SR 0.589；此数是作者演示，独立于本次回算。
3. 只读检查 Data.zip 的 53 个年度文件和作者股票宽表。演示 yy/mm 全部比 date 晚 12 个月。独立宽表实际有 648 个月，若从第 1 行标为 1964-01，就会误用 1963-01。在正式输入上按年月和 PERMNO 匹配，抽查三段首月及最后一月，复建 AP10 的十条路径。本步骤验证单位、日期、VW、RF 和节点身份。
4. 只读回放作者保存的路径。固定阶段只读 cv_3 的 portsN 与 valid_SR，逐对网格取首个 K 解，再按验证最大值选参数。逐列校验节点和权重名称。模型冻结后读取测试收益、因子和 full 权重。论文原值仅在统计量计算结束时合并。回放不调用优化器，不生成股票收益，不使用测试指标决定模型。

| 档案目标 | 验证最大 SR | 网格索引 i,j（从 1 起） | 训练固定权重的测试 SR | 360 月重估权重的测试 SR |
|---|---:|---|---:|---:|
| AP10 | 0.829935 | 16,13 | 0.623404 | 0.599823 |
| AP40 | 1.091751 | 15,9 | 0.583052 | 0.618827 |
| TS32 | 0.612917 | 19,1 | 0.431812 | 0.472188 |
| TS64 | 0.518570 | 19,1 | 0.428061 | 0.538851 |

四组均唯一取最大。按 README 全网格，以上索引依次对应 (0.75, 1e−8)、(0.70, 1e−7)、(0.90, 1e−5)、(0.90, 1e−5)。归档路径文件只记索引，不嵌入 λ 本身。树包的 valid_SR_10.csv 实为 1×1 汇总，不能替代 19×13 的验证搜索。树 cv_3/full 在索引 (1,1) 与 (4,13) 的解矩阵分别只相差约 1.8e−13 和 1.9e−12；示例和大网格共用路径文件名，不能由文件名断言每个档案解的运行命令。以上均为 Data.zip 数据版本，逐行数值及源文件见 outputs/intermediate/archive_selection.csv。

## 复跑轻量核查

以下命令从 ap_trees_replication/ 执行。审计环境位于上一级 .venv；库版本见 replication/requirements-audit.txt。没有改动任何 original_code 脚本。

```bash
../.venv/bin/python replication/audit_inputs.py
../.venv/bin/python replication/check_public_nodes.py
../.venv/bin/python replication/replay_table1.py
../.venv/bin/python -m unittest discover -s tests -v
```

验证项包括公开文件与原 ZIP 字节一致、日期连续、四个边界月的 40 个节点收益、回放 SR 与档案 SR 相符、正式核验值与诊断值按来源写入对应列。CSV 路径列须按字符串读取，保留浅层方向码。审计程序的 Python 统计回算没有重新实现 AP Pruning。

## 输入与统计核查记录

| 风险 | 实测、来源与剩余限制 |
|---|---|
| 特征前视与会计可得日期 | Table A.I 定义 LME 为上月底市值，OP 为年度营业利润相对账面权益，Investment 为相邻财年资产增长率；会计变量六月末更新。公开宽表按收益月使用预构造值；四个月复建支持此索引。未取得原始公告日期、历史更正和提取程序，不能据此证明所有特征无前视。 |
| 日期及收益对齐 | 正式宽表与公开节点按 YYYYMM 检查，三段为 240/120/276。演示数据 636 个年月标签全部偏移 12 个月；不能只给匿名收益矩阵补上官方日历并视为正式数据。 |
| 退市、筛选与缺失 | Step1 按可用变量和 PERMNO 取交集。演示年度表 2,551,309 行；键重复、任一列缺失、非正市值均为 0。Step1 未展示 RET 与 DLRET 的合并，退市口径待证。上游证券/交易所筛选及会计源字段回溯仍待核实。 |
| VW 与空格 | 标签 1964-01 的演示数据 504 只股票，VW 根总收益 0.04963079，EW 为 0.07435784。复建树第一层低组和 TS 的全部 32/64 格；TS 上最大绝对差分别低于 3.2e−16 / 4.8e−16，当月无空格。其他月份空格循原代码扣 RF 后填零的规则。 |
| 单位和 RF | 配套 rf_factor.csv 与 tradable_factors.csv 的 rf 列相差 100 倍，换算后最大差 <2e−18。正式 1964-01 的 562 只股票根总收益 0.02959559，减 0.003 得公开超额收益 0.02659559。四个月全部 10 条路径验证同一规则。 |
| 协方差病态与深度 | 树的候选数大于训练月份，协方差秩最多 239。作者只保留特征值 >1e−10 的子空间，ridge 增广后求 LASSO 路径。深度 0–4 数量为 1、6、36、216、1,248，共删 48 个单特征终端。 |
| 验证、SR 和权重 | 验证用第 241–360 行。回放没有在测试期选参；月 SR 用 ddof=1，无年化。作者复估与固定训练权重两条路径已分别报告。 |
| Alpha 与 XS-R² | 截距基于测试期均值归一为 1 的 SDF 组合，普通 OLS t。XS-R² 逐资产、无中心化并扣自由度（含常数项）。FF5/XSF 核对到实际列序差异，保留 by_name 与 R_column_positions 两组结果。 |

## 2026-12-09 进入正式 Table I

在完成代码、数据、日期审计并汇报四个月的节点核对结果后，按用户的“继续执行”推进。预先指定 Definition 1 的固定训练权重作主口径、作者代码 360 月重估作次口径。主因子规格按表头经济名称，另保留脚本按位置的规格。四组目标数来自论文的实验设计；四个 SR 对照数保存在单独的 table1_published.csv，拟合器不读取该表。

准备程序以字典对应四个宽表的股票列，按真实年月筛选。为避免原 Step1 把第 1 行当 1964-01，以及 Linux 上 lme.csv/LME.csv 的大小写差别，用独立的逐月输入适配器写年度表。保留 R 的全截面平均秩算法，先排再取股票交集；按 RET 列序打破后续 ntile 的并列。每次重新生成 53 个无新增噪声文件。该改动只在 replication/ 中，未改写作者文件。

R 环境采用项目内 micromamba 前缀 .runtime/r。拟合与回归调用原 lars、树分裂、TS 和回归函数，绕过 IDE 目录推断、自动安装与整篇绘图入口。R 包来源为 conda-forge。正式流程的执行入口是 replication/run_table1.sh。

私有环境实际为 R 4.3.3、OpenBLAS 0.3.34、LAPACK 3.12.0、dplyr 1.1.4、lars 1.3。完整 117 个包已按构建号与 MD5 锁定。运行前以原 lasso.R 在实际配套 TS32 上重算验证 SR 和权重；另在配套树的同一参数点，K=10 和 40 的权重与归档最大差分别为 3.51e−12、9.10e−12。正式输入的 1964 年 12 个月 10 个节点与作者正式 CSV 的最大差为 9.1e−17。

真实年月的四变量交集共 2,596,369 个有效股票月，每月 562–6,961 只股票，输入键唯一，市值全正。TS32 无空格，TS64 的 636×64 个月份格中共 6 个空格，采用原函数扣 RF 后将 NA 超额收益置零的处理。逐月基数及收益范围留在 clean/monthly_universe.csv。原分裂代码按年度并行（8 个进程），拟合按 ridge 并行（5 个进程），每个进程限定 1 个 BLAS 线程。

对独立宽表中的 OP 与 Investment 原始数值，额外比较相邻月均有观测的同一股票。采用相对容差 1e−10、绝对容差 1e−12，1964–2016 年检测到的全部变动只出现在七月收益对应的输入行（OP 236,370 对，Investment 216,356 对）。这与六月末更新、用于七月持仓一致；不可观测的原始公告日期仍无法从面板反推。结果保存在 clean/accounting_updates.csv。

### 正式计算记录

以下为实际命令，工作目录为项目根。run_table1.sh 将输入、拟合、回算及验证串联，可在已固定依赖的环境中完整重跑。

```bash
../.venv/bin/python replication/prepare_clean_inputs.py
../.venv/bin/python replication/check_clean_universe.py
../.venv/bin/python replication/check_accounting_dates.py
OPENBLAS_NUM_THREADS=1 .runtime/r/bin/Rscript --vanilla replication/fit_clean_table1.R smoke
OPENBLAS_NUM_THREADS=1 AP_WORKERS=8 .runtime/r/bin/Rscript --vanilla replication/build_clean_returns.R
OPENBLAS_NUM_THREADS=1 AP_WORKERS=5 .runtime/r/bin/Rscript --vanilla replication/fit_clean_table1.R
../.venv/bin/python replication/evaluate_clean.py
OPENBLAS_NUM_THREADS=1 .runtime/r/bin/Rscript --vanilla replication/check_clean_metrics.R
OPENBLAS_NUM_THREADS=1 .runtime/r/bin/Rscript --vanilla replication/check_author_fits.R
../.venv/bin/python -m unittest discover -s tests -v
```

| 正式模型 | 验证 λ₀、λ₂ | 验证 SR | 训练 240 个月权重的测试 SR | 重估 360 个月权重的测试 SR |
|---|---|---:|---:|---:|
| AP10 | 0.15，1e−8 | 1.086822 | 0.611619 | 0.646327 |
| AP40 | 0.15，5.6234132519e−6 | 1.186070 | 0.603347 | 0.690008 |
| TS32 | 0.90，1e−5 | 0.708518 | 0.495934 | 0.506873 |
| TS64 | 0.90，1e−5 | 0.547432 | 0.437691 | 0.527756 |

实际使用的三个候选收益矩阵分别为 636×1507、636×32、636×64。全样本的公开十条节点与正式候选矩阵对应列的最大绝对差为 1.0131e−15。每个模型 247 项验证成绩已保存到 clean/*_validation.csv。八组冻结权重在 clean/*_weights.csv。tree_paths.csv 逐列解码完整路径；test_returns.csv 存放每个模型与权重窗口的 276 个测试收益。配置中仅有一个特征三元组。用作者原回归与横截面统计函数重算，所有可用 alpha、t、XS-R² 与 Python 回算通过精度核验。六项自动化测试通过。完整数值差异见表格，四个 SR 的主要差距来自估权窗口，t 值残差仍未定位。已逐文件核验本地展开的 45 个作者文件与原 ZIP 字节一致。[产物 SHA-256](../outputs/intermediate/clean/data_sha256.csv)

额外对照只在验证选参和正式评价完成后执行。用冻结的四组 λ 在未经修改的 AP_Pruning.R 入口重跑完整 LARS 路径，核对两个估权窗口的选中列与权重。这个检查读取测试月以回放原函数，但不会改变已经冻结的权重、模型或网格。

原 R 剪枝入口的八组结果全部通过。四个模型在两个窗口的非零资产集合逐一相同，最大权重绝对差为 1.073×10⁻¹¹ 以下，测试月 SR 的最大绝对差为 2.322×10⁻¹³ 以下。再次运行六项自动化测试均通过，已核对十个正式产物的 SHA-256。[原 R 检验逐项结果](../outputs/intermediate/clean/original_R_winner_checks.csv)
