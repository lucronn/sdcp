"""Choose keyboard-only games and play the original offline programs through the GGA browser."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sources

DATE = "2026-12-29"
SALT = "sdcp-button-20261229"
DEVELOPMENT = ("tappump", "zoneb", "ladderdrop", "revolvea", "zoomio", "upshot")
CONTROLS = ("once", "periodic")
PAGE = """<!doctype html>
<meta charset="utf-8">
<script src="bundle.js"></script>
<script src="main.js"></script>
<script>
Object.assign(options, {isPlayingBgm: false, isSoundEnabled: false, isReplayEnabled: false});
window.addEventListener("load", onLoad);
</script>
<body></body>
"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def eligible(data):
    """Read instruction and option declarations for registration. Never send source to the player."""
    description = re.search(r"\bdescription\s*=\s*\x60([^\x60]+)\x60", data)
    settings = re.search(r"\boptions\s*=\s*({.*?}\s*);", data, re.S)
    if not description or not settings:
        return "missing declaration"
    labels = re.findall(r"\[([^\]]+)\]", description[1])
    if not labels or set(labels) - {"Press", "Tap", "Hold", "Release"}:
        return "other controls"
    if re.search(r"\binput\s*\.\s*pos\b|\b(mouse|pointer|cursor|drag)\b", data, re.I):
        return "position dependent"
    if not re.search(r"\binput\s*\.\s*is(?:Just)?(?:Pressed|Released)\b", data):
        return "no button"
    if re.search(r"\b(isShowingScore|isRewindEnabled|isCapturing|isShowingTime|viewSize|theme|isMinifying)\b",
                 settings[1]):
        return "other presentation"
    return dict(instructions=description[1].strip(), group="hold" if "Hold" in labels else "tap")


def inventory(cache):
    cases, rejected = {}, Counter()
    for path in sources.programs(cache):
        info = eligible(path.read_text(encoding="utf-8"))
        if isinstance(info, str):
            rejected[info] += 1
        else:
            cases[path.parent.name] = dict(info, source=digest(path))
    assert len(cases) == 48 and set(DEVELOPMENT) <= cases.keys()
    return cases, dict(sorted(rejected.items()))


def draw(cases, seed):
    """Three from each stratum, alternating the two groups."""
    if type(seed) is not int or seed <= 0:
        raise ValueError("Expected the public registration comment number")
    groups = []
    for group in ("tap", "hold"):
        pool = [name for name in cases if name not in DEVELOPMENT and cases[name]["group"] == group]
        ordered = sorted(pool, key=lambda name: sha256(f"{seed}:{name}".encode()).digest())
        groups.append(ordered[:3])
    names = [name for pair in zip(*groups, strict=True) for name in pair]
    assert len(set(names)) == 6
    return names


def case(name, spec, seconds):
    controls = ("Space is the only button. Press Space to start or retry after game over.\n"
                + spec["instructions"])
    registry = dict(title=name, genre="Action", entry=f"{name}/index.html", published=False,
                    description="Get the highest score you can. You can play again after game over.",
                    controls=controls)
    return dict(game=name, date=DATE, salt=SALT, seed=crc32(f"{SALT}:{name}".encode()), seconds=seconds,
                source=spec["source"], group=spec["group"], viewport=[640, 400], registry=registry)


def stage(cache, base, dest, item, sdk):
    copytree(base, dest, ignore=ignore_patterns("assets", "games.json", "assets.sha256", "__pycache__", ".git"))
    name = item["game"]
    target = dest / "assets" / name
    target.mkdir(parents=True)
    copyfile(cache / "docs" / name / "main.js", target / "main.js")
    copyfile(cache / "bundle.js", target / "bundle.js")
    for notice in ("LICENSE.txt", "runtime-LICENSE.txt"):
        copyfile(cache / notice, target / notice)
    assert digest(target / "main.js") == item["source"]
    assert digest(target / "bundle.js") == sources.BUNDLE
    (target / "index.html").write_text(PAGE)
    settings = dict(default_minutes=1, default_viewport=item["viewport"], games={name: item["registry"]})
    (dest / "games.json").write_text(json.dumps(settings, indent=2) + "\n")
    assert sdk(base) == sdk(dest)


def control_book(role):
    condition = {"once": "obs.frame == 4", "periodic": "obs.frame % 8 == 4", "idle": "False"}[role]
    player = f"""%%writefile agent.py
from gga.protocol import Action


class Agent:
    def step(self, obs, tools):
        if {condition}:
            return Action("press_key", {{"key": "Space"}})
        return Action("skip", {{}})
"""
    server = ("from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n"
              "GGAInferenceServer().run()\n")
    cells = [dict(cell_type="code", id=name, source=text.splitlines(True),
                  metadata={}, execution_count=None, outputs=[])
             for name, text in (("agent", player), ("server", server))]
    return (json.dumps(dict(nbformat=4, nbformat_minor=5, metadata={}, cells=cells), indent=2) + "\n").encode()


def play(args, item, book, output, log, reference=None):
    """The organizer owns the game process, input timing, rendering and observation delivery."""
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    with TemporaryDirectory() as temp:
        kit = Path(temp) / "kit"
        stage(args.cache, args.kit, kit, item, circuit["sdk"])
        command = [sys.executable, "-I", "-B", args.benchmarks / circuit["RECORDER"], args.source,
                   kit, book, output, item["game"], "--minutes", str(item["seconds"] / 60),
                   "--day", item["date"], "--seed-salt", item["salt"]]
        if reference:
            command.extend(("--reuse-camera", reference / "pictures"))
        run(command, stdout=log, stderr=log, check=True)
    assert read(output / "notebook/listening.json")["notebook_sha256"] == digest(book)


def arguments(parser):
    for field in ("benchmarks", "kit", "source", "cache"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())


def practice():
    parser = ArgumentParser(description="Play a development game outside the evaluation pool.")
    arguments(parser)
    parser.add_argument("game", choices=DEVELOPMENT)
    parser.add_argument("output", type=Path)
    parser.add_argument("role", help="once, periodic, idle or a notebook file")
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    cases, _ = inventory(args.cache)
    item = case(args.game, cases[args.game], args.seconds)
    with TemporaryDirectory() as tmp:
        if args.role in (*CONTROLS, "idle"):
            book = Path(tmp) / "agent.ipynb"
            book.write_bytes(control_book(args.role))
        else:
            book = Path(args.role).resolve(strict=True)
        play(args, item, book, args.output.resolve(), sys.stdout)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Use python -I -B with assertions enabled")
    practice()
