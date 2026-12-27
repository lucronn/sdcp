"""Verify the saved notebook, installed files and complete command replay against the candidate."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from check_controls import BENCH, HERE, SELECTED, read, verify

sys.path.insert(0, str(BENCH / "submission-output/episode-boundaries"))
from rehearse import canonical_cells, verify_notebooks


def check_copies(release, upload, returned):
    pin = read(HERE / "selection.json")
    package = read(HERE / "package.json")
    wire = read(HERE / "serialization.json")
    hosted = verify_notebooks(release, returned, HERE / "hosted.json")
    assert all(pin[k] == v for k, v in read(HERE / "candidate.json").items())
    assert pin["previous"] == read(SELECTED / "selection.json")["release"]
    assert pin["notebook"] == package["notebook"] == wire["released_sha256"] == hosted["release_notebook"]
    assert pin["source"] == package["source"] and pin["release"] == wire["release"]
    assert pin["size"] == wire["released_bytes"] == release.stat().st_size
    assert hosted["returned_bytes"] == returned.stat().st_size
    assert hosted["version"] == pin["kaggle_version"] > 0
    assert hosted["source_cells"] == wire["cells"] == len(canonical_cells(upload)) == 31
    assert sha256(upload.read_bytes()).hexdigest() == wire["upload_sha256"]
    assert upload.stat().st_size == wire["upload_bytes"] and canonical_cells(upload) == canonical_cells(release)
    for record in (wire, hosted):
        assert record["is_private"] and record["competition_sources"] == ["generalist-gaming-agent"]
        assert not any(record[k] for k in ("enable_internet", "enable_tpu", "enable_gpu"))
    assert hosted["compiled_helpers_in_output"] == package["native_helpers"]
    assert hosted["output"]["schema"] == {"game_id": "large_string", "score": "double"}
    assert hosted["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    restore = run_path(str(HERE.parent / "visible-charge/last-point/kaggle/records.py"))["restore_notebook"]
    with TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "returned.ipynb"
        restore(release, hosted, rebuilt)
        assert rebuilt.read_bytes() == returned.read_bytes()
    return wire, hosted


def check(release, upload, returned, participant, offline, results):
    wire, hosted = check_copies(release, upload, returned)
    assert read(participant / "listening.json")["notebook_sha256"] == hosted["returned_sha256"]
    assert sorted(p.name for p in participant.glob("*.so")) == hosted["compiled_helpers_in_output"]
    controls = read(HERE / "controls.json")
    files = controls["installed"]["modules"]
    for name, expected in files.items():
        assert Path(name).name == name and sha256((participant / name).read_bytes()).hexdigest() == expected
    sent = verify(offline, wire["upload_sha256"])
    assert sent == read(HERE / "preflight.json")
    saved = verify(results, hosted["returned_sha256"])
    assert sent["matched"] == saved["matched"] == controls["total"] == 28296
    return dict(release=hosted["release_notebook"], version=hosted["version"], upload=sent,
                returned=saved, returned_replies=saved["matched"], checked_modules=len(files),
                native_helpers=len(hosted["compiled_helpers_in_output"]),
                prior_maze_differences={key: len(controls[key]["maze"]["changes"]) for key in ("racing", "mixed")},
                new_mazes=controls["installed"]["mazes"], passed=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("release", "upload", "returned", "participant", "offline", "results"):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument("--check", action="store_true")
    if not __debug__:
        parser.error("Enable assertions for delivery checks")
    args = vars(parser.parse_args())
    compare = args.pop("check")
    result = check(**args)
    if compare:
        assert result == read(HERE / "delivery.json")
        print(result["returned_replies"], "matching replies from the Kaggle copy")
    else:
        print(json.dumps(result, indent=2))
