"""Rebuild a pinned maze player and play the two registered clocks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
import subprocess
import sys

from stage import CASES, stage

HERE = Path(__file__).resolve().parent
PREPARE = HERE.parent / "submission-output/public-roster/hosted-linux/prepare.py"
CLOCKS = {"c": 3, "h": 4}
FULL_COURSES = ("a", "b", "c", "k", "l", "m", "n", "o")


def prepare(root, player="result-screen", *, local_archive=None):
    study = HERE / player
    config = json.loads((study / "practice.json").read_bytes())
    expected = json.loads((study / "builds.json").read_bytes())["trial"]
    package = root / "organizer"
    pins = {"release": config["parent"], "source": config["source"], "notebook": config["notebook"]}
    runpy.run_path(str(PREPARE))["stage"](package, local_archive, notebook_release=pins)
    source = package / "source"
    for patch in [*config.get("prerequisite_patches", ()), "reader.patch"]:
        subprocess.run(["patch", "-p1", "-i", (study / patch).resolve()], cwd=source, check=True)
    notebook = root / "trial.ipynb"
    subprocess.run([sys.executable, "build_submission.py", notebook], cwd=source, check=True)
    assert sha256(notebook.read_bytes()).hexdigest() == expected["notebook"]
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == expected["agent"]
    return source, package / "kit", notebook


def play(root, player="result-screen", course=None):
    from playwright.sync_api import sync_playwright
    source, sdk, notebook = prepare(root, player)
    cameras = root / "cameras"
    cameras.mkdir()
    with sync_playwright() as engine:
        browser = engine.chromium.launch()
        browser_version = browser.version
        browser.close()
    host = {"system": platform.system(), "architecture": platform.machine(), "browser": browser_version,
            "notebook": sha256(notebook.read_bytes()).hexdigest(), "organizer": json.loads((sdk.parent / "stage.json").read_bytes())}
    (cameras / "host.json").write_text(json.dumps(host, indent=2) + "\n")
    clocks = {course: 10} if course else CLOCKS
    for case, minutes in clocks.items():
        kit = root / ("kit-" + case)
        stage(sdk, root / "upstream", kit, case)
        day, salt, _, _ = CASES[case]
        game = cameras / case
        subprocess.run([sys.executable, HERE.parent / "unfamiliar-paddle/play.py", source, kit, notebook, game,
                        "corridor", "--minutes", str(minutes), "--day", day, "--seed-salt", salt], check=True)
        for label, args in (("review", [HERE / "review.py", game]),
                            ("route", [HERE / "survey_route.py", source, notebook, game])):
            output = subprocess.check_output([sys.executable, *args])
            (cameras / f"{case}-{label}.json").write_bytes(output)
        summary = json.loads((cameras / f"{case}-review.json").read_bytes())
        assert summary["notebook"] == host["notebook"] and summary["game_seconds"] == 60 * minutes
        print(case, summary["turns"], summary["missing_turns"], summary["action_errors"], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--player", choices=("result-screen", "nearer-wall", "returning-width", "center-doorway", "floor-crop", "doorway-floor-crop", "opening-bounds", "sloping-doorway", "exhausted-map", "repeated-corridor", "passage-closures", "seen-junction"), default="result-screen")
    cli.add_argument("--ten-minute-course", "--original", dest="course", choices=FULL_COURSES,
                     help="Play one full ten-minute clock")
    args = cli.parse_args()
    play(args.root.resolve(), args.player, args.course)
