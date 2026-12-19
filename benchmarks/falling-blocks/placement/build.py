"""Freeze the normal contestant notebook with the pictured falling-piece controller."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TRAIL = HERE.parents[1] / "growing-trail"

spec = spec_from_file_location("trail_build", TRAIL / "build.py")
parent_build = module_from_spec(spec)
spec.loader.exec_module(parent_build)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(project, stage, output):
    rules = json.loads((HERE / "protocol.json").read_bytes())
    assert not output.exists()
    parent_build.copy_project(project, stage)
    builder, agent = stage / "build_submission.py", stage / "agent.py"
    before, original_agent = digest(builder), digest(agent)
    with TemporaryDirectory() as tmp:
        parent = Path(tmp) / "parent.ipynb"
        subprocess.run([sys.executable, builder, parent], check=True)
        assert digest(parent) == rules["parent"]
        original = json.loads(parent.read_bytes())["cells"]
    module = stage / "falling_blocks.py"
    shutil.copy2(HERE / "falling_blocks.py", module)
    parent_build.insert(
        agent,
        "        from growing_trail import TrailPlayer, trail_keys",
        "        from falling_blocks import BlockPlayer, block_keys\n"
        "        keys = block_keys(controls, goal)\n"
        "        self.blocks = BlockPlayer(keys) if keys else None\n",
    )
    parent_build.insert(
        agent,
        "        if self.trail:\n",
        "        if self.blocks:\n"
        "            if self.opening:\n"
        "                opening = self.enter(obs, game_thumbnail(obs.image, 256), now)\n"
        "                if opening is not None:\n"
        "                    return opening\n"
        "            return self.blocks.decide(obs)\n",
    )
    parent_build.insert(
        builder,
        "    groups = Path(__file__).with_name('group_puzzle.py')",
        "    blocks = Path(__file__).with_name('falling_blocks.py').read_text(encoding='utf-8')\n",
    )
    parent_build.insert(
        builder,
        "            code_cell('clear-search',",
        "            code_cell('falling-blocks', '%%writefile falling_blocks.py\\n' + blocks),\n",
    )
    subprocess.run([sys.executable, builder, output], check=True)
    cells = json.loads(output.read_bytes())["cells"]
    without = [cell for cell in cells if cell["id"] != "falling-blocks"]
    assert len(cells) == len(original) + 1 and [c["id"] for c in without] == [
        c["id"] for c in original
    ]
    assert [c["id"] for c, old in zip(without, original, strict=True) if c != old] == [
        "agent"
    ]
    assert (
        "".join(next(c for c in cells if c["id"] == "falling-blocks")["source"])
        == "%%writefile falling_blocks.py\n" + module.read_text()
    )
    return dict(
        parent=rules["parent"],
        parent_agent=original_agent,
        candidate=digest(output),
        agent=digest(agent),
        module=digest(module),
        builder_before=before,
        builder_after=digest(builder),
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for field in ("project", "stage", "output"):
        args.add_argument(field, type=Path)
    v = args.parse_args()
    print(json.dumps(build(v.project, v.stage, v.output), indent=2))
