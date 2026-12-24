# Agent Runtime Lab

从单个 Agent 的执行循环出发，逐步验证把 Agent 封装成工具、交给 Supervisor 调用的设计。

- [框架设计](docs/architecture.md) 记录职责、取舍与扩展边界。
- [阶段计划](docs/roadmap.md) 记录每个阶段的实验和验收条件。

每次增加一种行为，在同一份变更里更新示例、测试与相关设计。用 Git 历史保留旧版本，避免按阶段复制多份框架。
