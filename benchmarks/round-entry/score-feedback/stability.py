"""Repeat the previous 54 openings and their 648 encodes against this build."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def measure(modules, root, successor=None):
    build = json.loads((modules.parent / "build.json").read_bytes())
    parent = "8edbdfc3343dc2ade77e1a91498a643da58dac0a36c4df555c694dd87c686170"
    assert build["notebook"] == (successor or parent)
    for name, pin in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == pin
    reference = "score-feedback" if successor else "one-key"
    before = json.loads((root / reference / "stability.json").read_bytes())
    expected = parent if successor else "0d4d64ac29923198f4428d4822140658702c559fffdbfdc9c9f8000b9c96926c"
    assert build["previous"] == before["notebook"] == expected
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
    cli.add_argument("--successor", help="Expected notebook SHA-256 for a direct successor to revision 29")
    for field in ("modules", "kit", "root"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    print(json.dumps(measure(args.modules, args.root, args.successor), indent=2))
