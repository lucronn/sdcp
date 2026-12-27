"""Freeze the installed candidate's replies and compare each serialized copy."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from build_player import HERE, PARENT, SELECTED, digest, read
from regression import verify as check_regression

CONTROLS = HERE / "controls"


def expected_modules(package, protocol):
    """The two upgrades replaced three Python files in the selected notebook."""
    previous = read(SELECTED / "controls.json")
    assert previous["notebook"] == read(SELECTED / "selection.json")["notebook"]
    modules = previous["installed"]["modules"]
    modules["agent.py"] = package["agent"]
    modules["jpeg_rows.py"] = read(PARENT / "development.json")["change"]["jpeg_rows.py"]
    modules["falling_blocks.py"] = protocol["modules"]["trial"]
    assert len(modules) == 29
    return modules


def check_boards(blocks, identity, protocol):
    """Compare the old camera replay and the new games to their own recorded commands."""
    assert set(blocks) == {"original", "live"}
    original = HERE.parent / "first-shift"
    series = (("original", original, "games", set("cefg")),
              ("live", HERE, "boards", set(protocol["boards"])))
    count = 0
    for name, root, key, boards in series:
        report = read(root / "results.json")
        reference = read(CONTROLS / f"{name}-trial.json")
        assert report["passed"] and reference["notebook"] == identity and reference["modules"] == 29
        assert blocks[name] == reference["games"]
        assert blocks[name].keys() == report[key].keys() == boards
        for board, record in blocks[name].items():
            game = report[key][board]["trial"]
            assert record["archive"] == game["archive_sha256"] == digest(root / f"{board}-trial.tar.xz")
            assert game["delivery"] and not game["failures"] and not game["invalid_receipts"]
            assert not game["missing_frames"] and game["receipts"] == protocol["goals"]["receipts"]
            assert record["replies"] == game["replies"] == protocol["goals"]["replies"]
            count += record["replies"]
    goals = protocol["goals"]
    changed = blocks["original"][goals["diagnostic"]]
    assert changed["first"]["frame"] == goals["decision"]
    assert changed["first"]["reply"] == ["press_key", {"key": goals["first_command"]}]
    assert all(game["differences"] == 0 for game in blocks["live"].values())
    return count


def collect(folder, notebook):
    package = read(HERE / "package.json")
    candidate = read(HERE / "candidate.json")
    assert all(package[k] == candidate[k] for k in ("notebook", "source"))
    protocol = read(HERE / "protocol.json")
    previous = read(SELECTED / "selection.json")
    assert protocol["selected"] == previous["release"]
    regression = check_regression(CONTROLS)
    assert regression == read(HERE / "regression.json")
    assert regression["selected"] == previous["notebook"] and regression["trial"] == candidate["notebook"]

    reports = {}
    for name in ("racing", "instructions", "mixed"):
        path = name + ".json"
        actual = read(folder / path)
        assert actual.pop("notebook") == notebook
        assert dict(actual, notebook=candidate["notebook"]) == read(CONTROLS / path), name
        reports[name] = actual

    installed = read(folder / "installed-games.json")
    assert installed.pop("notebook") == notebook
    assert set(installed) == {"modules", "mazes", "blocks"}
    assert installed["modules"] == expected_modules(package, protocol)
    assert installed["mazes"] == read(CONTROLS / "mazes.json")["games"]
    falling = check_boards(installed["blocks"], candidate["notebook"], protocol)
    outside = sum(regression["matched"].values())
    total = outside + falling
    assert outside == 24700 and total == 32791
    return dict(notebook=notebook, selected=previous["notebook"], outside_blocks=outside, total=total,
                racing=reports["racing"], setup=reports["instructions"], mixed=reports["mixed"],
                installed=installed)


def verify(folder, notebook):
    baseline = HERE / "controls.json"
    frozen = read(baseline)
    assert frozen["notebook"] == read(HERE / "candidate.json")["notebook"]
    actual = collect(folder, notebook)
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
        assert info["cells"] == 31 and info["upload_bytes"] > 0
        return info["upload_sha256"]
    assert info["status"] == "COMPLETE" and info["release_notebook"] == candidate["notebook"]
    assert info["source_cells"] == 31 and info["version"] > 0
    return info["returned_sha256"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--receipt", type=Path, help="Serialization or returned notebook receipt")
    parser.add_argument("--mixed", nargs=6, type=lambda path: Path(path).resolve(),
                        metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"))
    if not __debug__:
        parser.error("Enable assertions to check controls")
    args = parser.parse_args()
    identity = copy_identity(args.receipt)
    if args.mixed:
        sys.path.insert(0, str(SELECTED.parent / "harvest-step"))
        from other_controls import mixed

        book, reader, kit = args.mixed[:3]
        assert digest(book) == identity
        sys.path[:0] = [str(kit), str(reader)]
        result = mixed(*args.mixed)
        (args.results / "mixed.json").write_text(json.dumps(result, indent=2) + "\n")
    report = verify(args.results, identity) if args.receipt else collect(args.results, identity)
    print(json.dumps(report, indent=2))
