"""Rebuild the first seven-helper rehearsal and the preceding six-helper pair."""
import argparse
import json
from pathlib import Path
import re
import runpy
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
PRIOR = BENCH / "moving-lanes/transfer/departure-window/selection/stock-clock"
HOSTED = BENCH / "submission-output/public-roster/hosted-linux"
summarize = runpy.run_path(str(PRIOR / "cpu_windows.py"))["summarize"]
analyze = runpy.run_path(str(BENCH / "pictured-minefield/responsive-grid/stock-clock/cadence.py"))["analyze"]
verify_archive = runpy.run_path(str(HOSTED / "check.py"))["verify_archive"]
from submission_output import scheduled_points


def read(path):
    return json.loads(path.read_bytes())


def build_receipts(pack, package):
    stage = json.loads(pack.read("proof/stage.json"))
    assert stage["agent"] == package["agent"]
    compiled = {}
    for role in ("save-dataset", "save-competition", "participant"):
        entry = json.loads(pack.read(f"proof/{role}/entry.json"))
        compiled[role] = entry["compiled_helpers"]
        assert sorted(compiled[role]) == package["native_helpers"], role
    binaries = json.loads(pack.read("proof/helpers.json"))
    assert sorted(binaries) == package["native_helpers"]
    assert all(re.fullmatch("[0-9a-f]{64}", item["sha256"]) for item in binaries.values())
    return {"stage": stage, "compiled_helpers": compiled, "participant_binaries": binaries}


def game_rows(pack, games, details):
    cadence = analyze(details)
    cpu = summarize(pack.read("cpu-samples.jsonl"), pack.read("proof/gateway/process.log").decode(),
                    [row["game"] for row in games])
    rows = []
    for stock, episode in zip(games, details["per_game_results"], strict=True):
        game = stock["game"]
        assert game == episode["game_id"]
        delivery = cadence[game]
        assert stock["applied_replies"] == delivery["applied"]
        scheduled = stock["scheduled_decisions"]
        assert scheduled == delivery["reached_slots"] + delivery["scheduled_after_end"]
        # A partial last interval can start a prediction without reaching its apply slot.
        requests = scheduled_points(stock["game_s"])
        receipts = episode["cadence_stats"]["replies"]
        delivery.update(request_opportunities=requests, unreached_requests=scheduled - requests,
                        grid_receipts=receipts, terminal_predictions=stock["gateway_steps"] - receipts)
        rows.append({"game": game, "stock": stock, "delivery": delivery, "cpu": cpu[game]})
    return rows


def release_results(folder, workflow_run):
    archives = read(folder / "archives.json")
    selected = read(folder / "inputs.json")
    package = read(folder.parent / "package.json")
    assert all(package[key] == selected[key] for key in ("notebook", "source"))
    assert set(archives) == {"aarch64", "x86_64"}
    result = {}
    for arch, manifest in sorted(archives.items()):
        assert manifest["name"] == f"stock-{arch}"
        path = folder / f"stock-{arch}.zip"
        assert path.stat().st_size == manifest["size_in_bytes"]
        summary, details = verify_archive(path, manifest["digest"].removeprefix("sha256:"),
                                          arch, folder / "inputs.json")
        assert summary["machine"]["workflow_run"] == workflow_run, arch
        full = summary["full"]
        with ZipFile(path) as pack:
            assert pack.testzip() is None and json.loads(pack.read("release.json")) == selected
            for member in ("stage.json", "machine.json", "launch.json"):
                assert pack.read(member) == pack.read(f"proof/{member}"), member
            for member in pack.namelist():
                if member.startswith("raw/"):
                    assert pack.read(member) == pack.read(member.replace("raw/", "proof/", 1)), member
            build = build_receipts(pack, package)
            games = game_rows(pack, full["games"], details)
        result[arch] = {
            "release": selected["release"], "notebook": summary["notebook"], "machine": summary["machine"],
            "build": build, "saves": summary["saves"], "participant": full["participant"],
            "gateway_wall_s": full["gateway_wall_s"],
            "qualifying_games": sum(full["participant"]["clean"] and not g["problems"] for g in full["games"]),
            "full_qualification": full["qualified"], "games": games,
        }
    return result


def compare():
    previous = release_results(PRIOR, "51621098177")
    current = release_results(HERE, "52118338176")
    result = {}
    for arch, after in current.items():
        before = previous[arch]
        for old, new in zip(before["games"], after["games"], strict=True):
            assert (old["game"], old["stock"]["seed"]) == (new["game"], new["stock"]["seed"])
        result[arch] = {"previous": before, "current": after}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Verification requires Python assertions enabled")
    report = compare()
    if args.check:
        assert report == read(HERE / "results.json")
        print("Verified eight current and eight previous games from four original archives.")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
