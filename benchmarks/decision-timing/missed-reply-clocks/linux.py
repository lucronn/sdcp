"""Run the released notebook on a public game, before and after the runner patch."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify import inspect, pauses, read

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path[:0] = [str(BENCH / "submission-output/public-roster/hosted-linux"),
                str(BENCH / "four-in-a-row")]
from build import install_helpers
from prepare import stage


def keep(source, dest):
    for name in ("practice.json", "gga_run_details.json", "turns.jsonl", "submission.parquet",
                 "last-hud.jpg", "notebook/listening.json", "notebook/last-callback.bin"):
        if (source / name).is_file():
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, dest / name)


def run(out):
    pin = read(BENCH / "four-in-a-row/changed-disc-samples/board-region/releases.json")["trial"]
    out.mkdir()
    with TemporaryDirectory() as temp:
        root = Path(temp)
        public = root / "package"
        stage(public, notebook_release=pin)
        install_helpers(public)
        old = public / "source"
        revised = root / "revised"
        shutil.copytree(old, revised)
        for patch in ("runner.patch", "optional-frame.patch"):
            subprocess.run(["patch", "-p1", "-i", HERE / patch], cwd=revised, check=True)
        book, kit = public / "sdcp-contest.ipynb", public / "kit"
        subprocess.run([sys.executable, "build_submission.py", root / "rebuilt.ipynb"], cwd=revised, check=True)
        assert (root / "rebuilt.ipynb").read_bytes() == book.read_bytes()
        import os
        with (out / "tests.log").open("w") as log:
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                           env=dict(os.environ, PYTHONPATH=str(kit)), cwd=revised, check=True, stdout=log, stderr=subprocess.STDOUT)
        report = {}
        for name, project in [("clean-earlier", old), ("clean-revised", revised),
                              ("pause-revised", revised), ("pause-earlier", old)]:
            game = root / name
            if name.startswith("clean"):
                args = [project / "practice_notebook.py", book, game, "--official", kit, "--games", "off_line",
                        "--minutes", ".5", "--practice-date", "2026-07-23", "--practice-seed-salt", "gap-clocks-july",
                        "--hash-frames", "--reuse-tool-catalog"]
            else:
                args = [HERE / "delayed_game.py", project, kit, book, game, "--game", "off_line",
                        "--day", "2026-07-23", "--salt", "gap-clocks-july", "--prepare-frame", "76", "--player-frame", "192"]
            subprocess.run([sys.executable, *args], check=True)
            keep(game, out / name)
            result = inspect(out / name)
            assert result["notebook"] == pin["notebook"] and result["drawn"] == 600
            if name.startswith("pause"):
                pauses(result, 76, 192, require_clocks=project == revised)
            report[name] = result
        report["patch_sha256"] = sha256((HERE / "runner.patch").read_bytes()).hexdigest()
        report["optional_frame_patch_sha256"] = sha256((HERE / "optional-frame.patch").read_bytes()).hexdigest()
        (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
