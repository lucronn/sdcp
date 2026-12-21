"""Pack original pictures once and independently verify matched flight games."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

import playback
from inspect_centers import inspect

HERE = Path(__file__).resolve().parent
RECORDS = ("practice.json", "turns.jsonl", "last-hud.json", "last-hud.jpg")


def read_turns(folder):
    return [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]


def pack(study, output, case_names):
    seen = set()
    with tarfile.open(output, "x:gz", compresslevel=2) as bundle:
        observer = study / "project"
        for source in sorted(observer.glob("practice*.py")):
            bundle.add(source, "observer/" + source.name)
        for name in ("submission_output.py", "jpeg_rows.py", "dungeon_attempts.py", "dungeon_feedback.py"):
            bundle.add(observer / name, "observer/" + name)
        for case in case_names:
            folder = study / case
            for name in RECORDS:
                bundle.add(folder / name, "cases/" + case + "/" + name)
            for row in read_turns(folder):
                key = row["image_sha256"]
                if key not in seen:
                    image = folder / "decision-pictures" / (key + ".jpg")
                    assert sha256(image.read_bytes()).hexdigest() == key
                    bundle.add(image, "pictures/" + image.name)
                    seen.add(key)


def pair(cases, case, scores):
    def commands(arm):
        return read_turns(cases / (case + "-" + arm))
    left, right = commands("parent"), commands("candidate")
    matched = 0
    first_change = None
    for a, b in zip(left, right):
        if (a["frame"], a["image_sha256"]) != (b["frame"], b["image_sha256"]):
            break
        matched += 1
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            first_change = dict(frame=a["frame"], seconds=a["seconds"], image=a["image_sha256"],
                                parent=dict(tool=a["tool"], params=a["params"]),
                                candidate=dict(tool=b["tool"], params=b["params"]))
            break
    same_through_change = bool(first_change) or matched == len(left) == len(right)
    a, b = (scores[case + "-" + arm] for arm in ("parent", "candidate"))
    assert a["seed"] == b["seed"]
    return dict(seed=a["seed"], identical_opening_pictures=matched,
                same_through_first_change=same_through_change, first_change=first_change,
                parent_cash=a["cash"], candidate_cash=b["cash"],
                parent_ships=a["ships"], candidate_ships=b["ships"])


def measure(root, case_names, freeze, outcome, *, navigation=False):
    sys.path.insert(0, str(HERE.parent / "ship-motion"))
    import practice_hud
    salts = dict(zip((order[0] for order in freeze["order"]), freeze["salts"], strict=True))
    books = {"parent": HERE.parent / "flood-input-recovery/startup/candidate.ipynb",
             "candidate": HERE / "candidate.ipynb"}
    if navigation:
        books["candidate"] = HERE / "platform-turn/games/candidate.ipynb"
    cases, pictures = root / "cases", root / "pictures"
    scores = {}
    pilot = {}
    with playback.players(books, freeze) as modules:
        if "pilot" in case_names:
            pilot["pilot_center_counts"] = inspect(cases / "pilot", modules["parent"], pictures)["counts"]
        for name in case_names:
            arm = "candidate" if name.endswith("candidate") else "parent"
            folder = cases / name
            s = playback.replay(folder, pictures, modules, arm, practice_hud, recheck_shields=not navigation)
            assert s["notebook"] == freeze[arm]
            receipt = json.loads((folder / "practice.json").read_bytes())
            salt = "shield-centers-diagnostic" if name == "pilot" else salts[name.rsplit("-", 1)[0]]
            assert receipt["practice_date"] == "2026-07-23" and receipt["practice_seed_salt"] == salt
            last = json.loads((folder / "last-hud.json").read_bytes())
            photo = (folder / "last-hud.jpg").read_bytes()
            row = next(r for r in read_turns(folder) if r["frame"] == last["frame"])
            assert playback.digest(photo) == row["image_sha256"] and last["ships"] == s["ships"]
            scores[name] = s
    paired = [pair(cases, label, scores) for label, *_ in freeze["order"]]
    assert len({p["seed"] for p in paired}) == len(paired)
    cash = {arm: sum(p[arm + "_cash"] for p in paired) for arm in books}
    ships = {arm: sum(p[arm + "_ships"] for p in paired) for arm in books}
    criteria = dict(complete=all(
        s["steps"] == s["grid"]["observed_points"] == s["audit"]["verified_images"] == 449 and
        (s["grid"]["first_frame"], s["grid"]["last_frame"]) == (4, 1796) and
        s["grid"]["unobserved_points"] == s["errors"] == s["dropped"] == s["refused"] == 0
        for name, s in scores.items() if name != "pilot"
    ), matched=all(p["same_through_first_change"] for p in paired),
        earnings=cash["candidate"] * 100 >= cash["parent"] * 103,
        survival=ships["candidate"] >= ships["parent"])
    result = dict(cases=scores, **pilot, pairs=paired, total_cash=cash, total_ships=ships,
                  criteria=criteria, **{outcome: all(criteria.values())})
    if outcome == "confirmation_passed":
        deltas = [p["candidate_cash"] - p["parent_cash"] for p in paired]
        result["cash_record"] = dict(wins=sum(d > 0 for d in deltas), ties=deltas.count(0),
                                     losses=sum(d < 0 for d in deltas))
        controls = [{r["frame"]: r["image_sha256"] for r in read_turns(cases / (name + "-parent"))}
                    for name, *_ in freeze["order"]]
        aligned = equal = 0
        for left, right in combinations(controls, 2):
            frames = left.keys() & right.keys()
            aligned += len(frames)
            equal += sum(left[frame] == right[frame] for frame in frames)
        result["across_control_seeds"] = dict(distinct_seeds=len({row["seed"] for row in paired}),
                                              aligned_pictures=aligned, identical_pictures=equal)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("pack")
    create.add_argument("study", type=Path)
    create.add_argument("archive", type=Path)
    confirm = sub.add_parser("verify")
    confirm.add_argument("archive", type=Path)
    confirm.add_argument("--record", type=Path)
    for command in (create, confirm):
        group = command.add_mutually_exclusive_group()
        group.add_argument("--linux", dest="batch", action="store_const", const="linux", help="Four Debian repeat games")
        group.add_argument("--confirmation", dest="batch", action="store_const", const="confirmation",
                           help="Eight Mac games on the four extra seeds")
        group.add_argument("--navigation", dest="batch", action="store_const", const="navigation",
                           help="Four fresh games with the navigation-only ship center")
        command.set_defaults(batch="mac")
    args = parser.parse_args()
    paths = {"mac": (HERE, "", "qualified_for_linux"), "linux": (HERE, "linux-", "linux_replication_passed"),
             "confirmation": (HERE / "confirmation", "", "confirmation_passed"),
             "navigation": (HERE / "platform-turn/games", "", "navigation_passed")}
    destination, prefix, outcome = paths[args.batch]
    source = args.study if args.command == "pack" else destination
    freeze = json.loads((source / "freeze.json").read_bytes())
    case_names = ["pilot"] if args.batch == "mac" else []
    for case, *arms in freeze["order"]:
        assert sorted(arms) == ["candidate", "parent"]
        case_names.extend(case + "-" + arm for arm in arms)
    assert len(case_names) == len(set(case_names))
    if args.command == "pack":
        pack(args.study, args.archive, case_names)
        return
    if not args.record:
        expected = (destination / (prefix + "pictures.sha256")).read_text().split()[0]
        assert sha256(args.archive.read_bytes()).hexdigest() == expected
    with TemporaryDirectory() as directory, tarfile.open(args.archive, "r:gz") as bundle:
        bundle.extractall(directory, filter="data")
        measured = measure(Path(directory), case_names, freeze, outcome, navigation=args.batch == "navigation")
    payload = json.dumps(measured, indent=2) + "\n"
    if args.record:
        args.record.write_text(payload)
    else:
        assert json.loads(payload) == json.loads((destination / (prefix + "results.json")).read_bytes())
    print(json.dumps({k: v for k, v in measured.items() if k != "cases"}, indent=2))


if __name__ == "__main__":
    main()
