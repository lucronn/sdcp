"""Freeze revisions 38 and 39 before drawing the two fresh games for a four-pair test."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "single-opening"
base = run_path(str(PREVIOUS / "panel.py"))
arguments, digest, pinned, qualification, read, require, save, verify_files = (
    base[key] for key in ("arguments", "digest", "pinned", "qualification", "read", "require", "save", "verify_files")
)
PARENT = "80e43622f71bdc70f94c503cbd22a90eea74d5ea7dfdcb139f0bc3aea8d7de42"
REGISTRATION = "552294e8eb6cdfeab01ca109d2fa11a908f5d70acbc392a197f5cf0ffcaa29d0"
SUMMARY = "fab06ff19d791c1913b5df339ac899b75da1f7cace6aeee076bfa4b4b1db5588"
SOURCES = ("build.py", "qualify.py", "panel.py", "play.py", "first-round.patch", "test_play.py")
GROUPS = ("tap", "hold")


def practice(args, previous, prior):
    older = HERE.parent / "round-roles"
    registered = pinned(older / "registration.json", base["REGISTRATION"])
    frozen = pinned(older / "freeze.json", registered["freeze"])
    originals, judge, pool, available = base["practice"](args, frozen, registered)
    from registry import encoded

    require(all(prior[k] == v for k, v in available.items()), "Changed revision 38 practice pool")
    require(previous["names"] == previous["fresh"] == ["bwalls", "liftup"], "Wrong previous draw")
    used = set(available["excluded"])
    for group, name in zip(GROUPS, previous["names"], strict=True):
        case = previous["games"][name]
        original = originals.case(name, pool.pop(name), prior["seconds"])
        require(group == case["group"] and original["registry"]["controls"] == case["usual_controls"],
                "Wrong group or original legend")
        original["registry"]["controls"] = case["registry"]["controls"]
        require(all(case[k] == v for k, v in original.items()), "Changed rematch settings")
        used.add(name)
    counts = dict(sorted(Counter(g["group"] for g in pool.values()).items()))
    require(len(used) == 40 and counts == {"hold": 3, "tap": 5}, "Unexpected unused games")
    return originals, judge, pool, dict(excluded=sorted(used), remaining=counts, pool=encoded(pool))


def prepare(args):
    rounds = args.benchmarks / "round-entry"
    require(HERE == rounds / "first-round", "Run the published organizer beside its pinned helpers")
    for path in (args.output, getattr(args, "episodes", args.output)):
        require(not path.is_relative_to(args.benchmarks) or path.is_relative_to(HERE), "Earlier benchmark directory")
        require(not path.is_relative_to(args.cache) and not path.is_relative_to(args.kit), "Protected organizer data")
    previous = pinned(PREVIOUS / "registration.json", REGISTRATION)
    prior = pinned(PREVIOUS / "freeze.json", previous["freeze"])
    helpers = {**prior["helpers"], **{f"round-entry/single-opening/{k}": v for k, v in prior["source"].items()}}
    verify_files(args.benchmarks, helpers)
    verify_files(rounds, {f"{n}/registration.json": p for n, p in prior["previous_registrations"].items()})
    verify_files(PREVIOUS, {"checks/qualification.json": prior["qualification"], "deck.json": previous["deck"]})
    summary = pinned(PREVIOUS / "episodes/summary.json", SUMMARY)
    require(summary["registration"] == REGISTRATION and summary["players"]["candidate"] == PARENT,
            "Wrong prior recordings")
    for name in previous["names"]:
        game = summary["games"][name]
        verify_files(PREVIOUS / "episodes/games" / name, {"capture.json": game["capture"],
                                                         "pictures.tar.xz": game["archive"]["sha256"]})

    originals, judge, pool, available = practice(args, previous, prior)
    players = {role: judge.identity(getattr(args, role)) for role in ("parent", "candidate")}
    parent, candidate = players["parent"], players["candidate"]
    require(parent == prior["players"]["candidate"] and parent["notebook"] == PARENT, "Wrong parent")
    source = {name: digest(HERE / name) for name in SOURCES}
    receipt = HERE / "checks/qualification.json"
    qualified = qualification(receipt)
    commands = list(map(json.loads, (receipt.parent / "commands.jsonl").read_bytes().splitlines()))
    scripts = {c["check"]: c["script"] for c in commands}
    require(all(c["exit"] == 0 for c in commands)
            and scripts["build-release"] == scripts["build-copy"] == source["build.py"], "Wrong build evidence")
    require(qualified["parent"] == PARENT and qualified["notebook"] == candidate["notebook"] != PARENT
            and qualified["agent"] == candidate["modules"]["agent.py"] != parent["modules"]["agent.py"]
            and qualified["patch"] == source["first-round.patch"] and qualified["qualifier"] == source["qualify.py"]
            and candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]},
            "Wrong candidate, modules or qualification")
    probe = read(HERE / "probe.json")
    require(probe["player"] == candidate["notebook"] and isinstance(probe["checks"], dict) and probe["checks"],
            "Missing first-round checks")

    rules = {k: prior[k] for k in ("practice_lock", "seconds", "fps", "grid_frames", "max_relay_ms_exclusive",
                                  "checkpoints", "minimum_consecutive_score_frames", "selection", "seed",
                                  "fresh_orders")}
    headings = {c["group"]: c["registry"]["controls"].split("\n", 1)[0] for c in previous["games"].values()}
    lock = dict(players=players, source=source, helpers=helpers, qualification=digest(receipt),
                probe=digest(HERE / "probe.json"), previous_freeze=previous["freeze"], previous_summary=SUMMARY,
                previous_registrations={**prior["previous_registrations"], "single-opening": REGISTRATION},
                known=previous["names"], known_orders=[order[::-1] for order in rules["fresh_orders"]],
                headings=headings, targets=dict(fresh_minimum_wins=1, fresh_maximum_losses=0), **available, **rules)
    return lock, pool, originals, judge


def register(args, lock, pool, originals, freeze_pin, nonce):
    require(pinned(args.output / "freeze.json", freeze_pin) == lock, "Wrong frozen study")
    require(type(nonce) is int and nonce > 0, "Expected a positive public comment number")
    previous = pinned(PREVIOUS / "registration.json", REGISTRATION)
    games = {name: dict(previous["games"][name], exposure="known", order=lock["known_orders"][i])
             for i, name in enumerate(lock["known"])}
    fresh = []
    for i, group in enumerate(GROUPS):
        choices = [key for key, item in pool.items() if item["group"] == group]
        name = min(choices, key=lambda key: (sha256(f"{nonce}:{key}".encode()).digest(), key))
        item = originals.case(name, pool[name], lock["seconds"])
        usual = item["registry"]["controls"]
        heading, legend = usual.split("\n", 1)
        require(heading == previous["games"][lock["known"][i]]["usual_controls"].split("\n", 1)[0],
                "Changed standard heading")
        item["registry"]["controls"] = lock["headings"][group] + "\n" + legend
        games[name] = dict(item, usual_controls=usual, exposure="fresh", order=lock["fresh_orders"][i])
        fresh.append(name)
    return dict(freeze=freeze_pin, public_comment=nonce, names=list(games), known=lock["known"], fresh=fresh,
                games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    arguments(modes.add_parser("freeze"))
    sub = modes.add_parser("register")
    arguments(sub)
    sub.add_argument("freeze_sha")
    sub.add_argument("comment", type=int)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, pool, originals, _ = prepare(args)
    if args.mode == "freeze":
        print(save(args.output / "freeze.json", lock), "freeze.json", lock["remaining"])
    else:
        plan = register(args, lock, pool, originals, args.freeze_sha, args.comment)
        print(save(args.output / "registration.json", plan), "registration.json", plan["names"])
