"""Require a complete request and action match on every familiar practice camera."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def recheck(args):
    study = args.benchmarks / "round-entry"
    sys.path[:0] = [str(HERE), str(study / "one-key")]
    from qualify import CANDIDATE
    from panel import read, digest
    from registry import RELEASES
    from familiar import restore

    args.release = study / "board-openings"
    args.registration = study / "tour/registration.json"
    sys.path.insert(0, str(args.release))
    import compare

    build = read(args.root / "build.json")
    build["helpers"] = sorted(read(args.root / "retention.json")["native"])
    assert len(build["helpers"]) == 8
    successor = getattr(args, "successor", None)
    reference = RELEASES["r28"]
    if successor:
        reference = CANDIDATE
        parents = (
            ("combined", "f17f4bf4ba6b56ab1dee8a21e836619391e1446097bfd1d50cf15f42900a39bf"),
            ("paired-controls", "9241e5f8ebda6d8c719bd424bbe42841b7a85c4a38be57d31277363c635d3094"),
            ("release-label", "7d148ead17fe2f98a458b6a07a953eb3f32ae65e3472ac8dd97c183287809fcd"),
        )
        for family, pin in parents:
            if build["previous"] == reference:
                break
            parent = study / family / "build.json"
            assert digest(parent) == pin
            assert read(parent)["previous"] == reference
            reference = read(parent)["notebook"]
        assert build["previous"] == reference
    expected = successor or CANDIDATE
    assert build["notebook"] == expected
    if args.release_only:
        assert digest(args.r29) == expected
        identity = {"release": expected}
    else:
        hosted = read(args.root / "returned/hosted.json")
        assert hosted["release_notebook"] == expected and hosted["status"] == "COMPLETE"
        assert build["files"] == read(args.root / "returned/files.json")
        assert digest(args.r29) == hosted["returned_sha256"]
        identity = {"download": hosted["returned_sha256"]}
    rows = {}
    with compare.players(args) as ctx, TemporaryDirectory() as tmp:
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        path = Path(tmp).resolve() / "r29"
        with server(args.source, args.kit, args.r29, path) as (client, _):
            compare.tour.installed(path, args.r29, build)
            for group in ctx["plan"]["sets"]:
                source, plan = compare.tour.prepare_set(ctx, group)
                for game in compare.tour.GAMES:
                    with TemporaryDirectory(dir=tmp) as scratch:
                        folder, grade, role, pin = restore(compare, ctx, group, game, source, plan, Path(scratch))
                        match = compare.matched(client, ctx, folder, role, grade)
                        key = group + "/" + game
                        print(key, grade[0]["score"], match["turns"], match["timing"]["max_ms"],
                              match["timing"]["at_least_200_ms"], file=sys.stderr, flush=True)
                        assert match["timing"]["at_least_200_ms"] == 0
                        rows[key] = dict(result=pin, camera=role, requests=match["requests"],
                                         score=grade[0]["score"], matched=match["turns"])
            compare.tour.installed(path, args.r29, build)
    baseline = read(study / "one-key/familiar.json")
    assert len(rows) == 114 and rows == baseline["recordings"]
    return dict(registration=compare.tour.REGISTRATION, reference=reference, **identity,
                games=len(rows), matched=sum(item["matched"] for item in rows.values()),
                confirmed_actions=sum(item["score"] for item in rows.values()), maximum=8 * len(rows),
                recordings=rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release-only", action="store_true", help="Replay the original release before uploading")
    parser.add_argument("--successor", help="Expected notebook SHA-256 for a successor to revisions 29–32")
    for name in ("root", "benchmarks", "kit", "source", "r19", "r24", "before", "notebook", "current", "r29"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(recheck(parser.parse_args()), indent=2, allow_nan=False))
