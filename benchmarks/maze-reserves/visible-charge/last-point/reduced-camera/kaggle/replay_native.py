"""Replay the frozen public game with the six libraries returned by Kaggle."""

from argparse import ArgumentParser
import ctypes
import json
from pathlib import Path
import platform
import re
from runpy import run_path
import sys
import tarfile

from collect import ASSET, HERE, identity, verify_elf

BENCH = HERE.parents[4]
sys.path.insert(0, str(HERE.parent))
from measure import camera, read
from records import require_asset, restore_notebook


def install_readers(returned, released_source, archive_path, destination, helpers):
    destination.mkdir()
    written = set()
    for cell in read(returned)["cells"]:
        head, _, body = "".join(cell["source"]).partition("\n")
        if not head.startswith("%%writefile "):
            continue
        match = re.fullmatch(r"%%writefile ([a-z0-9_]+\.py)", head)
        if not match or match[1] in written:
            raise ValueError(f"Unexpected notebook source cell: {head}")
        name = match[1]
        payload = body.encode()
        if payload != (released_source / name).read_bytes():
            raise ValueError(f"Code from the saved notebook differs from the selected release: {name}")
        (destination / name).write_bytes(payload)
        written.add(name)
    if "agent.py" not in written or "jpeg_rows.py" not in written:
        raise ValueError("Missing contest entry or JPEG reader")
    with tarfile.open(archive_path) as archive:
        if sorted(archive.getnames()) != sorted(helpers):
            raise ValueError("Shared objects differ from the private save's output manifest")
        for member in archive:
            if not member.isfile() or member.size != helpers[member.name]["bytes"]:
                raise ValueError(f"Unexpected archived file: {member.name}")
            data = archive.extractfile(member).read()
            verify_elf(data, member.name)
            if identity(data) != helpers[member.name]:
                raise ValueError(f"Shared object digest differs: {member.name}")
            (destination / member.name).write_bytes(data)
    return sorted(written)


def game_library_maps(source, helpers, decoder):
    mapped = {}
    address = ctypes.cast(decoder, ctypes.c_void_p).value
    decoder_found = False
    for line in Path("/proc/self/maps").read_text().splitlines():
        cols = line.split(maxsplit=5)
        if len(cols) != 6 or not cols[5].startswith("/"):
            continue
        path = Path(cols[5])
        if path.name in helpers:
            if path != source / path.name:
                raise ValueError(f"Game loaded {path.name} outside the verified installation")
            mapped[path.name] = helpers[path.name]["sha256"]
            if path.name == "jpeg_rows_v1.so" and "x" in cols[1]:
                start, end = (int(v, 16) for v in cols[0].split("-"))
                decoder_found |= address is not None and start <= address < end
    if not decoder_found:
        raise ValueError("The active JPEG function is outside the saved library's executable mapping")
    return dict(sorted(mapped.items()))


def run(work, cache):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("The returned Kaggle libraries require Linux x86-64")
    work.mkdir(parents=True)
    cache.mkdir(parents=True, exist_ok=True)
    entry = read(HERE.parent / "candidate.json")
    package = read(HERE.parent / "package.json")
    hosted = read(HERE / "hosted.json")
    native = read(HERE / "readers.json")
    if (native["release"] != entry["release"] or native["returned_notebook"] != hosted["returned_sha256"]
            or native["version"] != hosted["version"] or package["notebook"] != hosted["release_notebook"]
            or sorted(native["helpers"]) != sorted(package["native_helpers"])
            or sorted(hosted["compiled_helpers_in_output"]) != sorted(native["helpers"])):
        raise ValueError("Notebook version or helper inventory differs across the published receipts")

    staged = work / "release"
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](staged, notebook_release=entry)
    returned = work / "returned.ipynb"
    restore_notebook(staged / "sdcp-contest.ipynb", hosted, returned)
    source = work / "from-kaggle"
    archive = require_asset(cache, entry["release"], ASSET, native["asset"])
    modules = install_readers(returned, staged / "source", archive, source, native["helpers"])
    if identity((source / "agent.py").read_bytes())["sha256"] != package["agent"]:
        raise ValueError("Wrong contest agent module")

    selected_camera, inputs = camera("nov12", cache, work)
    prior = require_asset(cache, entry["release"], "ubuntu-replay-evidence.tar.gz",
                          read(HERE.parent / "replay-archives.json"))
    control = work / "reference"
    control.mkdir()
    with tarfile.open(prior) as tar:
        record = tar.extractfile("ubuntu-nov12/round-1/tile/states.json.gz")
        (control / "states.json.gz").write_bytes(record.read())
    played = work / "played"
    trace = run_path(str(HERE.parent / "trace.py"))["trace"]
    actual = trace(source, staged / "kit", selected_camera, returned, control, work / "reads.json", replay_output=played)
    expected = read(HERE.parent / "tile-reads.json")
    for key in ("calls", "bytes", "exact_tiles", "total_rgb_bytes"):
        if actual[key] != expected[key]:
            raise ValueError(f"Saved reader differs from the selected release for {key}")
    result = read(played / "run.json")
    if (result["frames"] != 999 or result["matches_recorded_actions"] != 999 or result["pictured_peak"] != 192
            or actual["calls"]["_maze_tile"] != 94 or actual["calls"]["read_rgb_source"] != 58):
        raise ValueError("The frozen camera differs from its registered thresholds")
    import jpeg_rows
    active = game_library_maps(source, native["helpers"], jpeg_rows._decoder())
    for name, receipt in native["helpers"].items():
        path = source / name
        if identity(path.read_bytes()) != receipt:
            raise ValueError(f"Helper changed during replay: {name}")
        ctypes.CDLL(str(path))
    report = {"system": platform.platform(), "machine": platform.machine(), "python": platform.python_version(),
              "private_version": hosted["version"], "returned_notebook": hosted["returned_sha256"],
              "agent": result["agent"], "source_modules": len(modules), "input_camera": inputs,
              "decisions": result["frames"], "matching_issued_moves": result["matches_recorded_actions"],
              "matched_complete_visual_and_action_states": result["frames"], "last_frame": result["last_frame"],
              "pictured_peak": result["pictured_peak"], "reduced_reader_frames": result["used_reduced"],
              "successful_reads": actual["calls"], "matching_tile_images": len(actual["exact_tiles"]),
              "first_tile": actual["exact_tiles"][0], "mapped_during_play": active,
              "loadable_libraries": sorted(native["helpers"]), "passed": True}
    (work / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    run(args.work.resolve(), args.cache.resolve())
