"""Rebuild the trial and reproduce a complete paired measurement from the published games."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

from earlier import originals
from inspect_game import HERE, inspect, read
from ubuntu_maze import prepare


def restore(cache, name, reader, kit_archive=None):
    cache.mkdir(parents=True, exist_ok=True)
    if name == "September":
        key = "n"
        published = read(HERE / "september.json")
        reference = {field: published["control_" + field] for field in ("archive", "bytes", "sha256")}
        control_tag = "maze-side-passage"
    else:
        key, reference = originals()[name]
        published = read(HERE / "outcomes.json")[name]
        control_tag = "first-person-maze-practice"
    fetch = runpy.run_path(str(HERE.parents[1]/"flight-closing/verify.py"))["fetch"]
    old = fetch(cache, control_tag, reference["archive"], reference["sha256"])
    new = fetch(cache, "maze-side-passage", published["archive"], published["sha256"])
    if old.stat().st_size != reference["bytes"] or new.stat().st_size != published["bytes"]:
        raise ValueError("Published game size differs from the original")
    with TemporaryDirectory(dir=cache) as scratch:
        work = Path(scratch)
        source, _, notebook = prepare(work/"build", HERE.name, local_archive=kit_archive)
        folders = []
        for archive, label in ((old,"release"), (new,"trial")):
            folder = work/label
            folder.mkdir()
            items = [f"cameras/{key}"]
            if label == "trial":
                items.append(f"cameras/{key}-route.json")
            subprocess.run(["tar","-xf",archive,"-C",folder,*items],check=True)
            folders.append(folder/"cameras"/key)
        actual = inspect(source, notebook, *folders, reader)
    expected = {k:published[k] for k in actual}
    for role in ("baseline","trial"):
        # OCR engines can disagree on spaces in the replay prompt. Both game clocks stay exact.
        expected[role]["card"].pop("printed_lines")
        actual[role]["card"].pop("printed_lines")
    # The in-memory tuples for intervals and controls serialize as arrays in the public measurement.
    if json.loads(json.dumps(actual, allow_nan=False)) != expected:
        raise ValueError("The restored clocks, controls, route or optical observations disagree")
    print(f"{name}: reproduced {actual['original_moves_reproduced']} moves and {len(actual['side_pulses'])} lateral pulses.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache",type=lambda p:Path(p).resolve())
    cli.add_argument("course",choices=(*originals(), "September"))
    cli.add_argument("--reader",type=lambda p:Path(p).resolve(),default=HERE/"read_card_tesseract.py")
    cli.add_argument("--kit-archive",type=lambda p:Path(p).resolve(),
                     help="Reuse the downloaded organizer source archive after its files are checked")
    a = cli.parse_args()
    restore(a.cache,a.course,a.reader,a.kit_archive)
