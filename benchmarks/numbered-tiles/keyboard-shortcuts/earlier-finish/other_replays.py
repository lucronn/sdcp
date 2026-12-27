"""Check the other recorded decisions against the selected release's frozen controls."""
from hashlib import sha256
from pathlib import Path
from argparse import ArgumentParser
import json

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[2] / "falling-blocks/cleared-entry"


def read(file):
    return json.loads(file.read_bytes())


def compare(folder):
    selected = read(PARENT / "controls.json")
    builds = read(HERE / "builds.json")
    assert selected["notebook"] == builds["selected"]["notebook"]
    trial = builds["trial"]["notebook"]
    fingerprints = {}
    for filename, label in (("racing", "racing"), ("mixed", "mixed"), ("instructions", "setup"),
                            ("mazes", "mazes"), ("block-replay", "blocks")):
        path = folder / (filename + ".json")
        actual = read(path)
        if label in ("mazes", "blocks"):
            expected = selected["installed"][label]
        else:
            assert actual.pop("notebook") == trial
            expected = selected[label]
        assert actual == expected, filename
        fingerprints[label] = sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    race, mixed = selected["racing"], selected["mixed"]
    games = selected["installed"]
    groups = dict(racing=race["unchanged"], mixed=mixed["unchanged"], setup=selected["setup"]["matched"],
                  previous_mazes=race["maze"]["requests"] + mixed["maze"]["requests"],
                  new_mazes=sum(row["replies"] for row in games["mazes"].values()),
                  blocks=sum(row["replies"] for series in games["blocks"].values() for row in series.values()))
    assert sum(groups.values()) == selected["total"]
    return dict(selected=selected["notebook"], trial=trial, counts=groups, matched=selected["total"],
                reference_sha256=sha256((PARENT / "controls.json").read_bytes()).hexdigest(), records=fingerprints)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    if not __debug__:
        cli.error("Use assertions for replay verification")
    print(json.dumps(compare(cli.parse_args().folder), indent=2))
