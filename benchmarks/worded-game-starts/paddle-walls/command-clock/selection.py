"""Apply the frozen selection rules to the published pictures and independent test receipts."""

import argparse
import json

from circuit import report as regular
from compare import HERE, read


def eligibility():
    ids = read(HERE / "identity.json")
    games = read(HERE / "outcomes.json")
    assert set(games) == set("ABCDE")
    for layout, outcome in games.items():
        assert outcome["qualifies"] == all(outcome["requirements"].values()), layout
    older = read(HERE / "older-paddles.json")
    assert set(older) == {"keyboard_breakout", "keyboard_pong", "mouse_breakout"}
    circuit = regular()
    assert circuit == read(HERE / "regular-games.json")
    logs = [(HERE / name).read_text() for name in ("tests.txt", "portable-tests.txt")]
    gates = dict(
        courts={k: v["qualifies"] for k, v in games.items()},
        older_controls=all(
            v["decisions"] == v["parent_matches_recorded"] == 149
            and not v["changed_frames"]
            for v in older.values()
        ),
        regular_games=all(v["qualifies"] for v in circuit.values()),
        tests=all(
            "Ran 466 tests" in log and log.rstrip().endswith("OK") for log in logs
        ),
    )
    passed = all(gates["courts"].values()) and all(
        gates[k] for k in ("older_controls", "regular_games", "tests")
    )
    return dict(
        selected_before=ids["selected"],
        candidate=ids["candidate"],
        gates=gates,
        eligible_for_repeat=passed,
    )


def repeat_result():
    from compare import E, RegisteredCourt, game
    from score import score

    identity = read(HERE / "identity.json")["candidate"]
    installed = RegisteredCourt(HERE / "E-repeat", identity, "E", case=E)
    trial = game("E", "trial")
    result = score(installed)
    expected = read(HERE / "outcomes.json")["E"]["players"]["trial"]
    frames = set(installed.by_frame) | set(trial.by_frame)
    pictures = sum(installed.by_frame.get(f) == trial.by_frame.get(f) for f in frames)
    controls = sum(
        (a["frame"], a["tool"], a["params"]) == (b["frame"], b["tool"], b["params"])
        for a, b in zip(installed.rows, trial.rows, strict=True)
    )
    same_score = all(expected[k] == v for k, v in result.items())
    return dict(
        qualifies=same_score and pictures == len(frames) == 596 and controls == 149,
        matching_pictures=pictures,
        matching_controls=controls,
        score=result,
    )


def report():
    r = eligibility()
    repeat = HERE / "installed-repeat.json"
    verified = False
    if r["eligible_for_repeat"]:
        result = repeat_result()
        assert read(repeat) == result
        verified = result["qualifies"]
    else:
        assert not repeat.exists()
    selected = r["candidate"] if verified else r["selected_before"]
    return dict(
        **r, repeat_verified=verified, promoted=verified, selected_after=selected
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "selection.json")
    print(json.dumps(result, indent=2))
