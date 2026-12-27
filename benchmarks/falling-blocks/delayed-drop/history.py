"""Count measured evidence before the practice comparison."""
from argparse import ArgumentParser
from collections import Counter
import json

from build_player import BASE, HERE, digest, read
from measure_drop import recording, witness


def history():
    prior = read(HERE / "controls/old-selected.json")
    trial = read(HERE / "controls/old-trial.json")
    assert prior["notebook"] == read(BASE / "package.json")["notebook"]
    assert trial["notebook"] == read(HERE / "package.json")["notebook"]
    assert set(prior["games"]) == set(trial["games"]) == set("ilmnopq")
    counts = Counter()
    boards = {}
    for case, game in trial["games"].items():
        original = prior["games"][case]
        assert original["replies"] == game["replies"] == 899
        assert not original["changes"] and not original["doubles"]
        path = BASE / f"{case}-trial.tar.xz"
        assert digest(path) == game["archive"] == original["archive"]
        camera = recording(path)
        affected = game["doubles"]
        assert affected[0] == game["changes"][0] and set(affected) <= set(game["changes"])
        events = [witness(camera, f) for f in affected]
        assert all(e["role"] == "selected" for e in events)
        counts.update(replies=game["replies"], new_pairs=len(affected), changed=len(game["changes"]),
                      single_steps=sum(e["verified"] for e in events),
                      incomplete=sum(e["clock_ended"] for e in events))
        boards[case] = dict(first=events[0], paired_at=affected, changes=len(game["changes"]))
    return dict(totals=dict(counts), boards=boards)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable assertions for the archived game checks")
    report = history()
    if cli.parse_args().check:
        assert read(HERE / "history.json") == report
        print(report["totals"])
    else:
        print(json.dumps(report, indent=2))
