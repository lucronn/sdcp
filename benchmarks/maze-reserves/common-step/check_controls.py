"""Check the selected player's controls and pin every candidate reply before the private save."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "falling-blocks/first-shift"
HARVEST = HERE.parent / "harvest-step"


def read(path):
    return json.loads(path.read_bytes())


def mixed_changes(previous, trial):
    """Both samples refer to the older camera. Apply the selected build's changes first."""
    ledger = BENCH / "odd-color-tiles/faint-colors/public-controls.jsonl"
    assert sha256(ledger.read_bytes()).hexdigest() == read(ledger.with_name("public-starters.json"))["controls_sha256"]
    rows = [row for row in map(json.loads, ledger.read_bytes().splitlines()) if row["game"] == "blarglike"]
    recorded = {(row["frame"], row["request"]): row["selected"] for row in rows}
    assert len(recorded) == len(rows) == 149

    def fingerprint(actions):
        wire = [(key, action) for (_, key), action in actions.items()]
        return sha256(json.dumps(wire, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def reconstruct(report):
        assert report["requests"] == len(rows) == report["matching"] + len(report["changes"])
        assert report["selected_sha256"] == fingerprint(recorded)
        commands = recorded.copy()
        for event in report["changes"]:
            key = event["frame"], event["request"]
            assert commands[key] == recorded[key] == event["selected"] and event["trial"] != recorded[key]
            commands[key] = event["trial"]
        assert fingerprint(commands) == report["trial_sha256"]
        return commands

    old = reconstruct(previous)
    new = reconstruct(trial)
    changes = [dict(frame=frame, request=key, selected=old[frame, key], trial=action)
               for (frame, key), action in new.items() if old[frame, key] != action]
    return dict(requests=len(rows), matching=len(rows)-len(changes), changes=changes,
                selected_sha256=fingerprint(old), trial_sha256=fingerprint(new))


def collect(folder, notebook):
    reference = read(HARVEST / "controls.json")
    prior = read(SELECTED / "regression.json")
    assert reference["notebook"] == prior["selected"]
    assert prior["trial"] == read(SELECTED / "selection.json")["notebook"]
    assert prior["replayed"] == 19904
    for key, details in prior["checks"].items():
        assert sha256(json.dumps(reference[key], sort_keys=True).encode()).hexdigest() == details["digest"]

    racing = read(folder / "racing.json")
    setup = read(folder / "instructions.json")
    mixed = read(folder / "mixed.json")
    games = read(folder / "installed-games.json")
    for data in (racing, setup, mixed, games):
        assert data.pop("notebook") == notebook

    roads = reference["racing"]["recordings"].copy()
    original = roads.pop("blarglike")
    assert racing["recordings"] == roads
    maze = racing["maze"]
    assert maze["archive"] == original["archive"]
    assert maze["selected_sha256"] == original["request_and_action_sha256"]
    assert maze["requests"] == original["verified"] == maze["matching"] + len(maze["changes"]) == 149
    assert racing["unchanged"] == sum(r["verified"] for r in roads.values()) == 15293
    assert setup == reference["setup"] and setup["matched"] == 1124
    assert mixed["games"] == reference["mixed"]["games"]
    assert mixed["unchanged"] == reference["mixed"]["unchanged"] == 3189
    mixed["maze"] = mixed_changes(reference["mixed"]["maze"], mixed["maze"])

    blocks = games["blocks"]
    assert blocks == read(SELECTED / "delivery.json")["boards"]
    falling = sum(b["replies"] for b in blocks.values())
    outside = racing["unchanged"] + setup["matched"] + mixed["unchanged"] + falling
    assert falling == 3596 and outside == 23202
    fresh = sum(b["replies"] for b in games["mazes"].values())
    assert fresh == 4796 and len(games["modules"]) == 29
    assert games["modules"]["agent.py"] == read(HERE / "package.json")["agent"]
    total = outside + maze["requests"] + mixed["maze"]["requests"] + fresh
    assert total == 28296
    return dict(notebook=notebook, selected=prior["trial"], outside_maze=outside, total=total,
                racing=racing, setup=setup, mixed=mixed, installed=games)


def verify(folder, notebook):
    baseline = read(HERE / "controls.json")
    assert baseline["notebook"] == read(HERE / "candidate.json")["notebook"]
    actual = collect(folder, notebook)
    assert actual == dict(baseline, notebook=notebook)
    return dict(notebook=notebook, matched=actual["total"], outside_maze=actual["outside_maze"],
                controls_sha256=sha256((HERE / "controls.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--receipt", type=Path, help="Check the serialized upload or saved copy against the frozen candidate")
    parser.add_argument("--mixed", nargs=6, type=lambda path: Path(path).resolve(),
                        metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"))
    if not __debug__:
        parser.error("Enable assertions to check controls")
    args = parser.parse_args()
    identity = read(HERE / "package.json")["notebook"]
    if args.receipt:
        info = read(args.receipt)
        if "upload_sha256" in info:
            assert info["released_sha256"] == identity
            identity = info["upload_sha256"]
        else:
            assert info["status"] == "COMPLETE" and info["release_notebook"] == identity
            identity = info["returned_sha256"]
    if args.mixed:
        sys.path.insert(0, str(HARVEST))
        from other_controls import mixed

        book, reader, kit = args.mixed[:3]
        assert sha256(book.read_bytes()).hexdigest() == identity
        sys.path[:0] = [str(kit), str(reader)]
        result = mixed(*args.mixed)
        (args.results / "mixed.json").write_text(json.dumps(result, indent=2) + "\n")
    report = verify(args.results, identity) if args.receipt else collect(args.results, identity)
    print(json.dumps(report, indent=2))
