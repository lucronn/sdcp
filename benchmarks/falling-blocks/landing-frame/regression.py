"""Compare the frozen control reports with the selected player and count moves in the alternate layout."""
from argparse import ArgumentParser
import json
from pathlib import Path

from build_player import HERE, SELECTED, digest, read


def compare(folder):
    selected = read(SELECTED / "controls.json")
    trial = read(HERE / "package.json")
    assert selected["notebook"] == read(SELECTED / "package.json")["notebook"]
    assert trial["parent"] == read(SELECTED / "package.json")["source"]
    records = {}
    for name, field in (("racing", "racing"), ("mixed", "mixed"), ("instructions", "setup")):
        actual = read(folder / f"{name}.json")
        assert actual.pop("notebook") == trial["notebook"]
        assert actual == selected[field], name
        records[name] = actual
    mazes = read(folder / "mazes.json")
    assert mazes == selected["installed"]["mazes"]
    race, mixed = records["racing"], records["mixed"]
    counts = dict(racing=race["unchanged"], mixed=mixed["unchanged"], instructions=records["instructions"]["matched"],
                  short_mazes=race["maze"]["requests"] + mixed["maze"]["requests"],
                  full_mazes=sum(game["replies"] for game in mazes.values()))
    blocks = sum(g["replies"] for series in selected["installed"]["blocks"].values() for g in series.values())
    assert sum(counts.values()) + blocks == selected["total"]
    other_layout = read(folder / "nested.json")
    nested = read(HERE.parent / "first-shift/archive.json")
    assert set(other_layout) == set("acd")
    for game in other_layout.values():
        assert game["identical"] == game["original_matches"] == 299
    assert other_layout == nested["nested"]
    hashes = {name: digest(folder / f"{name}.json") for name in (*records, "mazes", "nested")}
    return dict(selected=selected["notebook"], trial=trial["notebook"], passed=True,
                controls=counts, matched=sum(counts.values()),
                second_layout=sum(game["identical"] for game in other_layout.values()), sha256=hashes)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable assertions to check the saved reports")
    args = cli.parse_args()
    report = compare(args.folder)
    if args.check:
        assert report == read(HERE / "regression.json")
        print(report["matched"], "control decisions and", report["second_layout"], "second-layout moves")
    else:
        print(json.dumps(report, indent=2))
