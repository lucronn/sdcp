"""Recompute the full-run checks and clock accounting from the original archives."""
import argparse
import ast
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import tarfile
from tempfile import TemporaryDirectory

from reply_windows import reply_windows

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BENCH = REPO / "benchmarks"
PRIOR = BENCH / "racing-health/car-ink-bounds/stock-linux"
ROSTER = BENCH / "submission-output/public-roster"
sys.path.insert(0, str(PRIOR))
from clock_budget import game_budget
from summarize_cpu import cpu_by_game


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_identity(book, release):
    from nbformat import validate

    selection = read(release / "selection.json")
    builds = read(release / "builds.json")
    if "promoted" in selection:
        build = builds["trial" if selection["promoted"] else "release"]
    else:
        build, = (entry for entry in builds.values() if entry["notebook"] == selection["selected"])
    assert sha(book) == selection["selected"] == build["notebook"]
    document = read(book)
    validate(document)
    cells = [cell for cell in document["cells"] if cell["cell_type"] == "code"]
    native, = (cell for cell in cells if cell["id"] == "native-helpers")
    tree = ast.parse("".join(native["source"]))
    call, = (node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == "build_native_helpers")
    names = sorted(ast.literal_eval(call.args[0]))
    ids = [cell["id"] for cell in cells]
    assert len(set(ids)) == len(ids) and len(names) == len(set(names)) == 6
    return {"candidate": selection["selected"], "agent": build["agent"],
            "native_helpers": names, "code_cells": ids}


def extract(originals, destination):
    receipt = read(originals / "finished.json")
    archive = originals / "linux-originals.tar.gz"
    assert sha(archive) == receipt["archive"]
    with tarfile.open(archive) as source:
        source.extractall(destination, filter="data")
    assert read(destination / "exit.json")["exit_code"] == receipt["exit_code"]
    return receipt


def windows(proof, games):
    episodes = {row["game_id"]: row for row in read(proof / "gateway/gga_run_details.json")["per_game_results"]}
    assert list(episodes) == [game["game"] for game in games]
    result = {}
    for game in games:
        episode = episodes[game["game"]]
        cadence = episode.get("cadence_stats") or {}
        replies, refused = cadence.get("replies"), cadence.get("refused")
        applied = replies - refused if type(replies) is int and type(refused) is int and 0 <= refused <= replies else None
        if game["applied_replies"] is not None:
            assert applied == game["applied_replies"]
        result[game["game"]] = reply_windows(episode, game["requested_s"], game["applied_replies"])
    return result


def verify(study, book, release=HERE.parent, parent_study=None, intermediate_release=None):
    identity = notebook_identity(book, release)
    if intermediate_release is not None and parent_study is None:
        raise ValueError("The intermediate release requires a full comparison study")
    previous = parent_study if parent_study is not None else PRIOR
    full_check = runpy.run_path(str(BENCH / "card-pairs/linux-release/check_stock.py"))["verify_stock_files"]
    power_check = runpy.run_path(str(PRIOR / "check.py"))["power_coverage"]
    with TemporaryDirectory() as scratch:
        temp = Path(scratch)
        old_dir, current_dir = temp/"old", temp/"new"
        extract(previous, old_dir)
        receipt = extract(study, current_dir)
        pins = read(PRIOR / "inputs.json") | {"current.ipynb": identity["candidate"]}
        stage = read(current_dir / "stage.json")
        assert stage["inputs"] == pins
        old_stage = read(old_dir / "stage.json")
        if parent_study is not None:
            parent_book = read(release / "selection.json")["previous"]
            comparison_book = parent_book
            if intermediate_release is not None:
                middle = read(intermediate_release / "selection.json")
                middle_builds = read(intermediate_release / "builds.json")
                assert middle["promoted"] and middle["selected"] == middle_builds["trial"]["notebook"] == parent_book
                comparison_book = middle["previous"]
                assert comparison_book == middle_builds["release"]["notebook"]
            assert old_stage["inputs"] == (pins | {"current.ipynb": comparison_book})
            assert stage == (old_stage | {"inputs": pins})
        assert all(stage[key] == old_stage[key] for key in ("observer", "browser", "cpus", "architecture"))
        assert stage["observer"] == sha(PRIOR / "observe.py")
        result = {"inputs": pins, "exit_code": receipt["exit_code"], "archive": receipt["archive"],
                  "previous_windows": windows(old_dir / "proof-full", read(previous / "results.json")["stock"]["games"])}
        if receipt["exit_code"]:
            return {**result, "qualified": False, "files": sorted(str(p.relative_to(current_dir))
                    for p in current_dir.rglob("*") if p.is_file())}
        proof = current_dir / "proof-full"
        if parent_study is not None:
            games_file = "gateway/gga_run_details.json"
            old_episodes = read(old_dir / "proof-full" / games_file)["per_game_results"]
            new_episodes = read(proof / games_file)["per_game_results"]
            old_seeds = [(game["game_id"], game["seed"]) for game in old_episodes]
            seeds = [(game["game_id"], game["seed"]) for game in new_episodes]
            assert len(seeds) == 4 and seeds == old_seeds
            result.update(parent_notebook=parent_book, seeds=dict(seeds))
            if intermediate_release is not None:
                result["comparison_notebook"] = comparison_book
        assert read(proof / "notebook.json")["code_cells"] == identity["code_cells"]
        launch = read(proof / "launch.json")
        assert launch == read(current_dir / "launch-full.json")
        machine = read(proof / "machine.json")
        assert machine["browser_sha256"] == stage["browser"]
        build = {"notebook": identity["candidate"], "organizer": pins["generalist-gaming-agent.zip"],
                 "python": stage["python"], "kernel": stage["kernel"]}
        stock = full_check(proof, REPO, identity, build)
        games = stock["full"]["games"]
        host_samples = [json.loads(line) for line in (study / "power.jsonl").read_bytes().splitlines()]
        cpu, observer = cpu_by_game(current_dir, [row["game"] for row in games], host_samples)
        timing = {row["game_id"]: game_budget(row.get("render_stats"), 600)
                  for row in read(proof / "gateway/gga_run_details.json")["per_game_results"]}
        power = power_check(host_samples, launch)
        return {**result, "qualified": stock["full"]["qualified"], "stock": stock["full"],
                "saves": stock["saves"], "current_windows": windows(proof, games), "wall_budgets": timing,
                "power": power, "cpu": cpu, "observer": observer}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("notebook", type=Path, nargs="?", help="Downloaded notebook for the selected release")
    cli.add_argument("--previous", action="store_true", help="Recalculate just the archived six-core run")
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--release", type=Path, default=HERE.parent, help="Directory with selection.json and builds.json")
    cli.add_argument("--parent-study", type=Path, help="Full run of the selected release's parent notebook")
    cli.add_argument("--intermediate-release", type=Path,
                     help="Selected direct parent when the full comparison study tested its predecessor")
    cli.add_argument("--record", action="store_true", help="Write the reconstructed results.json")
    args = cli.parse_args()
    if args.previous:
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            extract(PRIOR, root)
            games = read(PRIOR / "results.json")["stock"]["games"]
            print(json.dumps(windows(root / "proof-full", games), indent=2))
        raise SystemExit(0)
    if args.notebook is None:
        cli.error("Specify the released notebook or --previous")
    result = verify(args.study, args.notebook, args.release, args.parent_study, args.intermediate_release)
    target = args.study / "results.json"
    if args.record:
        target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    else:
        assert result == read(target)
    print("Full roster qualified:", result["qualified"])
