"""Check both serializations and the participant installed from the private CPU save."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from build_player import BENCH, HERE, digest, read
from check_controls import SELECTED, check_settings, verify

SUBMISSION = BENCH / "submission-output"
sys.path[:0] = [str(SUBMISSION / "episode-boundaries"), str(SUBMISSION / "compact-policy-sources")]
from notebook_imports import python_cells
from rehearse import canonical_cells, verify_notebooks


def check_copies(release, upload, returned):
    pin = read(HERE / "selection.json")
    package = read(HERE / "package.json")
    wire = read(HERE / "serialization.json")
    hosted = verify_notebooks(release, returned, HERE / "hosted.json")
    assert all(pin[k] == v for k, v in read(HERE / "candidate.json").items())
    assert pin["previous"] == read(SELECTED / "selection.json")["release"] == "cleared-entry"
    assert pin["url"] == f"https://github.com/lucronn/sdcp/releases/download/{pin['release']}/sdcp-contest.ipynb"
    assert pin["notebook"] == package["notebook"] == wire["released_sha256"] == hosted["release_notebook"]
    assert pin["source"] == package["source"] and pin["release"] == wire["release"] == "bar-redraw"
    assert pin["size"] == wire["released_bytes"] == release.stat().st_size
    assert hosted["version"] == pin["kaggle_version"] > 0
    assert digest(upload) == wire["upload_sha256"] and 0 < upload.stat().st_size == wire["upload_bytes"] < 1048576
    cells = canonical_cells(upload)
    assert cells == canonical_cells(release) and len(cells) == hosted["source_cells"] == wire["cells"] == 31
    assert sum(len(source.encode()) for _, _, source in cells) == wire["source_bytes"]
    check_settings(wire)
    check_settings(hosted)
    assert hosted["compiled_helpers_in_output"] == package["native_helpers"]
    output = hosted["output"]
    assert output["schema"] == {"game_id": "large_string", "score": "double"}
    assert output["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    assert output["bytes"] > 0 and len(bytes.fromhex(output["sha256"])) == 32
    parquet = returned.with_name("submission.parquet")
    if parquet.is_file():
        assert parquet.stat().st_size == output["bytes"] and digest(parquet) == output["sha256"]
    records = BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py"
    restore = run_path(str(records))["restore_notebook"]
    with TemporaryDirectory() as temp:
        rebuilt = Path(temp) / "returned.ipynb"
        restore(release, hosted, rebuilt)
        assert rebuilt.read_bytes() == returned.read_bytes()
    return wire, hosted


def check(release, upload, returned, participant, offline, results):
    wire, hosted = check_copies(release, upload, returned)
    assert read(participant / "listening.json")["notebook_sha256"] == hosted["returned_sha256"]
    helpers = sorted(p.name for p in participant.glob("*.so"))
    assert helpers == hosted["compiled_helpers_in_output"] and len(helpers) == 7
    controls = read(HERE / "controls.json")
    files = {}
    for name, body in python_cells(read(returned)):
        assert name not in files and Path(name).name == name
        assert (participant / name).read_bytes() == body
        files[name] = sha256(body).hexdigest()
    assert len(files) == 29 and files == controls["installed"]["modules"]

    sent = verify(offline, wire["upload_sha256"])
    assert sent == read(HERE / "preflight.json")
    saved = verify(results, hosted["returned_sha256"])
    assert sent["matched"] == saved["matched"] == controls["total"] == 59759
    blocks = controls["installed"]["blocks"]
    counts = {name: sum(game["replies"] for game in series.values()) for name, series in blocks.items()}
    nested = sum(game["identical"] for game in controls["installed"]["nested"].values())
    assert sum(counts.values()) == 38 * 899 and nested == 897
    return dict(release=hosted["release_notebook"], version=hosted["version"], upload=sent,
                returned=saved, returned_replies=saved["matched"], checked_modules=len(files),
                native_helpers=len(helpers), block_replies=counts, second_layout=nested,
                first_change=blocks["delayed-drop"]["u"]["changes"][0],
                new_mazes=controls["installed"]["mazes"], passed=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("release", "upload", "returned", "participant", "offline", "results"):
        parser.add_argument(key, type=lambda path: Path(path).resolve())
    parser.add_argument("--check", action="store_true")
    if not __debug__:
        parser.error("Enable assertions for delivery checks")
    args = vars(parser.parse_args())
    compare = args.pop("check")
    result = check(**args)
    if compare:
        assert result == read(HERE / "delivery.json")
        print(result["returned_replies"], "matching replies from the saved notebook")
    else:
        print(json.dumps(result, indent=2))
