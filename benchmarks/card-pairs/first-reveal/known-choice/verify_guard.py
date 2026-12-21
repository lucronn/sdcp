"""Re-score the released and guarded notebooks from the delivered card pictures."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SHUFFLES = {
    "a": ("2026-12-23", "first-card-dec23-a"),
    "c": ("2026-12-28", "known-card-dec28-c"),
    "d": ("2027-01-03", "known-card-jan03-d"),
}


def scores(first):
    sys.path.insert(0, str(first))
    from audit import measured_game, read

    ids = read(HERE / "frozen.json")
    assert ids["parent"] == read(first / "frozen.json")["parent"]
    assert all(
        "Ran 506 tests" in (HERE / name).read_text()
        and (HERE / name).read_text().endswith("OK\n")
        for name in ("suite.txt", "rebuilt-suite.txt")
    )
    launches = read(HERE / "launches.json")
    assert launches[0]["game"] == "trial-a"
    assert all(p["finished"] <= q["started"] for p, q in zip(launches, launches[1:]))
    for l in launches:
        assert l["exit_code"] == 0 and l["notebook"] == ids[l["game"].split("-")[0]]
    names = ["parent-a"] + [row["game"] for row in launches]
    games, turns = {}, {}
    with TemporaryDirectory() as temp:
        for name in names:
            role, board = name.split("-")
            parent = (first if board == "a" else HERE) / ("parent-" + board)
            folder = parent if role == "parent" else HERE / name
            archive = Path(temp) / (name + ".tar")
            base = parent / "capture.tar.gz" if role == "trial" else None
            games[name], turns[name], _ = measured_game(
                name, ids[role], archive, folder=folder, base=base, shuffles=SHUFFLES
            )
    parent, trial = games["parent-a"], games["trial-a"]
    assert (
        parent == read(first / "results.json")["games"]["parent-a"]
        and parent["seed"] == trial["seed"]
    )
    assert (
        parent["chooser_return"]["seconds"] == 38.1
        and parent["pairs"] == 4
        and parent["clicks"] == 14
    )
    targeted = bool(
        trial["full_clock"]
        and trial["pairs"] >= 4
        and trial["clicks"] <= 14
        and trial["chooser_return"]
        and trial["chooser_return"]["seconds"] < 38.1
    )
    assert read(HERE / "screening-game.json") == dict(
        games={n: games[n] for n in ("parent-a", "trial-a")}, qualifies=targeted
    )
    expected = ["trial-a"] + (
        ["parent-c", "trial-c", "trial-d", "parent-d"] if targeted else []
    )
    assert expected == [entry["game"] for entry in launches]
    replays = read(HERE / "replays.json")
    assert set(replays) == set(games)
    for name, report in replays.items():
        assert (
            report["game"] == name
            and report["at"] is None
            and report["matching_prefix"] == games[name]["replies"]
        )
        assert report["first_change"] is None
        if name.startswith("parent-"):
            assert not report["readings"]
        for event in report["readings"]:
            assert type(event["supported"]) is bool and 0 <= event["cell"] < 10
            assert any(r["frame"] == event["frame"] for r in turns[name])
    opening, truck = read(HERE / "screen.json")
    assert opening["frame"] == 84 and opening["readings"] == [
        dict(cell=0, supported=True)
    ]
    assert opening["matching_prefix"] == 21 and opening["first_change"] is None
    assert truck["frame"] == 264 and truck["readings"] == [
        dict(cell=4, supported=False)
    ]
    assert truck["matching_prefix"] == 65 and truck["first_change"]["replayed"] == [
        "skip",
        {},
    ]
    with TemporaryDirectory() as temp:
        from audit import assemble

        files, _ = assemble(
            first / "trial-a",
            first / "parent-a/capture.tar.gz",
            Path(temp) / "original.tar",
        )
        import json

        old = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
        assert (
            old[65]["frame"] == 264
            and old[65]["image_sha256"] == truck["first_change"]["picture"]
        )
        assert truck["first_change"]["recorded"] == [old[65]["tool"], old[65]["params"]]
    boards = {}
    for b in ["a"] + (["c", "d"] if targeted else []):
        parent, trial = games["parent-" + b], games["trial-" + b]
        assert parent["seed"] == trial["seed"]
        saving = None
        if parent["chooser_return"] and trial["chooser_return"]:
            saving = round(
                parent["chooser_return"]["seconds"]
                - trial["chooser_return"]["seconds"],
                2,
            )
        a, z = [turns[role + "-" + b] for role in ("parent", "trial")]
        change = next(
            (
                dict(
                    frame=x["frame"],
                    seconds=x["seconds"],
                    parent=[x["tool"], x["params"]],
                    trial=[y["tool"], y["params"]],
                )
                for x, y in zip(a, z)
                if x["frame"] == y["frame"]
                and (x["tool"], x["params"]) != (y["tool"], y["params"])
            ),
            None,
        )
        clicks = [[r for r in rows if r["tool"] == "click"][1:] for rows in (a, z)]
        location = next(
            (
                dict(
                    board_click=i,
                    parent_s=x["seconds"],
                    trial_s=y["seconds"],
                    parent_xy=x["params"],
                    trial_xy=y["params"],
                )
                for i, (x, y) in enumerate(zip(*clicks), 1)
                if x["params"] != y["params"]
            ),
            None,
        )
        boards[b] = dict(
            first_different_control=change,
            first_different_card=location,
            seconds_saved=saving,
            qualifies=bool(
                parent["full_clock"]
                and trial["full_clock"]
                and saving is not None
                and saving >= 0
                and trial["pairs"] >= parent["pairs"]
                and trial["clicks"] <= parent["clicks"]
            ),
        )
    qualifies = False
    if targeted:
        qualifies = (
            all(v["qualifies"] for v in boards.values())
            and max(games["trial-" + b]["pairs"] for b in "cd") == 5
            and sum(boards[b]["seconds_saved"] for b in "cd") >= 2
        )
    return dict(games=games, boards=boards, qualifies_for_stock_regression=qualifies)


def verify_selection(result, first):
    from audit import read
    from hashlib import sha256

    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    frozen = read(HERE / "frozen.json")
    selection = read(HERE / "selection.json")
    assert selection["previous"] == frozen["parent"]
    qualifies = result["qualifies_for_stock_regression"]
    if qualifies:
        bench = first.parents[1]
        sys.path.insert(0, str(bench / "crate-pushing/goal-check"))
        from roster import read_circuit, compare_circuits

        base = (
            bench
            / "worded-game-starts/block-court/horizontal-steps/qualification/stock/preview-timed"
        )
        checked = compare_circuits(
            read_circuit(base, frozen["parent"]),
            read_circuit(HERE / "stock", frozen["trial"]),
        )
        assert checked == read(HERE / "stock.json")
        qualifies = all(v["qualifies"] for v in checked.values())
    assert selection["promoted"] == qualifies
    assert selection["selected"] == frozen["trial" if qualifies else "parent"]
    if qualifies:
        assert digest(HERE / "practice-source.tar.gz") == selection["source_sha256"]
        assert digest(HERE / "stock.json") == selection["stock_sha256"]
        assert digest(HERE / "results.json") == selection["cards_sha256"]
        assert digest(HERE / "installed-suite.txt") == selection["full_suite_sha256"]
        assert all(
            "Ran 506 tests" in (HERE / log).read_text()
            and (HERE / log).read_text().endswith("OK\n")
            for log in ("installed-suite.txt", "packaged-suite.txt")
        )


if __name__ == "__main__":
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--first", type=Path, default=HERE.parent)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    result = scores(args.first.resolve())
    if args.record:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads((HERE / "results.json").read_bytes())
        verify_selection(result, args.first.resolve())
    for name, row in result["games"].items():
        print(
            name,
            row["pairs"],
            row["clicks"],
            row["chooser_return"] and row["chooser_return"]["seconds"],
        )
    print(result["boards"], result["qualifies_for_stock_regression"])
