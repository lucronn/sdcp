"""Replay the served opening JPEGs through the notebook's public Agent.step callback."""

import argparse
import ast
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory


def make_tape(run, output):
    rows = [json.loads(line) for line in (run / "turns.jsonl").open()]
    turns, images = [], {}
    for r in rows:
        photo = run / "opening" / f"{r['frame']:05}.jpg"
        if not photo.exists():
            break
        image = photo.read_bytes()
        digest = sha256(image).hexdigest()
        assert digest == r["image_sha256"]
        images[digest + ".jpg"] = image
        turns.append(
            {
                k: r[k]
                for k in (
                    "frame",
                    "seconds",
                    "image_sha256",
                    "previous",
                    "tool",
                    "params",
                )
            }
        )
        if r.get("key") in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"):
            break
    assert turns[0]["frame"] == 4 and turns[-1]["params"]["key"].startswith("Arrow")
    images["turns.json"] = json.dumps(turns).encode()
    with tarfile.open(output, "x:xz", preset=2) as tape:
        for name, content in sorted(images.items()):
            member = tarfile.TarInfo(name)
            member.size = len(content)
            tape.addfile(member, BytesIO(content))


def packaged_imports(stage):
    """Resolve named imports between submitted Python files, including imports inside methods."""
    modules = {p.stem for p in stage.glob("*.py")}
    names = set()
    for path in stage.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.ImportFrom) and node.module in modules:
                names.update(
                    (node.module, item.name) for item in node.names if item.name != "*"
                )
    missing = []
    for module, name in sorted(names):
        implementation = import_module(module)
        assert Path(implementation.__file__).parent == stage
        if not hasattr(implementation, name):
            missing.append(module + "." + name)
    return dict(named_imports=len(names), missing=missing)


def replay(book, runtime, official, tape):
    notebook = book.read_bytes()
    cells = json.loads(notebook)["cells"]
    with TemporaryDirectory() as location:
        stage = Path(location)
        for cell in cells:
            head, *body = cell["source"]
            if not head.startswith("%%writefile "):
                continue
            name = head.split()[1]
            source = "".join(body).encode()
            if name != "agent.py":
                assert source == (runtime / name).read_bytes()
            (stage / name).write_bytes(source)
        for lib in runtime.glob("*.so"):
            shutil.copy2(lib, stage / lib.name)
        sys.path[:0] = [str(stage), str(official)]
        imports = packaged_imports(stage)
        import agent
        from gga import protocol
        from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

        entrant = agent.Agent()
        info = json.loads((official / "games.json").read_bytes())["games"]["blarglike"]
        tools = protocol.tools(1600, 1000)
        with tarfile.open(tape) as archive:
            turns = json.load(archive.extractfile("turns.json"))
            actions, errors = [], []
            for row in turns:
                photo = archive.extractfile(row["image_sha256"] + ".jpg").read()
                assert sha256(photo).hexdigest() == row["image_sha256"]
                obs = _reconstruct_observation(
                    dict(
                        image=photo,
                        frame=row["frame"],
                        elapsed_s=row["seconds"],
                        last_action=row["previous"],
                        info=dict(
                            info,
                            fps=20,
                            grid_frames=4,
                            width=1600,
                            height=1000,
                            remaining_s=600 - row["seconds"],
                        ),
                    )
                )
                try:
                    action = entrant.step(obs, tools)
                except ImportError as error:
                    errors.append(
                        dict(
                            frame=row["frame"],
                            error=type(error).__name__,
                            module=error.name,
                            message=str(error).split(" (")[0],
                        )
                    )
                    actions.append(None)
                else:
                    actions.append([action.tool, action.params])
        matches = sum(
            a == [r["tool"], r["params"]] for a, r in zip(actions, turns, strict=True)
        )
        first_arrow = next(
            (
                row["frame"]
                for row, action in zip(turns, actions, strict=True)
                if action
                and action[0] == "press_key"
                and action[1].get("key", "").startswith("Arrow")
            ),
            None,
        )
        return dict(
            notebook=sha256(notebook).hexdigest(),
            packaged_imports=imports,
            turns=len(turns),
            matches=matches,
            first_arrow=first_arrow,
            errors=errors,
            last_action=actions[-1],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(dest="verb", required=True)
    prepare = verbs.add_parser("pack")
    prepare.add_argument("paths", type=Path, nargs=2)
    play = verbs.add_parser("play")
    play.add_argument("paths", type=Path, nargs=4)
    play.add_argument("--require-match", action="store_true")
    opts = parser.parse_args()
    if opts.verb == "pack":
        make_tape(*opts.paths)
    else:
        result = replay(*opts.paths)
        print(json.dumps(result, indent=2))
        if opts.require_match and (
            result["packaged_imports"]["missing"]
            or result["errors"]
            or result["matches"] != result["turns"]
        ):
            raise SystemExit(1)
