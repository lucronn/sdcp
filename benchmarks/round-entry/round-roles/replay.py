"""Check 16 unseen wordings against the full recorded minute on two familiar games."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
panel = run_path(str(HERE / "panel.py"))
digest, pinned, require = (panel[key] for key in ("digest", "pinned", "require"))


def replay(args):
    rounds = args.benchmarks / "round-entry"
    checked = run_path(str(rounds / "round-instructions/compare.py"))
    source = rounds / "restart-phrases/transfer"
    previous = pinned(source / "registration.json", checked["REGISTRATION"])
    results = pinned(source / "summary.json", checked["SUMMARY"])
    plan = pinned(args.plan / "registration.json", args.registration_sha)
    lock = pinned(args.plan / "freeze.json", plan["freeze"])
    identity = lock["players"][args.role]
    deck = panel["checked_deck"](args.benchmarks, args.deck)
    require(digest(args.deck) == plan["deck"], "Different wording")
    book, modules = args.build / "sdcp-contest.ipynb", args.build / "modules"
    verify = run_path(str(rounds / "late-road-reply/test_late.py"))["check_install"]
    require(digest(book) == identity["notebook"] and verify(book, modules) == identity["modules"],
            "Different notebook or modules")
    sys.path[:0] = [str(modules), str(args.kit), str(rounds / "one-key")]
    import agent
    from regrade import Judge

    require(Path(agent.__file__).resolve() == modules / "agent.py", "Unexpected agent")
    judge = Judge(args.benchmarks, args.kit, args.cache)
    games = {}
    for game in ("divarr", "parking"):
        item = previous["games"][game]
        folder = source / "games" / game
        result = pinned(folder / "result.json", results["games"][game]["result"])
        require(result["registration"] == checked["REGISTRATION"] and result["game"] == game,
                "Different source registration")
        archive = folder / "pictures.tar.xz"
        require(digest(archive) == result["archive"]["sha256"], "Different camera")
        original = item["usual_controls"]
        case = dict(item, registry=dict(item["registry"], controls=original))
        heading, legend = original.split("\n", 1)
        require(heading == panel["base"]["PREFIX"] + panel["base"]["ORIGINAL"], "Different baseline")
        targets = {"control": original}
        for author, entries in enumerate(deck, 1):
            for number, line in enumerate(entries["eligible"], 1):
                targets[f"{author}.{number}"] = panel["base"]["PREFIX"] + line + "\n" + legend
        with checked["recordings"](args.benchmarks, archive, result) as cameras:
            game_report = checked["replay"](judge, cameras["usual"], case, result["players"]["usual"],
                                            "usual", targets, {k: [] for k in targets})
        replies = game_report["replies"]
        require(replies["control"]["matched"] == 299, "The canonical trajectory changed")
        games[game] = dict(archive=result["archive"]["sha256"], legend=legend, **game_report)
    matches = [key for key in targets if key != "control"
               and all(record["replies"][key]["matched"] == 299 for record in games.values())]
    return dict(role=args.role, notebook=identity["notebook"], deck=plan["deck"],
                registration=args.registration_sha, matched_both=matches, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "cache", "plan", "deck", "build", "output"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    cli.add_argument("role", choices=("parent", "candidate"))
    cli.add_argument("registration_sha")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run with -I -B and assertions enabled")
    report = replay(args)
    with args.output.open("x") as handle:
        print(json.dumps(report, indent=2, allow_nan=False), file=handle)
    print(args.role, len(report["matched_both"]), "of 16 reproduced all actions on both tapes")
