"""Rebuild both frozen notebooks and compare their organizer games on Ubuntu."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from trials import BENCH, STUDY, load, trials

CASES = (
    ("june18", "2031-06-18", "painted-actor-june18-v1", ("parent", "revised")),
    ("july2", "2031-07-02", "painted-title-july2-v1", ("revised", "parent")),
    ("july14", "2031-07-14", "painted-title-july14-v1", ("parent", "revised")),
)
SIZES = ((944, 704), (896, 672), (928, 696))


def native(root):
    parent, candidate = root / "parent", root / "candidate"
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](parent, notebook_release={**load(HERE.parent / "package.json"),
                     "release": "corroborated-flight-opening"}, keep_source_archive=True)
    (parent / "installed").symlink_to(parent / "source", target_is_directory=True)
    kit = parent / "kit"
    built = run_path(str(HERE / "build.py"))["build"](parent / "practice-source.tar.gz", kit, candidate)
    if built != load(HERE / "package.json"):
        raise ValueError("Linux package differs from the frozen candidate")
    stage = run_path(str(STUDY / "stage.py"))["stage"]
    for case, size in zip(CASES, SIZES, strict=True):
        stage(kit, root / ("kit-" + case[0]), *size)
    trials(root, parent, candidate, CASES[:1], study=HERE)
    trials(root, parent, candidate, CASES[1:], study=HERE, minutes=1)
    output = root / "reader-evidence"
    output.mkdir()
    folders = [f"{case[0]}-{role}" for case in CASES for role in ("parent", "revised")]
    pack = run_path(str(STUDY.parent / "court-and-opening/pack_cameras.py"))["pack"]
    archive = pack(root, output / "pictured-restart-ubuntu.tar.gz", folders)
    (output / "archive.json").write_text(json.dumps(archive, indent=2) + "\n")
    for name in folders:
        result = load(root / name / "practice.json")
        expected = 149 if name.startswith("june18-") else 299
        if result["steps"] != expected or any(result[k] for k in ("dropped", "refused", "agent_errors")):
            raise ValueError(f"Incomplete game in {name}: {result['steps']}/{expected}")


if __name__ == "__main__":
    native(Path(sys.argv[1]).resolve())
