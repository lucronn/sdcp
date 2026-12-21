"""Replay the selected public download on the first full recordings of both fresh courses."""

from argparse import ArgumentParser, Namespace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from replay_notebook import digest, replay

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCHMARKS = STUDY.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def download(url, path, expected):
    deadline = time.monotonic() + 240
    while True:
        try:
            with urlopen(
                Request(url, headers={"User-Agent": "SDCP race release check"}),
                timeout=30,
            ) as response:
                data = response.read()
            break
        except (OSError, HTTPError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(5)
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Published {path.name} differs from the selected bytes")
    path.write_bytes(data)


def check(output):
    folder = STUDY / "fresh-races"
    selection = read(folder / "selection.json")
    frozen = read(STUDY / "frozen.json")
    parent = read(BENCHMARKS / "numbered-tiles/exact-cell-reads/frozen.json")
    assert selection["parent"] == frozen["parent"] == parent["candidate"]
    assert selection["candidate"] == frozen["candidate"]
    if selection["selected"]:
        notebook = frozen["candidate"]
        source = frozen["source"]
        tag = "bounded-racing-car-search"
    else:
        notebook = parent["candidate"]
        source = parent["source"]
        tag = "identical-puzzle-tiles"
    assert selection["after"] == notebook
    original = folder / "races.tar.xz"
    assert digest(original) == selection["original_races"]
    base = "https://github.com/lucronn/sdcp/releases/download/" + tag + "/"
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        book = tmp / "sdcp-contest.ipynb"
        sources = tmp / "practice-source.tar.gz"
        download(base + book.name, book, notebook)
        download(base + sources.name, sources, source)
        inspected = tmp / "source"
        with tarfile.open(sources) as bundle:
            bundle.extractall(inspected, filter="data")
        rebuilt = tmp / "rebuilt.ipynb"
        subprocess.run(
            [sys.executable, inspected / "build_submission.py", rebuilt],
            cwd=inspected,
            check=True,
        )
        assert rebuilt.read_bytes() == book.read_bytes()
        same = replay(
            Namespace(
                kit=None, notebook=book, source=sources, archive=original, output=output
            )
        )
    report = read(output / "relay.json")
    assert report["os"] == "Linux"
    assert set(report["games"]) == {
        f"{course}-{role}" for course in ("A", "B") for role in ("parent", "candidate")
    }
    live = read(folder / "results.json")["courses"]
    for name, r in report["games"].items():
        course, role = name.split("-")
        assert (
            r["seed"] == live[course][role]["seed"]
            and r["replies"] == live[course][role]["steps"]
        )
        assert (
            r["original_notebook"] == frozen[role]
            and r["installed_agent_sha256"]
            == (frozen if selection["selected"] else parent)["agent"]
        )
        assert len(r["helpers"]) == 6
    complete = all(r["replies"] == 299 for r in report["games"].values())
    result = dict(
        tag=tag,
        notebook=notebook,
        source=source,
        archive=report["archive"],
        raw="relay.json",
        recorded=sum(r["replies"] for r in report["games"].values()),
        exact=sum(r["exact"] for r in report["games"].values()),
        all_scheduled=complete,
        exact_on_all=complete and same,
    )
    (output / "outcome.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    # An actual replay difference is a benchmark outcome. Missing evidence still raises.


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    check(cli.parse_args().output.resolve())
