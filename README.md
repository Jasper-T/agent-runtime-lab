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

当前已实现阶段 01。示例通过规则模拟模型决策，真实执行两个本地查询函数。下一步用真实模型适配器替换 demo_model。
