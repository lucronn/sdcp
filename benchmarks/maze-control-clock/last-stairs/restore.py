"""Rebuild both players and reproduce the measured games from their public originals."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from january_archive import restore as restore_january
from measure import compare, read
from trial import BENCH, BOARDS, HERE, build

sys.path.insert(0, str(BENCH / "flight-closing"))
from verify import fetch


def qualification(directory):
    sys.path.insert(0, str(BENCH / "three-in-a-row"))
    from check_compatibility import check

    builds = read(HERE / "identity.json")
    for v in builds.values():
        v["cells"] = 24
    with TemporaryDirectory() as temp:
        study = Path(temp)
        (study / "builds.json").write_text(json.dumps(builds))
        original = check(directory, study, (695, 701))
    if original != read(directory / "comparison.json"):
        raise ValueError("The suites, saves or stock game reports differ")
    return original


def summarize(pairs, compatibility):
    dated = [pairs["january"], *(pairs[course] for course in BOARDS)]
    dates = ["2026-01-01", *(date for date, _ in BOARDS.values())]
    for pair, date in zip(dated, dates, strict=True):
        if pair["release"]["pictured_date"] != date:
            raise ValueError(f"Expected the game camera to show {date}")
    distinct = len({p["release"]["opening_walls_sha256"] for p in dated}) == len(dated)
    held = [pairs[course] for course in BOARDS]
    matched = all(p["valid_comparison"] for p in held) and distinct
    differences = [p["score_difference"] for p in held]
    gain = (matched and all(v is not None and v >= 0 for v in differences)
            and any(p["first_different_control"] and p["score_difference"] > 0 for p in held))
    jan = pairs["january"]
    january_gain = (jan["valid_comparison"] and jan["release"]["best"]["score"] == 9102
                    and jan["score_difference"] is not None and jan["score_difference"] > 0)
    paired = pairs["paired_january"]
    same_january = (paired["release"]["pictured_date"] == "2026-01-01" and
                    paired["release"]["opening_walls_sha256"] == jan["release"]["opening_walls_sha256"])
    paired_gain = (same_january and paired["valid_comparison"] and paired["score_difference"] is not None
                   and paired["score_difference"] > 0)
    return {"pairs": pairs, "different_opening_walls": distinct, "january_gain": january_gain,
            "dedicated_january_gain": paired_gain,
            "transferred_scoring_gain": gain, "stock_compatibility": compatibility["passed"],
            "candidate_met_registered_gates": bool(january_gain and gain and compatibility["passed"])}


def extract(archive, dest):
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-xf", archive, "-C", dest], check=True)


def fixed_camera(stages, recording):
    observed = {}
    for role, stage in stages.items():
        notebook = read(stage / "sdcp-contest.ipynb")
        cell, = (cell for cell in notebook["cells"] if cell["id"] == "native-helpers")
        subprocess.run([sys.executable, "-c", "".join(cell["source"]) + "\nassert all(results.values())"],
                       cwd=stage / "source", check=True)
        reply = subprocess.check_output([sys.executable, HERE / "replay_controls.py", stage / "source",
                                         stage / "kit", recording])
        observed[role] = json.loads(reply)
    if observed != read(HERE / "fixed-camera.json"):
        raise ValueError("The players returned different controls on the January reference camera")


def restore(cache):
    cache.mkdir(parents=True, exist_ok=True)
    manifests = read(HERE / "archives.json")
    baseline = read(HERE.parent / "headless-mesa/archives.json")
    inputs = read(BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json")
    sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
    from prepare import stage

    with TemporaryDirectory(dir=cache) as temp:
        root = Path(temp)
        stock, trial = root / "released", root / "trial"
        stage(stock, notebook_release=inputs)
        build(stock, trial)
        saved_book = fetch(cache, "maze-finish-clock", "clock-aware-maze.ipynb",
                           manifests["clock-aware-maze.ipynb"]["sha256"])
        if saved_book.read_bytes() != (trial / "sdcp-contest.ipynb").read_bytes():
            raise ValueError("The downloaded challenger does not match the rebuilt notebook")
        previous = "mac-stock-maze-cameras.tar.zst"
        extract(fetch(cache, "headless-maze-clock", previous, baseline[previous]["sha256"]), root)
        def get(name):
            return fetch(cache, "maze-finish-clock", name, manifests[name]["sha256"])
        extract(get("january-new-pictures.tar.zst"), root)
        restore_january(root / "mac-maze", root / "january-trial")
        fixed_camera({"release": stock, "trial": trial}, root / "mac-maze")
        pairs = {"january": compare(stock, trial, root / "mac-maze", root / "january-trial", 600)}
        for course in BOARDS:
            extract(get(course + "-cameras.tar.zst"), root)
            pairs[course] = compare(stock, trial, root / (course + "-released"), root / (course + "-trial"), 120)
        dedicated = root / "dedicated"
        extract(get("january-cameras.tar.zst"), dedicated)
        pairs["paired_january"] = compare(stock, trial, dedicated / "january-released",
                                         dedicated / "january-trial", 600)
        extract(get("maze-qualification.tar.zst"), root / "qualification")
        checked = qualification(root / "qualification")
        result = summarize(pairs, checked)
        if result != read(HERE / "results.json") or checked != read(HERE / "compatibility.json"):
            raise ValueError("The original cameras, scores or compatibility suites differ from the published result")
    print("Reproduced the ten maze records, both fixed-camera decisions, both suite reports, both saves and both four-game circuits.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    restore(cli.parse_args().cache.resolve())
