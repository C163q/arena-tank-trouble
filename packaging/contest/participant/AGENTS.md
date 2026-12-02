# 参赛任务

本说明适用于解压后的参赛工作区。实现控制一辆坦克的 Bot，交付可加载的 `submission/libteam.so`。从[参赛说明](README.md)开始。需要决定策略时读[基本规则](docs/rules.md)，编写或调试程序时查[接口说明](docs/api.md)和[自测说明](docs/testing.md)。

- 开始及每轮主要修改后执行 `bin/fff-timer-query`，按[开发时限](README.md#llm-开发时限)安排实现和自测。查询异常交给组织者处理。
- 先把一个可构建的版本保存到提交路径，再逐步改进。用新文件构建下一版，编译成功后替换提交库。
- 验证实际提交路径能通过 `python3 scripts/selftest.py check --out runs/final-check`。若目录已存在，换一个新的输出目录。
- 只修改自己的策略和构建文件。使用题包原样提供的裁判、计时查询器和自测工具。
