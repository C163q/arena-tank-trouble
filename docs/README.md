# 项目文档入口

本入口只链接持续维护的文档。查找某次调研、设计或实施计划时，按主题和日期到对应目录查阅。

## 常用文档

- [项目 README](../README.md)提供本地试玩、Bot 对战和参赛题包的使用入口。
- [Bot 对战、接口与回放](development/bot-match.md)说明单局运行、裁判实现和回放格式。
- [多局 Bot 测评](development/league.md)说明配置场数与并行、查看总榜和逐局回放。
- [构建参赛题包](development/contest-kit.md)说明参赛模板、计时工具、发布和验收。
- [静止靶试玩开发](development/playtest.md)说明浏览器与 Rust 服务的交互、规则实现和验证流程。
- [项目协作约定](../AGENTS.md)说明项目目标，以及开发代理开始工作时应阅读的材料。
- [文档编写与维护规范](documentation.md)规定文档的读者、命名、阅读范围和维护责任。

## 文档与本地文件放在哪里

以下路径均相对于仓库根目录，按实际内容创建。

| 路径 | 用途 |
| --- | --- |
| `docs/development/` | 面向开发者的持续维护文档，说明当前实现的结构、接口和验证方式。 |
| `docs/research/` | 只存放调研资料，如原作机制的观察记录、来源和待核实问题。 |
| `docs/superpowers/specs/` | Superpowers 设计规格，文件名为 `YYYY-MM-DD-<topic>-design.md`。 |
| `docs/superpowers/plans/` | Superpowers 实施计划，文件名为 `YYYY-MM-DD-<feature-name>.md`。 |
| `docs/local.md` | 本机环境记录，包括工具版本、工作区路径和本地参考项目。由各开发者在本机维护，Git 忽略此文件。 |
| `runs/` | 本地测评、回放和结果输出。Git 忽略此目录。 |
| `dist/` | 参赛题包生成目录。Git 忽略此目录。 |
| `.tmp/` | 需要跨重启保留的本地临时文件，Git 忽略此目录。 |
| `.worktrees/` | 本地 Git 工作树的存放位置，Git 忽略此目录。 |
