"""Compare registered camera paths with the new native captures, including partial matches."""

import json
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from expected_paths import HERE, fingerprint, read, unpack_archive
from portable_results import parsed, steering
from probe_results import timeline


def photo_comparison(a, b, tick):
    images = []
    for race in (a, b):
        frames = timeline(parsed(race, "packets.jsonl"))
        with Image.open(race / "pictures" / (frames[tick] + ".jpg")) as frame:
            images.append(frame.convert("RGB"))
    assert images[0].size == images[1].size
    width, height = images[0].size
    delta = ImageChops.difference(*images)
    red, green, blue = delta.split()
    changed = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    return {
        "frame": tick,
        "pixels": width * height,
        "changed_pixels": width * height - changed.histogram()[0],
        "largest_channel_difference": max(high for low, high in delta.getextrema()),
    }


def compare(current_assets, previous_assets, scratch):
    report = read(HERE / "results.json")
    expected = read(HERE / "expected-paths.json")
    current = read(HERE / "archives.json")["groups"]
    previous = read(HERE.parent / "sideways-before-up/archives.json")["groups"]
    probes = read(HERE.parent / "shorter-sideways-turns/archives.json")
    out = {}
    for road, row in report["roads"].items():
        registration = expected[road]
        actual = row["predicted_path"]["actual"]
        known = registration["fingerprint"]
        assert (known["pictures"], known["controls"]) == (
            actual["pictures"],
            actual["controls"],
        )
        item = {
            "pictures_matched": known["pictures"],
            "replies_matched": known["controls"],
        }
        if (known["camera"], known["program"]) != (actual["camera"], actual["program"]):
            candidates = [
                (entry, role, assets)
                for groups, role, assets in (
                    (probes, "player", current_assets),
                    (previous, "trial", previous_assets),
                )
                for group in groups.values()
                for entry in group.values()
                if entry["sha256"] == registration["source_sha256"]
                and entry["asset"] == registration["source_asset"]
            ]
            [(reference, role, assets)] = candidates
            entry = current[row["selected"]][road]
            with TemporaryDirectory(dir=scratch) as tmp:
                old, new = [Path(tmp) / n for n in ("reference", "measured")]
                unpack_archive(reference, assets / reference["asset"], old)
                unpack_archive(entry, current_assets / entry["asset"], new)
                a, b = old / (road + "-" + role), new / (road + "-trial")
                assert fingerprint(a) == known and fingerprint(b) == actual
                diffs = steering(a, b)
                item["pictures_matched"] -= diffs["differing_pictures"]
                item["replies_matched"] -= diffs["differing_requests"]
                item["difference"] = diffs
                first = diffs["first_different_picture"]
                if first is not None:
                    item["first_picture"] = photo_comparison(a, b, first)
        out[road] = item
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("current_assets", "previous_assets", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = compare(a.current_assets, a.previous_assets, a.scratch)
    output = HERE / "route-matches.json"
    if a.check:
        assert read(output) == result
    else:
        output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
