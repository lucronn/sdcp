"""Replay authenticated opening pictures with only the movement legend changed."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import chain, permutations
import json
from pathlib import Path
from runpy import run_path
import sys
from time import perf_counter_ns


def load_opening(root):
    first = json.loads((root / "pictures.json").read_bytes())[0]

    def jpeg(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError("Camera hash mismatch")
        return data

    from gga.protocol import Observation
    return Observation(
        image=jpeg(first["image"]), frame=first["frame"], elapsed_s=first["seconds"],
        info=first["info"], held=first["held"],
        frames=[(t, jpeg(h)) for t, h in first["recent"]],
    )


def measure(build, kit, benchmarks, walk, slide):
    receipt = json.loads((build / "build.json").read_bytes())
    book = (build / "sdcp-contest.ipynb").read_bytes()
    if sha256(book).hexdigest() != receipt["notebook"]:
        raise ValueError("Notebook changed")
    for file, digest in receipt["files"].items():
        if sha256((build / "modules" / file).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected module " + file)

    directory = benchmarks / "worded-game-starts/direction-bindings"
    original_paths = sys.path.copy()
    sys.path.insert(0, str(directory))
    try:
        from same_picture import briefs, ARROWS
    finally:
        sys.path[:] = original_paths
    sys.path[:0] = [str(build / "modules"), str(kit)]
    from agent import Agent
    from gga.protocol import tools, validate
    from test_movement import legend

    first = {"Walk": load_opening(walk), "Slide": load_opening(slide)}
    player = Agent()
    rows = []

    def play(task, brief, group, expected=None):
        observation = first[task]
        observation.info["controls"] = brief
        size = observation.info["width"], observation.info["height"]
        catalog = tools(*size)
        start = perf_counter_ns()
        reply = player.step(observation, catalog)
        elapsed = perf_counter_ns() - start
        validate(reply.tool, reply.params, *size)
        action = [reply.tool, reply.params]
        rows.append(dict(group=group, task=task, brief=brief, action=action, ns=elapsed, expected=expected))
        return action

    reference = play("Walk", ARROWS, "reference")
    if reference[0] != "press_key" or not reference[1]["key"].startswith("Arrow"):
        raise ValueError("Board did not yield a direction")
    direction = reference[1]["key"][5:].lower()
    more = run_path(str(directory / "sentences/more_briefs.py"))
    for style, brief, mapping, _ in chain(briefs(), more["additional"]()):
        expected = ["press_key", {"key": mapping[direction]}] if mapping else ["skip", {}]
        play("Walk", brief, "legacy" if mapping else "ambiguous", expected)

    for verb in first:
        for keys in permutations("hjkl"):
            spec = ", ".join(f"{key} ({name})" for key, name in zip(keys, ("left","down","up","right")))
            prose = play(verb, f"{verb} using {spec}.", "prose")
            if prose[0] != "press_key":
                raise ValueError(f"No first move for {verb}")
            for reverse in (False, True):
                play(verb, legend(verb, keys, reverse), "table", prose)
        valid = legend(verb)
        for invalid in (legend(verb, "hjjl"), valid.replace("left", "up"),
                        valid.rsplit("\n", 1)[0], valid + "\nPress L to walk left.",
                        valid.replace(verb, "Move camera"), valid.replace(verb, "Move menu"),
                        valid.replace(verb, "Move pointer")):
            play(verb, invalid, "conflict", ["skip", {}])

    groups = {}
    for name in ("legacy", "ambiguous", "table", "conflict"):
        cases = [r for r in rows if r["group"] == name]
        groups[name] = dict(total=len(cases), correct=sum(r["action"] == r["expected"] for r in cases),
                            skips=sum(r["action"][0] == "skip" for r in cases))
    return dict(notebook=receipt["notebook"], groups=groups, rows=rows,
                pictures={verb: sha256(obs.image).hexdigest() for verb, obs in first.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "walk", "slide", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = measure(args.build.resolve(), args.kit.resolve(), args.benchmarks.resolve(),
                     args.walk, args.slide)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(result["groups"])
    mode = json.loads((args.build / "build.json").read_bytes())["mode"]
    for name, expected in (("legacy", 216), ("ambiguous", 8), ("table", 96), ("conflict", 14)):
        group = result["groups"][name]
        assert group["total"] == expected
        if name == "table" and mode == "control":
            assert group["skips"] == expected
        else:
            assert group["correct"] == expected
