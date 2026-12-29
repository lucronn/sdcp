"""Freeze the three earlier number boards and run both players with #384's first introductions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from zlib import crc32


PARENT = "d7a1b12d8bd3e7e3bc58725463419c323e63ae9aeafc5c541d06d4921c463114"
WRITING = "0db7567a29611d3954fef43bbe11c660093d83deb66ef1938cbad8dc70cb5452"
ORIGINALS = "8a7eb7357f08d39a31115b56b27c0fe4c8f6644149753ccf56cf5588457f9d07"
PRACTICE = "bar-redraw-20261227/trial/installed"
READER = "c61d1ad78f52f2a8c38bfecfcf26a5974e6307936c8df8572585d0d0a72e092a"
RECORDER = "unfamiliar-paddle/play.py"
ROLES = ("parent", "trial")
KITS = {
    "slide": "8bbb384702ce8eedb93481d6de4c1c419adc0ca0882c955b0fb47269b6d492a4",
    "line": "5cb484095be50b34feb77f4e22a5700b462eb91db5d9c2756def1fd7a5f110d4",
    "numbers": "2e90b0e8fc4cdad5d31335d381f9aeabdc4641177d496818fea5ee5bd48acf01",
}
COURSES = {
    "slide": ("board", "2031-07-09", "twelve-tiles", 592147, "gap"),
    "line": ("board", "2031-06-12", "sliding-board", 732851, "click"),
    "numbers": ("grid-a", "2030-01-13", "bound-grid-a", None, "hjkl"),
}
READERS = (
    RECORDER, "combined-briefs/play.py", "combined-briefs/compare.py", "rewritten-controls/compare.py",
    "board-starts/compare.py", "board-starts/replay.py", "board-starts/play.py",
    "unfamiliar-paddle/camera_replay.py", "settled-slides/judge.py",
    "animated-number-merge/check.py", "animated-number-merge/score.py",
    "numbered-tiles/line-clicks/qualification/score.py", "numbered-tiles/line-clicks/qualification/circuit.py",
    "numbered-tiles/line-clicks/play.py", "numbered-tiles/line-clicks/measure.py",
    "numbered-tiles/arrow-direction/play.py", "numbered-tiles/arrow-direction/measure.py",
    "numbered-tiles/portable-digits/browser-regular/original_fixture.py",
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as out:
        print(json.dumps(data, indent=2, allow_nan=False), file=out)


def sources(runs, state):
    return {
        "slide": (runs / "fifteen-earlier-finish-20261227/mac/games/new-gap-selected/kit", None),
        "line": (runs / "numbered-line-clicks-20261226/live/clock-trial/kit", None),
        "numbers": (state / "kaggle-legends-20261228/revision/trial/numbers/kit", None),
    }


def case_for(name, original, brief):
    game, date, salt, shuffle, mode = COURSES[name]
    assert brief.keys() == {"description", "controls"} and all(brief.values())
    return dict(game=game, seconds=30, date=date, salt=salt, seed=crc32(f"{salt}:{game}".encode()),
                shuffle=shuffle, mode=mode, viewport=[840, 850 if name == "numbers" else 700],
                order=list(ROLES[::-1] if name == "line" else ROLES), target=10 if name == "numbers" else 1,
                original=original["controls"], original_description=original["description"], example=1, **brief)


def template(benchmarks, trial, code, glyphs):
    assert trial != PARENT
    old = benchmarks / "opening-actions"
    assert digest(old / "independent.json") == WRITING and digest(old / "trial-new.json") == ORIGINALS
    writing = read(old / "independent.json")
    originals = read(old / "trial-new.json")["cases"]
    cases = {name: case_for(name, originals[name]["results"]["original"]["brief"], writing[name][0])
             for name in COURSES}
    assert sha256(json.dumps(glyphs).encode()).hexdigest() == "2ed20d1b5ac7e1c51ddabcf95604f530c3a7adc673d881148caa88fa37c8035b"
    readers = {name: digest(benchmarks / name) for name in READERS}
    for path in sorted((benchmarks / "animated-number-merge/score-strips").glob("*.png")):
        readers[str(path.relative_to(benchmarks))] = digest(path)
    return dict(notebooks=dict(parent=PARENT, trial=trial), code=code, cases=cases, writing=WRITING,
                kits=KITS, glyphs=glyphs, readers=readers, agent_reader=READER, driver=digest(Path(__file__)),
                judge=digest(Path(__file__).with_name("compare.py")), replay=digest(Path(__file__).with_name("replay.py")),
                practice="9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8")


def check(lab, benchmarks):
    plan = read(lab / "browser-freeze.json")
    assert plan == template(benchmarks, plan["notebooks"]["trial"], plan["code"], plan["glyphs"])
    return plan


def registration(args):
    assert digest(args.parent) == PARENT
    kits = sources(args.runs, args.state)
    for name, (kit, _) in kits.items():
        files = {str(path.relative_to(kit)): digest(path) for path in kit.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
        assert sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == KITS[name], name
    reader = args.runs / PRACTICE
    assert digest(reader / "agent.py") == READER
    # The fixture imports gga. Preload the same harness the recorder will use.
    harness = args.only[0].split("-")[0] if args.command == "record" else "slide"
    sys.path[:0] = [str(kits[harness][0]), str(reader)]
    tiles = args.benchmarks / "numbered-tiles"
    fixture = run_path(str(tiles / "portable-digits/browser-regular/original_fixture.py"))
    arrows = run_path(str(tiles / "arrow-direction/measure.py"))
    # Store the independently photographed solved-board masks for archive-only grading.
    masks = arrows["template"](args.runs / "tile-arrow-direction-20261226/live", 4, fixture)
    cells = ["".join(cell["source"]) for cell in read(args.trial)["cells"] if cell["cell_type"] == "code"]
    plan = template(args.benchmarks, digest(args.trial), sha256(json.dumps(cells).encode()).hexdigest(), list(masks))
    assert digest(reader / "practice_notebook.py") == plan["practice"]
    return plan


def play_pairs(args, plan):
    pairs = args.lab / "pairs"
    pairs.mkdir(exist_ok=True)
    for name, case in plan["cases"].items():
        for role in case["order"]:
            label = f"{name}-{role}"
            if args.only and label not in args.only:
                continue
            if (pairs / label).exists():
                raise FileExistsError(pairs / label)
            print("Playing", label, flush=True)
            command = [sys.executable, "-I", "-B", Path(__file__).resolve(), "record", args.runs, args.benchmarks,
                       args.parent, args.trial, args.lab, "--only", label, "--state", args.state]
            with (pairs / (label + ".log")).open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            print(label, read(pairs / label / "practice.json")["steps"], "decisions", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play", "record"))
    for arg in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    cli.add_argument("--only", nargs="+", choices=[f"{name}-{role}" for name in COURSES for role in ROLES])
    cli.add_argument("--state", type=Path, help="Earlier practice archive, defaults to LAB's parent")
    args = cli.parse_args()
    if not __debug__:
        cli.error("The camera and notebook checks require assertions")
    args.state = (args.state or args.lab.parent).resolve()
    plan = registration(args)
    if args.command == "freeze":
        path = args.lab / "browser-freeze.json"
        save(path, plan)
        print(digest(path), plan["notebooks"])
    elif plan != check(args.lab, args.benchmarks):
        raise ValueError("Browser inputs differ from registration")
    elif args.command == "play":
        play_pairs(args, plan)
    else:
        label, = args.only
        recorder = run_path(str(args.benchmarks / "combined-briefs/play.py"))["record"]
        recorder(args, dict(sources=sources, RECORDER=RECORDER, PRACTICE=PRACTICE), plan, *label.split("-"))
