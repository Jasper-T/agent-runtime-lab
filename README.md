# Agent Runtime Lab

从单个 Agent 的执行循环出发，逐步验证把 Agent 封装成工具、交给 Supervisor 调用的设计。

- [框架设计](docs/architecture.md) 记录职责、取舍与扩展边界。
- [阶段计划](docs/roadmap.md) 记录每个阶段的实验和验收条件。

每次增加一种行为，在同一份变更里更新示例、测试与相关设计。用 Git 历史保留旧版本，避免按阶段复制多份框架。

## 01 · 跑通最小循环

使用 Python 3.10+ 标准库，在仓库根目录运行。无需联网或密钥。

```bash
python -m examples.tracking
python -m unittest discover -s tests -v
```

先看[逐轮讲解](docs/01-single-agent.md)，再看[运行循环](runtime.py)、[模拟模型和工具](examples/tracking.py)、[回归测试](tests/test_runtime.py)。

当前已实现阶段 01。示例通过规则模拟模型决策，真实执行两个本地查询函数。阶段 02 使用相同的 run 函数接入真实模型。

## 02 · DeepSeek Chat Completions

[逐轮阅读 HTTP 请求和响应](docs/02-deepseek.md) · [模型适配器](deepseek.py) · [协议测试](tests/test_deepseek.py)

在本地环境变量或仓库根目录的私有文件 `.env` 中设置 DEEPSEEK_API_KEY。DEEPSEEK_MODEL 默认使用 deepseek-flash，环境变量优先。不要提交密钥。以下命令会请求真实 API，可能产生费用。

```bash
python -m examples.live order
python -m examples.live missing
python -m examples.live clarify
```

示例只发送虚构订单。命令输出每轮请求体、响应体、HTTP 状态与耗时，省略 reasoning_content 内容。日志仍包含用户输入和工具结果，请勿用于记录真实客户数据。
