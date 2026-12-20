"""Apply the evaluated maze policy to the current ordinary notebook build."""

import ast
import argparse
import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

SELECTED = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"
EARLIER = "5b1da6dbd7cb1e37b49e683a80345ceb1c4f1f37cc500f7b56c6a420b57aa039"
MAZE_TRIAL = "8e355012115b158f84e12eb237951fbce7521c31ccda6d1086f6bb42d8e6272a"


def digest(data):
    return sha256(data).hexdigest()


def agent(path, identity):
    payload = path.read_bytes()
    assert digest(payload) == identity
    cells = [c for c in json.loads(payload)["cells"] if c["id"] == "agent"]
    assert len(cells) == 1 and cells[0]["source"][0] == "%%writefile agent.py\n"
    return "".join(cells[0]["source"][1:])


def parts(source):
    opening, separator, remainder = source.partition("DUNGEON_WIDTH = 30\n")
    maze, end, rest = remainder.partition("class CaveView:")
    assert separator and end
    return opening, separator + maze, end + rest


def definitions(source):
    return {
        node.name: ast.dump(node)
        for node in ast.parse(source).body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef))
    }


def reader_parts(maze):
    (node,) = [
        n
        for n in ast.parse(maze).body
        if isinstance(n, ast.ClassDef) and n.name == "DungeonReadings"
    ]
    lines = maze.splitlines(keepends=True)
    return (
        "".join(lines[: node.lineno - 1]),
        "".join(lines[node.lineno - 1 : node.end_lineno]),
        "".join(lines[node.end_lineno :]),
    )


def build(source, registry, donor, output, *, keep_reader=False):
    current = registry / "current.ipynb"
    selected, predecessor, earlier_trial = (
        agent(current, SELECTED),
        agent(registry / "by-sha256" / (EARLIER + ".ipynb"), EARLIER),
        agent(donor, MAZE_TRIAL),
    )
    before, existing, after = parts(selected)
    old_before, old_maze, old_after = parts(predecessor)
    trial_before, wanted, trial_after = parts(earlier_trial)
    assert existing == old_maze and (trial_before, trial_after) == (
        old_before,
        old_after,
    )
    if keep_reader:
        trial_prefix, _, trial_suffix = reader_parts(wanted)
        original_reader = reader_parts(existing)[1]
        wanted = trial_prefix + original_reader + trial_suffix
    result = before + wanted + after
    expected = {
        "DungeonReadings",
        "DungeonNavigator",
        "rescue_flower",
        "flower_on_battery_route",
        "viable_rescue_step",
        "equal_flower_approach",
        "tied_intercept_exit",
    }
    original_defs, new_defs = definitions(selected), definitions(result)
    if keep_reader:
        expected.remove("DungeonReadings")
    changed_defs = sorted(
        k
        for k in original_defs.keys() | new_defs.keys()
        if original_defs.get(k) != new_defs.get(k)
    )
    assert set(changed_defs) == expected

    def unchanged_statements(text):
        return [
            ast.dump(node)
            for node in ast.parse(text).body
            if getattr(node, "name", None) not in expected
        ]

    assert unchanged_statements(selected) == unchanged_statements(result)
    # Verify the source root before creating an output directory for this attempt.
    assert (source / "agent.py").read_text() == selected
    if not (source / "build_submission.py").is_file():
        raise FileNotFoundError(source / "build_submission.py")
    stage = output / "source"
    stage.mkdir()
    for pattern in ("*.py", "*.c"):
        for f in source.glob(pattern):
            shutil.copy2(f, stage / f.name)
    assert (stage / "agent.py").read_text() == selected
    builder = stage / "build_submission.py"
    parent, trial = output / "parent.ipynb", output / "candidate.ipynb"
    subprocess.run([sys.executable, builder, parent], check=True)
    assert parent.read_bytes() == current.read_bytes()
    (stage / "agent.py").write_text(result)
    subprocess.run([sys.executable, builder, trial], check=True)
    a, b = (json.loads(f.read_bytes()) for f in (parent, trial))
    assert {k: v for k, v in a.items() if k != "cells"} == {
        k: v for k, v in b.items() if k != "cells"
    }
    assert [y["id"] for x, y in zip(a["cells"], b["cells"], strict=True) if x != y] == [
        "agent"
    ]
    out = {
        "parent": SELECTED,
        "candidate": digest(trial.read_bytes()),
        "earlier_selected": EARLIER,
        "donor": MAZE_TRIAL,
        "parent_agent": digest(selected.encode()),
        "candidate_agent": digest(result.encode()),
        "maze_before": digest(existing.encode()),
        "maze_after": digest(wanted.encode()),
        "unchanged_prefix": digest(before.encode()),
        "unchanged_suffix": digest(after.encode()),
        "changed_definitions": changed_defs,
        "builder": digest(builder.read_bytes()),
        "unchanged_cells": [cell["id"] for cell in a["cells"] if cell["id"] != "agent"],
    }
    if keep_reader:
        assert reader_parts(parts(result)[1])[1] == original_reader
        out["unchanged_picture_reader"] = digest(original_reader.encode())
    (output / "build.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out["candidate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs=4, metavar="PATH")
    parser.add_argument(
        "--keep-reader",
        action="store_true",
        help="Keep the selected notebook's complete maze picture reader",
    )
    args = parser.parse_args()
    build(*(p.resolve() for p in args.paths), keep_reader=args.keep_reader)
