"""Rebuild the selected notebook, apply the trail steering change, and compare every cell."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import copy_project


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(project, stage, output, *, selected=None, change=None, additional_changes=()):
    assert not output.exists()
    if selected is None:
        selected = json.loads((HERE / "protocol.json").read_bytes())["parent"]
    if change is None:
        change = HERE / "steer-when-blocked.patch"
    copy_project(project, stage)
    builder = stage / "build_submission.py"
    module = stage / "growing_trail.py"
    old_module = digest(module)
    with TemporaryDirectory() as tmp:
        original = Path(tmp) / "original.ipynb"
        subprocess.run([sys.executable, builder, original], check=True)
        assert digest(original) == selected
        before = json.loads(original.read_bytes())
    for path in (change, *additional_changes):
        subprocess.run(
            ["patch", "-p1", "-i", str(path)],
            cwd=stage,
            check=True,
            stdout=subprocess.DEVNULL,
        )
    subprocess.run([sys.executable, builder, output], check=True)
    after = json.loads(output.read_bytes())
    sources = [c for c in after["cells"] if c["id"] == "growing-trail"]
    assert len(sources) == 1
    assert (
        "".join(sources[0]["source"])
        == "%%writefile growing_trail.py\n" + module.read_text()
    )
    previous = next(c for c in before["cells"] if c["id"] == "growing-trail")
    sources[0]["source"] = previous["source"]
    assert after == before
    return dict(
        parent=selected,
        candidate=digest(output),
        parent_module=old_module,
        module=digest(module),
        agent=digest(stage / "agent.py"),
        builder_before=digest(builder),
        builder_after=digest(builder),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "stage", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.project, args.stage, args.output), indent=2))
