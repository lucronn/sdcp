"""Apply the measured full-resolution filter to a frozen entrant and preserve every other cell."""

import argparse
import ast
import json
import subprocess
from hashlib import sha256
from pathlib import Path

PARENT = "bacada55fc092ba6327ca5be43d00954e2e3967a55b03a859b704330388d5d16"
FILTER_PATCH = "c45ab4d929ad9ecbc61d5e93bbe52bbe7c03b913cf90fb0e245e330864833910"


def digest(data):
    return sha256(data).hexdigest()


def build(parent_path, original_patch, destination, parent_sha256=PARENT):
    parent = parent_path.read_bytes()
    assert digest(parent) == parent_sha256
    payload = json.loads(parent)
    cells = {cell["id"]: cell for cell in payload["cells"]}
    assert len(cells) == len(payload["cells"])
    sources = {}
    python_files = {"agent": "agent.py", "jpeg-rows-module": "jpeg_rows.py"}
    for cell_id, name in python_files.items():
        magic, body = "".join(cells[cell_id]["source"]).split("\n", 1)
        assert magic == "%%writefile " + name
        sources[name] = body
    native = "".join(cells["native-helpers"]["source"])
    calls = [
        node
        for node in ast.walk(ast.parse(native))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "build_native_helpers"
    ]
    assert len(calls) == 1
    sources["jpeg_rows.c"] = ast.literal_eval(calls[0].args[0])["jpeg_rows_v1.so"]
    assert native.count(repr(sources["jpeg_rows.c"])) == 1
    patch = original_patch.read_bytes()
    assert digest(patch) == FILTER_PATCH
    # The selected participant added two terrain fields after native_frame.
    before = "         self.stripes = ()\n         self.prior_rgb = None\n         self.horizontal = None\n"
    after = "         self.terrain_view = None\n         self.terrain = MazeTerrain()\n         self.stripes = ()\n"
    assert patch.decode().count(before) == 1
    destination.mkdir()
    for name, body in sources.items():
        (destination / name).write_text(body)
    subprocess.run(
        ["git", "apply", "-"],
        input=patch.decode().replace(before, after),
        text=True,
        cwd=destination,
        check=True,
    )
    edited = {name: (destination / name).read_text() for name in sources}
    for cell_id, name in python_files.items():
        cells[cell_id]["source"] = (
            "%%writefile " + name + "\n" + edited[name]
        ).splitlines(True)
    cells["native-helpers"]["source"] = native.replace(
        repr(sources["jpeg_rows.c"]), repr(edited["jpeg_rows.c"])
    ).splitlines(True)
    notebook = (json.dumps(payload, indent=1) + "\n").encode()
    identity = dict(
        parent=parent_sha256,
        candidate=digest(notebook),
        filter_patch=FILTER_PATCH,
        previous_sources={n: digest(v.encode()) for n, v in sources.items()},
        candidate_sources={n: digest(v.encode()) for n, v in edited.items()},
    )
    assert (
        identity["candidate_sources"]["jpeg_rows.c"]
        == "9120dbe22eabe0e518022bda170a67269d1d458c8c41fafc81944b73f5de87cf"
    )
    assert (
        identity["candidate_sources"]["jpeg_rows.py"]
        == "8c1f43690540756791172bab277c89e17dd30c199037033d7dae53c531cd7a85"
    )
    (destination / "candidate.ipynb").write_bytes(notebook)
    (destination / "identity.json").write_text(json.dumps(identity, indent=2) + "\n")
    print(identity["candidate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("patch", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--parent-sha256", default=PARENT)
    args = parser.parse_args()
    build(args.parent.resolve(), args.patch.resolve(), args.destination.resolve(), args.parent_sha256)
