"""Score the revised notebook and trace the missed shift on the known board."""

import argparse
import json
from pathlib import Path
import sys

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from audit import Camera, Episode, measured, read, read_positions, retain

ORDER = ("a-revised", "c-revised", "d-release", "d-revised")


def scores():
    ids = read(FOLDER / "notebooks.json")
    first = read(FOLDER.parent / "results.json")
    layouts = read(FOLDER.parents[1] / "cameras.json")
    games = {}
    for board in "acd":
        games[board] = first[board]["games"].copy() if board in first else {}
        salt = (
            "count-unseen-shifts-d" if board == "d" else "paired-shift-descent-" + board
        )
        layout = dict(layouts[board.upper()], day="2026-12-24", seed_salt=salt)
        for role in ("release", "revised") if board == "d" else ("revised",):
            folder = FOLDER / (board + "-" + role)
            ep = Episode(folder, ids[role], seconds=60)
            games[board][role] = measured(ep, layout, folder)
        assert len({item["seed"] for item in games[board].values()}) == 1
    a, landings = {}, {}
    for role, digest in ids.items():
        folder = FOLDER if role == "revised" else FOLDER.parent
        ep = Episode(folder / ("a-" + role), digest, seconds=60)
        first_layout = dict(
            layouts["A"], day="2026-12-24", seed_salt="paired-shift-descent-a"
        )
        locks = read_positions(ep, first_layout)["locks"]
        landings[role] = locks[1]
        camera = Camera(ep, first_layout)
        trajectory = []
        for row in ep.rows:
            frame = row["frame"]
            if not 112 <= frame <= 168:
                continue
            position = camera.top_piece(frame)
            trajectory.append(
                {
                    "frame": frame,
                    "tool": row["tool"],
                    "params": row["params"],
                    "left": position["left"] if position else None,
                    "row": position["top"] if position else None,
                    "camera": row["image_sha256"],
                }
            )
        a[role] = trajectory
    # Criterion uses the first paired run as the counterfactual at its fourth Right request.
    compare = {r: next(t for t in path if t["frame"] == 124) for r, path in a.items()}
    same = compare["candidate"]["camera"] == compare["revised"]["camera"]
    waited = (
        same
        and compare["revised"]["tool"] == "skip"
        and compare["candidate"]["params"] == {"key": "ArrowRight"}
    )
    clean = all(
        v["replies"] == 299 and not v["missing_frames"] and not v["unscored_spawns"]
        for pair in games.values()
        for v in pair.values()
    )
    deltas = {
        b: games[b]["revised"]["lines"] - games[b]["release"]["lines"] for b in "acd"
    }
    holdout = all(deltas[b] >= 0 for b in "cd") and sum(deltas[b] for b in "cd") > 0
    return {
        "games": games,
        "known_approach": a,
        "second_landing": landings,
        "same_frame_124": same,
        "recovered_wait": waited,
        "line_delta_vs_release": deltas,
        "qualified": clean and waited and deltas["a"] >= 0 and holdout,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain(args.retain, ORDER, FOLDER)
    data = json.dumps(scores(), indent=2) + "\n"
    if args.check:
        assert (FOLDER / "results.json").read_text() == data
    else:
        (FOLDER / "results.json").write_text(data)
