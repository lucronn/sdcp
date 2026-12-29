"""Repeat the previous 54 openings and their 648 encodes against this build."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def measure(modules, root):
    build = json.loads((modules.parent / "build.json").read_bytes())
    assert build["notebook"] == "0a3ab29b535d622ed94acdaca264efacff43e8151bbcf872ff370ec4441bc875"
    for name, pin in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == pin
    before = json.loads((root / "printed-zero/jpeg.json").read_bytes())
    assert build["previous"] == before["notebook"] == "b2521430c1c5c5d7f80f417cb5c94565110d65a7c7a4ffb9008dca65fd390884"
    checks = run_path(str(root / "rematches/caption_stability.py"), init_globals=dict(agent=agent, tools=tools))
    helpers = run_path(str(root / "contrast/probe_openings.py"), init_globals=dict(Observation=Observation))
    start = checks["start"]
    qualities = checks["QUALITIES"]
    assert list(qualities) == before["qualities"] and len(before["cases"]) == 54
    cases = []
    for old in before["cases"]:
        family, tag = old["game"], old["series"]
        first = helpers["opening"](root / tag / "fresh", family)
        assert sha256(first.image).hexdigest() == old["jpeg"]
        original = start(first)
        responses = [start(first, quality) for quality in qualities]
        cases.append(dict(game=family, series=tag, original=original, recoded=responses,
                          jpeg=old["jpeg"], different=sum(answer != original for answer in responses)))
    return dict(notebook=build["notebook"], qualities=qualities,
                originals=sum(case["original"] for case in cases),
                unstable=sum(case["different"] > 0 for case in cases),
                changed=sum(case["different"] for case in cases), cases=cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "root"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    print(json.dumps(measure(args.modules, args.root), indent=2))
