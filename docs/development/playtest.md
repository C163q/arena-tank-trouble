# 静止靶试玩开发

从仓库根目录按[试玩入口](../../README.md#本地试玩)启动。HTTP 页面和 WebSocket 共用一个绑定在 `127.0.0.1` 的端口。端口被占用时，可把 `--port 0` 放在 Cargo 的 `--` 后让系统分配端口，再打开程序标准输出首行给出的地址。`--seed 407` 固定第一张地图和出生条件，便于重现问题。

## 修改入口

| 职责 | 位置 |
| --- | --- |
| 迷宫与出生 | [maze.rs](../../crates/arena-core/src/maze.rs) |
| 移动参数、默认值与校验 | [Params](../../crates/arena-core/src/motion.rs) |
| 墙体和物体尺寸、旋转车身与碰撞 | [lib.rs](../../crates/arena-core/src/lib.rs) · [hull.rs](../../crates/arena-core/src/hull.rs) · [collision.rs](../../crates/arena-core/src/collision.rs) |
| 补弹、开火和单步结算 | [Round](../../crates/arena-core/src/round.rs) |
| 弹丸反弹、道具和安全区 | [projectile.rs](../../crates/arena-core/src/projectile.rs) · [pickups.rs](../../crates/arena-core/src/pickups.rs) · [zone.rs](../../crates/arena-core/src/zone.rs) |
| 本地 HTTP 入口、WebSocket 与定时器 | [arena-playtest 主程序](../../crates/arena-playtest/src/main.rs) |
| 消息格式、同图与换图重开、计分 | [Session](../../crates/arena-playtest/src/session.rs) |
| 按键、连接与设置，Canvas 绘制 | [app.js](../../crates/arena-playtest/web/app.js) · [canvas.js](../../crates/arena-playtest/web/canvas.js) |

## 浏览器与模拟

每个 WebSocket 连接创建独立的 `Session`。浏览器发送移动、开火和重开命令，服务保存移动输入，并在下一步处理开火请求。服务调用 `Round::step` 时给玩家传入当前操作，给静止靶传入等待，并在结算后把快照发回浏览器。Canvas 按快照绘制双方位置、弹丸和危险区。重开时 Rust 校验参数，并更新回合编号，使旧回合的输入失效。重新连接会建立新会话。

## 规则实现

试玩和 Bot 对战共享 `arena-core`。裁判使用 `Params::default()`，试玩可以在重开时调整参数。普通弹速度随本局的坦克前进速度变化。同一构建、种子、参数和逐步输入生成相同局面。[默认比赛规则](../../packaging/contest/participant/docs/rules.md)

移动、转向和子弹命中都使用随朝向旋转的矩形车身，长度沿车头方向测量。墙段是直角矩形，端头超出网格线端点半个墙厚。弹丸沿单步路径判断命中。试玩与回放的 Canvas 使用快照中的墙厚、车身尺寸、弹丸半径和炮口距离，使显示与碰撞尺寸一致。

道具在格子中心刷新，避开已有道具和仍存活的车身。每步先移动再拾取，之后才开火。散弹先结算共同的炮口扫掠，若反弹后仍有有效弹道，再围绕反弹后的方向散开。激光按路径生成带到期步号的线段，直到到期都参与碰撞。

## 回合结算

快照的 `safe_zone` 提供当步的安全区边界，Canvas 将区外涂为红色。出局坦克的 `alive` 为 `false`，从画面和碰撞中移除。等待结算时 `outcome` 仍为 `running`，`victory_at` 为预定结算步。只有玩家或静止靶获胜时才更新胜负场数，平局不计入两项计数。

## 验证

在仓库根目录运行。浏览器测试需要 Python Playwright 和 Chromium，可使用 Playwright 自带的 Chromium 或系统 Chromium。用 `ARENA_CHROMIUM` 指定浏览器路径。

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
cargo build --locked -p arena-playtest
python3 tests/playtest_browser.py
```

浏览器脚本临时启动本地服务，覆盖按键、胜负计数、补弹、重开、失焦、断线和两种道具。默认使用 `target/debug/arena-playtest`，可用 `--binary` 指定其他构建产物。截图默认保存到 `.tmp/`，可用 `--artifacts` 更改目录。[浏览器测试](../../tests/playtest_browser.py)
