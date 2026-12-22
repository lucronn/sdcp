"""Download the released inputs, rebuild the two measured trials and verify all eight game records."""

import json
import sys
from pathlib import Path

from build import build
from compare import commands, compare
from referee import PROTOCOL
from referee import check as check_game

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-control-clock"))
from verify import fetch, unpack


def flight_inputs(folder):
    controls = [(r["frame"], r["tool"], r["params"]) for r in commands(folder)]
    photos = [
        frame
        for row in json.loads((folder / "pictures.json").read_bytes())
        for frame in row["recent"]
    ]
    return controls, photos


def check(root):
    root.mkdir(parents=True, exist_ok=True)
    tag = "pictured-mining-controls"
    fetch(root, tag, "sdcp-contest.ipynb", PROTOCOL["previous"])
    parent = fetch(
        root,
        tag,
        "practice-source.tar.gz",
        "036595535184f5dd3f7ea41456747a95e58e6774c402aaad1ba5642d63dd893c",
    )
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=root) as tmp:
        for role in ("trial", "lookahead"):
            build(parent, Path(tmp) / role, role)
    archive = json.loads((HERE / "archive.json").read_bytes())
    raw = fetch(root, "thrust-flight-evidence", archive["name"], archive["sha256"])
    assert raw.stat().st_size == archive["bytes"]
    with TemporaryDirectory(dir=root) as tmp:
        games = Path(tmp)
        unpack(raw, games)
        for name, receipt in archive["games"].items():
            assert (
                len(list((games / name / "pictures").glob("*.jpg")))
                == receipt["distinct_jpegs"]
            )
        data = compare(games)
        assert json.loads(json.dumps(data)) == json.loads(
            (HERE / "results.json").read_bytes()
        )
        if "repeat-B" in archive["games"]:
            second = check_game(
                games,
                "B",
                "lookahead",
                PROTOCOL["lookahead"],
                folder=games / "repeat-B",
            )
            assert second["clean"]
            moves, pictures = flight_inputs(games / "B-lookahead")
            repeated_moves, repeated_pictures = flight_inputs(games / "repeat-B")
            assert {
                "matching_controls": sum(
                    a == b for a, b in zip(moves, repeated_moves, strict=True)
                ),
                "controls": len(moves),
                "matching_pictures": sum(
                    a == b for a, b in zip(pictures, repeated_pictures, strict=True)
                ),
                "pictures": len(pictures),
            } == json.loads((HERE / "repeat.json").read_bytes())
    if (HERE / "stock.json").is_file():
        sys.path.insert(0, str(HERE.parent / "crate-pushing/goal-check"))
        from roster import compare_circuits, read_circuit

        assert compare_circuits(
            read_circuit(HERE.parent / "pictured-mining/stock", PROTOCOL["previous"]),
            read_circuit(HERE / "stock", PROTOCOL["lookahead"]),
        ) == json.loads((HERE / "stock.json").read_bytes())
    selection = json.loads((HERE / "selection.json").read_bytes())
    if selection["promoted"]:
        import subprocess
        import tarfile
        from hashlib import sha256

        release = root / "selected"
        release.mkdir(exist_ok=True)
        notebook = fetch(
            release,
            "thrust-flight-evidence",
            "sdcp-contest.ipynb",
            selection["selected"],
        )
        compiled = fetch(
            release,
            "thrust-flight-evidence",
            "practice-source.tar.gz",
            selection["source_sha256"],
        )
        with TemporaryDirectory(dir=root) as tmp:
            source = Path(tmp)
            with tarfile.open(compiled) as packed:
                packed.extractall(source, filter="data")
            book = source / "rebuilt.ipynb"
            subprocess.run(
                [sys.executable, source / "build_submission.py", book],
                cwd=source,
                check=True,
            )
            assert (
                sha256(book.read_bytes()).digest()
                == sha256(notebook.read_bytes()).digest()
            )
    print(data["selection_thresholds"])


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
