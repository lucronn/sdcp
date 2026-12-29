"""Measure color agreement on the camera pictures, independently of the player."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
from statistics import median

from PIL import Image


def sample(folder, first):
    last = run_path(str(Path(__file__).resolve().parent.parent / "passes/last_move.py"))
    measured = last["measure"](folder, first["box"])
    assert measured == first
    with Image.open(folder / "pictures" / (first["source"] + ".jpg")) as source:
        source.draft("RGB", (512, 320))
        image = source.convert("RGB").resize((512, 320), Image.Resampling.BILINEAR)
    x, y, width, height = first["box"]
    seen = {tuple(item["point"]) for item in first["samples"]}
    assert len(seen) == 16 and min(width, height) >= 8 * 29
    weak, = [item for item in first["samples"] if not item["accepted"]]
    assert weak["dark"] and 32 <= weak["contrast"] == 49 < first["minimum"] == 58
    more = []

    def distance(pixel, other):
        return max(abs(c - d) for c, d in zip(pixel, other))

    for a, b in ((.27, .11), (.11, .27)):
        for dx in (-a, a):
            for dy in (-b, b):
                point = int(x + (7.5 + dx) * width / 8), int(y + (1.5 + dy) * height / 8)
                assert point not in seen
                seen.add(point)
                color = image.getpixel(point)
                contrast = distance(color, first["background"])
                dot = distance(color, first["marker"])
                assert max(color) < 105 and max(color) - min(color) < 54
                assert min(contrast, dot) >= first["minimum"]
                more.append(dict(point=list(point), rgb=list(color), contrast=contrast, marker_distance=dot))
    return dict(image=first["source"], frame=first["frame"], box=first["box"], center=first["center"],
                first_accepted=15, weak=weak, extra=more, distinct=len(seen))


def misses(report, render):
    """Inspect both stalled games using the grid boxes observed during replay."""
    # Zero-based game number, packet frame, then the reader's last good grid.
    recorded = ((6, 168, (76, 28, 258, 258)), (15, 196, (136, 90, 257, 258)))
    assert [i for i, game in enumerate(report["report"]["games"]) if game["end"] == "stalled"] == [6, 15]
    found = []
    for game_id, frame, box in recorded:
        game = report["games"][game_id]
        turn = game["history"][frame // 4 - 1]
        assert turn["frame"] == frame and turn["reply"] == ["skip", {}]
        assert turn["position"][turn["marker"]] == "B"
        blob = render(game["layout"], turn["position"], turn["marker"])
        assert sha256(blob).hexdigest() == turn["image"]
        with Image.open(BytesIO(blob)) as source:
            assert source.size == (512, 416)
            image = source.convert("RGB")
        x, y, w, h = box

        def pixel(index, dx, dy):
            row, col = divmod(index, 8)
            point = int(x + (col + .5 + dx) * w / 8), int(y + (row + .5 + dy) * h / 8)
            return image.getpixel(point)

        field = [pixel(i, dx, dy) for i in range(64) for dx in (-.36, .36) for dy in (-.36, .36)]
        surface = [median(channel) for channel in zip(*field)]
        center = pixel(turn["marker"], 0, 0)
        weak = []
        for a, b in ((.24, .17), (.29, .205)):
            for dx, dy in ((-a, 0), (a, 0), (0, -a), (0, a), (-b, -b), (-b, b), (b, -b), (b, b)):
                rgb = pixel(turn["marker"], dx, dy)
                for reference in (surface, center):
                    assert max(abs(p - q) for p, q in zip(rgb, reference)) >= 58
                assert max(rgb) < 105
                if max(rgb) - min(rgb) >= 54:
                    weak.append(list(rgb))
        assert len(weak) > 1
        found.append(dict(game=game_id + 1, frame=frame, image=turn["image"], box=list(box),
                          accepted=16-len(weak), tinted_pixels=weak))
    return found
