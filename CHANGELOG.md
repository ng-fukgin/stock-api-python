# Changelog

All notable changes to this project will be documented in this file.

## [0.3.0] — 2026-07-28

### Added
- **统一 K 线入口 `get_klines(code, period, adjust, count, source)`**：对齐原版 stock-api 的 `getKlines` 形态，`period` 支持 `day/week/month/1m/5m/15m/30m/60m`，`adjust` 支持 `none/qfq/hfq`。`Tencent`/`Sina`/`Eastmoney`/`Auto` 均新增 `get_klines(...)` 方法。
- **MCP Server**（`stock_api/mcp.py`）：可让 Claude Code / Cursor / Cline 等 MCP 客户端直接调用行情 / K 线 / 搜索 / 诊断。提供 `get_stock`/`get_stocks`/`get_klines`/`search_stocks`/`inspect_stock` 五个工具；`pyproject` 增加 `mcp` 可选依赖与 `stock-api-mcp` 命令。
- **`get_sources()` / `get_provider_capabilities()`**：查询可用数据源与各自能力。
- **CLI `get-klines` 命令**：支持 `--period` / `--count` / `--adjust` / `--source`；搜索命令新增 `search-stocks` 别名。
- **测试套件** `tests/`：纯逻辑单测 `test_unit.py` + 轻量实时冒烟测试 `test_integration.py`（无网络自动跳过）；CI 增加 `unit-test` job 跑 `pytest`。
- 腾讯 / 东方财富 K 线新增复权支持（`adjust`：前复权 / 后复权）。

### Fixed
- 东方财富 K 线复权参数（原为硬编码前复权，现支持 `none/qfq/hfq`）。

---

## [0.2.0] — 2026-07-28

### Added
- **LICENSE** 文件（MIT），修复了 README 中指向不存在的 LICENSE 链接
- **`.gitignore`**，清理了已提交的 `.pyc` 和 `.ipynb_checkpoints` 垃圾文件
- **`pyproject.toml`**，支持 `pip install` / PyPI 发布，含完整的 classifiers 和 metadata
- **GitHub Actions CI** 工作流（语法检查 + 导入测试 + CLI 测试）
- **示例脚本**：
  - `examples/candlestick.py` — 绘制 K 线蜡烛图（含均线 + 成交量）
  - `examples/realtime_board.py` — 实时行情看板表格
  - `examples/bulk_kline_csv.py` — 批量下载 K 线到 CSV
- **SKILL.md** — AI Agent 快速上手指南
- **CONTRIBUTING.md** — 贡献指南与发布流程
- **Issue / PR 模板**
- README 重写：新增对比表、快速开始、FAQ、示例链接、K 线展示图

### Changed
- README 中修正了新浪数据源的描述：明确区分 K 线（已下线）和实时行情（不稳定但可用）
- 功能一览表中将新浪标记为 ⚠️ 不稳定（而非 ✅）
- 版本号升级至 0.2.0

### Fixed
- README_EN.md 第 5 行的 `\n` 字面字符 bug
- Auto 兜底链中新浪的角色说明更加清晰

---

## [0.1.0] — 2026-05-21

### Added
- 初始发布：腾讯、东方财富、新浪、网易四个数据源
- 实时行情（单只 / 批量 / 搜索）
- 日 / 周 / 月 / 分钟 K 线
- 多源自动兜底（Auto / AutoKline）
- CLI 命令行工具
