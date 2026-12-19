"""Rebuild the selected parent, add the trail controller, and freeze the ordinary builder's output."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def early_module(folder):
    path = Path(folder) / "growing_trail.py"
    shutil.copy2(HERE / "growing_trail.py", path)
    subprocess.run(["patch", "-p1", "-i", str(HERE / "early-turns.patch")],
                   cwd=folder, check=True, stdout=subprocess.DEVNULL)
    return path


def insert(path, before, addition):
    text = path.read_text()
    assert text.count(before) == 1 and addition not in text
    path.write_text(text.replace(before, addition + before))


def copy_project(project, stage):
    stage.mkdir()
    for file in project.iterdir():
        if file.is_file() and file.suffix in {
            ".py",
            ".c",
            ".so",
            ".html",
            ".png",
            ".json",
        }:
            shutil.copy2(file, stage / file.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(
            project / name,
            stage / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )


def build(project, stage, notebook, module=HERE / "growing_trail.py"):
    assert not notebook.exists()
    expected = json.loads((HERE / "protocol.json").read_bytes())["parent"]
    copy_project(project, stage)
    builder = stage / "build_submission.py"
    parent_builder = digest(builder)
    with TemporaryDirectory() as tmp:
        parent = Path(tmp) / "parent.ipynb"
        subprocess.run([sys.executable, builder, parent], check=True)
        assert digest(parent) == expected
        prior = {cell["id"]: cell for cell in json.loads(parent.read_bytes())["cells"]}
    agent = stage / "agent.py"
    parent_source = digest(agent)
    shutil.copy2(module, stage / "growing_trail.py")
    insert(
        agent,
        "        from paddle import PaddlePlayer, paddle_controls\n",
        "        from growing_trail import TrailPlayer, trail_keys\n"
        "        trail = trail_keys(controls, goal)\n"
        "        self.trail = TrailPlayer(*trail) if trail else None\n",
    )
    insert(
        agent,
        "        if self.paddle:\n",
        "        if self.trail:\n"
        "            if self.opening:\n"
        "                opening = self.enter(obs, game_thumbnail(obs.image, 256), now)\n"
        "                if opening is not None:\n"
        "                    return opening\n"
        "            return self.trail.decide(obs, component_boxes)\n",
    )
    insert(
        builder,
        "    groups = Path(__file__).with_name('group_puzzle.py')",
        "    trail = Path(__file__).with_name('growing_trail.py').read_text(encoding='utf-8')\n",
    )
    insert(
        builder,
        "            code_cell('clear-search',",
        "            code_cell('growing-trail', '%%writefile growing_trail.py\\n' + trail),\n",
    )
    subprocess.run([sys.executable, builder, notebook], check=True)
    cells = {cell["id"]: cell for cell in json.loads(notebook.read_bytes())["cells"]}
    assert set(cells) - set(prior) == {"growing-trail"} and set(prior) <= set(cells)
    assert [name for name in prior if prior[name] != cells[name]] == ["agent"]
    return dict(
        parent=expected,
        parent_agent=parent_source,
        candidate=digest(notebook),
        agent=digest(agent),
        module=digest(stage / "growing_trail.py"),
        builder_before=parent_builder,
        builder_after=digest(builder),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "stage", "notebook"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--module", type=Path, default=HERE / "growing_trail.py")
    parser.add_argument("--early-turns", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        module = early_module(tmp) if args.early_turns else args.module.resolve()
        result = build(args.project.resolve(), args.stage.resolve(), args.notebook.resolve(), module)
    print(json.dumps(result, indent=2))
