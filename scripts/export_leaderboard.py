"""Export only public results and three short, pre-pickup match recordings."""

import argparse
import csv
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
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


def export(base, out):
    ratings = read(base / "ratings.json")
    games = read(base / "games.json")
    keys = (
        "name",
        "label",
        "rank",
        "elo",
        "played",
        "wins",
        "draws",
        "losses",
        "survived",
        "avg",
        "timeouts",
    )
    boards = {
        mode: [[{key: s[key] for key in keys} for s in rows] for rows in variants]
        for mode, variants in ratings["boards"].items()
    }
    for variants in boards.values():
        for rows in variants:
            for s in rows:
                if not re.fullmatch(r"[A-Za-z0-9]+", s["name"]) or not re.fullmatch(
                    r"[\w .-]+", s["label"]
                ):
                    raise ValueError("Unexpected team label")
    duels = [
        [g["map"], *g["seats"], *g["points"], *g["wins"]]
        for g in games
        if len(g["seats"]) == 2
    ]
    names = {s["name"] for s in boards["2"][0]}
    expected = {(i, a, b) for i in range(1, 7) for a in names for b in names if a != b}
    if len(duels) != 540 or {tuple(row[:3]) for row in duels} != expected:
        raise ValueError("Expected six maps with full seat rotations for all ten teams")
    clips = []
    for number, seats in CLIPS:
        (game,) = [g for g in games if g["map"] == number and g["seats"] == seats]
        clips.append(clip(base, game))
    out.mkdir(parents=True, exist_ok=True)
    write_script(out / "results.js", "results", dict(boards=boards, duels=duels))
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
            for s in variants[0]:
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
                            if mode == "2"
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
