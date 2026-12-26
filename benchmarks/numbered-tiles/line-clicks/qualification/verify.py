"""Re-score the public Fifteen circuit and verify its selected-release compatibility records."""

import argparse
import json
import tarfile
from hashlib import file_digest, sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq
from circuit import BENCH, HERE, LINE, PINS, read, write
from score import measure

SNAKE = BENCH / "growing-trail/selected-rows/qualification"
HOST = BENCH / "submission-output/public-roster/hosted-linux"


def digest(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def extract(file, folder):
    with tarfile.open(file) as tar:
        tar.extractall(folder, filter="data")


def source_difference(before, after):
    def inventory(folder):
        with tarfile.open(folder / "practice-source.tar.gz") as tar:
            return {
                f.name: file_digest(tar.extractfile(f), "sha256").hexdigest()
                for f in tar
                if f.isfile()
            }

    a, b = inventory(before), inventory(after)
    changed = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    assert changed == [
        "agent.py",
        "tests/test_line_clicks.py",
        "tests/test_tile_arrows.py",
    ]
    old, new = (read(p / "sdcp-contest.ipynb") for p in (before, after))
    xs, ys = old.pop("cells"), new.pop("cells")
    assert old == new and len(xs) == len(ys) == 27
    assert [x["id"] for x in xs] == [y["id"] for y in ys]
    cells = [x["id"] for x, y in zip(xs, ys, strict=True) if x != y]
    assert cells == ["agent"]
    return {"files": changed, "changed_cells": cells, "source_cells": len(xs)}


def offline_check(release):
    notebook = read(release / "sdcp-contest.ipynb")
    saved, client = read(HERE / "hosted.json"), read(HERE / "serialization.json")
    package = read(LINE / "package.json")
    assert (
        saved["status"] == "COMPLETE"
        and saved["is_private"]
        and not any(saved[k] for k in ("enable_internet", "enable_gpu", "enable_tpu"))
    )
    assert (
        saved["competition_sources"] == ["generalist-gaming-agent"]
        and saved["release_notebook"]
        == client["released_sha256"]
        == package["notebook"]
    )
    for cell in notebook["cells"]:
        cell["source"] = "".join(cell["source"])
    wire = json.dumps(notebook, separators=(",", ":"), ensure_ascii=False).encode()
    assert (
        sha256(wire).hexdigest() == saved["returned_sha256"]
        and len(wire) == saved["returned_bytes"]
    )
    assert saved["source_cells"] == client["cells"] == len(notebook["cells"]) == 27
    assert (
        len(package["native_helpers"]) == 6
        and saved["compiled_helpers_in_output"] == package["native_helpers"]
    )
    file = release / "offline-save.parquet"
    assert digest(file) == saved["output"]["sha256"] and pq.read_table(
        file
    ).to_pylist() == saved["output"]["rows"] == [
        {"game_id": "placeholder", "score": 0.0}
    ]
    for host in ("mac", "ubuntu"):
        log = (LINE / (host + "-tests.txt")).read_text()
        assert (
            f"Ran {package['installed_tests']} tests" in log
            and log.rstrip().endswith("OK")
        )
    return {
        "version": saved["version"],
        "cells": len(notebook["cells"]),
        "helpers": len(package["native_helpers"]),
        "installed_tests": package["installed_tests"],
    }


def qualify(previous, trial, sdk):
    for role, folder in (("selected", previous), ("trial", trial)):
        pin = read(PINS[role])
        assert (
            digest(folder / "sdcp-contest.ipynb") == pin["notebook"]
            and digest(folder / "practice-source.tar.gz") == pin["source"]
        )
    for name in ("mac-stock.tar.gz", "ubuntu-stock.tar.gz", "ubuntu-boundaries.tar.gz"):
        assert digest(previous / name) == read(SNAKE / "archives.json")[name]["sha256"]
    for name, record in read(HERE / "archives.json").items():
        assert (trial / name).stat().st_size == record["bytes"] and digest(
            trial / name
        ) == record["sha256"]
    core = run_path(str(HOST / "qualification.py"))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for role, folder in (("selected", previous), ("trial", trial)):
            extract(folder / "ubuntu-boundaries.tar.gz", work / role)
        assert (
            read(work / "trial/stage.json")["source"] == read(PINS["trial"])["source"]
        )
        audit = run_path(
            str(
                BENCH
                / "worded-game-starts/direction-bindings/sentences/compatibility.py"
            )
        )["audit"]
        paired = audit(
            work / "selected", work / "trial", previous_release=SNAKE, new_release=HERE
        )["paired"]
        history = {
            order: {
                "episodes": len(r["episodes"]),
                "same": r["same"],
                "different": r["different"],
            }
            for order, r in paired.items()
        }
        stock = {}
        for host in ("mac", "ubuntu"):
            sides = []
            for role, folder in (("selected", previous), ("trial", trial)):
                dest = work / (host + "-" + role)
                extract(folder / (host + "-stock.tar.gz"), dest)
                sides.append(
                    core["read_circuit"](dest / "current", read(PINS[role])["notebook"])
                )
            games = core["compare_circuits"](*sides)
            result = read(HERE / (host + "-stock.json"))
            assert result["games"] == games and result["kit_files"] == len(
                read(HOST / "inputs.json")["files"]
            )
            saves = (
                core["verify_saves"](
                    dest / "saves",
                    read(PINS["trial"]),
                    trial / "sdcp-contest.ipynb",
                    read(LINE / "package.json")["native_helpers"],
                )
                if host == "ubuntu"
                else []
            )
            assert saves == result["save_layouts"]
            stock[host] = {
                "matched_pictures": sum(g["matching_pictures"] for g in games.values()),
                "matched_controls": sum(g["matching_controls"] for g in games.values()),
                "clean": len(games) == 4
                and all(g["qualifies"] for g in games.values()),
                "saves": saves,
            }
        original = work / "live"
        extract(trial / "fifteen-control-circuit.tar.gz", original)
        extract(trial / "practice-source.tar.gz", work / "source")
        live = measure(original, original, sdk, work / "source", work / "analysis")
        assert live == read(HERE / "control-games.json")
    assert digest(trial / "four-games.mp4") == read(HERE / "film.json")["sha256"]
    passed = (
        live["passed"]
        and all(
            row == {"episodes": 32, "same": 6418, "different": 0}
            for row in history.values()
        )
        and set(history) == {"forward", "reverse"}
        and all(
            s["clean"] and s["matched_pictures"] == s["matched_controls"] == 596
            for s in stock.values()
        )
    )
    return {
        "release": read(PINS["trial"])["release"],
        "notebook": read(PINS["trial"])["notebook"],
        "offline": offline_check(trial),
        "source": source_difference(previous, trial),
        "history": history,
        "stock": stock,
        "live": live["passed"],
        "qualified": passed,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "trial", "sdk"):
        p.add_argument(name, type=lambda s: Path(s).resolve())
    p.add_argument("--write", type=Path)
    a = p.parse_args()
    result = qualify(a.previous, a.trial, a.sdk)
    if a.write:
        write(a.write, result)
    else:
        assert result == read(HERE / "qualification.json")
        if result["qualified"]:
            from installed import verify as verify_install

            verify_install(
                a.trial / "fifteen-control-circuit.tar.gz",
                HERE / "installed-entry.tar.gz",
                read(HERE / "installed-entry.json"),
            )
    print(json.dumps(result, indent=2))
