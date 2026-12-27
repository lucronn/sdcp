"""Verify the version Kaggle returned against the upload, installation and recorded games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from regression import BENCH, HERE, read, verify as check_replies
from verify_player import replay_boards, verify_modules

sys.path.insert(0, str(BENCH / "submission-output/episode-boundaries"))
from rehearse import verify_notebooks


def check_notebook(release, returned, participant):
    hosted = verify_notebooks(release, returned, HERE / "hosted.json")
    upload = read(HERE / "serialization.json")
    selection = read(HERE / "selection.json")
    package = read(HERE / "package.json")
    assert selection["kaggle_version"] == hosted["version"]
    assert selection["release"] == upload["release"]
    assert selection["source"] == package["source"]
    assert selection["size"] == upload["released_bytes"] == release.stat().st_size
    assert package["notebook"] == selection["notebook"] == upload["released_sha256"] == hosted["release_notebook"]
    assert hosted["source_cells"] == upload["cells"] == 31
    for record in (hosted, upload):
        assert record["is_private"] and record["competition_sources"] == ["generalist-gaming-agent"]
        assert not any(record[k] for k in ("enable_gpu", "enable_tpu", "enable_internet"))
    assert hosted["compiled_helpers_in_output"] == package["native_helpers"]
    assert hosted["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    assert hosted["output"]["schema"] == {"game_id": "large_string", "score": "double"}
    restore = run_path(str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py"))
    with TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "reconstructed.ipynb"
        restore["restore_notebook"](release, hosted, rebuilt)
        assert returned.read_bytes() == rebuilt.read_bytes()
    assert read(participant / "listening.json")["notebook_sha256"] == hosted["returned_sha256"]
    expected = read(HERE / "protocol.json")["modules"]["trial"]
    return verify_modules(participant, returned.read_bytes(), package, expected)


def verify(release, returned, participant, reader, kit, offline, results):
    sys.path[:0] = [str(participant), str(reader), str(kit)]
    modules = check_notebook(release, returned, participant)
    original = read(HERE / "regression.json")
    copies = {}
    for role, folder, receipt in (("upload", offline, "serialization.json"),
                                  ("returned", results, "hosted.json")):
        record = check_replies(folder, receipt=HERE / receipt)
        assert record == dict(original, trial=record["trial"])
        copies[role] = dict(notebook=record["trial"], matched=record["replayed"])
    boards = replay_boards(participant, read(HERE / "protocol.json"))
    matched = sum(b["replies"] for b in boards.values())
    assert matched == 3596
    return dict(release=sha256(release.read_bytes()).hexdigest(), files=modules,
                copies=copies, boards=boards, returned_replies=matched + copies["returned"]["matched"],
                passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("release", "returned", "participant", "reader", "kit", "offline", "results"):
        cli.add_argument(arg, type=lambda name: Path(name).resolve())
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = vars(cli.parse_args())
    check = args.pop("check")
    report = verify(**args)
    if check:
        assert report == read(HERE / "delivery.json")
        print(report["returned_replies"], "matching replies from the returned player")
    else:
        print(json.dumps(report, indent=2))
