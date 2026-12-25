"""Compare the released and experimental readers on the original menu cameras."""

from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image, JpegImagePlugin

HERE = Path(__file__).resolve().parent
SHORT = HERE.parents[1]
OPTICS = SHORT.parents[1]
OPENING = SHORT / "ubuntu-opening.jpg"


def read(path):
    return json.loads(path.read_bytes())


def cameras():
    yield OPENING.read_bytes(), "Amber Coast Mode"
    with ZipFile(OPTICS / "fresh-pictures.zip") as photos:
        for case in read(OPTICS / "fresh-panel.json")["cases"]:
            jpeg = photos.read(case["camera"] + ".jpg")
            assert sha256(jpeg).hexdigest() == case["camera"]
            yield jpeg, case["requested"]


def panel():
    import agent
    import button_print
    import jpeg_rows
    import menu_readback

    assert menu_readback.prepare_readers()
    results = []
    for jpeg, name in cameras():
        with Image.open(BytesIO(jpeg)) as image:
            size = image.size
        row = dict(
            camera=sha256(jpeg).hexdigest(),
            size=size,
            requested=name,
            crops=[],
            native_calls=[],
            full_loads=0,
        )
        inspect = button_print.inspect_label
        load = JpegImagePlugin.JpegImageFile.load
        native = getattr(jpeg_rows, "read_regions", None)
        original = button_print.locate_printed_button

        def capture(gray):
            row["crops"].append(
                dict(size=gray.size, sha256=sha256(gray.tobytes()).hexdigest())
            )
            return inspect(gray)

        def materialize(image, *args, **kwargs):
            if image.size == size and image.tile:
                row["full_loads"] += 1
            return load(image, *args, **kwargs)

        def fetch(data, w, h, boxes):
            regions = native(data, w, h, boxes)
            row["native_calls"].append(dict(boxes=boxes, used=regions is not None))
            return regions

        def scan(*args):
            # Count materialization only after the original thumbnail found the faces.
            with ExitStack() as changes:
                changes.enter_context(
                    patch.object(JpegImagePlugin.JpegImageFile, "load", materialize)
                )
                changes.enter_context(
                    patch.object(button_print, "inspect_label", capture)
                )
                if native is not None:
                    changes.enter_context(
                        patch.object(jpeg_rows, "read_regions", fetch)
                    )
                return original(*args)

        with patch.object(button_print, "locate_printed_button", scan):
            point = agent.pictured_mode_start(jpeg, name)
        row["point"] = point
        results.append(row)
    return results


def cold_opening():
    import agent
    import menu_readback

    jpeg = OPENING.read_bytes()
    assert menu_readback.prepare_readers()
    start = perf_counter_ns()
    point = agent.pictured_mode_start(jpeg, "Amber Coast Mode")
    return dict(ms=(perf_counter_ns() - start) / 1e6, point=point)


def crop_timing():
    import agent
    import button_print
    import jpeg_rows

    jpeg = OPENING.read_bytes()
    small = agent.game_thumbnail(jpeg, 320)
    faces = button_print.button_faces(small, agent.component_boxes)

    def full():
        patches = []
        with Image.open(BytesIO(jpeg)) as source:
            sx, sy = source.width / small.width, source.height / small.height
            for left, top, right, bottom in faces:
                w, h = right - left, bottom - top
                box = (
                    round((left + w * 0.08) * sx),
                    round((top + h * 0.18) * sy),
                    round((right - w * 0.08) * sx),
                    round((bottom - h * 0.18) * sy),
                )
                patches.append(source.crop(box).convert("L"))
        return patches

    assert jpeg_rows._decoder().regions is not None
    times = []
    methods = {
        "previous": full,
        "trial": lambda: list(button_print.label_regions(jpeg, small.size, faces)),
    }
    for i in range(40):
        pair = {}
        outputs = {}
        for role in tuple(methods) if i % 2 == 0 else tuple(reversed(methods)):
            start = perf_counter_ns()
            crops = methods[role]()
            pair[role] = (perf_counter_ns() - start) / 1e6
            outputs[role] = [(p.size, p.tobytes()) for p in crops]
        assert outputs["previous"] == outputs["trial"]
        times.append(pair)
    return times


def compare(previous, trial, kit, output):
    packages = {"previous": previous, "trial": trial}
    for role, pack in packages.items():
        source = pack / ("installed" if (pack / "installed").is_dir() else "source")
        book = pack / "sdcp-contest.ipynb"
        pin = read((HERE if role == "trial" else HERE.parent) / "candidate.json")
        assert sha256(book.read_bytes()).hexdigest() == pin["notebook"]
        cells = {c["id"]: "".join(c["source"]) for c in read(book)["cells"]}
        for cell in cells.values():
            if cell.startswith("%%writefile "):
                head, _, body = cell.partition("\n")
                assert (source / head.split()[1]).read_text() == body
        if not (source / "jpeg_rows_v1.so").is_file():
            subprocess.run(
                [sys.executable, "-c", cells["native-helpers"]], cwd=source, check=True
            )
        packages[role] = source

    def child(role, action):
        source = packages[role]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(source), str(kit))))
        run = subprocess.run(
            [sys.executable, __file__, action],
            cwd=source,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(run.stdout)

    panels = {role: child(role, "panel") for role in packages}
    known = [
        row["trial"]["point"] for row in read(OPTICS / "fresh-panel.json")["cases"]
    ]
    expected = [[0.4328125, 0.35096153846153844], *known]
    for before, after, point in zip(
        panels["previous"], panels["trial"], expected, strict=True
    ):
        assert (
            before["camera"] == after["camera"]
            and before["point"] == after["point"] == point
        )
        assert before["crops"] and before["crops"] == after["crops"]
        assert before["full_loads"] == 1 and after["full_loads"] == 0
        (call,) = after["native_calls"]
        assert call["used"] and len(call["boxes"]) == len(before["crops"])
    stage = child("trial", "stage")
    full = []
    for i in range(8):
        pair = {
            role: child(role, "opening")
            for role in (("previous", "trial") if i % 2 == 0 else ("trial", "previous"))
        }
        assert pair["previous"]["point"] == pair["trial"]["point"] == expected[0]
        full.append(pair)
    crop_ms = {role: median(p[role] for p in stage) for role in packages}
    opening_ms = {role: median(p[role]["ms"] for p in full) for role in packages}
    opening = panels["trial"][0]
    pixels = sum(r["size"][0] * r["size"][1] for r in opening["crops"])
    baseline = opening["size"][0] * opening["size"][1]
    result = dict(
        platform=platform.platform(),
        menu_cameras=len(expected),
        crops=sum(len(r["crops"]) for r in panels["trial"]),
        pixels=dict(previous=baseline, trial=pixels),
        crop_ms=crop_ms,
        crop_gain=1 - crop_ms["trial"] / crop_ms["previous"],
        opening_ms=opening_ms,
        crop_pairs=stage,
        opening_pairs=full,
        panels=panels,
    )
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        {
            k: v
            for k, v in result.items()
            if k not in ("panels", "crop_pairs", "opening_pairs")
        },
        flush=True,
    )


if __name__ == "__main__":
    methods = {"panel": panel, "stage": crop_timing, "opening": cold_opening}
    if len(sys.argv) == 2 and sys.argv[1] in methods:
        print(json.dumps(methods[sys.argv[1]]()))
    else:
        compare(*(Path(a).resolve() for a in sys.argv[1:]))
