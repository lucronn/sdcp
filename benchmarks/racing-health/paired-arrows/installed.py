"""Count how often the selected notebook queued a change of axis in an ordinary race."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from measure import HERE, read


def count(root):
    run = read(root / "practice.json")
    gateway = read(root / "gga_run_details.json")["per_game_results"][0]
    rows = list(map(json.loads, (root / "turns.jsonl").read_bytes().splitlines()))
    pictures = read(root / "pictures.json")
    assert run["notebook_sha256"] == read(HERE / "identity.json")["installed"]
    assert run["game_s"] == 60 and run["wall_capped_s"] is None
    assert (
        gateway["status"] == "ok"
        and gateway["steps"] == len(rows) == len(pictures) == 299
    )
    assert gateway["seed"] == 3987577535 and gateway["game_id"] == "off_line"
    assert not gateway["action_errors"] and all(
        gateway["cadence_stats"][key] == 0
        for key in ("dropped", "refused", "replaced", "relaunches", "reloads")
    )
    assert [r["frame"] for r in rows] == list(range(4, 1200, 4))
    for i, (r, p) in enumerate(zip(rows, pictures, strict=True)):
        assert (
            r["image_sha256"] == p["image"] == p["recent"][-1][1]
            and r["frame"] == p["frame"]
        )
        assert [round(t * 20) for t, key in p["recent"]] == list(
            range(r["frame"] - 3, r["frame"] + 1)
        )
        if i:
            assert r["previous"]["ok"] and r["previous"]["tool"] == rows[i - 1]["tool"]
    for key in {key for p in pictures for t, key in p["recent"]}:
        assert (
            sha256((root / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
        )
    tools = Counter(r["tool"] for r in rows)
    changes = []
    for r in rows:
        if r["tool"] != "sequence":
            continue
        steps = r["params"]["steps"]
        axes = []
        for step in steps:
            if not step["keys"]:
                continue
            (key,) = step["keys"]
            assert key in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight")
            axes.append("vertical" if key in ("ArrowUp", "ArrowDown") else "horizontal")
        if len(set(axes)) == 2:
            changes.append({"frame": r["frame"], "steps": steps})
    peak = max(
        (r for r in rows if r.get("race_score") is not None),
        key=lambda r: r["race_score"],
    )
    assert peak["race_score"] == run["racing"]["best_visible"]
    return dict(
        replies=len(rows),
        tools=dict(tools),
        mixed_axis_sequences=len(changes),
        changes=changes,
        highest_pictured_score=peak["race_score"],
        score_frame=peak["frame"],
        score_jpeg=peak["image_sha256"],
        gateway_row=run["gateway_row"],
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--runs", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.runs:
        result = count(args.runs / "installed-race")
    else:
        evidence = HERE / "installed-race"
        archive = evidence / "game.tar.gz"
        assert (
            sha256(archive.read_bytes()).hexdigest()
            == read(evidence / "gateway.json")["archive_sha256"]
        )
        with TemporaryDirectory() as temp, tarfile.open(archive) as tar:
            tar.extractall(temp, filter="data")
            result = count(Path(temp))
    file = HERE / "installed-race" / "controls.json"
    if args.check:
        assert result == read(file)
    else:
        file.write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["mixed_axis_sequences"],
        "axis changes across",
        result["tools"].get("sequence", 0),
        "steering programs;",
        result["highest_pictured_score"],
        "on screen",
    )
