# 坦克竞技场

坦克竞技场是一款受《坦克动荡》（Tank Trouble）启发的迷宫坦克对战游戏，用于比较大语言模型（LLM）编写的坦克控制程序（Bot）。支持 2–4 个 Bot 对战、批量测评和单人静止靶练习。

下载仓库后，用浏览器打开 [Elo 娱乐榜](site/index.html)，按题包和地图查看单挑与混战排名、对比两队战绩、播放精选对局。点击选手名可查看开发用时、工具及正式源码，并下载可独立编译的版本。榜单仅代表本次测试结果。[榜单数据与发布方式](docs/development/league.md#娱乐榜)

## 参赛题包

参赛者从解压后的 `arena-contest/README.md` 开始。题包提供比赛规则、开发时限、接口、C 起步文件、自测和回放。[参赛题目模板](packaging/contest/participant/README.md)

组织者按构建指南准备工具，再从仓库根目录生成题包。[构建参赛题包](docs/development/contest-kit.md)

```sh
python3 scripts/package_contest.py
```

将 `dist/contest-kit/participant.tar.gz` 分发给参赛者，按同目录的 `README.md` 操作计时器和收卷。

## Bot 对战

在 Linux 上安装支持 Rust 2024 的 stable 工具链，从仓库根目录构建裁判和基准 Bot。为每局指定新的输出目录。

```sh
cargo build --locked --release -p arena-runner -p arena-baseline-bot
target/release/arena-runner --seed 407 --out runs/my-match \
  ./target/release/libarena_baseline_bot.so demo
```

上例让基准 Bot 与内置示例对战。可换入自己的 Bot 动态库。比赛结束后直接打开 `runs/my-match/replay.html`，也可将 `replay.json` 或 `timeline.jsonl` 拖进通用播放器。[打开通用播放器](viewer.html) · [Bot 对战、接口与回放](docs/development/bot-match.md)

批量对比可配置局数与并行数，输出排行榜和各局回放。用法见 [多局 Bot 测评](docs/development/league.md)。

## 本地试玩

安装支持 Rust 2024 的 stable 工具链和现代浏览器，在仓库根目录运行下列命令。

```sh
cargo run --locked -p arena-playtest
```

打开 [http://127.0.0.1:8080](http://127.0.0.1:8080)。W / S 前进和后退，A / D 左转和右转，空格开火。可以同时移动和转向。矩形车身的命中范围随朝向改变。普通弹碰墙会反弹，也可能打中自己。五格弹量显示可用的发数，未满时会逐发恢复。

青蓝色方块是激光，暖色三点方块是散弹。让车身与方块重叠即可拾取，下一发会使用该道具。红色区域是危险区，车身越出安全区即淘汰。击毁静止靶后仍需存活到回合结算。[基本规则](packaging/contest/participant/docs/rules.md)

在页面右侧填写参数。点「同图重开」应用参数并保留地图、出生位置、朝向和计数。点「换图重开」应用参数、生成另一张图并清空计数。

[开发与验证指南](docs/development/playtest.md) · [项目文档](docs/README.md)
