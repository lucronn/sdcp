"""Check the combined steering and color reader against the previous steering notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "multiple-frogs"))
from replay import replay

NOTEBOOKS = {
    "steering": "0511c8299a78cab77f9be41199ff30b76356754f5f96dca5d38050627db1d512",
    "combined": "72eac4105f32ad1e373b006dbab2b52117107f7f7a135a541f4350402c7dbcaa",
}


def sample(source, kit, game):
    choices, elapsed = [], []
    recorded = replay(source, kit, game, decision_times=elapsed, choices=choices)
    return {**recorded, "cpu_ms": sum(elapsed) / 1e6, "p95_ms": float(np.percentile(elapsed, 95)) / 1e6,
            "choices_sha256": sha256(json.dumps(choices, sort_keys=True).encode()).hexdigest(),
            "camera_sha256": sha256((game / "pictures.json").read_bytes()).hexdigest()}


def compare(sources, kit, game):
    with TemporaryDirectory() as tmp:
        for role, source in sources.items():
            book = Path(tmp) / (role + ".ipynb")
            subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
            assert sha256(book.read_bytes()).hexdigest() == NOTEBOOKS[role]
    samples = {role: [] for role in sources}
    pairs = 5 if game.name == "aim-1-may" else 1
    for pair in range(pairs):
        for role in (("steering", "combined") if pair % 2 == 0 else ("combined", "steering")):
            result = subprocess.check_output([sys.executable, __file__, sources[role], kit, game, "--worker"])
            samples[role].append(json.loads(result))
    records = [sample for runs in samples.values() for sample in runs]
    hashes = {sample["choices_sha256"] for sample in records}
    assert len({sample["camera_sha256"] for sample in records}) == 1
    times = {role: median(s["cpu_ms"] for s in runs) for role, runs in samples.items()}
    return {"game": game.name, "notebooks": NOTEBOOKS, "pairs": pairs, "identical_controls": len(hashes) == 1,
            "median_cpu_ms": times, "cpu_reduction": 1 - times["combined"] / times["steering"], "samples": samples}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "game"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--combined", type=Path)
    cli.add_argument("--worker", action="store_true")
    args = cli.parse_args()
    if args.worker:
        result = sample(args.source, args.kit, args.game)
    else:
        result = compare({"steering": args.source.resolve(), "combined": args.combined.resolve()},
                         args.kit.resolve(), args.game.resolve())
    print(json.dumps(result, indent=2))
