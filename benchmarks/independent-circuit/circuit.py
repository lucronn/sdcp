"""Freeze six new games and run correct-input controls or paired GGA notebooks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree, ignore_patterns
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from zlib import crc32


HERE = Path(__file__).resolve().parent
GAMES = ("aim", "cross", "tiles", "carry", "rally", "depot")
PLAYERS = {
    "ranked": "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f",
    "practice": "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72",
}
RECORDER = "unfamiliar-paddle/play.py"
READERS = (RECORDER, "unfamiliar-paddle/camera_replay.py", "board-starts/compare.py",
           "board-starts/play.py", "board-starts/replay.py", "board-starts/outcomes.py",
           "board-starts/discs.py", "submission-output/compact-policy-sources/notebook_imports.py")
DAY = "2026-12-29"
SALT = "first-look-20261229-741359"
PROBE_SECONDS = 6


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open("x") as out:
        print(json.dumps(data, indent=2, allow_nan=False), file=out)


def sdk(folder):
    return {str(path.relative_to(folder)): digest(path)
            for package in ("gga", "kaggle_evaluation")
            for path in sorted((folder / package).rglob("*.py"))}


def fixture(name):
    return HERE / "games" / (name + ".html")


def proof_source(moves):
    """A tiny separate notebook tests the fixture. Neither player receives this schedule."""
    plan = {frame: (tool, params) for frame, tool, params in moves}
    if not plan or len(plan) != len(moves) or not set(plan) <= set(range(4, 104, 4)):
        raise ValueError("Invalid control timing")
    return ("from gga.protocol import Action\n\n"
            f"PLAN = {plan!r}\n\n"
            "class Agent:\n"
            "    def step(self, obs, tools):\n"
            "        tool, params = PLAN.get(obs.frame, ('skip', {}))\n"
            "        return Action(tool, params.copy())\n")


def proof_notebook(moves):
    cells = []
    for key, source in (
        ("agent", "%%writefile agent.py\n" + proof_source(moves)),
        ("server", "from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n"
                   "GGAInferenceServer().run()\n")
    ):
        cells.append(dict(cell_type="code", id=key, source=source.splitlines(True),
                          metadata={}, execution_count=None, outputs=[]))
    return dict(nbformat=4, nbformat_minor=5, metadata={}, cells=cells)


def case_for(name):
    path = fixture(name)
    data = read(path.with_suffix(".json"))
    assert data.keys() == {"title", "description", "controls", "genre", "proof", "unit"}
    assert all(isinstance(data[k], str) and data[k].strip() for k in data if k != "proof")
    registry = {k: data[k] for k in ("title", "description", "controls", "genre")}
    registry.update(entry=f"{name}/index.html", published=False)
    proof = data["proof"]
    notebook = json.dumps(proof_notebook(proof), indent=2) + "\n"
    return dict(game=name, date=DAY, salt=SALT, seed=crc32(f"{SALT}:{name}".encode()), seconds=30,
                viewport=[640, 400], registry=registry, unit=data["unit"], html=digest(path),
                manifest=digest(path.with_suffix(".json")), proof=proof,
                proof_agent=sha256(proof_source(proof).encode()).hexdigest(),
                proof_book=sha256(notebook.encode()).hexdigest(),
                order=list(PLAYERS) if GAMES.index(name) % 2 == 0 else list(reversed(PLAYERS)))


def staged_kit(base, dest, case):
    copytree(base, dest, ignore=ignore_patterns("assets", "games.json", "assets.sha256", "__pycache__", ".git"))
    name = case["game"]
    entry = dest / "assets" / case["registry"]["entry"]
    entry.parent.mkdir(parents=True)
    entry.write_bytes(fixture(name).read_bytes())
    assert digest(entry) == case["html"]
    save(dest / "games.json", dict(default_minutes=1, default_viewport=case["viewport"],
                                   games={name: case["registry"]}))
    assert sdk(base) == sdk(dest)


def player_manifest(args):
    unpack = run_path(str(args.benchmarks / READERS[-1]))["python_cells"]
    inventory = {}
    for role, pin in PLAYERS.items():
        path = getattr(args, role)
        if digest(path) != pin:
            raise ValueError(f"Wrong notebook for {role}")
        modules = {name: sha256(body).hexdigest() for name, body in unpack(read(path))}
        assert "agent.py" in modules
        inventory[role] = modules
    return inventory


def inputs(benchmarks, kit):
    return dict(books=PLAYERS, cases={name: case_for(name) for name in GAMES},
                control_seconds=PROBE_SECONDS, max_relay_ms=200, fps=20, grid=4, sdk=sdk(kit),
                files={name: digest(HERE / name) for name in ("circuit.py", "grade.py")},
                readers={name: digest(benchmarks / name) for name in READERS})


def registration(args):
    return dict(inputs(args.benchmarks, args.kit), agents=player_manifest(args),
                practice=digest(args.source / "practice_notebook.py"),
                controls=digest(args.lab / "controls.json"))


def record(args, name, role):
    case = case_for(name)
    if role == "proof":
        if (args.lab / "registration.json").exists():
            raise ValueError("Control must precede registration")
        duration = PROBE_SECONDS
    else:
        plan = read(args.lab / "registration.json")
        if plan != registration(args):
            raise ValueError("Frozen inputs changed")
        duration = case["seconds"]
    output = args.lab / "pairs" / f"{name}-{role}"
    with TemporaryDirectory() as scratch:
        kit = Path(scratch) / "kit"
        staged_kit(args.kit, kit, case)
        if role == "proof":
            book = Path(scratch) / "proof.ipynb"
            save(book, proof_notebook(case["proof"]))
            pin = case["proof_book"]
            modules = {"agent.py": case["proof_agent"]}
        else:
            book = getattr(args, role)
            pin = PLAYERS[role]
            modules = plan["agents"][role]
        assert digest(book) == pin
        play = run_path(str(args.benchmarks / RECORDER))["play"]
        play(args.source, kit, book, output, name, duration / 60, DAY, SALT)
        installed = output / "notebook"
        assert read(installed / "listening.json")["notebook_sha256"] == pin
        assert all(digest(installed / file) == expected for file, expected in modules.items())
        assert read(output / "practice.json")["notebook_sha256"] == pin


def play_all(args):
    pairs = args.lab / "pairs"
    pairs.mkdir(exist_ok=True)
    for name in args.games or GAMES:
        roles = ["proof"] if args.command == "prove" else case_for(name)["order"]
        for role in roles:
            label = f"{name}-{role}"
            command = [sys.executable, "-I", "-B", __file__, "record", args.lab, args.benchmarks,
                       args.kit, args.source, args.ranked, args.practice, "--games", name, "--role", role]
            print("Playing", label, flush=True)
            with (pairs / (label + ".log")).open("x") as out:
                run(command, stdout=out, stderr=out, check=True)
            print(label, read(pairs / label / "practice.json")["steps"], "decisions", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("prove", "freeze", "play", "record"))
    for field in ("lab", "benchmarks", "kit", "source", "ranked", "practice"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    cli.add_argument("--games", nargs="+", choices=GAMES)
    cli.add_argument("--role", choices=["proof", *PLAYERS])
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run python -I -B with assertions enabled")
    if args.command == "freeze":
        path = args.lab / "registration.json"
        plan = registration(args)
        controls = read(args.lab / "controls.json")
        assert controls["cases"] == plan["cases"] and controls["verified"] == list(GAMES)
        save(path, plan)
        print(digest(path), plan["books"])
    elif args.command == "record":
        name, = args.games
        record(args, name, args.role)
    else:
        play_all(args)
