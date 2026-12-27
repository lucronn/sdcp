"""Check the historical comparisons and measure only the recorded player's waits."""
import json
from build_player import HERE, SELECTED, read
from measure_entry import entry, recording


def history():
    selected = read(HERE / "controls/old-selected.json")
    trial = read(HERE / "controls/old-trial.json")
    assert selected["notebook"] == read(SELECTED / "package.json")["notebook"]
    assert trial["notebook"] == read(HERE / "package.json")["notebook"]
    boards = read(SELECTED / "results.json")["boards"]
    targets = read(HERE / "historical.json")
    assert set(boards) == set(targets) == set(selected["games"]) == set(trial["games"])
    waits = {}
    for case, frames in targets.items():
        current, candidate = selected["games"][case], trial["games"][case]
        original = boards[case]["trial"]
        camera = recording(SELECTED / f"{case}-trial.tar.xz")
        assert current["archive"] == candidate["archive"] == original["archive_sha256"]
        assert current["replies"] == candidate["replies"] == len(camera.turns) == 899
        assert current["changes"] == current["taps"] == []
        assert candidate["changes"] == candidate["taps"] == frames
        waits[case] = [entry(camera, f) for f in frames]
    events = [event for game in waits.values() for event in game]
    assert all(event["role"] == "selected" and not event["clock_ended"] for event in events)
    return dict(replies=sum(game["replies"] for game in selected["games"].values()),
                waits=len(events), seconds=round(sum(e["wait_s"] for e in events), 3), games=waits)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for camera verification")
    print(json.dumps(history(), indent=2))
