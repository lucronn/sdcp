"""Pack original game cameras, sharing identical photographs across recordings."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
from tempfile import TemporaryDirectory

GAMES = tuple(f"fresh-{course}-{name}" for course in ("e", "f") for name in ("released", "clearance", "held"))
RECEIPTS = ("turns.jsonl", "last-pair.json", "practice.json", "gga_run_details.json", "submission.parquet")
PROFILE_RECEIPTS = ("camera-clock.json", "notebook/agent-timings.jsonl", "decision-timings.jsonl")


def recording_receipts(folder):
    if not (folder / "camera-clock.json").exists():
        return RECEIPTS
    for name in PROFILE_RECEIPTS:
        if not (folder / name).is_file():
            raise ValueError(f"Missing original profile receipt: {folder / name}")
    return RECEIPTS + PROFILE_RECEIPTS


def ordered_pictures(folder, order):
    photos = sorted((folder / "decision-pictures").iterdir())
    if not photos:
        raise ValueError(f"No original pictures in {folder}")
    if order == "digest":
        return photos
    if order != "time":
        raise ValueError(f"Unknown picture order: {order}")

    remaining = {path.name: path for path in photos}
    # A repeated observation has one immutable source file at its original path.
    observed = {}
    previous_frame = -1
    with (folder / "turns.jsonl").open() as turns:
        for line in turns:
            row = json.loads(line)
            frame = row["frame"]
            if type(frame) is not int or frame <= previous_frame:
                raise ValueError(f"Invalid frame order at {frame} in {folder}")
            previous_frame = frame
            name = f"{row['image_sha256']}.jpg"
            if name not in observed:
                if name not in remaining:
                    raise ValueError(f"Frame {frame} is missing picture {name} in {folder}")
                observed[name] = remaining.pop(name)
    if not observed:
        raise ValueError(f"No recorded decisions in {folder}")
    return [*observed.values(), *remaining.values()]


def write_archive(root, output, shared, games, picture_order="digest"):
    names = {}
    count = payload = distinct_bytes = 0
    with output.open("xb") as destination:
        with subprocess.Popen(
            ["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=destination
        ) as compressor:
            with tarfile.open(mode="w|", fileobj=compressor.stdin, format=tarfile.PAX_FORMAT) as archive:
                for game in games:
                    folder = root / game
                    photos = ordered_pictures(folder, picture_order)
                    for path in [*photos, *(folder / name for name in recording_receipts(folder))]:
                        data = path.read_bytes()
                        member = tarfile.TarInfo(path.relative_to(root).as_posix())
                        member.mode = 0o644
                        canonical = None
                        if path.parent.name == "decision-pictures":
                            if (
                                not re.fullmatch(r"[0-9a-f]{64}\.jpg", path.name)
                                or sha256(data).hexdigest() != path.stem
                            ):
                                raise ValueError(f"Invalid camera picture {member.name}")
                            count += 1
                            payload += len(data)
                            canonical = names.get(path.name)
                            if canonical is None:
                                names[path.name] = member.name
                                distinct_bytes += len(data)
                        if shared and canonical is not None:
                            member.type = tarfile.LNKTYPE
                            member.linkname = canonical
                            archive.addfile(member)
                        else:
                            member.size = len(data)
                            archive.addfile(member, BytesIO(data))
            compressor.stdin.close()
            if compressor.wait():
                raise RuntimeError("Camera archive compression failed")
    return {
        "camera_paths": count,
        "unique_pictures": len(names),
        "all_picture_bytes": payload,
        "unique_picture_bytes": distinct_bytes,
        "compressed_bytes": output.stat().st_size,
    }


def pack(root, output, games=GAMES, picture_order="digest"):
    # Build both variants with identical headers, order and zstd settings.
    if (
        not games
        or len(games) != len(set(games))
        or any(not g or Path(g).name != g or g in (".", "..") for g in games)
    ):
        raise ValueError("Expected distinct run directory names")
    with TemporaryDirectory(dir=output.parent) as scratch:
        full = write_archive(root, Path(scratch) / "copies.tar.zst", False, games, picture_order)
        compact = Path(scratch) / "shared.tar.zst"
        deduplicated = write_archive(root, compact, True, games, picture_order)
        assert all(full[k] == deduplicated[k] for k in full if k != "compressed_bytes")
        compact.replace(output)
    return {
        **deduplicated,
        "independent_copies_compressed_bytes": full["compressed_bytes"],
        "compressed_bytes_saved": full["compressed_bytes"] - deduplicated["compressed_bytes"],
    }


def verify_extracted(root, expected, games=GAMES):
    files = {}
    paths = total = unique = 0
    for game in games:
        for path in (root / game / "decision-pictures").iterdir():
            key = sha256(path.read_bytes()).hexdigest()
            assert key == path.stem
            paths += 1
            total += path.stat().st_size
            if key in files:
                assert path.samefile(files[key])
            else:
                files[key] = path
                unique += path.stat().st_size
    assert (paths, len(files), total, unique) == tuple(
        expected[k] for k in ("camera_paths", "unique_pictures", "all_picture_bytes", "unique_picture_bytes")
    )


def compact_originals(root, expected, games=GAMES):
    """Share matching immutable camera files from completed runs on one filesystem."""
    files = {}
    pending = []
    allocated = {}
    for game in games:
        if any(not (root / game / name).is_file() for name in RECEIPTS):
            raise ValueError(f"Incomplete game {game}")
        for path in sorted((root / game / "decision-pictures").iterdir()):
            key = sha256(path.read_bytes()).hexdigest()
            if key != path.stem:
                raise ValueError(f"Damaged camera picture {path.name}")
            stat = path.stat()
            allocated[stat.st_dev, stat.st_ino] = stat.st_blocks * 512
            if key in files and not path.samefile(files[key]):
                pending.append((files[key], path))
            else:
                files[key] = path
    if len(files) != expected["unique_pictures"]:
        raise ValueError("Camera collection differs from the verified archive")
    with TemporaryDirectory(dir=root) as temp:
        link = Path(temp) / "photo"
        for canonical, other in pending:
            os.link(canonical, link)
            os.replace(link, other)
            link.unlink(missing_ok=True)
    verify_extracted(root, expected, games)
    return {
        "newly_shared_paths": len(pending),
        "allocated_camera_bytes_before": sum(allocated.values()),
        "allocated_camera_bytes_after": sum(p.stat().st_blocks * 512 for p in files.values()),
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--games", nargs="+", default=GAMES)
    parser.add_argument(
        "--picture-order", choices=("time", "digest"), default="time",
        help="Store pictures in play order (default), or digest order to reproduce the original archive",
    )
    parser.add_argument(
        "--compact-originals",
        action="store_true",
        help="Hard-link matching JPEGs in the completed run directories",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    result = pack(root, args.archive.resolve(), args.games, args.picture_order)
    if args.compact_originals:
        result["local_camera_storage"] = compact_originals(root, result, args.games)
    print(json.dumps(result, indent=2))
