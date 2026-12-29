"""Require a complete request and action match on every revision 27 practice camera."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from panel import read, digest
from registry import RELEASES


def restore(previous, ctx, group, game, source, plan, scratch):
    """Follow the chain through the last live recording for this case, including the two in 27."""
    study = ctx["study"]
    case = plan["cases"][game]
    folder, grade, role, pin, known = previous.baseline(
        ctx, study / "tour", source, plan, case, group, game, scratch)
    root = study / "board-openings/games" / group / game
    report = read(root / "result.json")
    assert report["registration"] == previous.tour.REGISTRATION and report["source"] == pin
    assert report["candidate"] == RELEASES["r27"] and report["baseline"] == previous.BASE
    assert (report["group"], report["game"]) == (group, game)
    if report["added"]:
        role = "r27"
        folder = scratch / role
        grade = previous.load_recording(ctx, folder, root / "r27.tar.xz", report["added"],
                                        known, case, role)
    replay = report["attempts"]["r27"][-1]
    assert replay["camera"] == role and replay["change"] is None and replay["turns"] == 149
    assert replay["requests"] == grade[0]["ordered_requests"]
    assert all(grade[0][key] == value for key, value in report["players"]["r27"].items())
    return folder, grade, role, digest(root / "result.json")


def recheck(args):
    study = args.benchmarks / "round-entry"
    args.release = study / "board-openings"
    args.registration = study / "tour/registration.json"
    sys.path.insert(0, str(args.release))
    import compare

    build = read(args.one_key / "build.json")
    hosted = read(args.one_key / "returned/hosted.json")
    build["helpers"] = sorted(read(args.one_key / "retention.json")["native"])
    assert len(build["helpers"]) == 8
    frozen = read(args.one_key / "freeze.json")["players"]["r28"]
    assert digest(args.returned) == hosted["returned_sha256"] == frozen["notebook"]
    assert build["files"] == frozen["modules"]
    assert build["notebook"] == hosted["release_notebook"] == RELEASES["r28"]
    rows = {}
    with compare.players(args) as ctx, TemporaryDirectory() as tmp:
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        path = Path(tmp).resolve() / "r28"
        with server(args.source, args.kit, args.returned, path) as (client, _):
            compare.tour.installed(path, args.returned, build)
            for group in ctx["plan"]["sets"]:
                source, plan = compare.tour.prepare_set(ctx, group)
                for game in compare.tour.GAMES:
                    with TemporaryDirectory(dir=tmp) as scratch:
                        folder, grade, role, pin = restore(compare, ctx, group, game, source, plan, Path(scratch))
                        match = compare.matched(client, ctx, folder, role, grade)
                        key = group + "/" + game
                        print(key, grade[0]["score"], match["turns"], match["timing"]["max_ms"],
                              match["timing"]["at_least_200_ms"], file=sys.stderr, flush=True)
                        rows[key] = dict(result=pin, camera=role, requests=match["requests"],
                                         score=grade[0]["score"], matched=match["turns"])
            compare.tour.installed(path, args.returned, build)
    assert len(rows) == 114
    return dict(registration=compare.tour.REGISTRATION, reference=RELEASES["r27"], download=digest(args.returned),
                games=len(rows), matched=sum(item["matched"] for item in rows.values()),
                confirmed_actions=sum(item["score"] for item in rows.values()), maximum=8 * len(rows),
                recordings=rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("one_key", "benchmarks", "kit", "source", "r19", "r24", "before", "notebook", "current", "returned"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(recheck(parser.parse_args()), indent=2, allow_nan=False))
