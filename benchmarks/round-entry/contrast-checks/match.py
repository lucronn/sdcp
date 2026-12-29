"""Register and regrade the 45-second continuation comparison."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / "marked"
ROLES = ("reference", "trial")


def plan(args, driver, frozen):
    digest = driver["digest"]
    assert all(frozen[k] == v for k, v in driver["inputs"](args.benchmarks, args.kit).items())
    assert digest(args.lab / "controls.json") == frozen["controls"]
    code = ("exercise.py", "games.py", "match.py", "scores.py", "test_samples.py", "test_games.py")
    earlier = ("marked/positions.py", "marked/whole.py", "marked/match.py", "marked/exercise.py",
               "passes/exercise.py", "passes/continuations.py", "passes/last_move.py")
    return dict(registration=digest(args.lab / "registration.json"),
                case=dict(frozen["cases"]["discs"], seconds=45),
                books={role: frozen["books"][role] for role in ROLES},
                prior="91245bce377d33041d50f6d460b072572561239b8258cb5c27d9f147f8c22e6e",
                checks={name: digest(HERE / name) for name in code},
                earlier={name: digest(HERE.parent / name) for name in earlier},
                rules=digest(args.benchmarks / "disc-placement/assess.py"),
                seed="issue 399 registration comment ID",
                positions=dict(cases=24, each_side=12, minimum=23, adverse=96, false_clicks=0, illegal=0),
                games=dict(count=16, each_side=8, minimum_finished=12, lost=0, illegal=0,
                           seed="{seed}:game:{zero-based index}", gain_if_control_stalls=True),
                short=dict(minimum=41, regressions=0),
                match=dict(minimum_placements=23, terminal=True, first_difference=360, deadline_ms=200))


def run(args):
    driver = run_path(str(args.lab / "circuit.py"))
    frozen = driver["read"](args.lab / "registration.json")
    design = plan(args, driver, frozen)
    file = args.full / "plan.json"
    if args.command == "plan":
        args.full.mkdir(parents=True, exist_ok=True)
        driver["save"](file, design)
        print(driver["digest"](file))
        return
    assert args.pin == driver["digest"](file) and driver["read"](file) == design
    compare = run_path(str(EARLIER / "match.py"))
    compare[args.command](args, driver, frozen, design["case"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["plan", "play", "grade"])
    for key in ("lab", "benchmarks", "kit", "full"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--source", type=lambda p: Path(p).resolve())
    cli.add_argument("--role", choices=ROLES)
    cli.add_argument("--book", type=lambda p: Path(p).resolve())
    cli.add_argument("--pin")
    entry = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if entry.command == "play" and not (entry.source and entry.book and entry.role):
        cli.error("Supply --source, --book and --role")
    run(entry)
