"""Test whether an unsupported binding is active, with positive checks on the same pictures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def selects_original(name, controls, info, folder):
    from agent import UnfamiliarGame

    game = UnfamiliarGame()
    game.configure(controls.lower(), info["description"].lower())
    if name == "slide":
        return bool(game.ordered and game.ordered.arrows)
    if name == "line":
        return bool(game.ordered and game.ordered.line_clicks)
    if name == "paddle":
        return game.paddle.bindings == {"right": ("ArrowUp", "ArrowDown"), "left": ("w", "s")}
    if name == "memory":
        if not game.flash or not hasattr(game.flash, "read_start"):
            return False
        key = read(folder / "pictures.json")[0]["image"]
        path = folder / "pictures" / (key + ".jpg")
        assert digest(path) == key
        point = game.flash.read_start(path.read_bytes())
        if point is None:
            return False
        expected = json.loads((folder / "turns.jsonl").read_bytes().splitlines()[0])["params"]
        return round(point[0] * info["width"]) == expected["x"] and round(point[1] * info["height"]) == expected["y"]
    if name == "runner":
        return game.jump_key == "Space"
    if name == "flight":
        return bool(game.flap and game.flap.key == "Space")
    assert name in ("drag", "aim")
    if not game.pointer_start or not game.pointer_start.controls:
        return False
    from agent import COLOR_NAME
    from directed import requested_pair
    from targeting import requested_color
    resolve = requested_pair if name == "drag" else requested_color
    return bool(resolve(game.pointer_start.controls, info["description"].lower(), COLOR_NAME))


def check(build, openings, cases):
    source = build / "modules"
    manifest = read(build / "build.json")
    assert digest(build / "sdcp-contest.ipynb") == manifest["notebook"]
    for file, checksum in manifest["files"].items():
        assert digest(source / file) == checksum
    sys.path.insert(0, str(source))
    examples = read(cases)
    assert set(examples) == {"slide", "line", "paddle", "memory", "runner", "flight", "drag", "aim"}
    failures = []
    for name, instructions in examples.items():
        folder = openings / name
        info = read(folder / "pictures.json")[0]["info"]
        assert selects_original(name, info["controls"], info, folder), name
        assert len(set(instructions)) == len(instructions) == 5
        for i, controls in enumerate(instructions):
            assert controls.strip() and controls != info["controls"]
            if selects_original(name, controls, info, folder):
                failures.append([name, i])
    return dict(notebook=manifest["notebook"], count=sum(map(len, examples.values())),
                cases=digest(cases), referee=digest(Path(__file__)), false_matches=failures)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("build", "openings", "cases", "output"):
        parser.add_argument(field, type=lambda name: Path(name).resolve())
    args = parser.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Use -I -B with assertions enabled")
    result = check(args.build, args.openings, args.cases)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(result["count"], result["false_matches"])
    raise SystemExit(int(bool(result["false_matches"])))
