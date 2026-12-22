"""Rebuild both notebooks and replay each of the six original games through its own player."""

import argparse
import json
import runpy
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
GAMES = tuple(f"{role}-{board}" for board in "abc" for role in ("release", "trial"))


def compare(sdk, release):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    materialize = runpy.run_path(str(BENCH / "card-pairs/picture-reuse/measure.py"))[
        "materialize"
    ]
    results = {}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for role, notebook in [("release", release), ("trial", HERE / "trial.ipynb")]:
            materialize(notebook, pins[role], root / role)
        for name in GAMES:
            game = root / name
            with tarfile.open(HERE / name / "game.tar.gz") as archive:
                archive.extractall(game, filter="data")
            module = root / name.split("-")[0]
            subprocess.run(
                [sys.executable, __file__, "--worker", game, sdk, module], check=True
            )
            result = json.loads((game / "replayed.json").read_bytes())
            assert result["frames"] == 299
            results[name] = result
    return results


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        game, sdk, module = map(Path, sys.argv[2:])
        # The shared worker checks JPEG hashes and every tool name and parameter.
        worker = runpy.run_path(str(BENCH / "card-pairs/picture-reuse/measure.py"))[
            "one_game"
        ]
        measurement = worker(game, sdk, module)
        result = {k: measurement[k] for k in ("frames", "actions_sha256")}
        (game / "replayed.json").write_text(json.dumps(result) + "\n")
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("sdk", type=Path)
        cli.add_argument("release", type=Path)
        cli.add_argument("--record", action="store_true")
        args = cli.parse_args()
        results = compare(args.sdk.resolve(), args.release.resolve())
        report = HERE / "replays.json"
        if args.record:
            report.write_text(json.dumps(results, indent=2) + "\n")
        else:
            assert results == json.loads(report.read_bytes())
        print(
            "Matched all",
            sum(row["frames"] for row in results.values()),
            "recorded decisions.",
        )
