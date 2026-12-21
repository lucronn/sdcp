"""Bind both notebook revisions, targeted tests and optical replay transcripts to the public recordings."""

import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BUILD = run_path(str(HERE / "build.py"))
PREFIX = run_path(str(HERE / "prefix.py"))
TRANSCRIPT = run_path(str(PREFIX["OPTICAL"] / "measure.py"))["transcript"]


def test_frozen_notebook():
    result = BUILD["rebuild"]("candidate")
    assert result == (HERE / "candidate.ipynb").read_bytes()
    BUILD["rebuild"]("setting-only")
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for cell in json.loads(result)["cells"]:
            marker, _, text = "".join(cell["source"]).partition("\n")
            if marker.startswith("%%writefile "):
                name = marker.split()[1]
                assert Path(name).name == name and name.endswith(".py")
                (root / name).write_text(text)
        shutil.copyfile(
            HERE / "test_room_charge_tradeoff.py", root / "test_room_charge_tradeoff.py"
        )
        subprocess.run(
            [sys.executable, "-m", "unittest", "test_room_charge_tradeoff"],
            cwd=root,
            check=True,
        )


def check_prefixes():
    reports = json.loads((HERE / "optical-replays.json").read_bytes())
    archives = {
        "april": HERE.parent / "installed-april-17.tar.xz",
        "june": PREFIX["HISTORICAL"]
        / "three-move-detour/food-value/june-19-candidate.tar.xz",
    }
    for label, archive in archives.items():
        with tarfile.open(archive, "r:xz") as t:
            rows = {
                r["frame"]: r for r in map(json.loads, t.extractfile("turns.jsonl"))
            }
            served = json.load(t.extractfile("served.json"))
        assert list(rows) == list(range(4, 12000, 4))
        for role in (
            ("parent", "setting-only", "candidate")
            if label == "april"
            else ("parent", "candidate")
        ):
            report = reports[role][label]
            assert (
                report["notebook"] == BUILD["IDS"][role]
                and report["recorded_notebook"] == served["notebook"]
            )
            n = report["matching_turns"]
            assert report["controls_sha256"] == TRANSCRIPT(rows, n)
            if report["status"] == "matched":
                assert n == 2999
            else:
                assert (
                    label == "april"
                    and report["status"] == "different_action"
                    and report["frame"] == 4 * (n + 1)
                )
                actual = rows[report["frame"]]
                assert (
                    report["recorded"] == [actual["tool"], actual["params"]]
                    and report["replayed"] != report["recorded"]
                )
    assert reports["parent"]["april"]["matching_turns"] == 2999
    assert reports["candidate"]["april"]["frame"] == 10184
    assert reports["candidate"]["april"]["replayed"] == [
        "press_key",
        {"key": "ArrowUp"},
    ]
    assert reports["setting-only"]["april"]["frame"] == 10260
    assert (
        reports["parent"]["june"]["matching_turns"]
        == reports["candidate"]["june"]["matching_turns"]
        == 2999
    )


if __name__ == "__main__":
    test_frozen_notebook()
    check_prefixes()
    print(
        "Verified both candidate builds, room comparison boundaries and five optical replay transcripts."
    )
