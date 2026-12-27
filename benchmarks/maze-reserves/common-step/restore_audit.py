"""Rebuild a failed audit from its original Ubuntu artifact, without starting a game."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
NATIVE = BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification/native.py"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def installation(study, role, stage, log):
    plan = read(study / "series.json")
    package = read(study / plan[role + "_package"])
    assert stage["verified_files"] == 102
    assert all(stage[k] == package[k] for k in ("source", "notebook", "agent"))
    assert re.search(f"^Ran {package['installed_tests']} tests in ", log, re.M)
    assert log.rstrip().endswith("OK") and "skipped" not in log
    return package


def restore(source, package, kit, case, role, destination, expected_sha256):
    assert digest(source) == expected_sha256
    plan = read(HERE / "series.json")
    assert role in plan["days"][case][1]
    kit_files = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    assert len(kit_files) == 102 and all(digest(kit / key) == value for key, value in kit_files.items())
    with TemporaryDirectory(dir=destination.parent) as temp, ZipFile(source) as archive:
        root = Path(temp)
        player = root / "packages" / role
        player.mkdir(parents=True)
        (root / "evidence").mkdir()
        stage = json.loads(archive.read(f"evidence/{role}-stage.json"))
        pins = installation(HERE, role, stage, archive.read("evidence/installed-tests.txt").decode())
        for name, key in (("sdcp-contest.ipynb", "notebook"), ("practice-source.tar.gz", "source"),
                          ("installed/agent.py", "agent")):
            assert digest(package / name) == pins[key]
        assert sorted(p.name for p in (package / "installed").glob("*.so")) == pins["native_helpers"]
        for name in ("sdcp-contest.ipynb", "practice-source.tar.gz", "installed"):
            (player / name).symlink_to(package / name)
        (player / "kit").symlink_to(kit)
        folder = root / "games" / role
        folder.mkdir(parents=True)
        for name in ("practice.json", "turns.jsonl", "camera.json", "submission.parquet",
                     "gga_run_details.json", "decisions.zst"):
            with archive.open(f"games/{role}/{name}") as src, (folder / name).open("wb") as out:
                shutil.copyfileobj(src, out)
        for run in read(folder / "practice.json")["maze_attempts"]:
            for key in ("opening", "peak", "depletion"):
                image = run.get(key)
                if image:
                    name = image["image"]
                    assert Path(name).name == name and name.endswith(".jpg")
                    (folder / name).write_bytes(archive.read(f"games/{role}/{name}"))
                    assert digest(folder / name) == image["sha256"]

        subprocess.run([sys.executable, "-B", NATIVE, "audit", root, case, role,
                        "--study", HERE / "series.json"], check=True)
        subprocess.run([sys.executable, "-B", HERE.parent / "flower-return/collect.py", root,
                        case, role, root / "assets", "--study", HERE], check=True)
        manifest = read(root / "assets" / f"ubuntu-{case}-{role}-archives.json")
        camera = manifest["sources"][role + "-decisions.zst"]
        assert manifest["files"][camera]["sha256"] == digest(folder / "decisions.zst")
        (root / "assets").rename(destination)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "package", "kit"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("case")
    cli.add_argument("role", choices=("parent", "trial"))
    cli.add_argument("destination", type=lambda s: Path(s).resolve())
    cli.add_argument("expected_sha256")
    if not __debug__:
        cli.error("Use Python with checks enabled")
    restore(**vars(cli.parse_args()))
