"""Verify the distributed notebook, both save layouts, four organizer games and external clocks."""
import argparse
import ast
from datetime import datetime
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from clock_budget import check_clock_source, game_budget
from summarize_cpu import cpu_by_game


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def notebook_release(study, temp):
    from nbformat import validate

    frozen = read(study.parent / "frozen.json")
    source = study.parent / "practice-source.tar.gz"
    assert sha(source) == frozen["source"]
    with tarfile.open(source) as arc:
        arc.extractall(temp / "source", filter="data")
    assert sha(temp / "source/agent.py") == frozen["agent"]
    output = temp / "rebuilt.ipynb"
    subprocess.run([sys.executable, "build_submission.py", output], cwd=temp/"source", check=True)
    assert sha(output) == frozen["candidate"]
    document = read(output)
    validate(document)
    cells = [c for c in document["cells"] if c["cell_type"] == "code"]
    native = next(c for c in cells if c["id"] == "native-helpers")
    calls = [node for node in ast.walk(ast.parse("".join(native["source"]))) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == "build_native_helpers"]
    call, = calls
    names = sorted(ast.literal_eval(call.args[0]))
    assert len(names) == 6
    return {"candidate": frozen["candidate"], "agent": frozen["agent"], "native_helpers": names,
            "jupyter_format": [document["nbformat"], document["nbformat_minor"]],
            "code_cells": len(cells), "bytes": output.stat().st_size}


def power_coverage(rows, launch):
    stamps = [datetime.fromisoformat(row["utc"]).timestamp() for row in rows]
    start = datetime.fromisoformat(launch["started_utc"]).timestamp()
    gaps = [b-a for a,b in zip(stamps, stamps[1:])]
    assert gaps and all(gap > 0 for gap in gaps)
    head, tail = stamps[0]-start, stamps[-1]-start-launch["wall_s"]
    return dict(samples=len(rows), all_ac=all(row["source"] == "AC Power" for row in rows),
                largest_gap_s=round(max(gaps), 2), first_minus_launch_s=round(head, 2),
                last_minus_finish_s=round(tail, 2), covers_run=max(gaps)<=75 and abs(head)<=75 and abs(tail)<=75)


def final_game_clock(notebook, episodes):
    final = next(row for row in episodes if row["game_id"] == "asteroid_capitalist")
    return {"notebook": notebook, "seed": final["seed"], **game_budget(final.get("render_stats"), 600)}


def previous_clocks(repo):
    powered = repo / "benchmarks/card-pairs/linux-release/powered-repeat/stock"
    older = final_game_clock(read(powered / "notebook.json")["sha256"],
                             read(powered / "gateway/gga_run_details.json")["per_game_results"])
    digits = repo / "benchmarks/numbered-tiles/portable-digits/browser-regular/stock-run"
    archive = digits / "linux-originals.tar.gz"
    assert sha(archive) == read(digits / "finished.json")["archive"]
    with tarfile.open(archive) as arc:
        book = json.load(arc.extractfile("proof-full/notebook.json"))["sha256"]
        episodes = json.load(arc.extractfile("proof-full/gateway/gga_run_details.json"))["per_game_results"]
    return [older, final_game_clock(book, episodes)]


def verify(study, repo, clock_source=None):
    roster = repo / "benchmarks/submission-output/public-roster"
    canonical = roster / "owned-reader/arm-linux"
    previous_machine = read(canonical / "full/machine.json")
    sources = read(repo / "benchmarks/animated-number-merge/linux-release/sources.json")
    clock_sha = sources["sdk_files"]["gga/game.py"]
    if clock_source is not None:
        check_clock_source(clock_source, clock_sha)
    receipt = read(study / "finished.json")
    archive = study / "linux-originals.tar.gz"
    assert sha(archive) == receipt["archive"]
    with TemporaryDirectory() as scratch:
        temp = Path(scratch)
        release = notebook_release(study, temp)
        with tarfile.open(archive) as arc:
            arc.extractall(temp / "original", filter="data")
        root = temp / "original"
        stage = read(root / "stage.json")
        assert stage["inputs"] == read(study / "inputs.json")
        assert stage["inputs"]["current.ipynb"] == release["candidate"]
        assert stage["observer"] == sha(study / "observe.py")
        for key, path in {"rehearse.py": roster.parent / "rehearse.py", "retain.py": roster / "retain.py",
                          "capture.py": canonical / "capture.py", "requirements.txt": canonical / "requirements.txt"}.items():
            assert stage["inputs"][key] == sha(path), key
        assert stage["inputs"]["generalist-gaming-agent.zip"] == previous_machine["organizer_zip_sha256"]
        assert stage["browser"] == previous_machine["browser_sha256"]
        assert stage["cpus"] == 6 and stage["architecture"] == "aarch64"
        assert read(root/"exit.json")["exit_code"] == receipt["exit_code"]
        artifact = dict(notebook=release["candidate"], jupyter_format=release["jupyter_format"],
                        code_cells=release["code_cells"], notebook_bytes=release["bytes"],
                        exit_code=receipt["exit_code"])
        if receipt["exit_code"]:
            return {**artifact, "qualified": False, "cpu_qualified": False,
                    "retained_files": sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())}

        proof = root / "proof-full"
        launch = read(root / "launch-full.json")
        assert launch == read(proof / "launch.json")
        actual = read(proof / "machine.json")
        assert actual["browser_sha256"] == stage["browser"]
        build = {"notebook": release["candidate"], "organizer": stage["inputs"]["generalist-gaming-agent.zip"],
                 "kernel": stage["kernel"], "python": stage["python"]}
        stock = runpy.run_path(str(repo / "benchmarks/card-pairs/linux-release/check_stock.py"))
        result = stock["verify_stock_files"](proof, repo, release, build)
        full = result["full"]
        host_samples = [json.loads(line) for line in (study / "power.jsonl").read_bytes().splitlines()]
        host = read(study / "host.json")
        observation = datetime.fromisoformat(host["utc"])
        assert datetime.fromisoformat(host_samples[0]["utc"]) <= observation <= datetime.fromisoformat(host_samples[-1]["utc"])
        clocks, observer = cpu_by_game(root, [row["game"] for row in full["games"]], host_samples)
        episodes = read(proof / "gateway/gga_run_details.json")["per_game_results"]
        budgets = {row["game_id"]: game_budget(row.get("render_stats"), 600) for row in episodes}
        history = previous_clocks(repo) + [final_game_clock(release["candidate"], episodes)]
        power = power_coverage(host_samples, launch)
        return dict(**artifact, qualified=full["qualified"],
                    stock=full, saves=result["saves"], launcher_wall_s=launch["wall_s"], power=power,
                    host_logical_cpus=host["sysctl"]["hw.logicalcpu"],
                    cpu=clocks, observer=observer, cpu_qualified=all(row["qualified"] for row in clocks.values()),
                    clock_source=clock_sha, wall_budgets=budgets, final_game_history=history)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("repo", type=Path)
    cli.add_argument("--record", action="store_true")
    cli.add_argument("--clock-source", type=Path, help="Check the formula against the distributed gga/game.py")
    args = cli.parse_args()
    study = args.study.resolve()
    result = verify(study, args.repo.resolve(), args.clock_source)
    path = study / "results.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    else:
        assert result == read(path)
    print("Stock rehearsal:", result.get("qualified"), "CPU windows:", result.get("cpu_qualified"))
