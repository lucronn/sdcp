"""Recheck the release decision from both notebooks and the original native and hosted receipts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from measure import compare_day, compare_stock, digest, extract
from native import BENCH, DAYS, HERE, PINS, read, save


def offline(notebook, parquet):
    saved, upload = read(HERE / "hosted.json"), read(HERE / "serialization.json")
    package = read(HERE.parent / "package.json")
    doc = read(notebook)
    for cell in doc["cells"]:
        cell["source"] = "".join(cell["source"])
    wire = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    assert saved["status"] == "COMPLETE" and saved["is_private"]
    assert not any(saved[k] for k in ("enable_internet", "enable_gpu", "enable_tpu"))
    assert saved["competition_sources"] == ["generalist-gaming-agent"]
    assert (
        digest(notebook) == saved["release_notebook"] == upload["released_sha256"] == package["notebook"]
    )
    assert saved["returned_sha256"] == sha256(wire).hexdigest() and saved["returned_bytes"] == len(wire)
    assert len(doc["cells"]) == upload["cells"] == saved["source_cells"] == 27
    assert (
        saved["compiled_helpers_in_output"] == package["native_helpers"]
        and len(package["native_helpers"]) == 6
    )
    assert digest(parquet) == saved["output"]["sha256"]
    assert (
        pq.read_table(parquet).to_pylist()
        == saved["output"]["rows"]
        == [{"game_id": "placeholder", "score": 0.0}]
    )
    return {"version": saved["version"], "source_cells": len(doc["cells"]), "compiled_helpers": 6}


def history(archive, root):
    path = root / "history"
    extract(archive, path)
    study = BENCH / "submission-output/episode-boundaries"
    result = read(path / "results.json")
    assert result["release_sha256"] == read(PINS["trial"])["notebook"]
    assert result["returned_sha256"] == read(HERE / "hosted.json")["returned_sha256"]
    assert read(path / "stage.json")["source"] == read(PINS["trial"])["source"]
    audit = run_path(str(study / "verify_ledgers.py"))["verify"](path, study / "schedule.json")
    return {
        **audit,
        "passed": audit["status"] == "matched"
        and all(
            t["turns"] == t["matches_fresh"] == 6418 and t["first_actions_matched"] == 32
            for t in audit["orders"].values()
        ),
    }


def replay_cameras(previous, trial, assets, kit, root):
    kit = kit.resolve()
    pins = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    for name, expected in pins["files"].items():
        assert digest(kit / name) == expected, name
    for role, release in (("parent", previous), ("trial", trial)):
        package = root / "packages" / role
        extract(release / "practice-source.tar.gz", package / "source")
        (package / "sdcp-contest.ipynb").symlink_to((release / "sdcp-contest.ipynb").resolve())
        (package / "installed").symlink_to("source", target_is_directory=True)
        (package / "kit").symlink_to(kit, target_is_directory=True)
        run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
    for day in DAYS:
        case = root / ("replay-" + day)
        extract(assets / f"ubuntu-{day}-practice-records.tar.gz", case / "games")
        (case / "packages").symlink_to(root / "packages", target_is_directory=True)
        for role in PINS:
            side = case / "games" / role
            camera = side / "decisions.zst"
            shutil.copyfile(assets / f"ubuntu-{day}-{role}-decisions.zst", camera)
            subprocess.run([sys.executable, HERE / "native.py", "audit", case, day, role], check=True)
            for filename in ("audit.json", "pairs.json"):
                assert read(side / filename) == read(case / "records" / role / filename), (
                    day,
                    role,
                    filename,
                )
        if day == "oct19":
            from route import inspect

            assert inspect(case / "games", root / "packages/trial/installed", kit) == read(
                HERE / "floor-detour.json"
            )
            for role in PINS:
                output = case / (role + "-clock.json")
                subprocess.run(
                    [
                        sys.executable,
                        HERE / "clock_probe.py",
                        role,
                        case / "games" / role,
                        root / "packages" / role / "installed",
                        kit,
                        output,
                    ],
                    check=True,
                )
                assert read(output) == read(HERE / output.name)
        for role in PINS:
            (case / "games" / role / "decisions.zst").unlink()


def evaluate(previous, trial, assets, kit=None):
    for role, folder in (("parent", previous), ("trial", trial)):
        pin = read(PINS[role])
        assert digest(folder / "sdcp-contest.ipynb") == pin["notebook"]
        assert digest(folder / "practice-source.tar.gz") == pin["source"]
    manifest = read(HERE / "archives.json")
    for name, meta in manifest.items():
        path = assets / name
        assert path.stat().st_size == meta["bytes"] and digest(path) == meta["sha256"], name
    book = trial / "sdcp-contest.ipynb"
    hosted = offline(book, assets / "native-offline-save.parquet")
    roster = {
        h: compare_stock(
            h, previous / (h + "-stock.tar.gz"), assets / ("native-" + h + "-stock.tar.gz"), book
        )
        for h in ("mac", "ubuntu")
    }
    tests = read(HERE.parent / "package.json")["installed_tests"]
    for path in (HERE.parent / "installed-tests.txt", HERE / "ubuntu-tests.txt"):
        output = path.read_text()
        assert (
            f"Ran {tests} tests in " in output
            and output.rstrip().endswith("OK")
            and "skipped" not in output
        )
    native = read(HERE / "native-runs.json")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        if kit is not None:
            replay_cameras(previous, trial, assets, kit, root)
        orders = history(assets / "native-ubuntu-boundaries.tar.gz", root)
        pairs = {}
        for day in DAYS:
            dest = root / day
            extract(assets / f"ubuntu-{day}-practice-records.tar.gz", dest)
            pairs[day] = compare_day(day, dest)
            operations = native[day]["operations"]
            pairs[day]["initial_operations"] = operations
            replay = None
            if any(x["audit"] for x in operations.values()):
                replay = read(HERE / (day + "-recheck.json"))
                assert replay["original_operations"] == operations
                assert replay["original_run"] == native[day]["environment"]["run_id"]
                pairs[day]["replay_run"] = replay["replay_run"]
            for role in PINS:
                camera = assets / f"ubuntu-{day}-{role}-decisions.zst"
                assert camera.stat().st_size == read(dest / role / "camera.json")["stream_bytes"]
                if replay:
                    audit = read(dest / role / "audit.json")
                    assert replay["results"][role] == {
                        "notebook": audit["notebook"],
                        "decisions": audit["matched_actions"],
                        "opening": audit["opening"],
                        "peak": audit["pictured_peak"],
                    }
            pairs[day]["eligible"] &= all(v["play"] == 0 for v in operations.values())
    for case in (*DAYS, "stock"):
        record = native[case]
        env = record["environment"]
        assert (
            env["case"] == case
            and env["machine"] == "x86_64"
            and env["os_release"].startswith("Ubuntu 24.04")
        )
        assert env["python"].startswith("3.12.")
        for role in ("trial",) if case == "stock" else PINS:
            stage, pin = record[role], read(PINS[role])
            assert all(stage[key] == pin[key] for key in ("source", "notebook"))
    gains = [p["trial_minus_selected"] for p in pairs.values()]
    return {
        "baseline": read(PINS["parent"])["release"],
        "trial": read(PINS["trial"])["release"],
        "pairs": pairs,
        "stock": roster,
        "private_save": hosted,
        "installed_tests_per_host": tests,
        "history": orders,
        "qualified": (
            all(p["eligible"] for p in pairs.values())
            and min(gains) >= 0
            and max(gains) > 0
            and orders["passed"]
            and all(r["passed"] for r in roster.values())
        ),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("selected_release", "trial_release", "evidence"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument(
        "--kit",
        type=Path,
        help="Also replay every original JPEG and action using the pinned organizer kit.",
    )
    args = cli.parse_args()
    result = evaluate(args.selected_release, args.trial_release, args.evidence, args.kit)
    if args.output:
        save(args.output, result)
    else:
        assert result == read(HERE / "qualification.json")
        print(
            "Reproduced the registered outcome. Selected download:",
            result["trial"] if result["qualified"] else result["baseline"],
        )
