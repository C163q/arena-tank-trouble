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

用浏览器打开 [site/index.html](../../site/index.html) 进入最新题包榜。每个题包的固定链接使用自己的目录，例如 [contest-kit-v1](../../site/kits/contest-kit-v1/index.html)。页面下方的「测试说明」列出 Elo 算法和样本限制。联赛脚本仍按场均积分排名。

### 版本与数据

[题包目录](../../site/editions.js)的第一项是默认榜。升级时，为实际生成题包的提交创建新标签，并在 `site/kits/<标签>/` 中单独放置页面、赛果、回放、档案和源码。登记新版本时保留旧目录和旧标签，核对页面的 `data-kit`、规则链接、参赛者、日期及计分说明。页面只读取同目录的数据。站点根目录的备用链接也应指向当前版本。

v1 收录 600 局单挑、630 局三人赛和 576 局四人赛。[导出脚本](../../scripts/export_leaderboard.py)为六张图的 63 种非空组合预先拟合各赛制的分数，并核对原始全图和逐次删图榜。单挑中，若某组选手面对组外选手全败，无法拟合有限的 Elo，页面留空等级分，改按得分率排序。地图选项同时影响单挑战绩，CSV 和精选回放保持全图版本。

点击选手名可查看正式源码和下载各版 ZIP。历史快照需要留有源文件，只有动态库的版本未收录。[源码整理脚本](../../scripts/archive_submissions.py)在解压后用 Bubblewrap 分别运行 `make` 和原题包接入检查，再比较动态库 SHA-256。每份正式提交都应与原库一致。历史版的比对结果见选手档案。压缩包与浏览器预览文件直接存入 Git，不需要 Git LFS。

### 本地预览与导出

仓库已包含网页数据。可在仓库根目录生成独立 HTML，文件位于 `dist/arena-tank-trouble-contest-kit-v1.html`。安装 Python Playwright 和 Chromium 后可验证项目子路径和离线版。

```sh
python3 scripts/bundle_leaderboard.py
python3 tests/leaderboard_browser.py --bundle
```

如需重新导出 v1，保留本轮 `runs/2027-01-02-seed-trial2/`、其引用的历次逐步记录和十个带日期的参赛目录（含豆包两次作答）。第二条命令会编译并运行参赛代码，需要 Linux x86_64、Bubblewrap、Make 和相同版本的 GCC、G++（本次为 16.2.1）。仅在隔离的测评环境中运行。换题包时需更新导出脚本中的阵容、版本和回放选择。

```sh
python3 scripts/export_leaderboard.py runs/2027-01-02-seed-trial2
python3 scripts/archive_submissions.py runs/2027-01-02-seed-trial2 ~/Program/workspace/contest/tank-trouble
```

Seed 2.1 Turbo 仅计第二次提交。单挑对手为两版 DeepSeek Flash、Hydrogen 和两个内置 Bot，混战对手为前三份模型提交。其余单挑组合显示「未交手」，不补首测成绩，不按平局或负场计分。

首测源码仅供查阅。首测留存的 `bot/bot.c` 多了最后一次编译后添加的开火视线检查。整理脚本核对快照哈希后，在副本中移除该检查，确认重编译结果与首测参赛库 v10 逐字节一致才标为可复现。原样保留的快照另行提供，未用于比赛。

### 发布

公开仓库中的源码包随 Git 提交一同公开。推送前核对 `site/` 中的文件，避免加入动态库、日志或本地路径。标签需单独推送，例如 `git push origin refs/tags/contest-kit-v1`。网页链接使用该标签定位对应的题包源码和规则。

需要公开展示时，将本地提交推送到 GitHub 的 `main` 分支，在仓库的 Settings → Pages 中把 Source 选为 GitHub Actions，再到 Actions → Publish leaderboard 选择 `main` 并点击 Run workflow。该[工作流](../../.github/workflows/pages.yml)仅手动运行，将 `site/` 中的文件发布到项目站点。[GitHub Pages 发布源设置](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## 验证

在 Linux 上构建裁判后运行下列命令。脚本用本机 C 编译器生成测试 Bot，覆盖同名库、换位、并行执行、失败场次和中断时关闭 Bot 进程组，并写出可查看的汇总。[批量测评集成测试](../../tests/league_integration.py)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/league_integration.py --artifacts .tmp/league-check
```
