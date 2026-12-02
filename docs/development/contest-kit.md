# 构建参赛题包

从 Git 工作区的根目录运行。构建机需要 Linux x86_64 GNU/glibc、支持 Rust 2024 的工具链、Python 3.11 或更新版本、Git 和 GNU `readelf`。

```sh
python3 scripts/package_contest.py
```

默认输出为 `dist/contest-kit/`。使用 `--out` 指定新目录，或者在 Cargo 依赖已缓存的机器上加 `--offline`。构建脚本使用独立的 `target/contest-build/` 缓存，并编译发布版裁判、基础档与挑战档 Bot 和计时工具。它检查构建产物的调试节、记录链接器要求的 glibc 版本，再以不覆盖已有目录的方式发布。

| 输出 | 用途 |
| --- | --- |
| `participant.tar.gz` | 分发给参赛者，解压后从 `arena-contest/README.md` 开始 |
| `README.md` | 组织者的环境检查、计时、收卷和正式评测说明，含压缩包和计时器的 SHA-256 校验命令 |
| `fff-timer` | 组织者操作的现场计时器 |
| `LICENSE` | 项目的 MIT 许可 |

参赛压缩包按打包脚本中的白名单收录裁判和两档基准的构建产物、参赛文档、只读查询器、头文件、C 起步文件、自测工具和离线播放器。包内 `manifest.json` 记录构建时提交、工作区状态、目标架构、ABI、glibc 最低版本和各文件的 SHA-256。[打包脚本](../../scripts/package_contest.py)

## 题包维护

参赛目录解压后独立使用。修改参赛者可见的规则、接口或流程时，在包内的对应说明中更新，并用新生成的包验证。题包文档之间的链接应在解压目录内可用。

| 变更内容 | 维护入口 |
| --- | --- |
| 开始、提交与参赛者查询时间 | [参赛说明](../../packaging/contest/participant/README.md) |
| 默认玩法与计分、观测与动作接口 | [基本规则](../../packaging/contest/participant/docs/rules.md) · [接口说明](../../packaging/contest/participant/docs/api.md) · [公共头文件](../../include/arena_bot.h) |
| 接入检查、换位自测与回放 | [自测说明](../../packaging/contest/participant/docs/testing.md) · [自测脚本](../../packaging/contest/participant/scripts/selftest.py) |
| 组织者准备环境、计时、收卷与正式评测 | [场外说明](../../packaging/contest/organizer/README.md) |

## 计时程序来源

`fff-timer` 和 `fff-timer-query` 复用 Fight for Flags 提交 `7f1f9d2` 的 `fff-session-timer`，沿用 Linux 时间基准和状态文件。与 Fight for Flags 同时使用时，需按场外说明处理共用的计时状态。[计时程序源码](../../crates/session-timer/src/lib.rs) · [项目许可](../../LICENSE)

## 验收题包

在满足题包要求的 Linux x86_64 GNU/glibc 机器上，准备 Python 3.11 和 C 编译器。以下命令会在指定的新目录中解压题包并实测接入。

```sh
python3 tests/contest_package.py --kit dist/contest-kit --out .tmp/contest-package-check
```

验收检查题包清单和编译命令，运行接入检查、两档对手的同图换位自测，并确认非法动作会被接入检查检出。结果和回放保存在解压目录的 `runs/`。[题包验收脚本](../../tests/contest_package.py)
