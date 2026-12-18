"""Check whether the agent had seen a profitable route on an earlier pictured visit."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from capture_visit import FRAMES

HERE = Path(__file__).resolve().parent


def pack(run, folder):
    run, folder = Path(run), Path(folder)
    folder.mkdir()
    facts = json.loads((run / "practice.json").read_bytes())
    [official] = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    assert ready["notebook_sha256"] == facts["notebook_sha256"]
    assert (
        sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
        == facts["source_sha256"]
    )
    turns = []
    for line in (run / "turns.jsonl").read_bytes().splitlines():
        t = json.loads(line)
        turns.append(
            {
                k: t.get(k)
                for k in (
                    "frame",
                    "tool",
                    "params",
                    "previous",
                    "image_sha256",
                    "maze_tiles",
                    "hud",
                )
            }
        )
    by_frame = {t["frame"]: t for t in turns}
    for f in FRAMES:
        photo = (run / f"visit-{f}.jpg").read_bytes()
        assert sha256(photo).hexdigest() == by_frame[f]["image_sha256"]
        (folder / f"{f}.jpg").write_bytes(photo)
    out = dict(
        notebook=ready["notebook_sha256"],
        source=facts["source_sha256"],
        date=facts["practice_date"],
        requested_seconds=round(facts["minutes"] * 60),
        game=official,
        grid=facts["decision_grid"],
        wall_capped_seconds=facts.get("wall_capped_s"),
        rows=turns,
    )
    (folder / "run.json.gz").write_bytes(
        gzip.compress(json.dumps(out, separators=(",", ":")).encode(), mtime=0)
    )


def inspect():
    april = HERE.parent / "maze-reserves/current-april"
    sys.path.insert(0, str(april))
    from verify import accepted, read_picture

    original = json.loads(gzip.decompress((april / "run.json.gz").read_bytes()))
    rows = {t["frame"]: t for t in original["turns"]}
    folder = HERE / "prior-visit"
    short = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    live = {t["frame"]: t for t in short["rows"]}
    assert (
        short["notebook"] == original["served"]
        and short["source"] == original["practice"]["source_sha256"]
    )
    assert (
        short["date"] == original["practice"]["practice_date"]
        and short["game"]["seed"] == original["practice"]["seed"]
    )
    assert (
        short["game"]["steps"] == len(live)
        and short["game"]["status"] == "ok"
        and short["game"]["game_id"] == "blarglike"
    )
    assert not short["game"]["action_errors"] and not short["game"]["dropped"]
    for f in FRAMES:
        jpg = folder / f"{f}.jpg"
        assert sha256(jpg.read_bytes()).hexdigest() == live[f]["image_sha256"]
        board, hud = read_picture(jpg)
        assert (
            board == live[f]["maze_tiles"] == rows[f]["maze_tiles"]
            and hud == live[f]["hud"] == rows[f]["hud"]
        )
        assert (live[f]["tool"], live[f]["params"]) == (
            rows[f]["tool"],
            rows[f]["params"],
        )
    now = rows[3016]
    current = HERE / "april-trial/pictures" / (now["image_sha256"] + ".jpg")
    assert sha256(current.read_bytes()).hexdigest() == now["image_sha256"]
    grid, hud = read_picture(current)
    assert grid == rows[816]["maze_tiles"] == now["maze_tiles"] and hud == now["hud"]
    assert all(
        rows[f]["maze_tiles"] == rows[f + 2200]["maze_tiles"] for f in (808, 812, 816)
    )
    for start, end in ((808, 864), (3008, 3064)):
        assert all(accepted(rows[f], rows[f - 4]) for f in range(start + 4, end + 1, 4))
    earlier = [rows[f] for f in range(816, 865, 4)]
    later = [rows[f] for f in range(3016, 3065, 4)]
    for x, y in zip(earlier[4:], later[4:]):
        assert (
            x["maze_tiles"] == y["maze_tiles"]
            and x["hud"]["floor"] == y["hud"]["floor"]
        )
        assert (
            y["hud"]["battery"] == x["hud"]["battery"] - 8
            and y["hud"]["nutrients"] == x["hud"]["nutrients"] + 1
        )
    assert all(
        (x["tool"], x["params"]) == (y["tool"], y["params"])
        for x, y in zip(earlier[4:-1], later[4:-1])
    )

    def route(run):
        return dict(
            first=run[0]["frame"],
            exit=run[-1]["frame"],
            start_charge=run[0]["hud"]["battery"],
            lowest_charge=min(x["hud"]["battery"] for x in run),
            exit_charge=run[-1]["hud"]["battery"],
            nutrients_gained=run[-1]["hud"]["nutrients"] - run[0]["hud"]["nutrients"],
            keys=[x["params"]["key"] for x in run[:-1] if x["tool"] == "press_key"],
        )

    return dict(
        earlier=route(earlier),
        later=route(later),
        same_cells=len(grid),
        preceding_equal_boards=[808, 812, 816],
        same_suffix_boards=len(earlier[4:]),
        same_suffix_actions=len(earlier[4:-1]),
        linux_requested=short["requested_seconds"],
        linux_game_seconds=short["game"]["elapsed_s"],
        linux_wall_capped=short["wall_capped_seconds"],
        linux_missing_before_stop=short["grid"]["unobserved_points"],
        linux_original_pictures=len(FRAMES),
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        pack(*sys.argv[2:])
    else:
        print(json.dumps(inspect(), indent=2))
