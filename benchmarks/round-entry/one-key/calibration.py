"""Publish the calibration controls and recheck the two development demonstrations."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import Recordings
from explain import timings
import panel
from panel import digest, read
from regrade import Judge, prefix
import registry
from verify import replay


def controls(args, judge, work):
    players = {}
    for role in (*panel.CONTROLS, "idle"):
        path = work / f"{role}.ipynb"
        path.write_bytes(panel.control_book(role))
        players[role] = judge.identity(path)
    for role, book in (("r27", args.r27), ("r28", args.r28)):
        assert digest(book) == registry.RELEASES[role]
        players[role] = judge.identity(book)
    return players


def calibration(args):
    judge = Judge(args.benchmarks, args.kit, args.cache)
    recorder = Recordings(args.benchmarks)
    games, _ = panel.inventory(args.cache)
    sys.path.insert(0, str(args.source))
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        players = controls(args, judge, work)
        download = judge.identity(args.returned)
        assert download["modules"] == players["r28"]["modules"]
        with server(args.source, args.kit, args.returned, work / "notebook") as (client, _):
            judge.installed(work / "notebook", download)
            for name in panel.DEVELOPMENT:
                roles = list(panel.CONTROLS)
                if name in ("tappump", "upshot"):
                    roles.extend(("r27", "r28"))
                if name == "tappump":
                    roles.append("idle")
                folder = args.output / name
                archive = folder / "pictures.tar.xz"
                if args.record and not archive.exists():
                    source = {role: args.record / f"{name}-{role}" for role in roles}
                    for role, live in source.items():
                        judge.installed(live / "notebook", players[role])
                    recorder.pack(source, archive)
                recorder.restore(archive, roles, work / name)
                result = dict(game=name, archive=digest(archive), players={})
                grades = {}
                for role in roles:
                    case = panel.case(name, games[name], 10 if role == "idle" else 30)
                    path = work / name / role
                    grades[role] = judge.measure(path, case, role, players[role])
                    result["players"][role] = grades[role][0]
                    if role == "r28":
                        card = grades[role][0]
                        check = replay(client, judge, path, card)
                        print(name, "returned", check["matched"], check["latency"], flush=True)
                        check.pop("latency")
                        result["replay"] = dict(check, download=download["notebook"])
                        result["feedback"] = timings(judge, path, card, args.modules)
                result["controls"] = prefix(grades["once"], grades["periodic"])
                if "r28" in roles:
                    result["versions"] = prefix(grades["r27"], grades["r28"])
                    result["taps"] = prefix(grades["periodic"], grades["r28"])
                saved = folder / "result.json"
                if args.record and not saved.exists():
                    registry.save(saved, result)
                assert read(saved) == result
                print(name, {role: list(card["scores"].values())[-1]["points"]
                             for role, card in result["players"].items()}, flush=True)
            judge.installed(work / "notebook", download)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    panel.arguments(parser)
    for field in ("r27", "r28", "returned", "modules", "output"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("--record", type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    calibration(parser.parse_args())
