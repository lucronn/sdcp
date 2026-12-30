"""Capture registered games or regrade the complete paired minutes from their camera archives."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys


panel = run_path(str(Path(__file__).with_name("panel.py")))
digest, pinned, read, require = (panel[key] for key in ("digest", "pinned", "read", "require"))


def main():
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("capture", "summary", "check"):
        sub = modes.add_parser(mode, allow_abbrev=False)
        panel["arguments"](sub)
        sub.add_argument("registration_sha")
        for name in ("deck", "episodes"):
            sub.add_argument(name, type=lambda p: Path(p).resolve())
        if mode == "capture":
            sub.add_argument("game")
            sub.add_argument("--retry-invalid", action="store_true", help="Retain failed attempts and resume.")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, pool, originals, judge = panel["prepare"](args)
    plan = pinned(args.output / "registration.json", args.registration_sha)
    expected = panel["register"](args, lock, pool, originals, plan["freeze"], plan["public_comment"])
    require(plan == expected, "Different registered games, wording or player order")

    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    practice = run_path(str(args.benchmarks / "round-entry/round-instructions/play.py"))
    if args.mode == "capture":
        require(args.game in plan["names"], "Unregistered game")
        practice["capture"](args, plan["games"][args.game], lock, judge, reader)
        return
    report = practice["summarize"](args, plan, lock, judge, reader)
    for name, game in report["games"].items():
        card = pinned(args.episodes / "games" / name / "capture.json", game["capture"])
        for role, live in game["live"].items():
            live["distinct"] = card["players"][role]["distinct"]
    path = args.episodes / "summary.json"
    if args.mode == "check":
        require(read(path) == report, "Camera regrade differs from the published summary")
    else:
        panel["save"](path, report)
    print(digest(path), report["fresh_candidate_vs_parent"], "target", report["fresh_target_met"], report["totals"])


if __name__ == "__main__":
    main()
