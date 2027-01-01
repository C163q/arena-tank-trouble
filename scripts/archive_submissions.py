"""Build the contest-kit-v1 source downloads from dated submissions."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
TAG = "contest-kit-v1"
STAMP = "赛后整理 · 坦克竞技场"
SUBMISSION = "submission/libteam.so"
# Durations supplied by the organizer, independent of filesystem timestamps.
TEAMS = {
    "Astra": ("20261214", "Codex", "22:14"),
    "Sol": ("20261126", "Codex", "28:54"),
    "Opus": ("20261229", "Claude Code", "54:08"),
    "Neon": ("20261126", "AntiGravity", "48:29"),
    "Hydrogen": ("20261215", "AntiGravity", "49:31"),
    "Helium": ("20261219", "AntiGravity", "51:43"),
    "Flash1017": ("20261126", "DeepSeek Harness", "27:02"),
    "Flash1214": ("20261214", "DeepSeek Harness", "32:11"),
    "Seed": ("20270102", "OpenCode", "57:10"),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def makefile(command):
    return (
        f"# {STAMP}，为独立构建补充此文件。\n"
        ".PHONY: all\nall:\n\tmkdir -p submission\n\t" + command + "\n"
    ).encode()


def seed_v10(snapshot):
    """Undo the uncompiled line-of-sight edit in a copy. build() checks the binary."""
    if (
        sha(snapshot)
        != "ff5e81b90faba6cf508268044961a8ae8e8bb7bda75dc71d5470c4b28c7beb24"
    ):
        raise ValueError("Unexpected Seed snapshot")
    source = snapshot.decode()
    source = source.replace("    bool can_see = false;\n", "")
    source = source.replace("        can_see = has_los(&g, g.own.pos, epos);\n", "")
    before, rest = source.split("        /* Only fire if line of sight")
    _, rest = rest.split("        if (can_see) {\n")
    body, after = rest.split("        }\n", 1)
    unguarded = "".join(line.removeprefix("    ") for line in body.splitlines(True))
    return (
        f"// {STAMP}，移除中断前未编译的开火视线检查，复现 v10 参赛库。\n"
        + before
        + unguarded
        + after
    ).encode()


def versions(name, folder):
    """Yield version, primary source, files, reference library and submission flag."""

    def files(*paths):
        return {path: (folder / path).read_bytes() for path in paths}

    if name == "Seed":
        path = "bot/bot.c"
        make = makefile(
            "$(CC) -std=c11 -O2 -Iinclude -fPIC -shared bot/bot.c -o "
            + SUBMISSION
            + " -lm"
        )
        yield "trial2", path, {**files(path), "Makefile": make}, SUBMISSION, True
        first = folder.parent / "arena-contest-Seed-2.1-Turbo-thinking-20270101"
        snapshot = (first / path).read_bytes()
        yield (
            "v10",
            path,
            {path: seed_v10(snapshot), "Makefile": make},
            (first / SUBMISSION).resolve(),
            False,
        )
        yield "snapshot", path, {path: snapshot, "Makefile": make}, None, False
    elif name in ("Neon", "Hydrogen"):
        extras = (
            ["src/json.hpp"]
            if name == "Neon"
            else ["src/types.hpp", "src/json_parse.hpp"]
        )
        yield (
            "final",
            "src/bot.cpp",
            files("Makefile", "src/bot.cpp", "src/physics.hpp", *extras),
            SUBMISSION,
            True,
        )
    elif name == "Sol":
        yield (
            "final",
            "strategy/bot.cpp",
            {
                **files("strategy/bot.cpp", "strategy/build.sh"),
                "Makefile": makefile("sh strategy/build.sh"),
            },
            SUBMISSION,
            True,
        )
    elif name == "Opus":
        common = files("build.sh", "src/compat.cpp", "src/sim.h", "src/obs.h")
        common["Makefile"] = makefile("sh build.sh " + SUBMISSION)
        for label, src in [
            ("final3", "src/bot.cpp"),
            ("bot_prev", "build/bot_prev.cpp"),
        ]:
            final = label == "final3"
            yield (
                label,
                "src/bot.cpp",
                {**common, "src/bot.cpp": (folder / src).read_bytes()},
                SUBMISSION if final else None,
                final,
            )
    elif name == "Helium":
        for i in range(8, 0, -1):
            src = "src/bot.c" if i == 8 else f"src/bot_v{i}.c"
            yield (
                f"v{i}",
                "src/bot.c",
                {
                    "src/bot.c": (folder / src).read_bytes(),
                    "Makefile": makefile(
                        "$(CC) -std=c11 -O3 -Iinclude -fPIC -shared src/bot.c -o "
                        + SUBMISSION
                        + " -lm"
                    ),
                },
                SUBMISSION if i == 8 else f"builds/v{i}.so",
                i == 8,
            )
    elif name == "Flash1214":
        yield (
            "final",
            "starter/bot.cpp",
            {
                **files("starter/bot.cpp"),
                "Makefile": makefile(
                    "$(CXX) -std=c++17 -O2 -Iinclude -fPIC -shared starter/bot.cpp -o "
                    + SUBMISSION
                    + " -lm"
                ),
            },
            SUBMISSION,
            True,
        )
    elif name == "Flash1017":
        assert (folder / "work/vAH.c").read_bytes() == (
            folder / "work/bot_best.c"
        ).read_bytes()
        sources = [folder / "work/bot.c", *sorted((folder / "work").glob("v*.c"))]
        for src in sources:
            label = "vF" if src.name == "bot.c" else src.stem
            path = "work/" + src.name
            clean, n = re.subn(
                rb'"/home/[^"]+/work/dbg.txt"', b'"work/dbg.txt"', src.read_bytes()
            )
            if n != 1:
                raise ValueError(path)
            clean = (
                f"// {STAMP}，仅将 DBG 调试日志路径改为相对路径。\n"
            ).encode() + clean
            final = label == "vAH"
            yield (
                label,
                path,
                {
                    path: clean,
                    "Makefile": makefile(
                        f"$(CC) -std=c11 -O2 -Iinclude -fPIC -shared {path} -o {SUBMISSION} -lm"
                    ),
                },
                SUBMISSION if final else f"work/{label}.so",
                final,
            )
    elif name == "Astra":
        yield (
            "final",
            "bot.cpp",
            files("bot.cpp", "world.h", "navigation.h", "team.map", "Makefile"),
            SUBMISSION,
            True,
        )
        for i in range(9, 0, -1):
            nav = 4 if i <= 4 else 5 if i <= 6 else 7
            world = 7 if i <= 7 else 8
            snapshot = {
                dst: (folder / "build" / src).read_bytes()
                for dst, src in [
                    ("bot.cpp", f"v{i}.cpp"),
                    ("navigation.h", f"nav{nav}.h"),
                    ("world.h", f"world{world}.h"),
                ]
            }
            if i == 9:
                snapshot.update(files("team.map", "Makefile"))
            else:
                snapshot["Makefile"] = makefile(
                    "$(CXX) -std=c++17 -O3 -Iinclude -fPIC -fno-math-errno -shared bot.cpp -o "
                    + SUBMISSION
                )
            yield f"v{i}", "bot.cpp", snapshot, f"build/v{i}.so", False


def archive(files):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for path, data in sorted(files.items()):
            if b"/home/" in data or b"\0" in data:
                raise ValueError(path)
            entry = ZipInfo(path)
            entry.external_attr = (0o100755 if path.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED)
    return buf.getvalue()


def verify(payload, kit):
    with tempfile.TemporaryDirectory() as tmp:
        with ZipFile(io.BytesIO(payload)) as z:
            z.extractall(tmp)
        sandbox = [
            "bwrap",
            "--unshare-user",
            "--unshare-pid",
            "--unshare-ipc",
            "--unshare-uts",
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--setenv",
            "PATH",
            "/usr/bin",
            "--ro-bind",
            "/usr",
            "/usr",
            "--symlink",
            "usr/lib",
            "/lib",
            "--symlink",
            "usr/lib",
            "/lib64",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
            "--bind",
            tmp,
            "/work",
            "--chdir",
            "/work",
        ]
        subprocess.run(
            [*sandbox, "make"], check=True, timeout=90, stdout=subprocess.DEVNULL
        )
        subprocess.run(
            [
                *sandbox,
                "--ro-bind",
                str(kit),
                "/kit",
                "python3",
                "-B",
                "/kit/scripts/selftest.py",
                "check",
                "--bot",
                "/work/" + SUBMISSION,
                "--out",
                "/work/check",
            ],
            check=True,
            timeout=15,
            stdout=subprocess.DEVNULL,
        )
        return sha((Path(tmp) / SUBMISSION).read_bytes())


def build(item):
    name, folder, kit, version, main, files, ref, final = item
    key = f"{name}-{version}"
    common = {f: (kit / f).read_bytes() for f in ["include/arena_bot.h", "LICENSE"]}
    note = f"{STAMP}\n{TAG} · {name} / {version}\n\nLinux x86_64，安装 GCC、G++ 和 GNU Make。解压后执行 make，输出 {SUBMISSION}。\n原版接口头文件沿用随附的 LICENSE。\n"
    if version == "bot_prev":
        note += "早期快照使用留存的最终版头文件和构建脚本，无法核对当时的二进制。\n"
    if name == "Flash1017":
        note += "只改了 DBG 调试路径，默认构建不启用 DBG。\n"
    if name == "Seed" and not final:
        note += (
            "赛后从留存源码移除未编译的开火视线检查，重编译结果与 v10 参赛库逐字节一致。\n"
            if version == "v10"
            else "作答中断时留存的源码，包含最后一次编译后的修改，未用于比赛。\n"
        )
    data = archive({**files, **common, "BUILD.txt": note.encode()})
    actual = verify(data, kit)
    match = bool(
        ref and (folder / ref).exists() and sha((folder / ref).read_bytes()) == actual
    )
    print(key, "matched" if match else "compiled", actual[:12], flush=True)
    if final and not match:
        raise ValueError(f"{key} does not reproduce the official submission")
    return (
        name,
        dict(
            id=version,
            main=main,
            submitted=final,
            matched=match,
            bytes=len(data),
            sha256=sha(data),
        ),
        data,
        files,
    )


def export(base, root, out):
    kit = (base / "arena-contest").resolve()
    manifest = json.loads((kit / "manifest.json").read_bytes())
    commit = subprocess.check_output(
        ["git", "rev-parse", TAG + "^{commit}"], cwd=ROOT, text=True
    ).strip()
    if manifest["source_commit"] != commit or manifest["source_dirty"]:
        raise ValueError(TAG)
    for path, meta in manifest["files"].items():
        if sha((kit / path).read_bytes()) != meta["sha256"]:
            raise ValueError(path)
    roster = json.loads((base / "roster.json").read_bytes())
    profiles = {}
    items = []
    for name, (date, harness, duration) in TEAMS.items():
        if name == "Seed" and name not in roster:
            continue
        folder = root / Path(roster[name]["source"]).parents[1].name
        if (
            not folder.name.endswith(date)
            or sha((folder / SUBMISSION).read_bytes()) != roster[name]["sha256"]
        ):
            raise ValueError(name)
        if (folder / "manifest.json").read_bytes() != (
            kit / "manifest.json"
        ).read_bytes():
            raise ValueError(name)
        profiles[name] = dict(
            date=f"{date[:4]}-{date[4:6]}-{date[6:]}",
            harness=harness,
            duration=duration,
            effort="thinking" if name == "Seed" else "high",
            binary=roster[name]["sha256"],
            versions=[],
        )
        items.extend((name, folder, kit, *args) for args in versions(name, folder))
    with ThreadPoolExecutor(4) as pool:
        outputs = list(pool.map(build, items))
    dest = out / "sources"
    dest.mkdir(exist_ok=True, parents=True)
    for name, entry, data, files in outputs:
        profiles[name]["versions"].append(entry)
        (dest / f"{name}-{entry['id']}.zip").write_bytes(data)
        if entry["submitted"]:
            preview = {path: body.decode() for path, body in files.items()}
            payload = json.dumps(preview, ensure_ascii=False, separators=(",", ":"))
            (dest / f"{name}.js").write_text(
                f'sourceFiles["{name}"] = {payload};\n', encoding="utf-8"
            )
    for profile in profiles.values():
        profile["versions"].sort(
            key=lambda v: (not v["submitted"], -len(v["id"]), v["id"])
        )
    (out / "profiles.js").write_text(
        "const profiles = "
        + json.dumps(profiles, ensure_ascii=False, indent=2)
        + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("submissions", type=Path)
    p.add_argument("--out", type=Path, default=ROOT / "site" / "kits" / TAG)
    args = p.parse_args()
    export(args.results, args.submissions, args.out)
