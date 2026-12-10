# Table I 的理论、数据与程序对照

依据为 2025 年期刊正文、作者 2023 年 5 月版 Internet Appendix 和本地 Stanford Code 包。引用附录时区分版本。路径从 `original_code/` 起算。论文版次与网盘包是否逐字节对应另见文件清单。[期刊正文](https://doi.org/10.1111/jofi.13477) · [作者上传的附录](https://www.researchgate.net/publication/340448842_Forest_Through_the_Trees_-_Internet_Appendix) · [作者资源](https://mpelger.people.stanford.edu/data-and-code)

| 论文定位 | 程序与输入输出 | 已核实的实现细节 |
|---|---|---|
| III.A、Appendix A Table A.I | `1_Portfolio_Creation/Tree_Portfolio_Creation/Step1_Combine_Raw_Chars_Convert_Quantile_Split_Yearly_Chunks.R` | 输入是已算好的 RET、LME、OP、Investment 宽表，不是 CRSP / Compustat 下载器。逐月按有效股票排序后映射到 [0,1]，取三特征、收益、size 的股票交集，生成逐年股票月表。 |
| I、III.B，Conditional Sorts | 同目录 `Step2_Generate_Tree_Portfolios_All_Levels_Char_Minmax.R` 和 `tree_portfolio_helper.R` | 枚举三个变量的四步序列（81 棵），每棵保留根、内部节点及叶，共 31 个位置。每个月在父节点内用 dplyr 的 ntile 分两桶；并列值可能被拆开，行顺序有意义。用 size 计算加权平均月收益。另存特征最小值、最大值。 |
| 同上，去重复与极端节点 | `Step3_RmRf_Combine_Trees.R`、`Step4_Filter_SingleSorted_Tree_Ports.R` | 合并列，用整条月收益向量去重复，减 RF/100。只删除同一特征连续使用四次的深度四终端（包括该特征全部 16 个方向组合）。根和浅层单特征节点保留。实施时应检查全期去重是否仅合并结构性重复。 |
| I.E，Portfolio ID | Step2–4、`2_AP_Pruning/AP_Pruning.R` | CSV 表头以字符读取。四位数字是该棵树的分裂变量序列，点后首个 1 是根，后续 1/2 表示低/高。浅层只使用变量序列的有效前缀。保存原名、R 读入名、变量路径、方向路径、深度与权重。主程序的顺序为 1=LME、2=OP、3=Investment；解释节点以实物列序为准（论文脚注 25 的变量次序与此不同）。 |
| III.B，Triple Sorts | `1_Portfolio_Creation/Triple_Sort_Portfolio_Creation/TripleSort32_Portfolios.R`、`TripleSort64_Portfolios.R` | 对同月三列各自独立 ntile，交叉取格。依次为 LME/OP/Investment，32 格为 2×4×4，64 格为 4×4×4。格内同样按 size 加权，扣 RF；对缺失超额格收益原程序赋 0，需留存格数与月份。 |
| II，Definition 1、Definition 2，Eq. (2)，Propositions 2–3 | `2_AP_Pruning/AP_Pruning.R` → `lasso_valid_par_full.R` → `lasso.R` | 对所有候选资产联合求 SDF。树收益乘以深度系数，TS 系数全为 1。用训练期均值与样本协方差构建增广回归，R 包 lars 给出完整 LASSO 路径。 |
| III.B、Figure 5，调参 | `main.R`、`3_Metrics_Collection/Pick_Best_Lambda.R` | 给定组合数取路径上第一个满足非零数的解，用 cv_3 的验证 SR 选网格，再按同一网格读取 full 的权重。这一步会改变选择和权重；正文口径须另外保留训练解。 |
| III.C、IV.E Table I | `3_Metrics_Collection/SDF_TimeSeries_Regressions.R`、`4_Plots/FigureC8ab_XSR2.R` | 前者在测试期对归一化的 SDF 组合收益作有截距 OLS；后者对各个基础资产分别估计 alpha 并计算横截面拟合度。两文件定义了同名函数，应使用独立 R 环境。 |
| Figures 6–9、14 | `4_Plots/Figure6a_7_8_SR_Plot_XSF.R`、`Figure6b_C2ab_C4_C5_SDF_AlphaT.R`、`Figure6c_C2c_XSR2_Plot.R`、`Figure9{a,b}*`、`Figure14_FF10_SDF_SR_Nport.R` | 汇总表驱动的作图脚本。存在绘图代码不等于已提供各模型的训练流程和全部输入。Figure 10、11、12 中部分图另用 Python Notebook。 |

## AP Pruning 的等价形式

令 $A=\hat\Sigma+\lambda_2 I$、$m=\hat\mu+\lambda_0\mathbf1$。Definition 1 的加权定价误差目标为 $\frac12(m-Aw)^\top A^{-1}(m-Aw)+\lambda_1\lVert w\rVert_1$。展开并略去与权重无关的常数，得到 $\frac12w^\top Aw-m^\top w+\lambda_1\lVert w\rVert_1$。Definition 2 的 Eq. (2) 以预算约束和目标收益下限追踪有效前沿，在方差上加入 LASSO 与 ridge 惩罚，再用验证 SR 选切点。Proposition 2 说明目标收益与均值收缩的对应关系。Proposition 3 给出非零权重上的一阶条件。正文均值位移的记号和实作的无量纲网格需要换算。[Section II](https://doi.org/10.1111/jofi.13477)

作者附录 IA.2.4–IA.2.5 与 R 实作对应如下。

1. 对深度 $d_j$ 的组合使用 $a_j=2^{-d_j/2}$，基于缩放后的训练收益计算 $\hat\mu,\hat\Sigma$。代码中的位移是 $\lambda_0\bar\mu\mathbf1$，其中 $\bar\mu$ 是跨组合均值。
2. 保留特征值大于 $10^{-10}$ 的特征空间，数量最多为 $\min(T,N)$。由此构造 $S=V D^{1/2}V^\top$、$y_0=VD^{-1/2}V^\top(\hat\mu+\lambda_0\bar\mu\mathbf1)$。此处的逆平方根只作用在保留的空间。
3. 设计矩阵纵向堆叠 $S$ 与 $\sqrt{\lambda_2}I$，响应纵向堆叠 $y_0$ 与零向量。调用 `lars(type="lasso", normalize=FALSE, intercept=FALSE)`，用路径上的非零个数锁定目标维数。原收益权重为 $b_j=a_j\beta_j/|\sum_i a_i\beta_i|$。节点收益的缩放不能重复应用。
4. 论文版网格由 README 和主程序注释给出，$\lambda_0=0,0.05,\ldots,0.9$，$\lambda_2=10^{-s},\ s=5,5.25,\ldots,8$，共 247 对，每个横截面各自选参。主程序实际启用 3×3；简版只用一对。固定示例值不能作为独立验证的最优值。[作者附录 IA.2.5](https://www.researchgate.net/publication/340448842_Forest_Through_the_Trees_-_Internet_Appendix)

## 统计口径与代码差异

- 636 个月中第 1–240 行为 1964-01 至 1983-12，第 241–360 行为 1984-01 至 1993-12，第 361–636 行为 1994-01 至 2016-12。论文所述训练权重固定；代码对 `full` 重估使用前 360 行。其验证 SR 来源仍是训练 240 行拟合再投到接下来的 120 行。默认 `fullCV=FALSE` 不平均早期折；TS 虽生成额外折，基准选择器只读 cv_3。
- 原程序逐组参数也写 test_SR，但选择器以 valid_SR 最大值选参数。实施时测试数据独立封存，只在模型冻结后评价；固定验证路径的并列、缺失目标维数或零权重和不能靠测试 SR 解决。
- SDF 收益 $r=R^{ex}b$ 的月度 SR 为均值除以样本标准差。alpha 回归用 $r/\bar r_{test}$，截距对应均值为 1 的尺度；机械地把原收益回归截距乘 100 会改变结果。归一化是事后报告尺度，不用于估权。t 值取 R 的 `summary(lm)` 常规 OLS 标准误。
- III.C 的 adjusted uncentered XS-R² 为 $1-\frac{N}{N-K}\frac{\sum_i\hat\alpha_i^2}{\sum_i(\bar R_i^{ex})^2}$。R 脚本的自由度扣除 `ncol(X)`（含截距）。需保存未调整值及调整值；分母自由度非正时不报告。AP10×FF11 在 Table I 为破折号。
- `main.R` 默认各类 SDF 回归都传入 10 个资产文件，另算的 TS32/64 权重没有自动送入这三次回归。回归输出文件也不含 K，反复调用可能同名覆盖。为 Table I 应显式传 AP10、AP40、TS32、TS64 并隔离输出目录。
- 两个回归脚本的 FF3 分支用 `length(factor)` 构造常数列，data.frame 的 length 返回 3。测试期 276 行可循环填充，但这不是清晰的行数约束。应检查实际矩阵常数列及样本数；另核对数据列标题，代码用列号取因子。
- Appendix B Table B.II 的第 16 行 AP10 SR 为 0.65；该行 FF3 alpha 为 1.06，Table I 为 0.94。本文作业的对照源固定为 IV.E Table I，附表数字仅记录为版本内差异。两表没有提供足够信息判定成因。[Table I 与 Appendix B](https://doi.org/10.1111/jofi.13477)

## 文件实测补充

- 正文 Eq. (1) 是 managed portfolios 对条件 SDF 投影的 spanning 要求。Definition 1 的加权定价误差在正文没有另编公式号；Definition 2 的约束优化才是 Eq. (2)。
- R 中的列号与 Data.zip 表头不完全一致。按实际表头，FF3 是 Mkt-RF/LME/BEME；脚本的 FF5 是这三列加 Investment/r12_2，XSF 是 Mkt-RF/LME/Investment/r12_2。按 III.C 的经济定义，后两者均应包含 OP 和 Investment。FF11 用 Mkt-RF 和全部十个特征因子。本次分别保留两套结果；按名称使用的是配套的 tradable factors，并未另行引入当前 French Data Library 的 SMB/HML 等序列。
- 在 1964-01、1984-01、1994-01、2016-12，依照 R 主程序的变量次序与 ntile 切分，从独立股票宽表还原十个公开节点的价值加权收益。每列均需扣 RF 一次才与公开值一致。日期匹配优先使用宽表真实日期。
