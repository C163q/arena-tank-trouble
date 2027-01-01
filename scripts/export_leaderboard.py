"""Export only public results and three short, pre-pickup match recordings."""

import argparse
import csv
import json
import re
import math
import statistics
from collections import Counter
from pathlib import Path

TAG = "contest-kit-v1"
SITE = Path(__file__).resolve().parents[1] / "site" / "kits" / TAG
CLIPS = [
    (2, ["Astra", "Opus"]),
    (2, ["Sol", "Opus", "Astra"]),
    (4, ["Astra", "Sol", "Helium", "Opus"]),
]


def read(path):
    return json.loads(path.read_bytes())


def write_script(target, variable, data):
    payload = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    target.write_text(f"const {variable} = {payload};\n", encoding="utf-8")


def clip(base, game):
    path = (base / game["replay"]).with_name("timeline.jsonl")
    with path.open("rb") as stream:
        header, *frames, footer = map(json.loads, stream)
    if (
        header["seats"] != game["seats"]
        or header["seed"] != game["seed"]
        or header["ticks_per_second"] != 60
        or footer["tick"] != len(frames) - 1
        or game["points"] != [sum(score.values()) for score in footer["scores"]]
    ):
        raise ValueError(f"Mismatched recording for {path}")
    walls = [
        [p["x"], p["y"]]
        for wall in header["map"]["walls"]
        for p in (wall["a"], wall["b"])
    ]
    samples = []
    for frame in frames:
        if frame["safe_zone"] or frame["pickups"] or frame["laser_trails"]:
            raise ValueError("Select a clip before power-ups and zone shrink")
        tanks = [
            [round(v, 3) for v in tank[:3]] if tank[3] else None
            for tank in frame["tanks"]
        ]
        bullets = [[s[0], round(s[2], 3), round(s[3], 3)] for s in frame["projectiles"]]
        samples.append([tanks, bullets])
    return dict(
        map=game["map"],
        names=game["seats"],
        scores=game["points"],
        walls=walls,
        frames=samples,
    )


def fit(scores, names, mode):
    """Solve Bradley-Terry using the iterative minorization update on strengths."""
    # The unpenalized fit exists only if the comparison graph is strongly connected.
    for start in names:
        seen = {start}
        todo = [start]
        while todo:
            for other, points in scores[todo.pop()].items():
                if points and other not in seen:
                    seen.add(other)
                    todo.append(other)
        if len(seen) != len(names):
            if mode != 2:
                raise ValueError("Disconnected multiplayer comparison")
            return {}
    wins = {a: sum(scores[a][b] for b in names) for a in names}
    games = {
        a: {b: scores[a][b] + scores[b][a] for b in names if b != a} for a in names
    }
    weight = {a: 1 for a in names}
    for _ in range(10000):
        updated = {
            a: wins[a] / sum(n / (weight[a] + weight[b]) for b, n in games[a].items())
            for a in names
        }
        if max(abs(updated[a] / weight[a] - 1) for a in names) < 1e-12:
            break
        weight = updated
    else:
        raise ValueError("Selection has no converged Elo fit")
    value = {a: 400 * math.log10(w) for a, w in weight.items()}
    offset = (
        1000 - value["Baseline"]
        if mode == 2
        else 1500 - statistics.mean(value.values())
    )
    return {a: round(v + offset, 6) for a, v in value.items()}


def evaluate(games, mode, labels):
    names = sorted({n for g in games for n in g["seats"]})
    scores = {a: Counter() for a in names}
    stats = {a: Counter() for a in names}
    for g in games:
        seats = g["seats"]
        result = g["wins" if mode == 2 else "points"]
        for i, a in enumerate(seats):
            stats[a].update(
                played=1,
                survived=g["wins"][i],
                points=g["points"][i],
                timeouts=g["calls"][i].get("timeout", 0),
            )
            for j, b in enumerate(seats):
                if a == b:
                    continue
                outcome = (result[i] > result[j]) - (result[i] < result[j])
                # A common weight 1/(mode - 1) cancels in the per-format fit.
                scores[a][b] += (1 + outcome) / 2
                stats[a][("losses", "draws", "wins")[1 + outcome]] += 1
    elo = fit(scores, names, mode)
    rows = []
    for name in names:
        s = stats[name]
        rows.append(
            dict(
                name=name,
                label=labels[name],
                elo=elo.get(name),
                played=s["played"],
                wins=s["wins"],
                draws=s["draws"],
                losses=s["losses"],
                survived=s["survived"],
                timeouts=s["timeouts"],
                avg=s["points"] / s["played"],
            )
        )

    def rating(r):
        return r["elo"] if elo else (r["wins"] + r["draws"] / 2) / r["played"]

    for r in rows:
        r["rank"] = 1 + sum(rating(x) > rating(r) for x in rows)
    return sorted(rows, key=lambda r: r["rank"])


def all_boards(games, ratings):
    boards = {}
    for mode in (2, 3, 4):
        group = [g for g in games if len(g["seats"]) == mode]
        variants = {}
        for mask in range(1, 64):
            chosen = [g for g in group if mask & (1 << (g["map"] - 1))]
            variants[mask] = evaluate(chosen, mode, ratings["labels"])
        # Check the original full board and all six leave-one-map-out boards.
        for mask, old in zip(
            [63, *[63 ^ (1 << i) for i in range(6)]],
            ratings["boards"][str(mode)],
            strict=True,
        ):
            for r, s in zip(variants[mask], old, strict=True):
                if (
                    any(r[k] != s[k] for k in r if k != "elo")
                    or abs(r["elo"] - s["elo"]) > 1e-5
                ):
                    raise ValueError(
                        f"Changed result in {mode}p, maps {mask}, {r['name']}"
                    )
        boards[mode] = variants
    return boards


def maze(base, games, index):
    game = next(g for g in games if g["map"] == index and len(g["seats"]) == 2)
    with (base / game["replay"]).with_name("timeline.jsonl").open("rb") as stream:
        header = json.loads(next(stream))
    if header["seed"] != game["seed"]:
        raise ValueError("Wrong map seed")
    m = header["map"]
    return dict(
        width=m["width"],
        height=m["height"],
        walls=[
            [int(w[p][c]) for p in ("a", "b") for c in ("x", "y")] for w in m["walls"]
        ],
    )


def export(base, out):
    ratings = read(base / "ratings.json")
    games = read(base / "games.json")
    kit = read(base / "arena-contest/manifest.json")
    if (
        kit["source_commit"] != "1c860aa134e6178fcd14cd35ac747b7a72920370"
        or kit["source_dirty"]
    ):
        raise ValueError("Data does not belong to " + TAG)
    for name, label in ratings["labels"].items():
        if not re.fullmatch(r"[A-Za-z0-9]+", name) or not re.fullmatch(
            r"[\w .-]+", label
        ):
            raise ValueError("Unexpected team label")
    boards = all_boards(games, ratings)
    maps = [maze(base, games, i) for i in range(1, 7)]
    duels = [
        [g["map"], *g["seats"], *g["points"], *g["wins"]]
        for g in games
        if len(g["seats"]) == 2
    ]
    names = {s["name"] for s in boards[2][63]}
    # Trial 2 replaces all previous Seed games, including pairs not replayed.
    seed_opponents = {"Flash1017", "Flash1214", "Hydrogen", "Baseline", "Challenge"}
    expected = {
        (i, a, b)
        for i in range(1, 7)
        for a in names
        for b in names
        if a != b
        and ("Seed" not in (a, b) or a in seed_opponents or b in seed_opponents)
    }
    if (
        names != set(ratings["labels"])
        or len(duels) != len(expected)
        or {tuple(row[:3]) for row in duels} != expected
    ):
        raise ValueError(
            "Expected six maps with both seat orders for each scheduled pair"
        )
    clips = []
    for number, seats in CLIPS:
        (game,) = [g for g in games if g["map"] == number and g["seats"] == seats]
        clips.append(clip(base, game))
    out.mkdir(parents=True, exist_ok=True)
    write_script(
        out / "results.js",
        "results",
        dict(tag=TAG, boards=boards, duels=duels, maps=maps),
    )
    write_script(out / "clips.js", "clips", clips)
    with (out / "ratings.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "人数",
                "排名",
                "提交",
                "Elo",
                "出场",
                "最终存活",
                "场均积分",
                "超时次数",
                "单挑胜",
                "单挑平",
                "单挑负",
            ]
        )
        for mode, variants in boards.items():
            for s in variants[63]:
                writer.writerow(
                    [
                        mode,
                        s["rank"],
                        s["label"],
                        round(s["elo"], 3),
                        s["played"],
                        s["survived"],
                        round(s["avg"], 3),
                        s["timeouts"],
                        *(
                            [s["wins"], s["draws"], s["losses"]]
                            if mode == 2
                            else ["", "", ""]
                        ),
                    ]
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--out", type=Path, default=SITE)
    args = parser.parse_args()
    export(args.results, args.out)
