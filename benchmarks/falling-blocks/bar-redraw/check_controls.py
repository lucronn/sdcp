"""Freeze installed replies and compare the serialized and saved notebooks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

from build_player import BENCH, HERE, digest, read
from regression import compare as check_regression

SELECTED = HERE.parent / "cleared-entry"
CONTROLS = HERE / "controls"
HISTORICAL = HERE / "historical-controls.json"
CAMPAIGNS = {
    "first-shift": set("cefg"),
    "cleared-entry": set("ehijk"),
    "landing-frame": set("ilmnopq"),
    "delayed-drop": set("lrstuvw"),
    "bar-redraw": {"u", "x", "y", "z", "aa", "ab", "ac"},
}
FRESH = {"ad", "ae", "af", "ag", "ah", "ai", "aj", "ak"}


def recorded_replies(path):
    with tarfile.open(path) as archive:
        turns = [json.loads(row) for row in archive.extractfile("turns.jsonl")]
    assert [row["frame"] for row in turns] == list(range(4, 3597, 4))
    commands = [(row["tool"], row["params"]) for row in turns]
    return sha256(json.dumps(commands, sort_keys=True).encode()).hexdigest()


def check_boards(blocks, candidate, previous, historical):
    """Historical replies may change. Live games must reproduce the recorded inputs."""
    campaigns = CAMPAIGNS.copy()
    if not historical:
        campaigns["comparison"] = FRESH
    assert blocks.keys() == campaigns.keys()
    references = {
        "delayed-drop": CONTROLS / "old-trial.json",
        "bar-redraw": CONTROLS / "live-trial.json",
        "comparison": HERE / "comparison/live-trial.json",
    }
    count = 0
    for name, expected in campaigns.items():
        root = HERE / "comparison" if name == "comparison" else HERE.parent / name
        report = read(root / "results.json")
        assert report["passed"], name
        games = report["games" if name == "first-shift" else "boards"]
        assert blocks[name].keys() == games.keys() == expected, name
        if name == "comparison":
            assert report["selected"] == previous and report["trial"] == candidate
        if name in references:
            reference = read(references[name])
            assert reference["notebook"] == candidate and reference["modules"] == 29
            assert blocks[name] == reference["games"], name
        for case, replay in blocks[name].items():
            game = games[case]["trial"]
            path = root / f"{case}-trial.tar.xz"
            assert replay["archive"] == game["archive_sha256"] == digest(path), path
            assert game["delivery"] and not game["failures"] and not game["invalid_receipts"]
            assert not game["missing_frames"] and game["receipts"] == 898
            assert game["pictures"] == 3596 and replay["replies"] == game["replies"] == 899
            assert len(bytes.fromhex(replay["reply_sha256"])) == 32
            if name in ("bar-redraw", "comparison"):
                assert game["notebook"] == candidate and not replay["changes"]
                assert replay["reply_sha256"] == recorded_replies(path), path
            count += replay["replies"]
    original = blocks["delayed-drop"]["u"]
    assert original["changes"][0] == 1540 and original["restores"] == [1540]
    assert blocks["bar-redraw"]["u"]["restores"] == [1540]
    return count


def collect(folder, notebook, historical=False):
    package = read(HERE / "package.json")
    candidate = read(HERE / "candidate.json")
    previous = read(SELECTED / "selection.json")
    prior = read(SELECTED / "controls.json")
    assert candidate["release"] == HERE.name and previous["release"] == SELECTED.name
    assert all(package[k] == candidate[k] for k in ("notebook", "source"))
    assert prior["notebook"] == previous["notebook"]
    regression = check_regression(CONTROLS)
    assert regression == read(HERE / "regression.json")
    assert regression["passed"] and regression["trial"] == candidate["notebook"]
    reports = {}
    for name, field in (("racing", "racing"), ("instructions", "setup"), ("mixed", "mixed")):
        path = name + ".json"
        actual = read(folder / path)
        assert actual.pop("notebook") == notebook
        assert dict(actual, notebook=candidate["notebook"]) == read(CONTROLS / path), name
        assert actual == prior[field], name
        reports[field] = actual

    installed = read(folder / "installed-games.json")
    assert installed.pop("notebook") == notebook
    assert set(installed) == {"modules", "mazes", "blocks", "nested"}
    modules = prior["installed"]["modules"].copy()
    modules["falling_blocks.py"] = read(HERE / "protocol.json")["modules"]["trial"]
    assert len(modules) == 29 and modules["agent.py"] == package["agent"]
    assert installed["modules"] == modules
    mazes = installed["mazes"]
    assert mazes == prior["installed"]["mazes"] == read(CONTROLS / "mazes.json")
    assert sum(game["replies"] for game in mazes.values()) == regression["controls"]["full_mazes"] == 4796
    assert installed["nested"] == read(CONTROLS / "nested.json")
    nested = sum(game["identical"] for game in installed["nested"].values())
    assert nested == regression["second_layout"] == 897
    outside = regression["matched"]
    assert outside == prior["outside_blocks"] == 24700
    falling = check_boards(installed["blocks"], candidate["notebook"], previous["notebook"], historical)
    total = outside + nested + falling
    assert total == (52567 if historical else 59759)
    result = dict(notebook=notebook, selected=previous["notebook"], outside_blocks=outside,
                  total=total, **reports, installed=installed)
    if not historical:
        # Only the eight fresh recordings may extend the pre-comparison freeze.
        frozen = read(HISTORICAL)
        assert frozen["notebook"] == candidate["notebook"] and frozen["total"] == 52567
        frozen["installed"]["blocks"]["comparison"] = installed["blocks"]["comparison"]
        assert result == dict(frozen, notebook=notebook, total=total)
    return result


def verify(folder, notebook, historical=False):
    baseline = HISTORICAL if historical else HERE / "controls.json"
    frozen = read(baseline)
    assert frozen["notebook"] == read(HERE / "candidate.json")["notebook"]
    actual = collect(folder, notebook, historical)
    assert actual == dict(frozen, notebook=notebook)
    return dict(notebook=notebook, matched=actual["total"], outside_blocks=actual["outside_blocks"],
                controls_sha256=digest(baseline))


def check_settings(record):
    assert record["is_private"] is True and record["competition_sources"] == ["generalist-gaming-agent"]
    assert all(record[k] is False for k in ("enable_internet", "enable_tpu", "enable_gpu"))


def copy_identity(receipt):
    candidate = read(HERE / "candidate.json")
    if receipt is None:
        return candidate["notebook"]
    info = read(receipt)
    check_settings(info)
    if "upload_sha256" in info:
        assert info["release"] == candidate["release"] and info["released_sha256"] == candidate["notebook"]
        assert info["cells"] == 31 and 0 < info["upload_bytes"] < 1048576
        return info["upload_sha256"]
    assert info["status"] == "COMPLETE" and info["release_notebook"] == candidate["notebook"]
    assert info["source_cells"] == 31 and info["version"] > 0
    return info["returned_sha256"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--historical", action="store_true", help="Check only the pre-comparison recordings")
    parser.add_argument("--receipt", type=Path, help="Serialization or returned notebook receipt")
    parser.add_argument("--mixed", nargs=6, type=lambda path: Path(path).resolve(),
                        metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"))
    if not __debug__:
        parser.error("Enable assertions to check controls")
    args = parser.parse_args()
    identity = copy_identity(args.receipt)
    if args.mixed:
        sys.path.insert(0, str(BENCH / "maze-reserves/harvest-step"))
        from other_controls import mixed

        book, reader, kit = args.mixed[:3]
        assert digest(book) == identity
        sys.path[:0] = [str(kit), str(reader)]
        result = mixed(*args.mixed)
        (args.results / "mixed.json").write_text(json.dumps(result, indent=2) + "\n")
    check = verify if args.receipt else collect
    print(json.dumps(check(args.results, identity, args.historical), indent=2))
