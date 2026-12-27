"""Build the two pinned notebooks and play one registered pair with the public organizer."""
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
CAVE = STUDY.parent
KIT_PREP = CAVE.parent / "submission-output/public-roster/hosted-linux/prepare.py"


def run(script, *args, **kwargs):
    return subprocess.run([sys.executable, "-B", script, *args], check=True, **kwargs)


def play_pair(root, case):
    pins = json.loads((HERE / "package.json").read_bytes())
    selected = json.loads((CAVE / "sampled-block-votes/dig-rows/nearby/package.json").read_bytes())
    base = root / "selected"
    run_path(str(KIT_PREP))["stage"](base, notebook_release={**selected, "release": "nearby-cave-dig"})
    source, kit = base / "source", base / "kit"
    cells = json.loads((base / "sdcp-contest.ipynb").read_bytes())["cells"]
    native, = ["".join(c["source"]) for c in cells if c["id"] == "native-helpers"]
    run("-c", native+"\nassert len(results)==7 and all(results.values())", cwd=source)
    opening = CAVE / "first-visible-offer/opening"
    run(opening / "receipts.py", "restore", opening / "mac-receipts.tar.zst", root / "calibration")
    parent = root / "parent-book"
    run(CAVE / "generator-line/build.py", source, root / "calibration/later/cave_build_offer-388.jpg",
        base / "sdcp-contest.ipynb", "scheduled", parent)
    trial = root / "trial-book"
    result = run(HERE / "build.py", parent / "sdcp-contest.ipynb", source, STUDY / "calibration.jpg",
                 trial, capture_output=True)
    assert json.loads(result.stdout) == pins
    games = root / "games"
    for role, book in (("parent", parent), ("trial", trial)):
        folder = games / role
        run(STUDY / "disputed_game.py", source, kit, book / "sdcp-contest.ipynb", folder, "--case", case)
        assert json.loads((folder / "practice.json").read_bytes())["notebook_sha256"] == pins[
            "parent" if role == "parent" else "notebook"]
        raw = [p.relative_to(games).as_posix() for p in sorted(folder.iterdir())
               if p.name in ("practice.json","pictures.json","turns.jsonl","submission.parquet","pictures")
               or p.name.startswith(("cave-battle-","cave-dig-","cave_build_"))]
        subprocess.run(["tar", "--zstd", "-cf", str(root / (role + ".tar.zst")), "-C", str(games),
                        *raw], check=True)
    if case == "november":
        with TemporaryDirectory() as temp:
            installed = Path(temp) / "installed"
            shutil.copytree(source,installed)
            for p in (games / "trial/notebook").iterdir():
                if p.suffix in (".py",".so"):
                    shutil.copyfile(p,installed / p.name)
            assert sha256((installed/"agent.py").read_bytes()).hexdigest()==pins["agent"]
            assert sha256((installed/"smelter_heading.py").read_bytes()).hexdigest()==pins["heading_module"]
            from package_source import update_builder
            update_builder(installed)
            rebuilt = root / "installed-rebuild.ipynb"
            run(installed / "build_submission.py", rebuilt, cwd=installed)
            assert rebuilt.read_bytes() == (trial / "sdcp-contest.ipynb").read_bytes()
            with (root/"installed-tests.txt").open("w") as out:
                run("-m","unittest","discover","-s","tests",cwd=installed,stdout=out,stderr=subprocess.STDOUT,
                    env={**os.environ,"PYTHONPATH":str(kit)})
            log=(root/"installed-tests.txt").read_text()
            assert "Ran 994 tests" in log and log.rstrip().endswith("OK") and "skipped" not in log


if __name__ == "__main__":
    play_pair(Path(sys.argv[1]).resolve(), sys.argv[2])
