# Contributing to stock-api-python

感谢你对本项目的关注！以下是参与贡献的方式。

## 开发环境搭建

```bash
git clone https://github.com/ng-fukgin/stock-api-python.git
cd stock-api-python
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[examples]" # 安装依赖 + matplotlib（可选）
```

## 提交 PR 前检查

1. **运行 CI 检查**：确保所有 Python 文件能通过编译和导入测试
2. **测试你的改动**：如果修改了数据解析逻辑，用真实 API 验证输出正确性
3. **更新文档**：如果添加了新功能或新数据源，同步更新 README 和 CHANGELOG

## 代码风格

- 使用类型注解（type hints）
- 函数和类应有 docstring
- 保持与现有代码风格一致

## 新增数据源

如果你要接入新的数据源：

1. 在 `stock_api/stocks/` 下创建新模块（参考 `tencent.py` 或 `eastmoney.py`）
2. 实现 `StockProvider` 或自定义 Provider 类（需包含 `get_stock` / `get_stocks` / `search_stocks` / `inspect_stock` 方法）
3. 在 `stock_api/index.py` 中导出
4. 如需 K 线支持，在 `stock_api/stocks/kline.py` 中添加对应类并注册到 `AutoKline.PROVIDERS`
5. 更新 README 的「功能一览」和「数据源现状」表格
6. 更新 `auto.py` 中的 `PROVIDERS` 列表（如需加入实时行情兜底）

