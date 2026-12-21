"""Apply the published December and October tie-breaks after checking the full games and clean repeats."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def decision():
    studies = [
        ("spare-charge", HERE, 944),
        ("entry-shortage", HERE / "supply-shortage", 1949),
    ]
    trials = {}
    eligible = []
    for name, directory, repeat_count in studies:
        ids = read(directory / "identity.json")
        scores = read(directory / "results.json")
        assert set(scores["games"]) == {
            "december",
            "september",
            "june",
            "later-december",
            "october",
        }
        assert all(
            game["trial"]["decisions"] == 2999 for game in scores["games"].values()
        )
        required = dict(
            december=1260,
            september=957,
            june=1911,
            **{
                "later-december": 1566,
                "october": scores["games"]["october"]["selected"]["best_score"],
            },
        )
        games = {date: g["trial"]["best_score"] for date, g in scores["games"].items()}
        gates = {date: score >= required[date] for date, score in games.items()}
        gates["september"] &= (
            scores["games"]["september"]["trial"]["highest_confirmed_floor"] >= 8
        )
        gates["regular"] = all(
            row["matched"] and row["comparison"]["matching_prefix"] == 149
            for row in scores["regular"].values()
        )
        assert len(scores["regular"]) == 4 and gates == scores["gates"]
        repeat = scores["pairs"]["repeat"]
        assert (
            repeat["matching_prefix"]
            == repeat["matching_controls"]
            == repeat["matching_pictures"]
            == repeat_count
        )
        trials[name] = dict(
            notebook=ids["trial"],
            gates=gates,
            best_scores=games,
            regular_matched=596
            if gates["regular"]
            else sum(
                r["comparison"]["matching_prefix"] for r in scores["regular"].values()
            ),
            repeat_matched=repeat_count,
        )
        if all(gates.values()):
            eligible.append((games["december"], games["october"], name))
    installed = read(HERE / "identity.json")["selected"]
    assert read(HERE / "supply-shortage/identity.json")["selected"] == installed
    if len(eligible) == 2 and eligible[0][:2] == eligible[1][:2]:
        raise ValueError("Both trials tied on both registered metrics")
    name = max(eligible)[2] if eligible else None
    return dict(
        before=installed,
        trials=trials,
        selected=name,
        after=trials[name]["notebook"] if name else installed,
        release={
            "entry-shortage": "maze-entry-shortage",
            "spare-charge": "maze-spare-charge",
            None: "maze-crossing-routes",
        }[name],
    )


if __name__ == "__main__":
    result = decision()
    assert result == read(HERE / "selection.json")
    print("Selected notebook:", result["after"])
