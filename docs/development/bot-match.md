# Bot 对战、接口与回放

## 运行一场比赛

在仓库根目录用支持 Rust 2024 的 stable 工具链运行。裁判按命令行顺序分配席位，可以混用 Linux 共享库和内置示例控制器 `demo`。

```sh
cargo run --locked -p arena-runner -- --seed 407 --out .tmp/my-match demo demo demo demo
```

输出目录必须尚未存在。成功后裁判会写出 `replay.html`、`replay.json` 和 `timeline.jsonl`。要找出某一场失败的原因，先检查裁判的错误输出，再查看已有回放中的动作状态和诊断。

## 裁判与结算

裁判从 `arena-core` 读取逐步结算结果，按出局事件与最终胜者计分。自定义测评可通过 `--kill-points` 和 `--survival-points` 调整分值。[比赛规则与默认分值](../../packaging/contest/participant/docs/rules.md#收缩区与得分)

`--max-ticks` 设置模拟步数上限，默认 5400 步。到达上限时若还有多辆坦克存活，则按时限平局结算。已进入胜负等待的对局会继续模拟到结算。[命令行入口](../../crates/arena-runner/src/main.rs) · [裁判](../../crates/arena-runner/src/matchplay.rs)

## 基准 Bot

两档基准都是通过公开 C ABI 加载的 Rust 动态库。基础档在敌人进入视线和射程时瞄准并间隔开火，平时沿迷宫格子的最短路径追击，未装填道具时也会拾取较近的道具。它预估弹丸碰到首面墙前的短时路径，比较前进、后退和停下的避弹空间。

在 Linux 上构建两档基准后，把 `./target/release/libarena_baseline_bot.so` 或 `./target/release/libarena_challenge_bot.so` 传给裁判或测评脚本。[基础档源码](../../crates/arena-baseline-bot/src/lib.rs) · [批量测评示例](league.md#与基准-bot-对比)

```sh
cargo build --locked --release -p arena-runner -p arena-baseline-bot -p arena-challenge-bot
```

挑战档沿最短路径向中心靠拢，搜索可达朝向上的直射与反弹射线，使用连续观测估计敌方位置，并根据弹丸反弹后的路径选择避让动作。[挑战档源码](../../crates/arena-challenge-bot/src/lib.rs)

## 逐步文本与通用播放器

`replay.json` 将全局和每帧数据放在一个 JSON 对象中，各字段使用完整名称，适合程序直接读取。`timeline.jsonl` 从同一份裁判帧导出，为逐行查看和 AI 分析压缩了重复字段。两种文件使用相同的裁判帧和结算结果。

`timeline.jsonl` 的首行记录地图、种子、规则和 `columns` 列定义，之后从 `tick = 0` 开始，每个模拟步一条记录，末行记录结果和分项积分。坦克与动作按席位顺序排列。帧 `tick = 0` 是初始局面，`decisions` 为空。帧 `tick = t` 记录推进后的真实局面，`decisions` 记录各 Bot 在第 `t - 1` 步决策后实际采用的操作。动作用 W/S/A/D/F 表示，F 表示开火，短横线表示等待。[逐步文本导出](../../crates/arena-runner/src/timeline.rs)

坐标以格为单位，角度用弧度，速度为格每秒。`zone_schedule` 记录起止步，`safe_zone` 记录当前帧的安全区边界，开始前为 `null`。在 `replay.json` 中边界为 `{min, max}` 两个坐标，在 `timeline.jsonl` 中为 `[min_x, min_y, max_x, max_y]`。`eliminations` 记录淘汰坦克和发射者的席位号，收缩区淘汰的 `owner` 为 `null`。动作状态还能辨认超时和其他错误。可按行截取所需模拟步，附上首行的列定义交给 AI 分析。

用现代浏览器打开项目根目录的通用播放器。把 `replay.json` 或 `timeline.jsonl` 从文件管理器拖到页面任意位置，也可点击「选择文件」。播放器从第 0 步开始显示所选对局，并保留原先打开的回放直到新文件通过校验。[通用播放器](../../viewer.html)

对局目录中的 `replay.html` 自带该局数据，打开后即可播放，也接受文件导入。两种 HTML 由裁判从同一套模板和脚本生成。修改模板、播放脚本或共享绘图后，用以下命令更新根目录播放器。临时 HTML 文件须使用新路径。[HTML 模板](../../crates/arena-runner/web/replay.html) · [播放脚本](../../crates/arena-runner/web/replay.js) · [Canvas 绘制](../../crates/arena-playtest/web/canvas.js)

```sh
cargo run --locked -p arena-runner -- viewer --out .tmp/viewer-update.html
mv .tmp/viewer-update.html viewer.html
```

## 编写 Bot

实现 C ABI 要求的两个导出函数，再把编译出的 Linux 共享库路径交给裁判。下例假设从仓库根目录运行，已安装 C 编译器并写好 `my_bot.c`。也可从参赛 C 起步文件开始。[接口说明](../../packaging/contest/participant/docs/api.md) · [C ABI 头文件](../../include/arena_bot.h) · [C 起步文件](../../packaging/contest/participant/starter/bot.c)

```sh
cc -std=c11 -O2 -shared -fPIC -I include my_bot.c -o my_bot.so
cargo run --locked -p arena-runner -- --out .tmp/native-match ./my_bot.so demo
```

裁判在每步推进前从当前帧提取自身状态，从历史帧提取其余动态观测。字段的序列化入口是 `Observation`。原生动态库由各席位的独立进程加载，进程拥有当前用户的系统权限。首次载入失败会终止开局。赛中决策失败时，裁判采用等待动作，仍存活的席位下步可重启进程。[观测与对局循环](../../crates/arena-runner/src/matchplay.rs) · [原生进程实现](../../crates/arena-runner/src/native.rs)

## 验证入口

头文件的真实编译和动态加载测试覆盖了首步与后续时限、崩溃、非法返回、错误版本和裁判退出时终止活跃 worker。验收脚本需要带 pidfd 支持的 Linux、Python 3.10 以上和 C 编译器。离线查看器测试还需要 Python Playwright 和 Chromium，可通过 `ARENA_CHROMIUM` 指定浏览器路径。

```sh
cargo test --workspace --locked
cargo build --locked -p arena-runner
python3 tests/bot_match.py --artifacts .tmp/bot-match-check --browser
```

验收选项和覆盖范围见 [对战集成测试](../../tests/bot_match.py)。回放文件写出及通用播放器的生成见 [replay.rs](../../crates/arena-runner/src/replay.rs)。
