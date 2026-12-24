"""Rebuild both practice scorecards, decision counts, and CPU attribution from original archives."""
import argparse
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

from cpu_windows import summarize


HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
HOSTED = BENCH / "submission-output/public-roster/hosted-linux"
PRIOR = BENCH / "submission-output/kaggle-practice"
analyze = runpy.run_path(str(BENCH / "pictured-minefield/responsive-grid/stock-clock/cadence.py"))["analyze"]
verify_archive = runpy.run_path(str(HOSTED / "check.py"))["verify_archive"]


def read(path):
    return json.loads(path.read_bytes())


def compare(previous_dir):
    archives = read(HERE / "archives.json")
    selected = read(HERE / "inputs.json")
    package = read(HERE.parent / "package.json")
    assert all(package[key] == selected[key] for key in ("notebook", "source"))
    previous = read(PRIOR / "linux.json")
    assert set(archives) == set(previous) == {"aarch64", "x86_64"}
    result = {}
    for arch, manifest in sorted(archives.items()):
        name = f"stock-{arch}.zip"
        old, _ = verify_archive(previous_dir / name, previous[arch]["artifact_sha256"], arch, PRIOR / "kernel.json")
        assert all(old[key] == previous[arch][key] for key in old)
        path = HERE / name
        assert path.stat().st_size == manifest["size_in_bytes"]
        new, details = verify_archive(path, manifest["digest"].removeprefix("sha256:"), arch, HERE / "inputs.json")
        games = new["full"]["games"]
        cadence = analyze(details)
        with ZipFile(path) as pack:
            assert pack.testzip() is None and json.loads(pack.read("release.json")) == selected
            for member in pack.namelist():
                if member.startswith("raw/"):
                    assert pack.read(member) == pack.read(member.replace("raw/", "proof/", 1)), member
            cpu = summarize(pack.read("cpu-samples.jsonl"), pack.read("proof/gateway/process.log").decode(),
                            [row["game"] for row in games])
        rows = []
        for before, current in zip(old["full"]["games"], games, strict=True):
            game = current["game"]
            assert (game, current["seed"]) == (before["game"], before["seed"])
            delivery = cadence[game]
            assert current["applied_replies"] == delivery["applied"]
            assert current["scheduled_decisions"] == (delivery["reached_slots"] + delivery["scheduled_after_end"])
            rows.append({"game": game, "previous_game_s": before["game_s"], "previous_applied": before["applied_replies"],
                         "stock": current, "delivery": delivery, "cpu": cpu[game]})
        result[arch] = {"notebook": new["notebook"], "previous_notebook": old["notebook"], "machine": new["machine"],
                        "participant": new["full"]["participant"], "saves": new["saves"],
                        "qualifying_games": sum(not r["problems"] for r in games),
                        "full_qualification": new["full"]["qualified"], "games": rows}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("previous_dir", type=Path, help="Directory with both original pictured-column-player archives")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = compare(args.previous_dir)
    if args.check:
        assert report == read(HERE / "results.json")
        print("All eight current and eight prior games verified from their original native archives.")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
