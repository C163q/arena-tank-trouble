# 多局 Bot 测评

在仓库根目录构建裁判并运行批量测评。脚本需要 Python 3.11 或更新版本，下例还需要 Linux 和三个可加载的 Bot 动态库。

```sh
cargo build --locked -p arena-runner
python3 scripts/league.py --matches 12 --jobs 2 --players 3 --seed 407 \
  --out runs/my-league ./alpha.so ./beta.so ./gamma.so
```

可以用 `demo` 替换任一库以跑通流程。Bot 按输入顺序编号，同名文件也能区分。输入数量超过单局席位时，工具优先选出场少的 Bot，出场次数相同时优先减少重复同场。每组使用同一张地图轮换出生位。场数设为席位数的整数倍，每组才能轮完所有出生位。相同的种子、输入顺序、席位数和局数生成相同赛程。

| 参数 | 用途 |
| --- | --- |
| `--matches` | 总对局数，默认等于单局席数 |
| `--jobs` | 同时运行的对局数上限，默认 1 |
| `--players` | 单局 2、3 或 4 个席位，默认取输入数与 4 中较小者 |
| `--seed` | 首组的地图种子，同时决定后续地图和赛程 |
| `--max-ticks`、`--kill-points`、`--survival-points` | 自定义每局模拟步数上限和计分，默认沿用[裁判设置](bot-match.md#裁判与结算) |
| `--runner` | 指定裁判二进制，默认使用 `target/debug/arena-runner` |

并行会让各局共享机器资源，决策超时可能随负载变化。比较不同测评结果时，报告中的并行数也是运行条件。

## 与基准 Bot 对比

在 Linux 上构建发布版裁判和基准库后，用库路径安排换位赛。示例中的 `demo` 可以换成待测 Bot 的动态库。[基准策略](bot-match.md#基准-bot)

```sh
cargo build --locked --release -p arena-runner -p arena-baseline-bot
python3 scripts/league.py --runner target/release/arena-runner \
  --matches 12 --jobs 2 --players 2 --seed 407 --out runs/baseline-league \
  ./target/release/libarena_baseline_bot.so demo
```

## 输出与排行榜

`--out` 指向尚未存在的目录。完成后打开其中的 `summary.md` 查看排行和各局回放链接。对应的 `summary.json` 包含赛程编号、实际结果、分项积分和文件路径。`plan.json` 记录赛程与输入文件的 SHA-256。每局使用期初指定的库路径。

排名按各 Bot 已完成场次的场均总分，场均完全相同则并列。总分为击杀分与存活分之和。没有完成任何场次的 Bot 无名次。场次失败或中断时，脚本仍生成汇总，列出对应日志路径，并返回非零状态。[赛程、执行与排名实现](../../scripts/league.py)

每个成功结束的 `match-NNNN/` 包含独立回放、可导入的 JSON 和逐步文本。任一局的 `replay.json` 或 `timeline.jsonl` 可拖入项目根目录的通用播放器。[通用播放器](../../viewer.html) · [回放格式](bot-match.md#逐步文本与通用播放器)

## 娱乐榜

在本地用浏览器打开 [site/index.html](../../site/index.html)，无需启动服务器。2026 年 12 月的榜单包含 540 局单挑、576 局三人赛和 552 局四人赛。页面下方的「测试说明」列出 Elo 的计算方法和样本限制。联赛脚本仍按场均积分排名。

仓库已包含网页需要的数据。若本机保留了本轮评测的 `ratings.json`、`games.json` 和对应的逐步记录，可在仓库根目录重新导出。

```sh
python3 scripts/export_leaderboard.py runs/2026-12-31-elo
```

导出脚本针对本轮 10 队和 6 张地图，提取排名、单挑比分和三场精选回放。回放只保留墙体、逐步位置、朝向与结算信息。换一批比赛时需同步核对阵容、地图、回放选择和页面说明。安装 Python Playwright 和 Chromium 后，可运行 `python3 tests/leaderboard_browser.py` 检查离线加载、项目子路径、榜单筛选和回放。

需要公开展示时，将本地提交推送到 GitHub 的 `main` 分支，在仓库的 Settings → Pages 中把 Source 选为 GitHub Actions，再到 Actions → Publish leaderboard 选择 `main` 并点击 Run workflow。该[工作流](../../.github/workflows/pages.yml)仅手动运行，将 `site/` 中的文件发布到项目站点。发布前检查该目录，避免加入参赛库、日志或本地路径。[GitHub Pages 发布源设置](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## 验证

在 Linux 上构建裁判后运行下列命令。脚本用本机 C 编译器生成测试 Bot，覆盖同名库、换位、并行执行、失败场次和中断时关闭 Bot 进程组，并写出可查看的汇总。[批量测评集成测试](../../tests/league_integration.py)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/league_integration.py --artifacts .tmp/league-check
```
