"""Compare complete competition decisions on the three original card games."""

import argparse
import json
import platform
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1] / "animated-number-merge" / "benchmark.py"
GAMES = ("deck-known-final", "deck-fresh-final", "smaller-candidate")
BOOKS = {
    "installed": "08cda41210b6490bb6d80546107b4bc1a647b87cca9047d410b8e75428a21e5a",
    "candidate": "d28b06135b601c52fc41d5b766cfee0c65908f29ea0d4f5ed7ba62cd706c2156",
}


def materialize(notebook, expected, directory):
    data = notebook.read_bytes()
    assert sha256(data).hexdigest() == expected
    directory.mkdir()
    for cell in json.loads(data)["cells"]:
        source = "".join(cell["source"])
        magic, _, body = source.partition("\n")
        if magic.startswith("%%writefile "):
            name = magic.split()[1]
            assert Path(name).name == name
            (directory / name).write_text(body)
        if cell["id"] == "native-helpers":
            subprocess.run(
                [sys.executable, "-c", source + "\nassert all(results.values())"],
                cwd=directory, check=True, stdout=sys.stderr,
            )


def one_game(run, sdk, module):
    import runpy

    sys.path.insert(0, str(sdk))
    from gga import protocol

    observation = protocol.Observation

    def packet_with_separate_buffer(**args):
        args["image"] = memoryview(args["image"]).tobytes()
        return observation(**args)

    # The replay loader interns JPEG files. The real gateway delivers a new
    # buffer per request. Copy outside the timed step to match that boundary.
    protocol.Observation = packet_with_separate_buffer
    return runpy.run_path(str(WORKER))["worker"](run, sdk, module, 0)


def compare(args):
    report = {"books": BOOKS, "host": platform.platform(), "python": platform.python_version(), "games": {}}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for role, digest in BOOKS.items():
            materialize(getattr(args, role), digest, root / role)
        for name in GAMES:
            run = args.runs / name
            rows = [json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()]
            assert len(rows) == 299 and [r["frame"] for r in rows] == list(range(4, 1200, 4))
            assert json.loads((run / "practice.json").read_bytes())["notebook_sha256"] == BOOKS["installed"]
            repeated = sum(a["image_sha256"] == b["image_sha256"] for a, b in zip(rows, rows[1:]))
            pairs = []
            controls = set()
            for i in range(5):
                pair = {}
                for role in (list(BOOKS) if i % 2 == 0 else list(reversed(BOOKS))):
                    data = subprocess.check_output([
                        sys.executable, __file__, "--one", str(run), str(args.sdk), str(root / role)
                    ])
                    result = json.loads(data)
                    assert result["frames"] == len(rows)
                    controls.add(result["actions_sha256"])
                    pair[role] = result["cpu_ms"]
                pairs.append(pair)
            assert len(controls) == 1
            report["games"][name] = {
                "turns": len(rows), "consecutive_repeats": repeated, "controls_sha256": controls.pop(),
                "turns_sha256": sha256((run / "turns.jsonl").read_bytes()).hexdigest(),
                "paired_cpu_ms": pairs,
                "median_paired_saving": median(1 - p["candidate"] / p["installed"] for p in pairs),
            }
            print(name, file=sys.stderr, flush=True)
    return report


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--one":
        result = one_game(*(Path(x).resolve() for x in sys.argv[2:]))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        for key in ("runs", "sdk", "installed", "candidate"):
            cli.add_argument(key, type=lambda s: Path(s).resolve())
        result = compare(cli.parse_args())
    print(json.dumps(result, indent=2))
