"""Replay every serialized camera packet and independently count the pictured discs."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def cell_text(book):
    return [(c["id"], c["cell_type"], "".join(c["source"])) for c in book["cells"]]


def replay(args, stage):
    sys.path[:0] = [str(stage), str(args.kit), str(Path(__file__).resolve().parent)]
    from proof import compile_helpers, compare_log

    builds = read(args.freeze)["notebooks"]
    pin = builds[args.player]
    assert digest(args.local) == pin
    actual = args.download or args.local
    book = read(actual)
    assert cell_text(book) == cell_text(read(args.local))
    if args.download:
        hosted = read(args.download.with_name("hosted.json"))
        assert hosted["status"] == "COMPLETE" and hosted["release_notebook"] == pin
        assert hosted["returned_sha256"] == digest(actual)
    imports = args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    modules = {}
    for name, raw in run_path(str(imports))["python_cells"](book):
        with (stage / name).open("xb") as stream:
            stream.write(raw)
        modules[name] = sha256(raw).hexdigest()
    native, = (body for name, _, body in cell_text(book) if name == "native-helpers")
    helpers = compile_helpers(native)
    assert len(modules) == 34 and len(helpers) == 8
    audit = run_path(str(args.benchmarks / "disc-placement/fixed-depth/review.py"))
    games = {}
    for course in read(args.freeze)["courses"]:
        folder = args.pairs / args.player / course
        game = folder / "game"
        card = read(folder / "result.json")
        assert card["passed"] and card["notebook"] == pin
        assert card["inputs"]["agent"] == modules["agent.py"]
        assert card["inputs"]["modules_sha256"] == sha256(json.dumps(modules, sort_keys=True).encode()).hexdigest()
        for name, seal in card["evidence"].items():
            assert digest(game / name) == seal, name
        checks = compare_log(game, args.benchmarks, pin)
        label = "full_window" if course == "full" else "fixed_depth"
        grid = audit["camera_grid"](game, label)
        assert list(grid) == card["review_grid"]
        result = audit["assess_run"](game, card["inputs"], grid)
        assert all(value == card[name] for name, value in result.items())
        assert result["terminal"] and not result["unreconciled_frames"]
        games[course] = dict(**checks, counts=result["last_visible_count"],
                             confirmed=len(result["visibly_confirmed_clicks"]))
    return dict(notebook=pin, replayed=digest(actual), games=games, modules=modules,
                helpers=helpers, matched=sum(v["matched"] for v in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("player", choices=["baseline", "trial"])
    for field in ("kit", "benchmarks", "freeze", "pairs", "local", "output"):
        cli.add_argument(field, type=lambda arg: Path(arg).resolve())
    cli.add_argument("--download", type=lambda arg: Path(arg).resolve())
    options = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        report = replay(options, Path(temp))
    courses = read(options.freeze)["courses"]
    assert courses and report["matched"] == 299 * len(courses)
    with options.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["matched"], "identical actions", sum(v["confirmed"] for v in report["games"].values()), "confirmed clicks")
