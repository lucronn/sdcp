"""Replay one original Ubuntu puzzle with the Python files and native library Kaggle returned."""

import argparse
import json
import platform
import tarfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from reproduce import HERE, LINUX, READERS, read


def replay(work, case):
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("Run the Kaggle-built x86-64 shared library on native Linux")
    output = work / ("kaggle-" + case)
    output.mkdir()
    player = output / "installed"
    player.mkdir()
    book = work / "kaggle-returned.ipynb"
    hosted = read(HERE / "hosted.json")
    if sha256(book.read_bytes()).hexdigest() != hosted["returned_sha256"]:
        raise ValueError("Different Kaggle notebook")
    emit = run_path(str(work / "rebuilt/installed/notebook_imports.py"))["python_cells"]
    for name, contents in emit(read(book)):
        (player / name).write_bytes(contents)
    native = work / "downloads/kaggle-native-helpers.tar.gz"
    pins = read(HERE / "helpers.json")["helpers"]
    with tarfile.open(native) as archive:
        if sorted(archive.getnames()) != sorted(pins):
            raise ValueError("Unexpected native library in Kaggle archive")
        for name, pin in pins.items():
            contents = archive.extractfile(name).read()
            if sha256(contents).hexdigest() != pin["sha256"]:
                raise ValueError("Different Kaggle binary " + name)
            (player / name).write_bytes(contents)

    originals = read(LINUX / "archives.json")
    fetch = run_path(str(READERS / "records.py"))["require_asset"]
    raw = fetch(
        work / "downloads",
        originals["release"],
        "linux-qualification-" + case + ".tar.gz",
        originals["files"],
    )
    folder = case + "-trial/game"
    with tarfile.open(raw) as archive:
        archive.extractall(
            output,
            members=(m for m in archive if m.name.startswith(folder + "/")),
            filter="data",
        )
    pilot = LINUX.parent
    result = run_path(str(pilot / "trace.py"))["replay"](
        output / folder, output, work / "previous/kit", pilot.parent
    )
    library = player / "fifteen_walk_v1.so"
    mapped = any(
        line.split()[-1] == str(library.resolve()) and "x" in line.split()[1]
        for line in Path("/proc/self/maps").read_text().splitlines()
    )
    original = read(LINUX / "traces.json")[case]

    def choices(trace):
        # The live reader returns a tuple. JSON represents the same ordered cells as a list.
        return [
            {
                **{k: v for k, v in row.items() if k != "comparison_cpu_ms"},
                "board": list(row["board"]),
            }
            for row in trace["comparisons"]
        ]

    if not mapped:
        raise ValueError(
            "The Kaggle puzzle library was absent from the replay's executable mappings"
        )
    if result["matching_decisions"] != 449 or original["matching_decisions"] != 449:
        raise ValueError(
            f"Incomplete replay: {result['matching_decisions']} matching decisions"
        )
    actual_choices, expected_choices = choices(result), choices(original)
    if actual_choices != expected_choices:
        raise ValueError(
            f"Different pictured route choice: {actual_choices!r} != {expected_choices!r}"
        )
    report = {
        "board": read(LINUX / "scores.json")[case]["shuffle"],
        "recorded_notebook": read(LINUX / "selection.json")["notebook"],
        "replayed_notebook": hosted["returned_sha256"],
        "mapped_library": pins[library.name]["sha256"],
        "matching_decisions": result["matching_decisions"],
        "route_comparisons": result["comparisons"],
    }
    out = work / (case + "-hosted-replay.json")
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(
        case, report["matching_decisions"], "matching decisions, Kaggle library mapped"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("case", choices=("known", "fresh-a", "fresh-b"))
    args = parser.parse_args()
    replay(args.work.resolve(), args.case)
