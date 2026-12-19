"""Make a separate copy of a contestant that raises one test error on its first callback."""

import argparse
import json
from pathlib import Path


def build(parent, destination):
    notebook = json.loads(parent.read_bytes())
    cells = notebook["cells"]
    if destination.exists():
        raise FileExistsError(destination)
    if cells[-1]["id"] != "server" or not any(
        "".join(c["source"]).startswith("%%writefile agent.py\n") for c in cells
    ):
        raise ValueError(
            "Expected a contestant with an agent source cell and final server cell"
        )
    fixture = """%%writefile -a agent.py

_contest_step = Agent.step


def test_first_error(self, observation, tools):
    if not getattr(self, '_test_first_turn_seen', False):
        self._test_first_turn_seen = True
        raise ValueError('test player missed its first decision')
    return _contest_step(self, observation, tools)


Agent.step = test_first_error
"""
    cells.insert(
        -1,
        dict(
            cell_type="code",
            execution_count=None,
            id="test-first-error",
            metadata={},
            outputs=[],
            source=fixture.splitlines(True),
        ),
    )
    destination.write_text(json.dumps(notebook, indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.parent, args.output)
