"""Restore and replay the Mac pair, including its original JPEGs and printed score rows."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from PIL import Image, ImageDraw

from road_results import (
    HERE,
    ROLES,
    audit,
    prepare,
    read,
    read_pair,
    save,
    steering,
    unpack_archive,
)
from mac_evidence import pack, restore
from score import cards

ROAD = "corner2"


def printed(folder, output=None, *, reference=None):
    found = {}
    for role in ROLES:
        for row, image in cards(folder / (ROAD + "-" + role)):
            key = row["score_crop"]
            found[key] = image.copy()
    if output is not None:
        sheet = Image.new("RGB", (440, max(len(found), 1) * 64), "#faf8ef")
        draw = ImageDraw.Draw(sheet)
        if not found:
            draw.text(
                (10, 20), "No crash scorecards in either Mac race.", fill="#182824"
            )
        for i, (key, img) in enumerate(sorted(found.items())):
            draw.text((8, i * 64 + 18), key[:14], fill="#182824")
            sheet.paste(img, (154, i * 64 + 8))
        sheet.save(output)
    if reference is not None:
        with Image.open(reference) as sheet:
            for i, (key, img) in enumerate(sorted(found.items())):
                x, y = 154, i * 64 + 8
                if (
                    sheet.crop((x, y, x + img.width, y + img.height)).tobytes()
                    != img.tobytes()
                ):
                    raise ValueError(f"Published Mac score crop differs: {key}")
    return sorted(found)


def verify(archives, source, kit, *, mac=None, study=HERE):
    linux_manifest = read(study / "archives.json")
    ubuntu = linux_manifest[
        "repeat" if ROAD in linux_manifest.get("repeat", {}) else "first"
    ][ROAD]
    target = study / "mac.json"
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        linux = w / "ubuntu"
        unpack_archive(ubuntu, archives / ubuntu["asset"], linux)
        if mac is not None:
            artifact = pack(
                mac,
                linux,
                ubuntu,
                archives
                / (
                    "mac-fractional-health.tar.zst"
                    if study == HERE
                    else f"mac-{study.name}.tar.zst"
                ),
            )
        else:
            artifact = read(target)["archive"]
        native = w / "mac"
        unpack_archive(artifact, archives / artifact["asset"], native)
        storage = restore(native, linux, ubuntu)
        players = w / "players"
        prepare(players, source, kit, study=study)
        audit(native, ROAD, players, study=study)
        labels = {
            **read(study / "score-labels.json"),
            **read(study / "mac-labels.json"),
        }
        score_sheet = study / "mac-scorecards.png"
        keys = printed(
            native,
            output=score_sheet if mac is not None else None,
            reference=score_sheet,
        )
        assert all(k in labels for k in keys)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        row = read_pair(
            native, ROAD, 523103, labels, ("Darwin", "arm64"), list(ROLES), study=study
        )
        across = {
            r: steering(linux / (ROAD + "-" + r), native / (ROAD + "-" + r))
            for r in ROLES
        }
        data = dict(
            archive=artifact,
            ubuntu=ubuntu["sha256"],
            host=read(native / "host.json"),
            storage=storage,
            row=row,
            across_hosts=across,
            score_crops=keys,
        )
        if mac is not None:
            save(target, data)
        elif data != read(target):
            raise ValueError("The original Mac cameras yielded different results")
        print(
            {r: (row[r]["total"], row[r]["crash_frames"]) for r in ROLES},
            row["eligible"],
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("archives", "source", "kit"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--pack-mac", type=Path)
    parser.add_argument("--study", type=Path, default=HERE)
    args = parser.parse_args()
    verify(
        args.archives.resolve(),
        args.source.resolve(),
        args.kit.resolve(),
        mac=args.pack_mac,
        study=args.study.resolve(),
    )
