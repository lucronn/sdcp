"""Verify the predeclared tests on fully restored notebook results."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
REFEREE = run_path(str(HERE / "games.py"))
PICTURES = REFEREE["PICTURES"]
ROLES = ("reference", "trial")
CONTROLS = {"missing_disc", "missing_flip", "refused", "damaged"}


def check_pair(frozen, reports, seed):
    for role, report in zip(ROLES, reports, strict=True):
        assert report["notebook"] == frozen["books"][role]
        assert report["seed"] == seed and len(report["native"]) == 8
        expected = frozen["agents"][role]
        assert {"agent.py", "disc_board.py"} <= report["modules"].keys()
        assert all(expected[k] == v for k, v in report["modules"].items())


def verify_picture(row, moves):
    before, target, after = row["before"], row["target"], row["after"]
    side = row["side"]
    assert moves(before, side)[target] == after
    assert not moves(after, "BW".replace(side, ""))
    assert row["legal"] and row["legal"] == sorted(moves(after, side))
    flip = next(i for i, piece in enumerate(before) if i != target and piece != after[i])
    layout = [tuple(v) if isinstance(v, list) else v for v in row["layout"]]
    assert row["pictures"].keys() == CONTROLS | {"valid"}
    for name, pin in row["pictures"].items():
        position = list(after)
        if name == "missing_disc":
            position[target] = "."
        if name == "missing_flip":
            position[flip] = before[flip]
        jpeg = PICTURES["render"](layout, position, target, damage=name == "damaged")
        assert sha256(jpeg).hexdigest() == pin
    assert len(set(row["pictures"].values())) == 4


def positions(before, after, moves):
    assert before["games"] == after["games"] and before["seed"] == after["seed"]
    correct = {role: dict(B=0, W=0) for role in ROLES}
    illegal = dict.fromkeys(ROLES, 0)
    adverse = dict.fromkeys(ROLES, 0)
    seen = set()
    lost, gained = [], []
    for i, (a, b) in enumerate(zip(before["cases"], after["cases"], strict=True)):
        assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != "actions")
        side = "BW"[i % 2]
        assert b["side"] == side
        verify_picture(b, moves)
        seen.add(b["pictures"]["valid"])
        hits = []
        for role, case in zip(ROLES, (a, b), strict=True):
            replies = case["actions"]
            assert set(replies) == CONTROLS | {"valid"}
            target = replies["valid"]
            hit = target in b["legal"]
            hits.append(hit)
            correct[role][side] += int(hit)
            illegal[role] += int(target is not None and not hit)
            adverse[role] += sum(replies[key] is not None for key in CONTROLS)
        if hits[0] != hits[1]:
            (gained if hits[1] else lost).append(i + 1)
    assert len(seen) == len(after["cases"]) == 24
    totals = {role: sum(row.values()) for role, row in correct.items()}
    passed = totals["trial"] >= 23 and not any(illegal.values()) and not any(adverse.values())
    return dict(seed=before["seed"], games=before["games"], cases=len(seen), correct=totals,
                by_side=correct, gained=gained, lost=lost, illegal=illegal, controls=96,
                incorrect_clicks=adverse, passed=passed)


def compare(root, frozen, seed, read, moves):
    def pair(kind):
        reports = [read(root / (name + "-" + kind + ".json")) for name in ("previous", "current")]
        check_pair(frozen, reports, seed)
        return reports

    old, new = pair("cases")
    passes = positions(old, new, moves)
    before, after = pair("games")
    for role, report in zip(ROLES, (before, after), strict=True):
        assert report["modules"] == frozen["agents"][role] and "disc_board.py" in report["loaded"]
    games = REFEREE["compare"](before, after, seed, moves)
    return passes, games
