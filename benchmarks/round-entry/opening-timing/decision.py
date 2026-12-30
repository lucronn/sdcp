"""Bind the steering comparison to the qualified builds and apply the posted rule."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
study = run_path(str(HERE / "study.py"))
digest = study["digest"]


def read(path):
    return json.loads(path.read_bytes())


def lock(args):
    root = args.out
    checks = root / "checks"
    players = {"parent": study["PARENT"], "candidate": digest(args.book52)}
    assert digest(args.book50) == players["parent"] != players["candidate"]
    manifest = read(args.book52.parent / "build.json")
    parent = read(args.book50.parent / "build.json")
    files = manifest["files"]
    assert files == {**parent["files"], "agent.py": files["agent.py"]} and files != parent["files"]
    report = read(checks / "qualification.json")
    assert report["notebook"] == report["normal_rebuild"] == manifest["notebook"] == players["candidate"]
    assert report["parent"] == manifest["previous"] == players["parent"]
    assert report["agent"] == files["agent.py"] and report["changed"] == ["agent.py"]
    assert report["qualifier"] == digest(HERE / "qualify.py")
    assert report["patch"] == manifest["patches"]["opening-timing.patch"] == digest(HERE / "opening-timing.patch")
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert report["road_matches_previous"] and sum(report["retained_road_tests"].values()) == 77
    assert report["patch_builds"] == 2
    assert digest(checks / "commands.jsonl") == report["commands"]
    logs = [json.loads(row) for row in (checks / "commands.jsonl").read_bytes().splitlines()]
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for path, pin in report["reports"].items():
        assert digest(checks / path) == pin, path
    assert report["language"]["candidate"] == report["language"]["parent"]
    assert report["language"]["parent"]["matrix"] == 144
    for role, pin in players.items():
        history = read(root / ("parent-history.json" if role == "parent" else "history.json"))
        assert history["candidate"] == pin and history["control"] == players["parent"]
        assert history["matches_fresh"] == 9568 and history["resets"] == 31
        assert history["changed"] == []
    stock = read(root / "sample.json")
    assert stock["passed"] and stock["runs"]["challenger"]["notebook"] == players["candidate"]
    assert len(stock["comparison"]) == 4
    assert all(r["qualifies"] and r["matching_controls"] == r["matching_pictures"] == 149
               for r in stock["comparison"].values())
    for name in ("motion", "landing", "words", "controls", "title-final"):
        assert read(root / (name + ".json"))["notebook"] == players["candidate"]
    controls = read(root / "controls.json")
    assert len(controls["games"]) == 3
    assert controls["edited_title"]["replies_ms"] == {"retry": 400, "first": 0}
    for game in controls["games"].values():
        stops = game["stop_replies_ms"]
        assert len(stops) == 12 and sum(ms == 0 for ms in stops.values()) == 8
        assert all(ms == (100 if key.endswith("/retry") else 0) for key, ms in stops.items())
    play = read(root / "play-final.json")
    assert play["player"] == players["candidate"] and play["retained"] == 96
    assert sum(map(len, play["checks"].values())) == 46
    assert len(read(root / "title-final.json")["edited"]) == 19
    before = read(root / "parent-prefix.json")
    after = read(root / "trial-prefix.json")
    assert digest(root / "parent-prefix.json") == "4370759e12d2fe8356bdac2f08b71719b0117e9173f0491514693e5d490c1101"
    assert before["notebook"] == players["parent"] and after["notebook"] == players["candidate"]
    assert before["original"] == after["original"]
    assert list(before["games"]) == list(after["games"]) and len(after["games"]) == 12
    for name, item in after["games"].items():
        old = before["games"][name]["replies"]
        replies = item["replies"]
        assert replies["direct"] == old["direct"] and replies["direct"]["matched"] == 299
        if name in study["GAMES"]:
            assert old["launch_only"]["matched"] < 5 <= replies["launch_only"]["matched"]
        else:
            assert old == replies
    reports = ["checks/qualification.json", "history.json", "parent-history.json",
               "motion.json", "landing.json", "words.json", "sample.json", "controls.json",
               "title-final.json", "play-final.json", "parent-prefix.json", "trial-prefix.json"]
    scripts = ["decision.py", "build.py", "qualify.py", "study.py", "test_controls.py", "prefix.py"]
    return dict(players=players, patch=report["patch"], reports={path: digest(root / path) for path in reports},
                scripts={path: digest(HERE / path) for path in scripts},
                games=list(study["GAMES"]), sources=study["SOURCES"], salt=study["SALT"],
                thresholds=dict(openings=8, seconds=1, wins=3, losses=1, lost_positive=0, input_errors=0))


def select(root, frozen):
    assert read(root / "freeze.json") == frozen
    target = frozen["thresholds"]
    plan = read(root / "registration.json")
    assert plan["freeze"] == digest(root / "freeze.json") and plan["players"] == frozen["players"]
    assert plan["names"] == frozen["games"] and plan["public_comment"] > 0
    summary = read(root / "summary.json")
    assert summary["registration"] == digest(root / "registration.json") and summary["freeze"] == plan["freeze"]
    assert summary["players"] == frozen["players"] and list(summary["games"]) == frozen["games"]
    totals = summary["totals"]
    assert totals["steps"] == totals["replayed"] == 4784
    prefix = {}
    for role, pin in frozen["players"].items():
        report = read(root / ("fresh-" + role + ".json"))
        assert report["notebook"] == pin and report["summary"] == digest(root / "summary.json")
        assert list(report["games"]) == frozen["games"]
        prefix[role] = {name: row["matched"] for name, row in report["games"].items()}
    paired = []
    for name, result in summary["games"].items():
        assert result["seed"] == plan["games"][name]["seed"]
        assert all(arm["steps"] == 299 for arm in result["live"].values())
        paired.append(tuple(result["live"][role]["points"]["60"] for role in ("parent", "candidate")))
    wins = sum(a < b for a, b in paired)
    losses = sum(a > b for a, b in paired)
    assert summary["outcomes"] == dict(wins=wins, losses=losses, ties=len(paired) - wins - losses)
    lost = sum(a > 0 and b == 0 for a, b in paired)
    matching = {k: sum(count >= target["seconds"] * 5 for count in row.values()) for k, row in prefix.items()}
    passed = dict(openings=matching["candidate"] == target["openings"], wins=wins >= target["wins"],
                  losses=losses <= target["losses"], lost_positive=lost <= target["lost_positive"],
                  inputs=totals["attempts_with_input_errors"] == target["input_errors"])
    selected = "candidate" if all(passed.values()) else "parent"
    return dict(freeze=plan["freeze"], players=frozen["players"], summary=digest(root / "summary.json"),
                reports={role: digest(root / ("fresh-" + role + ".json")) for role in prefix},
                matched_replies=prefix, matched_openings=matching, outcomes=summary["outcomes"],
                lost_positive=lost, passed=passed, selected=frozen["players"][selected])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide", "check"))
    for field in ("book50", "book52", "out"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    frozen = lock(args)
    data = frozen if args.mode == "freeze" else select(args.out, frozen)
    path = args.out / ("freeze.json" if args.mode == "freeze" else "outcome.json")
    if args.mode == "check":
        assert data == read(path)
    else:
        with path.open("x") as stream:
            print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(path.name, digest(path))
