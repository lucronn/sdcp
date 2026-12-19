"""Rebuild the contest notebook by adding the public recipe reader to its control."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTROL = "6c80492f300c52f06aca62d2c4e0774018958579aeb0f0216c539251dddc9f50"
SELECTED = "5b1da6dbd7cb1e37b49e683a80345ceb1c4f1f37cc500f7b56c6a420b57aa039"
SMELTER_REVISIT = "e8f49a6a41b07237f86ab8075fc3045b5712f995437077e0f7947ebee1e0f044"
COUNTER_STROKES = "aef3eaeb6e8f7a95c3100967238614f27658e06eeaf3bef440728b78b47873dc"


def build(control, target):
    source = control.read_bytes()
    parent = sha256(source).hexdigest()
    assert parent in {CONTROL, SELECTED, SMELTER_REVISIT, COUNTER_STROKES}
    notebook = json.loads(source)
    [cell] = [cell for cell in notebook["cells"] if cell["id"] == "agent"]
    code = "".join(cell["source"])
    helper = (
        (HERE / "generator.py")
        .read_text()
        .split("from PIL import Image, ImageChops\n", 1)[1]
    )
    start = "def cave_tooltip(image, point, offset, samples):"
    recipe = (
        "                recipe = cave_tooltip(image, hover, (64, 56), CAVE_RECIPES)\n"
    )
    assert code.count(start) == code.count(recipe) == 1 and "ImageChops" in code
    code = code.replace(start, helper.strip() + "\n\n\n" + start)
    code = code.replace(
        recipe,
        recipe
        + "                if recipe is None and printed_generator(image, hover):\n                    recipe = 'power'\n",
    )
    cell["source"] = code.splitlines(keepends=True)
    data = (json.dumps(notebook, indent=1) + "\n").encode()
    with target.open("xb") as output:
        output.write(data)
    return {
        "control": parent,
        "candidate": sha256(data).hexdigest(),
        "agent": sha256(code.split("\n", 1)[1].encode()).hexdigest(),
        "reader": sha256((HERE / "generator.py").read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.control, args.target), indent=2))
