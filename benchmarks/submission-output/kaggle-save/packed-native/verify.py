"""Compare a release's game code and compiler inputs with its compact Kaggle notebook."""

import argparse
import ast
import base64
import json
import zlib
from hashlib import sha256
from pathlib import Path


def compiler_inputs(cell):
    program = ast.parse("".join(cell["source"]))
    (compiler,) = [
        node
        for node in program.body
        if isinstance(node, ast.FunctionDef) and node.name == "build_native_helpers"
    ]
    assignments = {
        node.targets[0].id: node.value
        for node in program.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    }
    build = assignments["results"]
    if (
        not isinstance(build, ast.Call)
        or not isinstance(build.func, ast.Name)
        or build.func.id != "build_native_helpers"
        or build.keywords
        or len(build.args) != 1
    ):
        raise ValueError("Unexpected compiler invocation")
    argument = build.args[0]
    if isinstance(argument, ast.Dict):
        sources = ast.literal_eval(argument)
    elif isinstance(argument, ast.Name):
        expression = assignments[argument.id]
        (payload,) = [
            node.value
            for node in ast.walk(expression)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        ]
        expected = ast.parse(
            f"json.loads(zlib.decompress(base64.b64decode({payload!r})))", mode="eval"
        ).body
        if ast.dump(expected) != ast.dump(expression):
            raise ValueError("Unexpected native source decoder")
        sources = json.loads(zlib.decompress(base64.b64decode(payload, validate=True)))
    else:
        raise TypeError("Unexpected native source representation")
    if not isinstance(sources, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in sources.items()
    ):
        raise ValueError("Malformed native source mapping")
    return ast.dump(compiler), sources


def verify(previous, compact):
    read = lambda path: json.loads(path.read_bytes())
    left, right = read(previous), read(compact)
    if {k: v for k, v in left.items() if k != "cells"} != {
        k: v for k, v in right.items() if k != "cells"
    }:
        raise ValueError("Notebook metadata changed")
    changes = []
    for a, b in zip(left["cells"], right["cells"], strict=True):
        if a["id"] != b["id"]:
            raise ValueError("Cell ordering changed")
        if a != b:
            changes.append(a["id"])
            old, old_sources = compiler_inputs(a)
            new, sources = compiler_inputs(b)
            if old != new or sources != old_sources:
                raise ValueError("Compiler code or input bytes changed")
    if changes != ["native-helpers"]:
        raise ValueError("Expected exactly one changed native build cell")
    encoded = {
        name: sha256(s.encode("utf-8")).hexdigest()
        for name, s in sorted(sources.items())
    }
    return {
        "previous": sha256(previous.read_bytes()).hexdigest(),
        "compact": sha256(compact.read_bytes()).hexdigest(),
        "identical_cells": len(left["cells"]) - 1,
        "total_cells": len(left["cells"]),
        "identical_compiler": True,
        "compiler_inputs_sha256": encoded,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("compact", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.previous, args.compact), indent=2))
