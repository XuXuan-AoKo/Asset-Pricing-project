# 归档与恢复依据

[逐文件迁移清单](audit/migration.csv)记录原路径、现路径、前后 SHA-256 和处理状态。可按现路径以 `archive/` 开头筛出已归档文件。[操作前清单](audit/before.csv)包括项目和隐藏运行环境的文件大小、符号链接目标。项目文件已在移动前计算 SHA-256；已安装的运行环境与其中的旧临时面板在首次盘点时仅登记路径、大小和符号链接。

| 位置 | 归档内容及用途 |
|---|---|
| `audit/before_sources_results.tgz` | 整理前的自主程序、原测试、阶段文档、表格、PNG、绘图数据和旧汇总。压缩包保留原目录层级。18 个 PDF 图像的清理前哈希见盘点表，压缩包亦已清除图像 PDF |
| `audit/previous_index.csv`、`reference_sha256.csv`、`input_checks.json` | 旧索引、指向旧目录的基准哈希和输入诊断。正式索引新增 Table I 并记录新路径 |
| `docs/` | 文件审计、论文代码映射、阶段计划、执行日志、两份阶段报告、ZIP 成员清单。其历史路径和完成时间原样保留，可用迁移清单换算现路径 |
| `scripts/` | 已由统一执行依赖取代的两个 Shell 入口与旧批量 R 调度器，供核查历史调用次序 |
| `logs/reference/`、`logs/cross_sections/` | 原有 R 与批量任务日志，含中断和重试记录。当前运行使用项目根目录 `runs/` |
| `superseded/g37/` | 曾用于规模条件的另一组股票总体与估计缓存。正式 Table III.B 使用 g38 |
| `superseded/g38/`、`superseded/high/` | 当前生产脚本未读取的额外拟合，包括高维 V 候选的旧均值估计。正式 Figure 15 使用方差选择及训练支持集 |
| `superseded/markers/` | 已被完整阶段产品校验取代的历史 ready 标记 |
| `superseded/panel_scratch/` | 早期两套各 636 月的面板。与正式面板有数值差别的版本均保留。经逐字节摘要确认相同的矩阵共享磁盘 inode |

独立运行恢复应从三个作者输入和项目根目录的统一入口开始。历史程序的路径对应整理前的目录快照。阶段报告中关于未运行实验或局部成功的结论，以其写作日期为限。本次正式结论见[复刻报告](../reports/replication_report.md)。
