"""Isolate one decision by running revision 33 with its return detector disabled."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
COMMAND = 'self.returning = JumpReturn() if self.paired == "jump" and self.plan[1] > 2 else None'
DISABLED = "self.returning = None"


def control(args, previous):
    from panel import digest, read

    folder = args.control
    if not folder.exists():
        build = run_path(str(HERE.parent / "tap-response/build.py"))["build"]
        with TemporaryDirectory() as tmp:
            patch = Path(tmp) / "immediate.patch"
            source = (HERE / "restart.patch").read_text()
            assert source.count(COMMAND) == 1
            patch.write_text(source.replace(COMMAND, DISABLED))
            with redirect_stdout(sys.stderr):
                build(previous.book, args.source, args.kit, args.benchmarks, folder, patch, family="release-label")
    book = folder / "sdcp-contest.ipynb"
    alternate = previous.judge.identity(book)
    manifest = read(folder / "build.json")
    assert alternate == dict(notebook=manifest["notebook"], modules=manifest["files"])
    assert not read(folder / "imports.json")["errors"]
    for name, pin in alternate["modules"].items():
        candidate = (args.r33 / "modules" / name).read_bytes()
        if name == "agent.py":
            assert candidate.count(COMMAND.encode()) == 1
            candidate = candidate.replace(COMMAND.encode(), DISABLED.encode())
        source = folder / "modules" / name
        assert source.read_bytes() == candidate and digest(source) == pin
    assert set(alternate["modules"]) == set(previous.player["modules"])
    return book, alternate


def main(args):
    comparison = run_path(str(HERE / "compare.py"))
    previous, report, summary = comparison["baseline"](args)
    _, candidate = comparison["candidate"](args, previous)
    book, alternate = control(args, previous)
    from board_trial import record
    from experiment import first_change
    from panel import digest, read
    from regrade import prefix
    from verify import replay

    name = comparison["REMATCH"]
    case = previous.plan["games"][name]
    if args.scratch:
        args.build = args.control
        args.names = [name]
        record(args, previous.judge, previous.plan, alternate, "immediate")
        return
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    sys.path.insert(0, str(args.source))
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        def camera(path, role, player):
            return previous.restored(previous.judge, previous.archive, case, path / name, role, root, player)

        baseline = camera(args.results, "immediate", alternate)
        changed = camera(args.recordings, "r33", candidate)
        match = prefix(baseline, changed)
        split = first_change(baseline, changed)
        assert match["first_difference"] == 384 and split > match["matched_pictures"]
        assert baseline[2][95] == ["press_key", {"key": "Space", "hold_ms": 400}]
        assert changed[2][95] == ["skip", {}]
        assert changed[2][111] == baseline[2][95]
        stage = root / "server"
        with server(args.source, args.kit, book, stage) as (client, _):
            previous.judge.installed(stage, alternate)
            answer = replay(client, previous.judge, root / "immediate", baseline[0])
            previous.judge.installed(stage, alternate)
        previous.deadline(answer["latency"])
        if args.reference:
            saved = read(args.reference)
            previous.deadline(saved["replay"]["latency"])
            answer["latency"] = saved["replay"]["latency"]
        audit = dict(previous=report["notebook"], registration=summary["registration"],
                     release=candidate["notebook"], immediate=alternate["notebook"],
                     control=digest(args.results / name / "capture.json"),
                     rematch=digest(args.recordings / name / "capture.json"),
                     early=baseline[0]["scores"], wait=changed[0]["scores"], replay=answer,
                     paired=match, first_picture=split)
        if args.reference:
            assert saved == audit
        print(json.dumps(audit, indent=2, allow_nan=False))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "r32", "r33", "recordings", "control", "results"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--play", dest="scratch", type=lambda path: Path(path).resolve())
    mode.add_argument("--reference", type=Path)
    cli.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    if args.retry_invalid and not args.scratch:
        cli.error("--retry-invalid requires --play")
    main(args)
