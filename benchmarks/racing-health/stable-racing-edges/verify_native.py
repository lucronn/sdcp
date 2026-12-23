"""Rebuild the notebooks and independently score every original and repeated game from release assets."""

import sys
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from verify_archives import verifier, replay
from restore_descent import audit_pair
from native_results import one, read, summarize


def verify(assets, kit, output):
    files = read(
        HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    for name, expected in files.items():
        with (kit / name).open("rb") as f:
            assert file_digest(f, "sha256").hexdigest() == expected
    manifest = read(HERE / "archives.json")
    schedule = read(HERE / "courses.json")["primary"]
    assert set(manifest["groups"]["roads"]) == set(schedule)
    assert set(manifest["groups"].get("repeat", {})) == set(read(HERE / "repeats.json"))
    package = {"package": manifest["package"], "groups": {}}
    verifier.restore_archives(assets, output, package)
    candidate = replay(assets, output, kit, package, study=HERE)
    rows = {}
    seen = set()
    labels = read(HERE / "score-labels.json")
    for index, (name, seed) in enumerate(schedule.items()):
        with TemporaryDirectory(dir=output) as tmp:
            root = Path(tmp) / "recordings"
            groups = {
                g: {name: d[name]} for g, d in manifest["groups"].items() if name in d
            }
            verifier.restore_archives(assets, root, {"package": {}, "groups": groups})
            for group in groups:
                audit_pair(root / group / name, name, candidate.parent, kit, HERE)
            rows[name], used = one(root, name, seed, index, labels, candidate, kit)
            seen.update(used)
        print("Verified", name, flush=True)
    assert seen == set(labels)
    assert summarize(rows) == read(HERE / "native.json")
    print(
        "Verified",
        len(files),
        "organizer files, two rebuilt notebooks and",
        sum(map(len, manifest["groups"].values())),
        "native race pairs.",
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("assets", "kit", "output"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    verify(a.assets.resolve(), a.kit.resolve(), a.output.resolve())
