"""Build the experimental notebook from the exact selected practice source."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
from tempfile import TemporaryDirectory
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = "af7222e03428cc48c64fe0cdf06b838dcac6fd70aadceb42616c42ef8141b1cb"


def insert(path, before, addition):
    text = path.read_text()
    if text.count(before) != 1:
        raise ValueError(f"Expected one integration point in {path.name}")
    path.write_text(text.replace(before, addition + before))


def install_helpers(trial):
    cells = json.loads((trial / "sdcp-contest.ipynb").read_bytes())["cells"]
    (cell,) = (c for c in cells if c["id"] == "native-helpers")
    # Older cells pass six sources inline. Newer ones expose the named source map.
    command = "".join(cell["source"]) + """
if "native_sources" in globals():
    assert results and set(results) == set(native_sources)
else:
    assert len(results) == 6
assert all(results.values())
"""
    subprocess.run([sys.executable, "-c", command], cwd=trial / "source", check=True)


def build(source, trial):
    if sha256((source / "agent.py").read_bytes()).hexdigest() != BASE:
        raise ValueError("The selected player source differs")
    with TemporaryDirectory() as temp:
        selected = Path(temp) / "selected.ipynb"
        subprocess.run(
            [sys.executable, "build_submission.py", selected], cwd=source, check=True
        )
        if (
            sha256(selected.read_bytes()).hexdigest()
            != "9418d7f8a6428ffe1605d23afd75d110a9a20f9f17562fb35bec974b57eba4f7"
        ):
            raise ValueError(
                "The packaged baseline does not reproduce the selected notebook"
            )
    dest = trial / "source"
    copytree(source, dest, ignore=ignore_patterns("__pycache__", "*.so", "*.pyc"))
    for name in ("column_game.py", "test_column_game.py"):
        copyfile(
            HERE / name, (dest / "tests" if name.startswith("test_") else dest) / name
        )
    agent = dest / "agent.py"
    insert(
        agent,
        "from line_board import ",
        "from column_game import ColumnGame, column_rules\n",
    )
    insert(
        agent,
        "        role = line_role(controls, goal)",
        "        self.columns = ColumnGame() if column_rules(controls, goal) else None\n",
    )
    insert(
        agent,
        "        if self.lines:\n",
        "        if self.columns:\n            return self.columns.decide(obs, game_thumbnail, square_faces)\n",
    )
    insert(
        agent,
        "        if (line_rules(controls, goal) or flash_start",
        "        if column_rules(controls, goal):\n            return Action(*self.unfamiliar.decide(obs))\n",
    )
    builder = dest / "build_submission.py"
    insert(
        builder,
        "    lines = Path(__file__).with_name('line_board.py')",
        "    columns = Path(__file__).with_name('column_game.py').read_text(encoding='utf-8')\n",
    )
    insert(
        builder,
        "            code_cell('line-board',",
        "            code_cell('column-game', '%%writefile column_game.py\\n' + columns),\n",
    )
    subprocess.run(
        [
            sys.executable,
            "build_submission.py",
            str((trial / "sdcp-contest.ipynb").resolve()),
        ],
        cwd=dest,
        check=True,
    )
    install_helpers(trial)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("trial", type=Path)
    a = p.parse_args()
    build(a.source.resolve(), a.trial.resolve())
