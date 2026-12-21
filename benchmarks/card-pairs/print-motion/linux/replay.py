"""Replay every recorded Linux decision through the same downloaded notebook."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from play import BENCH, HERE, ORDER, read


def extract_notebook(notebook, dest, expected):
    assert sha256(notebook.read_bytes()).hexdigest() == expected
    dest.mkdir()
    cells = read(notebook)["cells"]
    for c in cells:
        first, _, source = "".join(c["source"]).partition("\n")
        if first.startswith("%%writefile "):
            name = first.split()[1]
            assert Path(name).name == name
            (dest / name).write_text(source)
    (native,) = [c for c in cells if c["id"] == "native-helpers"]
    code = "".join(native["source"]) + "\nassert all(results.values())"
    subprocess.run([sys.executable, "-c", code], cwd=dest, check=True)


def compare(captures, sdk, books):
    from score import sources
    from audit import assemble

    pins = read(HERE.parent / "frozen.json")
    outcomes = {}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for role, book in books.items():
            extract_notebook(book, work / role, pins[role])
        for name in ORDER:
            with TemporaryDirectory(dir=work) as trial:
                game = Path(trial)
                archive = game / "full.tar"
                assemble(*sources(captures, name), archive)
                with tarfile.open(archive) as tar:
                    tar.extractall(game, filter="data")
                subprocess.run(
                    [
                        sys.executable,
                        __file__,
                        "--worker",
                        str(game),
                        str(sdk),
                        str(work / name.split("-")[0]),
                    ],
                    check=True,
                )
                outcomes[name] = read(game / "own-replay.json")
    return outcomes


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        game, sdk, module = map(Path, sys.argv[2:])
        worker = runpy.run_path(str(BENCH / "animated-number-merge/benchmark.py"))[
            "worker"
        ]
        (game / "own-replay.json").write_text(
            json.dumps(worker(game, sdk, module, None, True), indent=2) + "\n"
        )
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        for name in ("captures", "sdk", "previous", "current"):
            cli.add_argument(name, type=Path)
        cli.add_argument("--record", action="store_true")
        args = cli.parse_args()
        result = compare(
            args.captures.resolve(),
            args.sdk.resolve(),
            {"parent": args.previous.resolve(), "trial": args.current.resolve()},
        )
        report = HERE / "replays.json"
        if args.record:
            report.write_text(json.dumps(result, indent=2) + "\n")
        else:
            assert read(report) == result
        print(result)
