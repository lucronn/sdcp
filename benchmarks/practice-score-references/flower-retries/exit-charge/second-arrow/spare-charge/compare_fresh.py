"""Read the original score photos and compare the three full runs on the independent October board."""

import argparse
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from bundles import HERE, restore

sys.path.insert(0, str(HERE.parent))
from verify import compare, read, score, write


def measure(source):
    sys.path.insert(0, str(source.resolve()))
    ids = read(HERE / "identity.json")
    second = HERE / "supply-shortage"
    october = HERE / "october-control.tar.xz"
    games = [
        (
            "december-first",
            HERE / "december.tar.xz",
            HERE.parent / "december.tar.xz",
            ids["trial"],
            "2026-12-11",
        ),
        ("october-control", october, None, ids["selected"], "2026-10-03"),
        (
            "october-first",
            HERE / "october-trial.tar.xz",
            october,
            ids["trial"],
            "2026-10-03",
        ),
        (
            "october-shortage",
            second / "october.tar.xz",
            october,
            read(second / "identity.json")["trial"],
            "2026-10-03",
        ),
    ]
    for name, day in (
        ("december", "2026-12-11"),
        ("september", "2026-09-14"),
        ("june", "2026-06-08"),
    ):
        games.append(
            (
                name + "-shortage",
                second / (name + ".tar.xz"),
                HERE.parent / (name + ".tar.xz"),
                read(second / "identity.json")["trial"],
                day,
            )
        )
    cards, turns = {}, {}
    with TemporaryDirectory() as temp:
        for name, archive, parent, digest, date in games:
            folder = Path(temp) / name
            restore(archive, folder, parent)
            game, rows = score(folder, digest, date, 600)
            receipt = read(folder / "practice.json")
            assert (
                game["decisions"] == 2999
                and receipt["decision_grid"]["unobserved_points"] == 0
            )
            peak = max(
                (a["peak"] for a in receipt["maze_attempts"] if a["peak"]),
                key=lambda p: p["score"],
            )
            assert peak["score"] == game["best_score"]
            jpeg = (folder / peak["image"]).read_bytes()
            assert (
                sha256(jpeg).hexdigest()
                == rows[peak["frame"] // 4 - 1]["image_sha256"]
                == peak["sha256"]
            )
            cards[name] = {
                "notebook": digest,
                "date": date,
                "seed": receipt["seed"],
                "pictures": len(rows),
                "peak": peak,
            }
            if name.startswith("october-"):
                turns[name] = rows
    assert (
        cards["october-control"]["seed"]
        == cards["october-shortage"]["seed"]
        == cards["october-first"]["seed"]
    )
    pair = compare(turns["october-control"], turns["october-shortage"])
    frame = pair["first_different_control"]
    fork = {}
    if frame is not None:
        for name in ("october-control", "october-shortage"):
            row = turns[name][frame // 4 - 1]
            fork[name] = {
                "seconds": row["seconds"],
                "picture": row["image_sha256"],
                "key": row["params"].get("key", row["tool"]),
            }
    return {
        "games": cards,
        "october": pair,
        "first_trial_october": compare(
            turns["october-control"], turns["october-first"]
        ),
        "first_different_control": fork,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = measure(args.source)
    receipt = HERE / "fresh-boards.json"
    if args.write:
        write(receipt, result)
    else:
        assert read(receipt) == result
    for name, game in result["games"].items():
        print(
            name, game["peak"]["score"], "pictured points,", game["pictures"], "turns"
        )
