"""Restore the verified memory reader and its tests in the current paddle-aware contestant."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged

MEMORY_FILES = ("flash_sequence.py", "button_print.py")
MEMORY_TESTS = ("test_observed_pattern.py", "test_menu_pattern.py", "test_printed_button.py",
                "test_painted_interior.py", "test_memory_configuration.py", "test_registered_samples.py",
                "test_visible_response.py")


def merge(parent, memory, target):
    pins = json.loads((HERE / "parents.json").read_bytes())
    for path, role in ((parent, "selected"), (memory, "memory")):
        if sha256(path.read_bytes()).hexdigest() != pins[role]["source"]:
            raise ValueError(f"Source archive differs from the pinned {role} release")
    with tarfile.open(parent) as archive:
        archive.extractall(target, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "menu.patch"], cwd=target, check=True)
    with tarfile.open(memory) as archive:
        for name in (*MEMORY_FILES, *("tests/" + f for f in MEMORY_TESTS)):
            content = archive.extractfile(name).read()
            (target / name).write_bytes(content)
    return pins["selected"]


def build(parent, memory, kit, output):
    output.mkdir()
    staged = output / "staged"
    parent_pin = merge(parent, memory, staged)
    trial = json.loads((HERE / "candidate.json").read_bytes())
    return pack_staged(staged, kit, output, parent_pin, trial)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent_source", "memory_source", "organizer_kit", "fresh_output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(build(args.parent_source.resolve(), args.memory_source.resolve(), args.organizer_kit.resolve(),
                args.fresh_output.resolve()))
