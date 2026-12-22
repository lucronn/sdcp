"""Verify the distributed notebooks, boxed game pictures, package repeat and ordinary four-game check."""

import json
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "maze-control-clock"),
    str(HERE.parent / "crate-pushing/goal-check"),
]
from verify import digest, fetch, unpack


def check(root):
    from roster import compare_circuits, read_circuit

    from audit import assess, compare, read
    from negative import check as check_unrelated

    pins = read(HERE / "identity.json")
    selection = read(HERE / "selection.json")
    evidence = read(HERE / "evidence.json")
    root.mkdir(parents=True, exist_ok=True)
    tag = selection["tag"]
    package = fetch(root, tag, "practice-source.tar.gz", pins["trial_source"])
    source = root / "source"
    with tarfile.open(package) as tar:
        tar.extractall(source, filter="data")
    book = root / "rebuilt.ipynb"
    subprocess.run(
        [sys.executable, source / "build_submission.py", book], cwd=source, check=True
    )
    assert digest(book) == pins["trial"]
    if selection["promoted"]:
        assert digest(fetch(root, tag, "sdcp-contest.ipynb", pins["trial"])) == digest(
            book
        )
    archive = fetch(root, tag, evidence["name"], evidence["sha256"])
    assert archive.stat().st_size == evidence["bytes"]
    originals = root / "games"
    unpack(archive, originals)
    assert {q.name for q in originals.iterdir() if q.is_dir()} == set(
        evidence["runs"]
    ) | {"pictures"}
    assert (
        len(list((originals / "pictures").glob("*.jpg"))) == evidence["distinct_jpegs"]
    )
    sys.path.insert(0, str(source))
    results = compare(originals)
    assert results == read(HERE / "results.json")
    opening = (
        originals
        / "pictures"
        / (read(HERE / "negative.json")["opening_sha256"] + ".jpg")
    )
    assert check_unrelated(source, opening) == read(HERE / "negative.json")
    if selection["promoted"]:
        assert all(v["qualified"] for v in results.values())
        check_stock = compare_circuits(
            read_circuit(HERE.parent / "flight-briefs/stock", pins["prior"]),
            read_circuit(HERE / "stock", pins["trial"]),
        )
        assert check_stock == read(HERE / "stock.json") and all(
            v["qualifies"] for v in check_stock.values()
        )
        repeat = assess(originals / "package-B", originals / "pictures", "B", "trial")
        assert repeat == results["Mac B"]["trial"]

        def controls(folder):
            return [
                (r["frame"], r["tool"], r["params"])
                for r in map(
                    json.loads, (folder / "turns.jsonl").read_bytes().splitlines()
                )
            ]

        def frames(folder):
            return [
                frame
                for row in read(folder / "pictures.json")
                for frame in row["recent"]
            ]

        first, second = originals / "B-trial", originals / "package-B"
        assert controls(first) == controls(second) and frames(first) == frames(second)
        assert read(HERE / "packaged-repeat.json") == {
            "generators": repeat["generators"],
            "excavations": repeat["excavations"],
            "matching_controls": len(controls(first)),
            "matching_camera_frames": len(frames(first)),
        }
    print(
        {
            k: (v["release"]["generators"], v["trial"]["generators"])
            for k, v in results.items()
        },
        flush=True,
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
